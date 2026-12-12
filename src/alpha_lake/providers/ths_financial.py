"""THS Financial-API transport. Only relative GET paths are admitted."""

from dataclasses import dataclass
from io import StringIO
import os
from pathlib import Path
import re
from urllib.parse import quote, quote_plus

from dotenv import dotenv_values
import requests

from ..config import PROJECT_ROOT
from .base import (AuthError, EndpointUnavailableError, GatewayPayloadError, RateLimitError,
                   RateLimiter, RawEnvelope, redact)

HOST = "https://fuyao.aicubes.cn"
KEY_NAME = "HITHINK_FINANCE_API_KEY"
MAX_ATTEMPTS = 35
MIN_INTERVAL = .5
GROUP_LIMITS = {"auth": 3, "A": 10, "B": 10, "C": 8, "D": 4}


def _settings(root):
    root = Path(root).resolve()
    path = root / ".env"
    if path.is_symlink() or path.resolve() != path:
        raise AuthError("Unsafe project configuration")
    values = {}
    if path.is_file():
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        text = "\n".join(line for line in lines if re.match(
            r"^\s*(?:export\s+)?(?:HITHINK_FINANCE_API_KEY|TUSHARE_TOKEN)\s*=", line))
        values = dotenv_values(stream=StringIO(text), interpolate=False)
    key = os.getenv(KEY_NAME, "").strip() or (values.get(KEY_NAME) or "").strip()
    if (not key or not key.isascii() or any(c.isspace() for c in key) or key.startswith(("<", "$"))
            or key.casefold() in {"changeme", "replace_me", "your_api_key", "your_key"}):
        raise AuthError("HITHINK_FINANCE_API_KEY is missing or invalid")
    return key, (os.getenv("TUSHARE_TOKEN"), values.get("TUSHARE_TOKEN"))


@dataclass(frozen=True)
class Security:
    ts_code: str
    is_bj: bool


def normalize_code(raw):
    """Keep leading zeros. Explicit suffixes must agree with the A-share board."""
    if not isinstance(raw, str):
        raise ValueError("Expected a six-digit security identifier")
    m = re.fullmatch(r"(?:(SH|SZ|BJ)\.?)?(\d{6})(?:\.(SH|SZ|BJ))?", raw.strip().upper(), re.ASCII)
    if not m or (m[1] and m[3]):
        raise ValueError("Invalid A-share identifier")
    code = m[2]
    if code.startswith(("4", "8", "920")):
        exchange = "BJ"
    elif code.startswith(("600", "601", "603", "605", "688", "689")):
        exchange = "SH"
    elif code.startswith(("000", "001", "002", "003", "300", "301")):
        exchange = "SZ"
    else:
        raise ValueError("Unknown stock board")
    if (m[1] or m[3] or exchange) != exchange:
        raise ValueError("Market suffix conflicts with security code")
    return Security(f"{code}.{exchange}", exchange == "BJ")


def rows_of(payload):
    """Accept record lists and tabular payloads, reject unknown shapes explicitly."""
    data = payload.get("data")
    if isinstance(data, dict):
        if data.get("board_type") == "hot_money" and "hot_money_items" in data:
            groups = data["hot_money_items"]
            if not isinstance(groups, list) or not all(
                    isinstance(g, dict) and isinstance(g.get("rows"), list) for g in groups):
                raise GatewayPayloadError("Malformed hot-money groups")
            return rows_of({"data": [row for g in groups for row in g["rows"]]})
        for key in ("stock_items", "item", "list", "rows", "items", "records", "result", "data"):
            if isinstance(data.get(key), list):
                values = data[key]
                fields = data.get("fields") or data.get("columns")
                if values and isinstance(values[0], list) and isinstance(fields, list):
                    if any(not isinstance(x, str) for x in fields) or len(set(fields)) != len(fields):
                        raise GatewayPayloadError("Invalid column list")
                    if any(not isinstance(row, list) or len(row) != len(fields) for row in values):
                        raise GatewayPayloadError("Inconsistent row width")
                    return [dict(zip(fields, row, strict=True)) for row in values]
                data = values
                break
        else:
            if data and all(not isinstance(v, (dict, list)) for v in data.values()):
                return [data]
    if isinstance(data, list) and all(isinstance(row, dict) for row in data):
        return data
    raise GatewayPayloadError("Missing or unsupported response table")


