"""Security settings (D034). Defaults live in config.yaml, environment variables override them, and secrets come ONLY
from the environment or a git-ignored .env file. With login on, a missing or weak key stops the app from starting."""
from __future__ import annotations

import base64
import binascii
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv

DEFAULT_LIMITS = {"login": 5, "heavy": 30, "api": 120}      # requests per client per minute
MIN_SECRET_CHARS = 32
HINT = "Run: python scripts/init_security.py (it writes a git-ignored .env with random keys)."


class SecurityConfigError(RuntimeError):
    """The security settings are unusable. The message never contains a key."""


@dataclass(frozen=True)
class SecurityConfig:
    require_login: bool = True
    rate_limit_enabled: bool = True
    session_hours: float = 8.0
    bcrypt_rounds: int = 12
    db_path: Path = Path("data/lab/discern_lab.db")
    limits: Mapping[str, int] = field(default_factory=lambda: dict(DEFAULT_LIMITS))
    default_prevalence: float = 0.05
    secret_key: bytes = field(default=b"", repr=False)
    data_key: bytes = field(default=b"", repr=False)


def _flag(value: str | None, default: bool) -> bool:
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() not in {"0", "false", "no", "off"}


def decode_data_key(text: str) -> bytes:
    """URL-safe base64 of exactly 32 random bytes."""
    try:
        key = base64.urlsafe_b64decode(text.strip() + "=" * (-len(text.strip()) % 4))
    except (binascii.Error, ValueError):
        raise SecurityConfigError(f"DISCERN_DATA_KEY is not valid base64. {HINT}") from None
    if len(key) != 32:
        raise SecurityConfigError(f"DISCERN_DATA_KEY must decode to 32 bytes. {HINT}")
    return key


def load_security(root: Path | None = None, environ: Mapping[str, str] | None = None) -> SecurityConfig:
    """Read config.yaml (section `security`) and the environment. `environ=None` also loads <root>/.env
    (or the file named by DISCERN_ENV_FILE, so the keys can live outside a synced folder)."""
    root = Path(root or os.environ.get("DISCERN_ROOT", ".")).resolve()
    if environ is None:
        env_file = Path(os.environ.get("DISCERN_ENV_FILE") or root / ".env")
        if env_file.is_file():
            load_dotenv(env_file, override=False)
        environ = os.environ
    config_file = root / "config.yaml"
    section = {}
    if config_file.is_file():
        section = (yaml.safe_load(config_file.read_text(encoding="utf-8")) or {}).get("security", {}) or {}

    require_login = _flag(environ.get("DISCERN_REQUIRE_LOGIN"), bool(section.get("require_login", True)))
    rate_limit = _flag(environ.get("DISCERN_RATE_LIMIT"), bool(section.get("rate_limit_enabled", True)))
    limits = {**DEFAULT_LIMITS, **{k: int(v) for k, v in (section.get("rate_limits") or {}).items()}}
    rounds = int(environ.get("DISCERN_BCRYPT_ROUNDS") or section.get("bcrypt_rounds", 12))
    if not 4 <= rounds <= 16:
        raise SecurityConfigError("bcrypt_rounds must be between 4 and 16.")
    db_path = Path(environ.get("DISCERN_DB_PATH") or section.get("db_path", "data/lab/discern_lab.db"))
    db_path = db_path if db_path.is_absolute() else root / db_path

    secret = environ.get("DISCERN_SECRET_KEY", "").encode("utf-8")
    data_key = b""
    if require_login:
        if len(secret) < MIN_SECRET_CHARS:
            raise SecurityConfigError(f"DISCERN_SECRET_KEY is missing or shorter than {MIN_SECRET_CHARS} characters. {HINT}")
        raw_data_key = environ.get("DISCERN_DATA_KEY", "")
        if not raw_data_key:
            raise SecurityConfigError(f"DISCERN_DATA_KEY is missing. {HINT}")
        data_key = decode_data_key(raw_data_key)
    return SecurityConfig(
        require_login=require_login, rate_limit_enabled=rate_limit,
        session_hours=float(section.get("session_hours", 8)), bcrypt_rounds=rounds, db_path=db_path,
        limits=limits, default_prevalence=float(section.get("default_prevalence", 0.05)),
        secret_key=secret, data_key=data_key,
    )
