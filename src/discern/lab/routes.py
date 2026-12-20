"""Routes for sign-in, the lab workspace (queue, review, report) and administration (D034).

`register` is called once from the app. Every route that touches stored or uploaded data names the lowest role that
may use it, so the rule is visible next to the route. Pages and JSON endpoints share the same service functions."""
from __future__ import annotations

from collections.abc import Callable
from urllib.parse import parse_qs, quote

from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from pydantic import ValidationError

from ..prevalence import archived_predictive_values
from ..research import BANNER
from . import service
from .auth import RANK, ROLES, User, login, logout, require_role, set_session_cookie
from .context import SecurityContext, security_context
from .passwords import check_policy, hash_password
from .report_pdf import build_report
from .schemas import (
    SAMPLE_ID,
    LabSamplesRequest,
    LoginRequest,
    ReviewRequest,
    UserCreate,
    UserUpdate,
)
from .store import UserExists

MAX_JSON_BYTES = 8 * 1024 * 1024
# pydantic treats `pattern` as a search, so it must be anchored or "a b" would pass because "a" matches
SAMPLE_PATH = Path(pattern=f"^{SAMPLE_ID.pattern}$", description="Sample ID")
PREVALENCE = Query(None, ge=0.001, le=0.5)
AUDIT_SAMPLE_SEARCH = Query("", pattern=r"^[A-Za-z0-9_.-]{0,64}$")
TECH, REVIEWER, ADMIN = (Depends(require_role(r)) for r in ROLES)


def safe_next(value: str | None) -> str:
    """Only a local path may be used after sign-in (no scheme, no host, no backslash)."""
    if value and value.startswith("/") and not value.startswith("//") and "\\" not in value and len(value) < 300:
        return value
    return "/"


def first_error(error: ValidationError) -> str:
    message = error.errors(include_input=False)[0]["msg"]
    return message.removeprefix("Value error, ")


async def read_form(request: Request, allowed: set[str], limit: int = 16 * 1024) -> dict[str, str]:
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/x-www-form-urlencoded":
        raise HTTPException(415, "Use the form on the page.")
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > limit:
            raise HTTPException(413, "The form is too large.")
    try:
        parsed = parse_qs(bytes(body).decode("utf-8"), keep_blank_values=True, max_num_fields=12, errors="strict")
    except ValueError:
        raise HTTPException(422, "Check the form and try again.") from None
    if parsed.keys() - allowed or any(len(v) != 1 for v in parsed.values()):
        raise HTTPException(422, "Check the form and try again.")
    return {k: v[0] for k, v in parsed.items()}


def store_ctx(request: Request) -> SecurityContext:
    ctx = security_context(request)
    if ctx.store is None:
        raise HTTPException(503, "The lab workspace needs login. Set DISCERN_REQUIRE_LOGIN=1 and the keys in .env.")
    return ctx


