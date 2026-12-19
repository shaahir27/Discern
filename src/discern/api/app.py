"""Serve the fixed research archive and the local Jinja interface."""

import logging
from collections import OrderedDict
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from secrets import token_urlsafe
from urllib.parse import parse_qs, quote, urlencode

import numpy as np
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi import Path as PathParam
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..decision import GENES, Predictor
from ..documentation import model_card
from ..domains import attach_domain_tracks
from ..grammar import valid_mutation
from ..i18n import COOKIE as LANG_COOKIE
from ..i18n import LANGS, local_path, pick, script_texts, translator
from ..importers import detect_and_parse_upload
from ..lab import service as lab_service
from ..lab.auth import User, capabilities, enforce, login_state, require_role
from ..lab.context import build_context, security_context
from ..lab.routes import register as register_lab
from ..label_shift import deduplicate_patient_probabilities, estimate_prevalence_mlls
from ..longitudinal import analyze_patient_timelines
from ..panels import PANELS, audit_sample_panel
from ..prevalence import adjust, archived_predictive_values
from ..quality import check_csv_quality
from ..research import (
    BANNER,
    MAX_CSV_BYTES,
    MODE,
    PROFILE_COLUMNS,
    REPORTS,
    Archive,
    UploadError,
    csv_text,
    read_batch,
    read_json,
    workspace,
)
from ..surveillance import batch_recurrence_audit
from ..validation import build as build_validation
from .schemas import PredictRequest

UI = Path(__file__).resolve().parents[1] / "ui"


def asset_url(name: str) -> str:
    version = (UI / "static" / name).stat().st_mtime_ns
    return f"/static/{name}?v={version}"


templates = Jinja2Templates(directory=UI / "templates")
templates.env.globals.update(banner=BANNER, mode=MODE, max_csv_bytes=MAX_CSV_BYTES, asset_url=asset_url)
UPLOAD_COOKIE = "discern_upload"
log = logging.getLogger("discern.app")
TECH = Depends(require_role("technician"))
NO_STORE_PREFIXES = ("/result", "/patient/", "/api/patient/", "/lab", "/admin", "/api/lab", "/api/admin", "/api/auth", "/login", "/auth")
DEFAULT_PREVALENCE = 0.05


@dataclass
class UploadedBatch:
    id: str
    owner: str
    quality: dict
    records: dict[str, dict]
    timelines: dict[str, dict]
    prevalence: dict
    rows: list[dict]
    alerts: list[dict]
    illustrative: bool


@asynccontextmanager
async def lifespan(api: FastAPI) -> AsyncIterator[None]:
    root = workspace()
    # Sample IDs travel in URLs, so the server's access log stays off even if it is started without --no-access-log.
    logging.getLogger("uvicorn.access").disabled = True
    api.state.archive = Archive(root)
    api.state.predictor = Predictor(root / "models/lr_model", root / "results", config_path=root / "config.yaml")
    api.state.uploads = OrderedDict()
    api.state.security = build_context(root)   # refuses to start if login is on and a key is missing (D034)
    yield
    api.state.uploads.clear()


# D036: with login on, only the landing page, the login form, the health check and the language switch are open to
# a visitor who is not signed in. Every other page and endpoint needs a signed-in user (technician or above): a
# browser is sent to the login form and a program gets 401. One global check, so a new page cannot be left open.
OPEN_PATHS = frozenset({"/", "/login", "/auth/login", "/api/auth/login", "/health"})
# D037: the study pages are the evidence a reviewer weighs, so a technician is neither shown nor allowed them.
STUDY_PATHS = frozenset({"/performance", "/validation", "/priority", "/panels", "/model-card", "/about"})


def sign_in_gate(request: Request) -> None:
    path = request.url.path
    if path in OPEN_PATHS or path.startswith("/language/"):
        return
    enforce(request, "reviewer" if path in STUDY_PATHS else "technician")


app = FastAPI(title="Discern Research Explorer", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None,
              dependencies=[Depends(sign_in_gate)])
app.mount("/static", StaticFiles(directory=UI / "static"), name="static")