class THSFinancial:
    def __init__(self, *, root=PROJECT_ROOT, session=None, limiter=None, archive_root=None):
        self._key, other = _settings(root)
        self._secrets = tuple({v for key in (self._key, *other) if key
                               for v in (key, quote(key, safe=""), quote_plus(key))})
        self.limiter = limiter if limiter is not None else RateLimiter(interval=.6)
        if self.limiter.limit > MAX_ATTEMPTS or self.limiter.interval < MIN_INTERVAL:
            raise ValueError("Unsafe Financial-API request policy")
        self.archive_root = archive_root
        self.before_request = None
        self.last_receipt = None
        self.counts = dict.fromkeys(GROUP_LIMITS, 0)
        self.session = session if session is not None else requests.Session()
        if session is None:
            self.session.trust_env = False
            self.session.mount("https://", requests.adapters.HTTPAdapter(max_retries=0))

    def close(self):
        self.session.close()

    def _envelope(self, response, endpoint, params):
        status = response.status_code
        try:
            body = response.json()
        except ValueError:
            body = None
        if not isinstance(body, dict):
            body = {"code": None, "message": "Non-object or malformed JSON"}
        safe = redact(body, self._secrets)
        code = safe.get("code")
        ok = status == 200 and type(code) is int and code == 0
        rows = None
        if ok:
            try:
                rows = rows_of(safe)
            except GatewayPayloadError:
                pass
        # Drop debug traces and echoed request objects on error.
        if not ok:
            message = safe.get("message") or safe.get("msg") or "Request rejected"
            safe = {"code": code if type(code) in (int, str) else None,
                    "message": message[:240] if isinstance(message, str) else "Request rejected"}
        try:
            result = RawEnvelope.capture(provider="ths_financial", endpoint=endpoint, params=params,
                                         http_status=status, business_code=safe.get("code"),
                                         row_count=len(rows or []), payload=safe, secrets=self._secrets)
        except (TypeError, ValueError):
            raise GatewayPayloadError("Invalid gateway JSON") from None
        if self.archive_root is not None:
            result.archive("probe", self.archive_root)
        self.last_receipt = result
        if status in (401, 403):
            raise AuthError("Financial-API authentication rejected")
        if status == 429:
            raise RateLimitError("Financial-API HTTP 429")
        if status != 200:
            raise EndpointUnavailableError(f"Financial-API HTTP {status}")
        if not ok:
            raise GatewayPayloadError(f"Gateway code={result.business_code!r}: {safe['message']}")
        if rows is None:
            raise GatewayPayloadError("Unsupported gateway data shape")
        return result

    def get(self, endpoint, params, *, group=None):
        if not re.fullmatch(r"/api/[a-z0-9_-]+(?:/[a-z0-9_-]+)*", endpoint):
            raise ValueError("Expected a relative Financial-API endpoint")
        if group is not None and group not in self.counts:
            raise ValueError("Unknown probe group")
        if redact(params, self._secrets) != params or redact(endpoint, self._secrets) != endpoint:
            raise ValueError("Credentials cannot appear in the URL")
        for attempt in range(3):
            if group is not None and self.counts[group] >= GROUP_LIMITS[group]:
                raise RateLimitError("Probe group budget exhausted")
            self.limiter.acquire()
            if group is not None:
                self.counts[group] += 1
            self.last_receipt = None
            if self.before_request:
                self.before_request(group, endpoint, params)
            try:
                try:
                    response = self.session.get(HOST + endpoint, params=params, headers={"X-api-key": self._key},
                                                allow_redirects=False, timeout=(15, 45))
                finally:
                    # Start the next cooldown after transport, including failures.
                    self.limiter.last = self.limiter.clock()
                return self._envelope(response, endpoint, params)
            except (requests.Timeout, RateLimitError) as exc:
                if attempt == 2 or self.limiter.count >= self.limiter.limit or (
                        group and self.counts[group] >= GROUP_LIMITS[group]):
                    if isinstance(exc, RateLimitError):
                        raise
                    raise EndpointUnavailableError("Financial-API timeout") from None
                self.limiter.sleep(2 ** attempt)
            except requests.RequestException as exc:
                names = [type(exc).__name__]
                cause = exc.__context__
                while cause is not None and len(names) < 5:
                    names.append(type(cause).__name__)
                    cause = cause.__context__
                raise EndpointUnavailableError("/".join(names)) from None
