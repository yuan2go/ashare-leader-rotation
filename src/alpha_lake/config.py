"""Project-local configuration. Secrets have no printable representation."""

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import ClassVar
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from dotenv import dotenv_values

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESEARCH_START = date(2016, 1, 1)
SHANGHAI = ZoneInfo("Asia/Shanghai")
DEFAULT_TUSHARE_URL = "https://api.tushare.pro"
PLACEHOLDERS = {"token", "your_token", "your_tushare_token", "replace_me", "changeme", "change_me"}


@dataclass(frozen=True)
class Settings:
    research_start: ClassVar[date] = RESEARCH_START
    timezone: ClassVar[ZoneInfo] = SHANGHAI
    root: Path
    tushare_token: str | None = field(default=None, repr=False)
    tushare_http_url: str = field(default=DEFAULT_TUSHARE_URL, repr=False)

    @property
    def lake_root(self) -> Path:
        return self.root / "data" / "lake"

    @property
    def raw_root(self) -> Path:
        return self.root / "data" / "raw"

    @property
    def reports_dir(self) -> Path:
        return self.root / "reports"

    @property
    def token_configured(self) -> bool:
        token = self.tushare_token
        return bool(token and not any(char.isspace() for char in token)
                    and token.casefold().strip("<>") not in PLACEHOLDERS
                    and not token.startswith(("${", "<")))

    @property
    def endpoint_configured(self) -> bool:
        try:
            url = urlsplit(self.tushare_http_url)
            return bool(url.scheme in {"http", "https"} and url.hostname
                        and url.port != 0 and not url.username and not url.password
                        and not url.query and not url.fragment
                        and not any(char.isspace() for char in self.tushare_http_url)
                        and (not self.tushare_token or self.tushare_token not in self.tushare_http_url))
        except ValueError:
            return False


def load_settings(root: Path = PROJECT_ROOT) -> Settings:
    root = root.resolve()
    config_path = root / ".env"
    # Never follow a linked secret file into another repository.
    if config_path.is_symlink() or config_path.resolve().parent != root:
        raise ValueError("Unsafe project environment file")
    config = dotenv_values(config_path, interpolate=False) if config_path.is_file() else {}
    token = (config.get("TUSHARE_TOKEN") or "").strip() or None
    url = (config.get("TUSHARE_HTTP_URL") or DEFAULT_TUSHARE_URL).strip()
    return Settings(root, token, url)
