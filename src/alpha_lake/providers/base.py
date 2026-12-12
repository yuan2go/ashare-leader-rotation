"""Credential-free JSON receipts. Hashes cover canonical, sanitized JSON bytes."""

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from threading import Lock
import time

from ..config import PROJECT_ROOT

RAW = PROJECT_ROOT / "data/raw"
NAME = re.compile(r"[a-z][a-z0-9_]*")
SENSITIVE = re.compile(r"token|api[_-]?key|authorization|secret|password|cookie", re.I)
CREDENTIAL = re.compile(r"(?i)((?:[\w-]*(?:token|api[_-]?key|authorization|secret|password))"
                        r"""["']?\s*[=:]\s*["']?(?:Bearer\s+)?)[^&\s,"'}]+""")


class ProviderError(RuntimeError):
    """Only sanitized diagnostics may be passed to this exception."""


class AuthError(ProviderError):
    pass


class RateLimitError(ProviderError):
    pass


class GatewayPayloadError(ProviderError):
    pass


class EndpointUnavailableError(ProviderError):
    pass


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def digest(value):
    return sha256(canonical(value)).hexdigest()


def redact(value, secrets=()):
    """Remove named credentials and literal echoes, including nested text and keys."""
    if isinstance(value, dict):
        return {redact(k, secrets): "[redacted]" if SENSITIVE.search(k) else redact(v, secrets)
                for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(x, secrets) for x in value]
    if isinstance(value, str):
        for secret in secrets:
            if secret:
                value = value.replace(secret, "[redacted]")
        return CREDENTIAL.sub(r"\1[redacted]", value)
    return value


@dataclass(frozen=True)
class RawEnvelope:
    provider: str
    endpoint: str
    params: dict = field(repr=False)
    fetched_at_utc: str
    http_status: int
    business_code: int | str | None
    row_count: int
    response_sha256: str
    payload: object = field(repr=False)

    @classmethod
    def capture(cls, *, provider, endpoint, params, http_status, business_code, row_count,
                payload, secrets=(), fetched_at_utc=None):
        body = redact(payload, secrets)
        when = fetched_at_utc or datetime.now(UTC).isoformat()
        obj = cls(provider, endpoint, redact(params, secrets), when, http_status,
                  redact(business_code, secrets), row_count, digest(body), body)
        obj.verify()
        return obj

    def verify(self):
        if not NAME.fullmatch(self.provider) or not re.fullmatch(r"/?[a-zA-Z0-9_/-]+", self.endpoint):
            raise ValueError("Unsafe provider or endpoint")
        if (not isinstance(self.params, dict) or not isinstance(self.row_count, int) or self.row_count < 0
                or not 100 <= self.http_status <= 599
                or datetime.fromisoformat(self.fetched_at_utc).utcoffset() != timedelta(0)):
            raise ValueError("Invalid receipt metadata")
        if redact(self.params) != self.params or redact(self.payload) != self.payload:
            raise ValueError("Unsanitized receipt")
        if digest(self.payload) != self.response_sha256:
            raise ValueError("Response SHA-256 mismatch")
        return self

    def archive(self, dataset, root=RAW):
        """An identical envelope always maps to the same immutable, content-named file."""
        self.verify()
        if not NAME.fullmatch(dataset):
            raise ValueError("Unsafe dataset")
        folder = Path(root).absolute() / self.provider / dataset
        if folder.resolve() != folder:
            raise ValueError("Redirected receipt directory")
        folder.mkdir(parents=True, exist_ok=True)
        data = canonical(asdict(self))
        path = folder / (sha256(data).hexdigest() + ".json")
        if path.is_symlink():
            raise ValueError("Linked receipt")
        try:
            with path.open("xb") as out:
                out.write(data + b"\n")
        except FileExistsError:
            if path.read_bytes() != data + b"\n":
                raise ValueError("Receipt collision")
        return path

    @classmethod
    def replay(cls, path):
        path = Path(path).absolute()
        if path.resolve() != path:
            raise ValueError("Redirected receipt")
        raw = path.read_bytes()
        obj = cls(**json.loads(raw)).verify()
        if raw != canonical(asdict(obj)) + b"\n" or digest(asdict(obj)) != path.stem:
            raise ValueError("Envelope SHA-256 mismatch")
        return obj


class RateLimiter:
    """Reserve before each physical request, including failed attempts and retries."""

    def __init__(self, limit=35, interval=.5, *, clock=time.perf_counter, sleep=time.sleep):
        if type(limit) is not int or limit < 1 or not math.isfinite(interval) or interval < 0:
            raise ValueError("Invalid request budget or interval")
        self.limit, self.interval = limit, interval
        self.count, self.last = 0, None
        self.clock, self.sleep = clock, sleep
        self.lock = Lock()

    def acquire(self, backoff=0):
        with self.lock:
            if self.count >= self.limit:
                raise RateLimitError("Request budget exhausted")
            if self.last is not None:
                deadline = self.last + max(self.interval, backoff)
                while (wait := deadline - self.clock()) > 0:
                    self.sleep(wait)
            self.last = self.clock()
            self.count += 1
            return self.count
