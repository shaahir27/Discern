"""One object per app that holds the security settings, the encrypted store, the vault and the rate limiter."""
from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from pathlib import Path

from fastapi import Request

from ..research import workspace
from .crypto import Vault
from .passwords import check_policy, hash_password
from .ratelimit import RateLimiter
from .settings import SecurityConfig, load_security
from .store import LabStore, UserExists

log = logging.getLogger("discern.security")


class SecurityContext:
    def __init__(self, config: SecurityConfig, environ: Mapping[str, str] | None = None) -> None:
        self.config = config
        self.limiter = RateLimiter(config.limits, enabled=config.rate_limit_enabled)
        self.vault = Vault(config.data_key) if config.require_login else None
        self.store = LabStore(config.db_path, self.vault) if config.require_login and self.vault else None
        self._dummy_hash: str | None = None
        if self.store is not None:
            self._bootstrap_admin(environ if environ is not None else os.environ)
        else:
            log.warning("Login is switched off (DISCERN_REQUIRE_LOGIN=0). Use this for development only.")

    @property
    def dummy_hash(self) -> str:
        """Checked when a user name does not exist, so a missing user takes as long as a wrong password."""
        if self._dummy_hash is None:
            self._dummy_hash = hash_password("not-a-real-password", self.config.bcrypt_rounds)
        return self._dummy_hash

    def _bootstrap_admin(self, environ: Mapping[str, str]) -> None:
        """First start only: create an admin from DISCERN_ADMIN_USER / DISCERN_ADMIN_PASSWORD, if both are set."""
        name, password = environ.get("DISCERN_ADMIN_USER", ""), environ.get("DISCERN_ADMIN_PASSWORD", "")
        if not (name and password) or self.store is None or self.store.count_users() > 0:
            return
        check_policy(password, name)
        try:
            self.store.create_user(name, "admin", hash_password(password, self.config.bcrypt_rounds))
            self.store.add_audit(name, "admin", "user_create", "ok", {"target": name, "via": "bootstrap"})
        except UserExists:
            pass

    def audit(self, username: str, role: str, action: str, outcome: str, detail: dict | None = None, *,
              critical: bool = False) -> None:
        """Write an audit row. A critical action fails loudly if it cannot be recorded; others only log the fault."""
        if self.store is None:
            return
        try:
            self.store.add_audit(username, role, action, outcome, detail)
        except Exception:
            log.exception("audit write failed for action %s", action)   # never logs the detail
            if critical:
                raise


def security_context(request: Request) -> SecurityContext:
    state = request.app.state
    ctx = getattr(state, "security", None)
    if ctx is None:
        ctx = SecurityContext(load_security(workspace()))
        state.security = ctx
    return ctx


def build_context(root: Path | None = None) -> SecurityContext:
    return SecurityContext(load_security(root or workspace()))
