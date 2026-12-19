"""Shared test setup.

The older tests were written before login existed, so by default the app runs with login and rate limits OFF. Tests of
login, roles, storage and rate limits use the `lab` fixture, which switches login ON with a temporary encrypted database."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ["DISCERN_REQUIRE_LOGIN"] = "0"
os.environ["DISCERN_RATE_LIMIT"] = "0"

from lab_support import DATA_KEY, SECRET, USERS, FakeClock

from discern.api.app import app
from discern.lab.context import SecurityContext
from discern.lab.passwords import hash_password
from discern.lab.ratelimit import RateLimiter
from discern.lab.settings import DEFAULT_LIMITS, SecurityConfig


@dataclass
class Lab:
    ctx: SecurityContext
    path: Path
    clock: FakeClock = field(default_factory=FakeClock)

    def client(self) -> TestClient:
        """A fresh client (its own cookie jar). Server faults come back as 500s instead of raising."""
        return TestClient(app, raise_server_exceptions=False)

    def login(self, role: str, client: TestClient | None = None) -> TestClient:
        client = client or self.client()
        name, password = USERS[role]
        response = client.post("/api/auth/login", json={"username": name, "password": password})
        assert response.status_code == 200, response.text
        return client

    def bearer(self, role: str) -> dict[str, str]:
        name, password = USERS[role]
        token = self.client().post("/api/auth/login", json={"username": name, "password": password}).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    def limit(self, **limits: int) -> None:
        """Switch rate limiting on with a controllable clock."""
        self.ctx.limiter = RateLimiter({**DEFAULT_LIMITS, **limits}, clock=self.clock)

    def db_bytes(self) -> bytes:
        """Everything SQLite wrote for this database, including any journal or WAL file."""
        return b"".join(p.read_bytes() for p in sorted(self.path.parent.glob(self.path.name + "*")))


def make_context(tmp_path: Path, *, secret: bytes = SECRET, data_key: bytes = DATA_KEY) -> SecurityContext:
    config = SecurityConfig(require_login=True, rate_limit_enabled=False, bcrypt_rounds=4, db_path=tmp_path / "lab.db",
                            secret_key=secret, data_key=data_key)
    ctx = SecurityContext(config, environ={})
    for role, (name, password) in USERS.items():
        ctx.store.create_user(name, role, hash_password(password, 4))
    return ctx


@pytest.fixture
def lab(tmp_path: Path):
    """The real app with login ON, a temporary encrypted database, fast password hashing and three seeded users."""
    ctx = make_context(tmp_path)
    previous = getattr(app.state, "security", None)
    app.state.security = ctx
    try:
        yield Lab(ctx, tmp_path / "lab.db")
    finally:
        if previous is None:
            del app.state.security
        else:
            app.state.security = previous