@app.middleware("http")
async def research_header(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    response = await call_next(request)
    response.headers["X-Research-Use"] = BANNER
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self'"
    if request.method == "POST" or "batch" in request.query_params or request.url.path.startswith(NO_STORE_PREFIXES):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, error: StarletteHTTPException) -> Response:
    accept = request.headers.get("accept", "")
    if error.status_code == 401 and "text/html" in accept:
        target = request.url.path + (f"?{request.url.query}" if request.url.query else "")
        return RedirectResponse("/login?next=" + quote(target) if request.method == "GET" else "/login", status_code=303)
    if "text/html" in accept:
        titles = {404: "Page not found", 403: "Access not allowed"}
        title = titles.get(error.status_code, f"Error {error.status_code}")
        response = render(
            request, "error", status=error.status_code,
            title=title, detail=str(error.detail), active="home",
        )
        if error.headers:
            response.headers.update(error.headers)
        return response
    return JSONResponse(
        {"detail": error.detail, "banner": BANNER}, status_code=error.status_code, headers=error.headers,
    )


@app.exception_handler(UploadError)
async def upload_error(_request: Request, error: UploadError) -> JSONResponse:
    return JSONResponse({
        "detail": str(error), "banner": BANNER,
        "error": {"code": error.code, "line": error.line, "column": error.column},
    }, status_code=error.status)


@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, _error: RequestValidationError) -> JSONResponse:
    return JSONResponse({"detail": "Check the request format.", "banner": BANNER}, status_code=422)


@app.exception_handler(Exception)
async def server_error(_request: Request, _error: Exception) -> JSONResponse:
    return JSONResponse({"detail": "The archive is temporarily unavailable.", "banner": BANNER}, status_code=500,
                        headers={"X-Research-Use": BANNER})


def archive(request: Request) -> Archive:
    if not hasattr(request.app.state, "archive"):
        root = workspace()
        request.app.state.archive = Archive(root)
    return request.app.state.archive


def get_predictor(request: Request) -> Predictor:
    if not hasattr(request.app.state, "predictor"):
        root = workspace()
        request.app.state.predictor = Predictor(root / "models/lr_model", root / "results", config_path=root / "config.yaml")
    return request.app.state.predictor


def get_uploads(request: Request) -> OrderedDict:
    if not hasattr(request.app.state, "uploads"):
        request.app.state.uploads = OrderedDict()
    return request.app.state.uploads


DYNAMIC_TITLES = (("Sample ", "title.sample"), ("Patient timeline for ", "title.patient"), ("Error ", "title.error"))


def page_title(t, title: str) -> str:
    """Translate a page title: fixed titles by their English text, a few with an ID or code by a pattern."""
    if t.has("title:" + title):
        return t("title:" + title)
    for prefix, key in DYNAMIC_TITLES:
        if title.startswith(prefix) and len(title) > len(prefix):
            return t(key, value=title[len(prefix):])
    return title


# Study pages: the top bar, navigation and banner are translated; the body is English (D035, tier 2).
ENGLISH_BODY = frozenset({"about", "model_card", "panels", "patient_timeline", "performance", "priority", "validation"})


def render(request: Request, name: str, *, status: int = 200, **context: object) -> Response:
    user, login_enabled = login_state(request)
    lang = pick(request.cookies)
    t = translator(lang)
    context.setdefault("user", user)
    context.setdefault("login_enabled", login_enabled)
    context.setdefault("can", capabilities(context["user"], login_enabled))
    context.update(lang=lang, t=t, languages=LANGS, speech_lang=LANGS[lang]["speech"], js_texts=script_texts(lang),
                   english_body=name in ENGLISH_BODY)
    context["title"] = page_title(t, str(context.get("title", "")))
    if "lang_next" not in context:   # where the language links return to (a page opened by POST returns home)
        query = f"?{request.url.query}" if request.url.query else ""
        context["lang_next"] = request.url.path + query if request.method == "GET" else "/"
    return templates.TemplateResponse(request=request, name=f"{name}.html", context=context, status_code=status)