def register(app: FastAPI, *, render: Callable, get_predictor: Callable, score_upload: Callable) -> None:
    from .auth import rate_limit_middleware

    app.middleware("http")(rate_limit_middleware)

    @app.middleware("http")
    async def size_limit(request: Request, call_next):
        declared = request.headers.get("content-length", "")
        if declared.isdigit() and int(declared) > MAX_JSON_BYTES:
            return JSONResponse({"detail": "The request is too large.", "banner": BANNER}, status_code=413,
                                headers={"X-Research-Use": BANNER, "X-Content-Type-Options": "nosniff"})
        return await call_next(request)

    # ------------------------------------------------------------------ sign in and out
    @app.post("/api/auth/login")
    def api_login(request: Request, payload: LoginRequest) -> Response:
        ctx = store_ctx(request)
        result = login(ctx, payload.username, payload.password)
        if result is None:
            raise HTTPException(401, "Wrong user name or password.")
        token, expires, user = result
        response = JSONResponse({"access_token": token, "token_type": "bearer", "username": user.username,
                                 "role": user.role, "expires_in": int(ctx.config.session_hours * 3600), "banner": BANNER})
        set_session_cookie(response, ctx, request, token, expires)
        return response

    @app.get("/login")
    def login_page(request: Request, next: str | None = None) -> Response:
        return render(request, "login", title="Log in", active="login", next=safe_next(next), error="")

    @app.post("/auth/login")
    async def form_login(request: Request) -> Response:
        ctx = store_ctx(request)
        form = await read_form(request, {"username", "password", "next"})
        destination = safe_next(form.get("next"))
        try:
            data = LoginRequest(username=form.get("username", ""), password=form.get("password", ""))
            result = login(ctx, data.username, data.password)
        except ValidationError:
            result = None
        if result is None:
            return render(request, "login", status=401, title="Log in", active="login", next=destination,
                          error="Wrong user name or password.")
        token, expires, _user = result
        response = RedirectResponse(destination, status_code=303)
        set_session_cookie(response, ctx, request, token, expires)
        return response

    @app.post("/api/auth/logout")
    def api_logout(request: Request, user: User | None = TECH) -> Response:
        if user is not None:
            logout(security_context(request), user)
        response = JSONResponse({"detail": "Logged out.", "banner": BANNER})
        response.delete_cookie("discern_session", path="/")
        return response

    @app.post("/auth/logout")
    def form_logout(request: Request, user: User | None = TECH) -> Response:
        if user is not None:
            logout(security_context(request), user)
        response = RedirectResponse("/login", status_code=303)
        response.delete_cookie("discern_session", path="/")
        return response

    @app.get("/api/auth/me")
    def me(user: User | None = TECH) -> dict:
        return {"username": user.username if user else None, "role": user.role if user else None, "banner": BANNER}

    # ------------------------------------------------------------------ samples (JSON)
    @app.post("/api/lab/samples")
    def api_ingest(request: Request, payload: LabSamplesRequest, user: User | None = TECH) -> dict:
        ctx = store_ctx(request)
        predictor = get_predictor(request)
        samples = {s.sample_id: {"variants": [{"gene": v.gene, "mutation": v.mutation, "frs": v.frs} for v in s.variants],
                                 "assay": s.assay, "patient_id": s.patient_id, "metadata": {}, "vcf_needs_review": []}
                   for s in payload.samples}
        records, *_ = score_upload(samples, predictor)
        results = service.ingest(ctx, user, records, {sid: s["assay"] for sid, s in samples.items()}, predictor)
        return {"results": results, "banner": BANNER}

    @app.get("/api/lab/queue")
    def api_queue(request: Request, prevalence: float | None = PREVALENCE, _user: User | None = TECH) -> dict:
        ctx = store_ctx(request)
        prev = prevalence if prevalence is not None else ctx.config.default_prevalence
        return {"prevalence": prev, "queue": service.queue(ctx, get_predictor(request), prev), "banner": BANNER}

    @app.get("/api/lab/samples/{sample_id}")
    def api_sample(request: Request, sample_id: str = SAMPLE_PATH, prevalence: float | None = PREVALENCE,
                   _user: User | None = TECH) -> dict:
        ctx = store_ctx(request)
        item = ctx.store.get_sample(sample_id)
        if item is None:
            raise HTTPException(404, "That sample is not in the lab workspace.")
        prev = prevalence if prevalence is not None else ctx.config.default_prevalence
        return {**service.sample_view(item, get_predictor(request), prev), "banner": BANNER}

    @app.post("/api/lab/samples/{sample_id}/review")
    def api_review(request: Request, payload: ReviewRequest, sample_id: str = SAMPLE_PATH,
                   user: User | None = REVIEWER) -> dict:
        ctx = store_ctx(request)
        try:
            entry = service.review(ctx, user, sample_id, payload.decision, payload.final_call, payload.reason)
        except service.ReviewError as error:
            raise HTTPException(422, str(error)) from None
        if entry is None:
            raise HTTPException(404, "That sample is not in the lab workspace.")
        item = ctx.store.get_sample(sample_id)
        return {"review": entry, "decision": service.decision_of(item), "banner": BANNER}

    @app.get("/api/lab/samples/{sample_id}/report.pdf")
    def api_report(request: Request, sample_id: str = SAMPLE_PATH, prevalence: float | None = PREVALENCE,
                   user: User | None = TECH) -> Response:
        ctx = store_ctx(request)
        item = ctx.store.get_sample(sample_id)
        if item is None:
            raise HTTPException(404, "That sample is not in the lab workspace.")
        predictor = get_predictor(request)
        prev = prevalence if prevalence is not None else ctx.config.default_prevalence
        view = service.sample_view(item, predictor, prev)
        ppv, npv = archived_predictive_values(predictor.cat_metrics, prev)
        actor, role = (user.username, user.role) if user else ("system", "-")
        pdf = build_report(view, banner=BANNER, generated_by=actor, role=role, generated_at=ctx.store.clock(), ppv=ppv, npv=npv)
        ctx.audit(actor, role, "report_generate", "ok", {"sample_id": sample_id}, critical=True)
        return Response(pdf, media_type="application/pdf", headers={
            "Content-Disposition": f'attachment; filename="discern-report-{sample_id}.pdf"', "Cache-Control": "no-store"})

    # ------------------------------------------------------------------ pages
    @app.get("/lab")
    def lab_page(request: Request, prevalence: float | None = PREVALENCE, user: User | None = TECH) -> Response:
        ctx = store_ctx(request)
        prev = prevalence if prevalence is not None else ctx.config.default_prevalence
        rows = service.queue(ctx, get_predictor(request), prev)
        return render(request, "lab_queue", title="Lab workspace", active="lab", rows=rows, prevalence=prev,
                      ranked=sum(r["rank"] is not None for r in rows), pending=sum(r["status"] == "pending" for r in rows))

    def sample_page(request: Request, sample_id: str, user: User | None, *, error: str = "", status: int = 200) -> Response:
        ctx = store_ctx(request)
        item = ctx.store.get_sample(sample_id)
        if item is None:
            raise HTTPException(404, "That sample is not in the lab workspace.")
        view = service.sample_view(item, get_predictor(request), ctx.config.default_prevalence)
        return render(request, "lab_sample", status=status, title=f"Sample {sample_id}", active="lab", s=view,
                      can_review=bool(user and RANK[user.role] >= RANK["reviewer"]), error=error)

    @app.get("/lab/samples/{sample_id}")
    def lab_sample(request: Request, sample_id: str = SAMPLE_PATH, user: User | None = TECH) -> Response:
        return sample_page(request, sample_id, user)

    @app.post("/lab/samples/{sample_id}/review")
    async def lab_review(request: Request, sample_id: str = SAMPLE_PATH, user: User | None = REVIEWER) -> Response:
        ctx = store_ctx(request)
        form = await read_form(request, {"decision", "final_call", "reason"})
        try:
            data = ReviewRequest(decision=form.get("decision", ""), final_call=form.get("final_call") or None,
                                 reason=form.get("reason", ""))
            entry = service.review(ctx, user, sample_id, data.decision, data.final_call, data.reason)
        except (ValidationError, service.ReviewError) as error:
            message = first_error(error) if isinstance(error, ValidationError) else str(error)
            return sample_page(request, sample_id, user, error=message, status=422)
        if entry is None:
            raise HTTPException(404, "That sample is not in the lab workspace.")
        return RedirectResponse(f"/lab/samples/{quote(sample_id)}", status_code=303)

    # ------------------------------------------------------------------ administration
    @app.get("/api/admin/users")
    def api_users(request: Request, _user: User | None = ADMIN) -> dict:
        return {"users": store_ctx(request).store.list_users(), "banner": BANNER}

    def create_user(ctx: SecurityContext, admin: User | None, data: UserCreate) -> None:
        check_policy(data.password, data.username)
        ctx.store.create_user(data.username, data.role, hash_password(data.password, ctx.config.bcrypt_rounds))
        ctx.audit(admin.username if admin else "system", admin.role if admin else "-", "user_create", "ok",
                  {"target": data.username, "role": data.role}, critical=True)

    def update_user(ctx: SecurityContext, admin: User | None, username: str, data: UserUpdate) -> None:
        if admin and username == admin.username and (data.active is False or (data.role and data.role != "admin")):
            raise ValueError("You cannot disable or demote your own account.")
        if data.password is not None:
            check_policy(data.password, username)
        ok = ctx.store.update_user(username, role=data.role, active=data.active,
                                   password_hash=hash_password(data.password, ctx.config.bcrypt_rounds) if data.password else None)
        if not ok:
            raise LookupError(username)
        changed = [name for name, value in (("role", data.role), ("active", data.active), ("password", data.password)) if value is not None]
        ctx.audit(admin.username if admin else "system", admin.role if admin else "-", "user_update", "ok",
                  {"target": username, "changed": changed, "role": data.role, "active": data.active}, critical=True)

    @app.post("/api/admin/users", status_code=201)
    def api_create_user(request: Request, payload: UserCreate, admin: User | None = ADMIN) -> dict:
        ctx = store_ctx(request)
        try:
            create_user(ctx, admin, payload)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        except UserExists:
            raise HTTPException(409, "That user name is taken.") from None
        return {"username": payload.username, "role": payload.role, "banner": BANNER}

    @app.patch("/api/admin/users/{username}")
    def api_update_user(request: Request, payload: UserUpdate, username: str = Path(pattern=r"^[A-Za-z0-9_.-]{3,32}$"),
                        admin: User | None = ADMIN) -> dict:
        ctx = store_ctx(request)
        try:
            update_user(ctx, admin, username, payload)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        except LookupError:
            raise HTTPException(404, "No such user.") from None
        return {"username": username, "banner": BANNER}

    @app.get("/api/admin/audit")
    def api_audit(request: Request, limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0, le=1_000_000),
                  action: str | None = Query(None, pattern=r"^[a-z_]{1,40}$"),
                  username: str | None = Query(None, max_length=64), sample_id: str = AUDIT_SAMPLE_SEARCH,
                  admin: User | None = ADMIN) -> dict:
        ctx = store_ctx(request)
        rows, total = ctx.store.list_audit(limit, offset, action, username, sample_id=sample_id)
        ctx.audit(admin.username if admin else "system", admin.role if admin else "-", "audit_view", "ok")
        return {"total": total, "entries": rows, "banner": BANNER}

    @app.get("/api/admin/audit/verify")
    def api_audit_verify(request: Request, admin: User | None = ADMIN) -> dict:
        ctx = store_ctx(request)
        result = ctx.store.verify_audit()
        ctx.audit(admin.username if admin else "system", admin.role if admin else "-", "audit_verify",
                  "ok" if result["ok"] else "broken")
        return {**result, "banner": BANNER}

    def users_page(request: Request, *, edit: str | None = None, error: str = "", notice: dict | None = None,
                   status: int = 200) -> Response:
        users = store_ctx(request).store.list_users()
        edited_user = next((record for record in users if record["username"] == edit), None)
        return render(request, "admin_users", status=status, title="Users", active="admin-users",
                      users=users, edited_user=edited_user, roles=ROLES, error=error, notice=notice)

    @app.get("/admin/users")
    def admin_users(request: Request, edit: str | None = Query(None, pattern=r"^[A-Za-z0-9_.-]{3,32}$"),
                    _admin: User | None = ADMIN) -> Response:
        return users_page(request, edit=edit)

    @app.post("/admin/users")
    async def admin_create(request: Request, admin: User | None = ADMIN) -> Response:
        ctx = store_ctx(request)
        form = await read_form(request, {"username", "password", "role"})
        try:
            data = UserCreate(username=form.get("username", ""), password=form.get("password", ""), role=form.get("role", ""))
            create_user(ctx, admin, data)
        except ValidationError as error:
            return users_page(request, error=first_error(error), status=422)
        except ValueError as error:
            return users_page(request, error=str(error), status=422)
        except UserExists:
            return users_page(request, error="That user name is taken.", status=409)
        return users_page(request, notice={"key": "users.created", "name": data.username})

    @app.post("/admin/users/{username}")
    async def admin_update(request: Request, username: str = Path(pattern=r"^[A-Za-z0-9_.-]{3,32}$"),
                           admin: User | None = ADMIN) -> Response:
        ctx = store_ctx(request)
        form = await read_form(request, {"role", "active", "password"})
        try:
            data = UserUpdate(role=form.get("role") or None, password=form.get("password") or None,
                              active={"1": True, "0": False}.get(form.get("active", "")))
            update_user(ctx, admin, username, data)
        except ValidationError as error:
            return users_page(request, edit=username, error=first_error(error), status=422)
        except ValueError as error:
            return users_page(request, edit=username, error=str(error), status=422)
        except LookupError:
            raise HTTPException(404, "No such user.") from None
        return users_page(request, notice={"key": "users.updated", "name": username})

    @app.get("/admin/audit")
    def admin_audit(request: Request, page: int = Query(1, ge=1, le=100_000), action: str | None = Query(None, pattern=r"^[a-z_]{0,40}$"),
                    sample_id: str = AUDIT_SAMPLE_SEARCH, admin: User | None = ADMIN) -> Response:
        ctx = store_ctx(request)
        per_page = 50
        rows, total = ctx.store.list_audit(per_page, (page - 1) * per_page, action, sample_id=sample_id)
        actions = ctx.store.audit_actions()
        if action and action not in actions:
            actions.append(action)
        verdict = ctx.store.verify_audit()
        ctx.audit(admin.username if admin else "system", admin.role if admin else "-", "audit_view", "ok")
        return render(request, "admin_audit", title="Audit log", active="admin-audit", rows=rows, total=total, page=page,
                      per_page=per_page, action=action or "", actions=actions, verdict=verdict, sample_search=sample_id)
