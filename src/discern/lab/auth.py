"""Login, signed session tokens and role checks (D034).

401 means "log in"; 403 means "logged in, but your role may not do this". The user is re-read from the database on
every request, so disabling an account or changing a role takes effect at once, and logout revokes the token."""
from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from urllib.parse import urlparse

import jwt
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse, Response

from ..research import BANNER
from .context import SecurityContext, security_context
from .crypto import VaultError
from .passwords import verify_password
from .ratelimit import classify
from .settings import SecurityConfigError

COOKIE = "discern_session"
ROLES = ("technician", "reviewer", "admin")
RANK = {role: i for i, role in enumerate(ROLES, 1)}
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


@dataclass(frozen=True)
class User:
    username: str
    role: str
    jti: str = ""
    expires: datetime | None = None


# ---------------------------------------------------------------------- tokens
def issue_token(ctx: SecurityContext, username: str, role: str, now: datetime | None = None) -> tuple[str, datetime]:
    now = now or datetime.now(UTC)
    expires = now + timedelta(hours=ctx.config.session_hours)
    claims = {"sub": username, "role": role, "jti": uuid.uuid4().hex, "iat": int(now.timestamp()), "exp": expires}
    return jwt.encode(claims, ctx.config.secret_key, algorithm="HS256"), expires


def read_token(ctx: SecurityContext, token: str) -> dict | None:
    """Claims of a valid, unexpired, unrevoked token, else None. Only HS256 is accepted."""
    try:
        claims = jwt.decode(token, ctx.config.secret_key, algorithms=["HS256"], options={"require": ["exp", "sub", "jti"]})
    except jwt.PyJWTError:
        return None
    if ctx.store is None or ctx.store.is_revoked(str(claims["jti"])):
        return None
    return claims


def _token_from(request: Request) -> tuple[str | None, bool]:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer ") and len(header) > 7:
        return header[7:].strip(), False
    cookie = request.cookies.get(COOKIE)
    return (cookie, True) if cookie else (None, False)


def authenticate(request: Request, ctx: SecurityContext) -> tuple[User | None, bool]:
    """(user, came_from_cookie). The role comes from the database, never from the token."""
    token, via_cookie = _token_from(request)
    if not token or ctx.store is None:
        return None, via_cookie
    claims = read_token(ctx, token)
    if claims is None:
        return None, via_cookie
    row = ctx.store.get_user(str(claims["sub"]))
    if row is None or not row["active"]:
        return None, via_cookie
    return User(row["username"], row["role"], str(claims["jti"]), datetime.fromtimestamp(int(claims["exp"]), UTC)), via_cookie


def peek_user(request: Request) -> User | None:
    """The signed-in user for page chrome; never raises."""
    try:
        ctx = security_context(request)
        return authenticate(request, ctx)[0] if ctx.config.require_login else None
    except (SecurityConfigError, sqlite3.Error, VaultError):
        return None


# ---------------------------------------------------------------------- dependencies
def _same_origin(request: Request) -> bool:
    origin = request.headers.get("origin")
    return not origin or urlparse(origin).netloc == request.headers.get("host", "")


def enforce(request: Request, minimum: str) -> User | None:
    """401 if not logged in, 403 if the role is too low. Does nothing (returns None) when login is switched off."""
    if minimum not in RANK:
        raise ValueError(minimum)
    ctx = security_context(request)
    if not ctx.config.require_login:
        return None
    user, via_cookie = authenticate(request, ctx)
    if user is None:
        raise HTTPException(401, "Log in to continue.", headers={"WWW-Authenticate": "Bearer"})
    if via_cookie and request.method not in SAFE_METHODS and not _same_origin(request):
        ctx.audit(user.username, user.role, "csrf_blocked", "refused", {"path": request.url.path})
        raise HTTPException(403, "Cross-site request refused.")
    if RANK[user.role] < RANK[minimum]:
        ctx.audit(user.username, user.role, "access_denied", "forbidden", {"path": request.url.path, "needs": minimum})
        raise HTTPException(403, "Your role is not allowed to do this.")
    request.state.user = user
    return user


def require_role(minimum: str):
    """FastAPI dependency for `enforce`."""
    if minimum not in RANK:
        raise ValueError(minimum)

    def dependency(request: Request) -> User | None:
        return enforce(request, minimum)

    return dependency


def login_state(request: Request) -> tuple[User | None, bool]:
    """(signed-in user, whether login is switched on) for page chrome; never raises."""
    try:
        ctx = security_context(request)
    except SecurityConfigError:
        return None, True
    return peek_user(request), ctx.config.require_login


def capabilities(user: User | None, login_enabled: bool) -> dict[str, bool]:
    """What the page chrome may offer this visitor (D037). Hiding an option is a courtesy so that nobody is offered
    what they cannot use; `enforce` is the control that actually refuses the request."""
    if not login_enabled:                                   # development mode: nothing is hidden
        return {"study": True, "lab": False, "review": False, "admin": False}
    rank = RANK[user.role] if user is not None else 0
    return {"study": rank >= RANK["reviewer"], "lab": rank >= RANK["technician"],
            "review": rank >= RANK["reviewer"], "admin": rank >= RANK["admin"]}


# ---------------------------------------------------------------------- sign in and out
def login(ctx: SecurityContext, username: str, password: str) -> tuple[str, datetime, User] | None:
    """Check a password. Failures are audited, return None, and take about as long as a success."""
    row = ctx.store.get_user(username) if ctx.store else None
    ok = verify_password(password, row["password_hash"] if row else ctx.dummy_hash)
    if not (row and ok and row["active"]):
        reason = "disabled" if row and ok and not row["active"] else "bad_credentials"
        ctx.audit(username if row else "unknown", row["role"] if row else "-", "login", "failure", {"reason": reason})
        return None
    token, expires = issue_token(ctx, row["username"], row["role"])
    ctx.audit(row["username"], row["role"], "login", "success")
    return token, expires, User(row["username"], row["role"])


def set_session_cookie(response: Response, ctx: SecurityContext, request: Request, token: str, expires: datetime) -> None:
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict", secure=request.url.scheme == "https",
                        max_age=int(ctx.config.session_hours * 3600), expires=expires, path="/")


def logout(ctx: SecurityContext, user: User) -> None:
    if ctx.store is not None and user.jti and user.expires is not None:
        ctx.store.revoke_token(user.jti, user.expires.isoformat(timespec="seconds"))
    ctx.audit(user.username, user.role, "logout", "ok")


# ---------------------------------------------------------------------- rate limiting
async def rate_limit_middleware(request: Request, call_next):
    ctx = security_context(request)
    bucket = classify(request.method, request.url.path)
    if bucket is not None and ctx.limiter.enabled:
        client = request.client.host if request.client else "unknown"
        allowed, wait = ctx.limiter.hit(client, bucket)
        if not allowed:
            if ctx.limiter.first_refusal_this_window(client, bucket):
                ctx.audit("-", "-", "rate_limited", "refused", {"bucket": bucket, "path": request.url.path})
            return JSONResponse({"detail": f"Too many requests. Try again in {wait} seconds.", "banner": BANNER},
                                status_code=429, headers={"Retry-After": str(wait), "X-Research-Use": BANNER,
                                                          "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})
    return await call_next(request)