def csv_response(text: str, filename: str) -> Response:
    return Response(text, media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{filename}"'})


def queue_csv(rows: list[dict]) -> Response:
    return csv_response(csv_text(["rank", "sample_id", "call", "call_label", "probability", "fold"], rows), "replay-queue.csv")


async def small_body(request: Request, limit: int = MAX_CSV_BYTES) -> bytes:
    payload = bytearray()
    async for chunk in request.stream():
        if len(payload) + len(chunk) > limit:
            raise UploadError("file_too_large", "Choose a smaller CSV of recorded sample IDs.", status=413)
        payload.extend(chunk)
    return bytes(payload)


@app.get("/language/{code}")
def set_language(request: Request, code: str = PathParam(pattern="^(en|te|hi)$"), next: str | None = None) -> Response:
    """Remember the interface language (a preference cookie, nothing personal) and go back to the page."""
    response = RedirectResponse(local_path(next), status_code=303)
    response.set_cookie(LANG_COOKIE, code, max_age=365 * 24 * 3600, httponly=True, samesite="lax",
                        secure=request.url.scheme == "https", path="/")
    return response


@app.get("/health")
def health(request: Request) -> dict:
    return {"status": "ok", "versions": archive(request).versions, "mode": MODE, "banner": BANNER}


@app.get("/replay/{sample_id}")
def replay(request: Request, sample_id: str) -> dict:
    try:
        return archive(request).replay(sample_id)
    except KeyError:
        raise HTTPException(404, "That sample is outside the replay collection.") from None


@app.get("/replay-samples.csv")
def replay_samples(request: Request) -> Response:
    return csv_response(csv_text(["sample_id"], list(archive(request).roster.values())), "replay-samples.csv")


@app.get("/example.csv")
def example(request: Request) -> Response:
    data = archive(request)
    return csv_response(csv_text(PROFILE_COLUMNS, data.profile(data.example_id)), "discern-example.csv")


@app.get("/evidence/{gene}/{mutation}")
def evidence(request: Request, gene: str, mutation: str) -> dict:
    if len(gene) > 12 or len(mutation) > 512:
        raise HTTPException(422, "Use a gene and variant from an archived evidence card.")
    prefix, separator, suffix = mutation.strip().partition("@")
    if separator and prefix != gene:
        raise HTTPException(422, "Mutation prefix must match the gene.")
    mut_suffix = suffix if separator else prefix
    if gene not in GENES:
        raise HTTPException(422, f"Gene must be one of {sorted(GENES)}")
    if not valid_mutation(mut_suffix):
        raise HTTPException(422, "Mutation must be standard variant notation.")
    # Equivalent spellings of one coding indel share a canonical name with the live prediction.
    canonical, _ambiguous = get_predictor(request).canonical_mutation(gene, mut_suffix)
    card = archive(request).evidence.card(f"{gene}@{canonical}")
    if card is None:
        raise HTTPException(404, f"Evidence card for {gene}@{mut_suffix} not found in the archive.")
    body = {**card, "banner": BANNER}
    if canonical != mut_suffix:
        body["requested"] = f"{gene}@{mut_suffix}"
    return body


@app.post("/predict")
async def predict_api(request: Request, payload: PredictRequest, _user: User | None = TECH) -> dict:
    predictor: Predictor = get_predictor(request)
    variants = [{"gene": v.gene, "mutation": v.mutation, "frs": v.frs} for v in payload.variants]
    result = predictor.predict(
        variants=variants,
        prevalence=payload.prevalence,
        sample_id=payload.sample_id,
        assay=payload.assay,
    )
    result["banner"] = BANNER
    return result


@app.post("/batch")
async def batch(request: Request, _user: User | None = TECH) -> Response:
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type not in {
        "text/csv", "text/plain", "text/tab-separated-values",
        "application/octet-stream", "application/gzip", "application/x-gzip",
    }:
        raise UploadError("unsupported_media_type", "Send a text/csv body containing recorded sample IDs or variant profiles.", status=415)
    data = archive(request)
    payload = await small_body(request)
    parsed = await run_in_threadpool(parse_upload, payload, "wgs", data)
    samples, quality, archived = parsed
    if archived:
        return queue_csv(data.queue(data.imported_ids(payload)))
    if quality.get("format") == "roster":
        return queue_csv(data.queue(data.imported_ids(payload)))
    predictor: Predictor = get_predictor(request)
    _records, queue_rows, _timelines, _prevalence, _alerts = await run_in_threadpool(
        score_upload, samples, predictor,
    )
    return queue_csv(queue_rows)


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> Response:
    user, login_enabled = login_state(request)
    if login_enabled and user is None:   # D036: the landing page comes first, the working pages after login
        return render(request, "landing", title="Welcome", active="landing")
    return sample_home(request)


def sample_home(request: Request, error: UploadError | None = None) -> Response:
    data = archive(request)
    return render(request, "home", title="Check a sample", active="home", roster=data.roster.values(),
                  example_id=data.example_id, error=str(error) if error else "", status=error.status if error else 200)


async def form_csv(request: Request) -> tuple[bytes, str, str]:
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/x-www-form-urlencoded":
        raise UploadError("unsupported_media_type", "Use the CSV upload form.", status=415)
    # Each CSV byte can expand to three bytes when the browser percent-encodes the form.
    body = await small_body(request, limit=3 * MAX_CSV_BYTES + 3 * 255 + 64)
    try:
        form = parse_qs(body.decode("utf-8"), max_num_fields=3, strict_parsing=True,
                        keep_blank_values=True, errors="strict")
    except ValueError:
        raise UploadError("invalid_form", "Open the CSV upload form and submit the file again.") from None
    if "csv" not in form or form.keys() - {"csv", "assay", "filename"} or any(
        len(values) != 1 for values in form.values()
    ):
        raise UploadError("invalid_form", "Open the CSV upload form and submit the file again.")
    raw_csv = form["csv"][0].encode("utf-8")
    if len(raw_csv) > MAX_CSV_BYTES:
        raise UploadError("file_too_large", "Choose a smaller file.", status=413)
    assay = form.get("assay", ["wgs"])[0].strip() or "wgs"
    if assay not in PANELS:
        raise UploadError("invalid_assay", "Choose a supported assay.", column="assay")
    filename = form.get("filename", [""])[0]
    if len(filename.encode("utf-8")) > 255 or "/" in filename or "\\" in filename or "\x00" in filename:
        raise UploadError("invalid_filename", "Choose a file with a valid name.")
    return raw_csv, assay, filename


@app.post("/review", response_class=HTMLResponse)
async def review(request: Request, _user: User | None = TECH) -> Response:
    return await review_upload(request, single_redirect=True)


@app.post("/queue", response_class=HTMLResponse)
async def queue_import(request: Request, _user: User | None = TECH) -> Response:
    return await review_upload(request, single_redirect=False)


@app.post("/longitudinal-example")
async def open_longitudinal_example(request: Request, _user: User | None = TECH) -> Response:
    return await review_upload(request, single_redirect=False, illustrative=True)


async def review_upload(request: Request, *, single_redirect: bool, illustrative: bool = False) -> Response:
    data = archive(request)
    try:
        if illustrative:
            payload, assay, filename = longitudinal_example_path().read_bytes(), "wgs", ""
        else:
            payload, assay, filename = await form_csv(request)
        parsed = await run_in_threadpool(parse_upload, payload, assay, data, filename=filename)
        rows, quality, archived = parsed
        if archived:
            if single_redirect and len(rows) == 1:
                params = {"sample_id": next(iter(rows))}
                if assay != "wgs":
                    params["assay"] = assay
                destination = "/result?" + urlencode(params)
                return RedirectResponse(destination, status_code=303)
            return render(request, "queue", title="Review queue", active="queue",
                          rows=data.queue(list(rows)), scope="import", upload_quality=quality, replay_assay=assay)
        predictor = get_predictor(request)
        records, queue_rows, timelines, prevalence, alerts = await run_in_threadpool(
            score_upload, rows, predictor,
        )
        quality["novel_review"] = novel_variants(records)
        lab_saved = await save_to_lab(request, records, rows, predictor)
    except UploadError as error:
        if single_redirect:
            return sample_home(request, error)
        return render(request, "queue", status=error.status, title="Review queue", active="queue", scope="all",
                      rows=data.queue(list(data.roster)), error=str(error))

    uploads = get_uploads(request)
    batch_id = token_urlsafe(18)
    previous = uploaded_batch(request)
    owner = previous.owner if previous else token_urlsafe(24)
    uploads[batch_id] = UploadedBatch(
        batch_id, owner, quality, records, timelines, prevalence, queue_rows, alerts, illustrative,
    )
    if lab_saved is not None:
        quality["lab_saved"] = lab_saved
    # shortcut: per-process cache for the local, single-worker explorer, use shared storage for multi-worker hosting.
    if len(uploads) > 16:
        uploads.popitem(last=False)
    if illustrative and timelines:
        patient_id = min(timelines)
        destination = request.url_for("patient_timeline_view", patient_id=patient_id)
        response = RedirectResponse(str(destination.include_query_params(batch=batch_id)), status_code=303)
    elif single_redirect and len(records) == 1:
        destination = "/result?" + urlencode({"sample_id": next(iter(records)), "batch": batch_id})
        response = RedirectResponse(destination, status_code=303)
    else:
        response = render_uploaded_queue(request, uploads[batch_id], batch_id)
    response.set_cookie(UPLOAD_COOKIE, owner, httponly=True, samesite="strict",
                        secure=request.url.scheme == "https")
    return response


async def save_to_lab(request: Request, records: dict[str, dict], samples: dict[str, dict], predictor: Predictor) -> list[dict] | None:
    """Keep the scored samples in the encrypted lab workspace. None when login (and so storage) is off.
    A storage fault is logged without sample data and does not stop the page."""
    user = getattr(request.state, "user", None)
    if user is None:
        return None
    ctx = security_context(request)
    if ctx.store is None:
        return None
    try:
        return await run_in_threadpool(
            lab_service.ingest, ctx, user, records, {sid: sample["assay"] for sid, sample in samples.items()}, predictor,
        )
    except Exception:
        log.exception("could not save the upload to the lab workspace")
        return None


def parse_upload(payload: bytes, assay: str, data: Archive, *, filename: str = "") -> tuple[dict[str, dict], dict, bool]:
    parsed = detect_and_parse_upload(payload, filename=filename)
    if parsed["format"] in ("discern_csv", "empty"):
        headers, rows = read_batch(payload)
        quality = check_csv_quality(payload)
        if all(row["sample_id"] in data.roster for _, row in rows):
            return {sid: {} for sid in data.imported_ids(payload)}, quality, True
        for issue in quality["issues"]:
            if issue["type"] != "duplicate":
                raise UploadError("invalid_profile", "Check this field in the uploaded profile.",
                                  line=issue["line"], column=issue["field"])
        inferred_assay = assay
        sample_ids: list[str] = []
    else:
        sample_ids = parsed["sample_ids"]
        rows = list(enumerate(parsed["rows"], 2))
        headers = PROFILE_COLUMNS
        inferred_assay = parsed["inferred_assay"] if assay == "wgs" else assay
        quality = check_csv_quality(
            csv_text(PROFILE_COLUMNS, parsed["rows"]) if rows
            else csv_text(["sample_id"], [{"sample_id": sid} for sid in sample_ids]),
        )
        for issue in quality["issues"]:
            if issue["type"] != "duplicate":
                raise UploadError("invalid_profile", "Check this field in the uploaded profile.",
                                  line=issue["line"], column=issue["field"])
        quality["format"] = parsed["format"]
        quality["row_accounting"] = parsed.get("row_accounting")
        if parsed.get("vcf_report"):
            quality["vcf"] = {**parsed["vcf_report"], "needs_review": parsed["needs_review"][:200]}
    metadata = parsed.get("metadata", {})
    samples: dict[str, dict] = {}
    for sample_id in sample_ids:
        samples[sample_id] = {
            "variants": [], "assay": inferred_assay, "metadata": metadata,
            "vcf_needs_review": [],
        }
    for item in parsed.get("needs_review", []):
        samples[item["sample_id"]]["vcf_needs_review"].append(item)
    for line, row in rows:
        sample_id = row["sample_id"]
        sample = samples.setdefault(sample_id, {"variants": [], "assay": inferred_assay})
        for field in ("patient_id", "collection_date", "assay"):
            value = row.get(field, "")
            if not value:
                continue
            if field == "assay" and value not in PANELS:
                raise UploadError("invalid_assay", "Choose a supported assay.",
                                  line=line, column=field)
            if field == "patient_id" and (len(value) > 64 or "/" in value or value in {".", ".."}):
                raise UploadError("invalid_patient_id", "Use a patient identifier without path separators.",
                                  line=line, column=field)
            if field in sample and (field != "assay" or sample.get("assay_in_file")) and sample[field] != value:
                raise UploadError("inconsistent_metadata", "Use the same metadata on all rows for this sample.",
                                  line=line, column=field)
            sample[field] = value
            if field == "assay":
                sample["assay_in_file"] = True
        if headers != ["sample_id"]:
            sample["variants"].append({
                "gene": row["gene"], "mutation": row["mutation"], "frs": float(row["frs"]),
            })
    return samples, quality, False


def novel_variants(records: dict[str, dict]) -> list[dict]:
    """Variants with no carriers in the study data: listed for a person to review, never guessed at."""
    found = []
    for sid, record in records.items():
        for card in record["evidence"]:
            if card["n_carriers"] == 0:
                found.append({"sample_id": sid, "variant": card["variant"], "frs": card["frs"],
                              "reason": "Not seen in the study data, so there is no evidence to base a call on."})
    return found[:200]


def score_upload(samples: dict[str, dict], predictor: Predictor) -> tuple[dict, list, dict, dict, list]:
    records = {}
    queue_rows = []
    visits = []
    for sid, sample in samples.items():
        variants = sample["variants"]
        assay = sample["assay"]
        pred = predictor.predict(
            variants, prevalence=DEFAULT_PREVALENCE, sample_id=sid, assay=assay,
            metadata=sample.get("metadata"),
        )
        model = pred["model"]
        variant_calls = pred["tier_a"]["variant_calls"]
        fractions = {variant["variant"]: variant["frs"] for variant in variant_calls}
        vcf_needs_review = sample.get("vcf_needs_review", [])
        call = "U" if vcf_needs_review else pred["call"]
        call_label = "Send for lab test" if vcf_needs_review else pred["call_label"]
        warnings = list(pred["warnings"])
        if vcf_needs_review:
            warnings.append("VCF_VARIANT_NEEDS_REVIEW")
        basic_record = {
            "sample_id": sid,
            "call": call,
            "call_label": call_label,
            "probability": model["probability_at_prevalence"],
            "fold": "Live",
            "source": "Uploaded profile",
            "phenotype": "Live prediction",
            "is_live": True,
            "patient_id": sample.get("patient_id"),
        }
        queue_rows.append(basic_record)
        records[sid] = {
            **basic_record,
            "probability_train": model["probability_train_prevalence"],
            "score_raw": model["score_raw"],
            "evidence": [{**card, "frs": fractions[card["variant"]]} for card in pred["evidence"]],
            "tier_a": pred["tier_a"],
            "clinical_reflex": pred["clinical_reflex"],
            "panel_audit": pred["panel_audit"],
            "sample_metadata": pred["sample_metadata"],
            "vcf_needs_review": vcf_needs_review,
            "vcf_review_required": bool(vcf_needs_review),
            "mode": "Live model evaluation (Discern Tier A + Tier B)",
            "banner": BANNER,
            "score_context": {
                "reference_prevalence": predictor.pi_tr,
                "uncertainty": None,
                "uncertainty_status": "live",
            },
            "warnings": warnings,
        }
        visits.append({
            **basic_record,
            "collection_date": sample.get("collection_date"),
            "probability_train": model["probability_train_prevalence"],
            "variants": [{"gene": row["gene"], "mutation": row["variant"].split("@", 1)[1],
                          "frs": row["frs"]} for row in variant_calls],
        })

    timelines = analyze_patient_timelines(visits)
    for row in queue_rows:
        if timeline := timelines.get(row["patient_id"]):
            row["n_visits"] = timeline["n_visits"]
            row["has_longitudinal_alerts"] = timeline["has_alerts"]
            records[row["sample_id"]]["longitudinal_timeline"] = timeline
    alerts = batch_recurrence_audit(
        {row["sample_id"]: row["variants"] for row in visits}, predictor.ev,
        patient_map={sid: row.get("patient_id") or sid for sid, row in samples.items()},
    )

    probabilities = deduplicate_patient_probabilities(visits)
    prevalence = estimate_prevalence_mlls(probabilities, predictor.pi_tr, beta_anchor=predictor.use_anchored_prevalence)
    if prevalence["status"] == "estimated":
        metrics = predictor.cat_metrics
        prevalence["ppv_hat"], prevalence["npv_hat"] = archived_predictive_values(metrics, prevalence["pi_hat"])
        prevalence["ppv_low"], prevalence["npv_high"] = archived_predictive_values(metrics, prevalence["ci95_low"])
        prevalence["ppv_high"], prevalence["npv_low"] = archived_predictive_values(metrics, prevalence["ci95_high"])
        prevalence["curve_points"] = [
            {"pi": float(pi), "ppv": archived_predictive_values(metrics, float(pi))[0]}
            for pi in np.linspace(0.005, 0.25, 40)
        ]
    queue_rows.sort(key=lambda row: (row["call"] != "U", -row["probability"], row["sample_id"]))
    for rank, row in enumerate(queue_rows, 1):
        row["rank"] = rank if row["call"] == "U" else None
    return records, queue_rows, timelines, prevalence, alerts


def uploaded_batch(request: Request, batch_id: str | None = None) -> UploadedBatch | None:
    uploads = get_uploads(request)
    owner = request.cookies.get(UPLOAD_COOKIE)
    if not owner:
        return None
    if batch_id is not None:
        batch = uploads.get(batch_id)
        return batch if batch and batch.owner == owner else None
    return next((batch for batch in reversed(uploads.copy().values()) if batch.owner == owner), None)


@app.get("/result", response_class=HTMLResponse)
def result(
    request: Request, sample_id: str, batch: str | None = None,
    prevalence: float | None = Query(None, ge=0.001, le=0.5),
    assay: str = "wgs",
) -> Response:
    data = archive(request)
    manual_prevalence = prevalence
    prevalence = DEFAULT_PREVALENCE if prevalence is None else prevalence
    if batch is not None:
        enforce(request, "technician")
        upload = uploaded_batch(request, batch)
        if upload is None or sample_id not in upload.records:
            return render(request, "error", status=404, title="Upload unavailable", active="home",
                          detail="Open the result from your upload or submit the file again.")
        predictor = get_predictor(request)
        record = upload.records[sample_id].copy()
        estimated = upload.prevalence.get("pi_hat")
        prefilled = manual_prevalence is None and estimated is not None and upload.prevalence["usable_for_prefill"]
        if prefilled:
            prevalence = min(0.5, max(0.001, estimated))
        record["probability"] = float(adjust(record["probability_train"], predictor.pi_tr, prevalence))
        ppv, npv = archived_predictive_values(predictor.cat_metrics, prevalence)
        return render(request, "result", active="home", title="Bedaquiline result", record=attach_domain_tracks(record),
                      prevalence=prevalence, ppv=ppv, npv=npv, upload_quality=upload.quality,
                      call_rates=predictor.cat_metrics, batch_prevalence_note=upload.prevalence.get("note"),
                      prefilled_from_batch=prefilled, batch_id=batch)

    try:
        record = data.replay(sample_id)
    except KeyError:
        return render(request, "error", status=404, title="Recorded isolate unavailable", active="home",
                      detail="Choose an isolate from the replay collection.")
    record["panel_audit"] = audit_sample_panel(
        data.profile(sample_id), assay, scoring_floor=get_predictor(request).art["frs_min"],
    )
    call_rates = data.reports.observed("catalogue")
    ppv, npv = archived_predictive_values(call_rates, prevalence)
    return render(request, "result", active="home", title="Bedaquiline result", record=attach_domain_tracks(record),
                  prevalence=prevalence, ppv=ppv, npv=npv, call_rates=call_rates, replay_assay=assay)


@app.get("/queue", response_class=HTMLResponse)
def queue(request: Request, scope: str = "all", download: bool = False, batch: str | None = None) -> Response:
    if batch is not None:
        enforce(request, "technician")
        upload = uploaded_batch(request, batch)
        if upload is None:
            return render(request, "error", status=404, title="Upload unavailable", active="queue",
                          detail="Open the queue from your upload or submit the file again.")
        if download:
            return queue_csv(upload.rows)
        return render_uploaded_queue(request, upload, batch)
    data = archive(request)
    ids = [sid for sid, row in data.roster.items() if scope != "unresolved" or row["call"] == "U"]
    rows = data.queue(ids)
    if download:
        return queue_csv(rows)
    return render(request, "queue", title="Review queue", active="queue", rows=rows, scope=scope)


def render_uploaded_queue(request: Request, upload: UploadedBatch, batch_id: str) -> Response:
    return render(request, "queue", title="Review queue", active="queue", rows=upload.rows, scope="import",
                  lang_next="/queue?" + urlencode({"batch": batch_id}),
                  upload_quality=upload.quality, batch_prevalence=upload.prevalence,
                  recurrence_alerts=upload.alerts, batch_id=batch_id, illustrative=upload.illustrative)


@app.get("/patient/{patient_id}", response_class=HTMLResponse)
def patient_timeline_view(request: Request, patient_id: str, batch: str | None = None, _user: User | None = TECH) -> Response:
    upload = uploaded_batch(request, batch)
    if upload is None or patient_id not in upload.timelines:
        return render(request, "error", status=404, title="Patient timeline unavailable", active="queue",
                      detail="Choose a patient with multiple visits from your uploaded queue.")
    return render(request, "patient_timeline", title=f"Patient timeline for {patient_id}", active="queue",
                  timeline=upload.timelines[patient_id], patient_id=patient_id, batch_id=upload.id,
                  illustrative=upload.illustrative)


@app.get("/api/patient/{patient_id}")
def api_patient_timeline(request: Request, patient_id: str, batch: str | None = None, _user: User | None = TECH) -> dict:
    upload = uploaded_batch(request, batch)
    if upload is None or patient_id not in upload.timelines:
        raise HTTPException(404, "Patient timeline unavailable.")
    return {**upload.timelines[patient_id], "banner": BANNER}


def longitudinal_example_path() -> Path:
    demo_csv = workspace() / "demo/longitudinal_example.csv"
    if not demo_csv.is_file():
        raise HTTPException(404, "Longitudinal example CSV not found.")
    return demo_csv


@app.get("/longitudinal-example.csv")
def longitudinal_example_csv() -> Response:
    return csv_response(longitudinal_example_path().read_text(encoding="utf-8"),
                        "discern-longitudinal-example.csv")


@app.get("/priority", response_class=HTMLResponse)
def priority(request: Request, page: int = Query(1, ge=1, le=1000)) -> Response:
    reports = archive(request).reports
    columns, rows, more = reports.table(REPORTS["priority"], "top_sets.csv", page)
    return render(request, "priority", title="Variant evidence priorities", active="priority",
                  columns=columns, rows=rows, page=page, more=more, overview=reports.observed("priority"))


@app.get("/performance", response_class=HTMLResponse)
def performance(
    request: Request, report: str = REPORTS["catalogue"], table: str = "",
    page: int = Query(1, ge=1, le=1000),
) -> Response:
    reports = archive(request).reports
    if report not in reports.paths:
        return render(request, "error", status=404, title="Report unavailable", active="performance",
                      detail="Choose a registered report from Performance.")
    record = reports.get(report)
    names = reports.tables(report, record)
    table = table if table in names else next(iter(names), "")
    columns, rows, more = reports.table(report, table, page) if table else ([], [], False)
    return render(request, "performance", title="Performance archive", active="performance",
                  approaches=reports.approaches, report=report, record=record, table=table,
                  names=names, columns=columns, rows=rows, more=more, page=page)


@app.get("/validation", response_class=HTMLResponse)
def validation_page(request: Request) -> Response:
    try:
        view = build_validation(archive(request).reports)
    except (KeyError, FileNotFoundError):
        return render(request, "error", status=404, title="Validation unavailable", active="validation",
                      detail="Run eval/e33_who_agreement.py and eval/e34_calibration.py first.")
    return render(request, "validation", title="Validation metrics", active="validation", v=view)


@app.get("/model-card", response_class=HTMLResponse)
def card(request: Request) -> Response:
    return render(request, "model_card", title="Model card", active="model-card",
                  sections=model_card(archive(request).reports))


@app.get("/panels", response_class=HTMLResponse)
def panels_page(request: Request) -> Response:
    panels_json_path = workspace() / "results/approaches/panel_audit/e24_distinct_isolate_coverage/results.json"
    if not panels_json_path.is_file():
        return render(request, "error", status=404, title="Panel coverage unavailable", active="panels",
                      detail="The saved panel coverage report is missing.")
    panels_data = read_json(panels_json_path)["extra"]
    return render(request, "panels", title="Panel coverage", active="panels", panels_data=panels_data)


@app.get("/about", response_class=HTMLResponse)
def about(request: Request) -> Response:
    return render(request, "about", title="About Discern", active="about")


register_lab(app, render=render, get_predictor=get_predictor, score_upload=score_upload)
