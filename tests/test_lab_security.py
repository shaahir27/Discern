"""R4 (D034): login and roles, 401/403/429, input validation, hashed passwords, secrets, and log hygiene."""
from __future__ import annotations

import json
import logging
import re
import subprocess
import time
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient
from lab_support import PROBE_SAMPLES, SECRET, USERS

from discern.api.app import app
from discern.lab.routes import safe_next
from discern.lab.settings import SecurityConfigError, load_security
from discern.research import BANNER

ROOT = Path(__file__).resolve().parents[1]
NEW_USER = {"username": "newbie_x", "password": "Newbie-Pass-2026!", "role": "technician"}
REVIEW = {"decision": "accept", "reason": "Checked against the plate result."}


def audit_rows(lab, **filters):
    return lab.ctx.store.list_audit(500, **filters)[0]


def forge(claims: dict, key: bytes | str = SECRET, algorithm: str = "HS256") -> dict[str, str]:
    base = {"jti": "forged-1", "iat": int(time.time()), "exp": int(time.time()) + 3600}
    return {"Authorization": "Bearer " + jwt.encode({**base, **claims}, key, algorithm=algorithm)}


# =========================================================================== login and sessions
def test_login_sets_a_locked_down_cookie_and_never_returns_a_hash(lab):
    name, password = USERS["technician"]
    client = lab.client()
    response = client.post("/api/auth/login", json={"username": name, "password": password})
    assert response.status_code == 200
    assert response.json()["role"] == "technician" and response.json()["banner"] == BANNER
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "path=/" in cookie
    assert "$2b$" not in response.text and password not in response.text
    assert client.get("/api/auth/me").json()["username"] == name          # the cookie alone is enough afterwards


def test_wrong_password_and_unknown_user_look_identical_and_are_audited(lab):
    name, _ = USERS["technician"]
    wrong = lab.client().post("/api/auth/login", json={"username": name, "password": "Not-The-Password-1"})
    ghost = lab.client().post("/api/auth/login", json={"username": "ghost_user", "password": "Not-The-Password-1"})
    assert wrong.status_code == ghost.status_code == 401
    assert wrong.json() == ghost.json()
    assert "set-cookie" not in wrong.headers and "set-cookie" not in ghost.headers
    failures = [r for r in audit_rows(lab, action="login") if r["outcome"] == "failure"]
    assert sorted(r["username"] for r in failures) == sorted([name, "unknown"])
    assert "ghost_user" not in json.dumps(audit_rows(lab))                 # typed user names are not stored


def test_me_needs_a_session_and_accepts_a_bearer_token(lab):
    assert lab.client().get("/api/auth/me").status_code == 401
    response = lab.client().get("/api/auth/me", headers=lab.bearer("reviewer"))
    assert response.json()["role"] == "reviewer"


def test_logout_revokes_the_token_and_is_audited(lab):
    headers = lab.bearer("technician")
    client = lab.client()
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert [r["username"] for r in audit_rows(lab, action="logout")] == [USERS["technician"][0]]


def test_expired_tampered_foreign_and_unsigned_tokens_are_rejected(lab):
    name = USERS["technician"][0]
    client = lab.client()
    good = lab.bearer("technician")["Authorization"]
    payload_mangled = good[:-6] + ("AAAAAA" if not good.endswith("AAAAAA") else "BBBBBB")
    cases = {
        "expired": forge({"sub": name, "exp": int(time.time()) - 5}),
        "other key": forge({"sub": name}, key=b"another-secret-key-another-secret-key-1234"),
        "unsigned (alg none)": forge({"sub": name}, key=None, algorithm="none"),
        "damaged signature": {"Authorization": payload_mangled},
        "unknown user": forge({"sub": "ghost_user"}),
        "no jti": {"Authorization": "Bearer " + jwt.encode({"sub": name, "exp": int(time.time()) + 60}, SECRET, "HS256")},
        "not a token": {"Authorization": "Bearer abc.def.ghi"},
    }
    for label, headers in cases.items():
        assert client.get("/api/auth/me", headers=headers).status_code == 401, label


def test_the_role_comes_from_the_database_not_from_the_token(lab):
    forged = forge({"sub": USERS["technician"][0], "role": "admin"})     # a technician's token that claims admin
    client = lab.client()
    assert client.get("/api/auth/me", headers=forged).json()["role"] == "technician"
    assert client.get("/api/admin/users", headers=forged).status_code == 403


def test_disabling_or_demoting_an_account_takes_effect_at_once(lab):
    admin = lab.login("admin")
    tech_headers = lab.bearer("technician")
    reviewer_client = lab.login("reviewer")
    name_tech, name_rev = USERS["technician"][0], USERS["reviewer"][0]
    assert lab.client().get("/api/auth/me", headers=tech_headers).status_code == 200
    assert admin.patch(f"/api/admin/users/{name_tech}", json={"active": False}).status_code == 200
    assert lab.client().get("/api/auth/me", headers=tech_headers).status_code == 401      # existing session ends
    again = lab.client().post("/api/auth/login", json={"username": name_tech, "password": USERS["technician"][1]})
    assert again.status_code == 401                                                       # and cannot log in again
    assert admin.patch(f"/api/admin/users/{name_rev}", json={"role": "technician"}).status_code == 200
    assert reviewer_client.get("/api/auth/me").json()["role"] == "technician"
    lab.ctx.store.add_audit("x", "-", "probe", "ok")
    reasons = [r["detail"].get("reason") for r in audit_rows(lab, action="login") if r["outcome"] == "failure"]
    assert "disabled" in reasons


# =========================================================================== roles: 401 and 403
ENDPOINTS = [
    ("GET", "/api/auth/me", None, "technician"),
    ("GET", "/api/lab/queue", None, "technician"),
    ("POST", "/api/lab/samples", PROBE_SAMPLES, "technician"),
    ("GET", "/api/lab/samples/LAB-S1", None, "technician"),
    ("GET", "/api/lab/samples/LAB-S1/report.pdf", None, "technician"),
    ("POST", "/predict", {"variants": []}, "technician"),
    ("POST", "/api/lab/samples/LAB-S1/review", REVIEW, "reviewer"),
    ("GET", "/api/admin/users", None, "admin"),
    ("POST", "/api/admin/users", NEW_USER, "admin"),
    ("GET", "/api/admin/audit", None, "admin"),
    ("GET", "/api/admin/audit/verify", None, "admin"),
    ("GET", "/queue", None, "technician"),                  # D037: the study pages need a reviewer
    ("GET", "/example.csv", None, "technician"),
    ("GET", "/performance", None, "reviewer"),
    ("GET", "/validation", None, "reviewer"),
    ("GET", "/priority", None, "reviewer"),
    ("GET", "/panels", None, "reviewer"),
    ("GET", "/model-card", None, "reviewer"),
    ("GET", "/about", None, "reviewer"),
]
RANK = {None: 0, "technician": 1, "reviewer": 2, "admin": 3}


@pytest.mark.parametrize("method, path, body, needs", ENDPOINTS, ids=[f"{m} {p}" for m, p, _b, _n in ENDPOINTS])
@pytest.mark.parametrize("caller", [None, "technician", "reviewer", "admin"])
def test_every_endpoint_checks_the_role(lab, method, path, body, needs, caller):
    lab.login("technician").post("/api/lab/samples", json=PROBE_SAMPLES)             # something to read and review
    client = lab.login(caller) if caller else lab.client()
    response = client.request(method, path, json=body)
    if caller is None:
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
    elif RANK[caller] < RANK[needs]:
        assert response.status_code == 403
        denied = audit_rows(lab, action="access_denied")
        assert denied and denied[0]["username"] == USERS[caller][0] and denied[0]["detail"]["needs"] == needs
    else:
        assert response.status_code in (200, 201), response.text
    assert response.headers["x-research-use"] == BANNER
    assert response.json()["banner"] == BANNER if response.headers["content-type"].startswith("application/json") else True


# D036: before this decision these pages and files were open to everyone.
FORMERLY_PUBLIC = ["/validation", "/performance", "/model-card", "/about", "/priority", "/panels", "/example.csv",
                   "/replay-samples.csv", "/longitudinal-example.csv", "/queue", "/result?sample_id=X1", "/replay/X1",
                   "/evidence/Rv0678/141_ins_c"]


def test_every_page_but_the_landing_and_login_needs_a_login(lab):
    json_headers = {"accept": "application/json"}
    for method, path in [("POST", "/predict"), ("POST", "/batch"), ("POST", "/review"), ("POST", "/queue"),
                         ("POST", "/longitudinal-example"), ("GET", "/patient/P1"), ("GET", "/api/patient/P1"),
                         ("GET", "/queue?batch=abc"), ("GET", "/result?sample_id=X1&batch=abc"), ("GET", "/lab"),
                         ("GET", "/lab/samples/LAB-S1"), ("GET", "/admin/users"), ("GET", "/admin/audit")]:
        assert lab.client().request(method, path, headers=json_headers).status_code == 401, (method, path)
    for path in FORMERLY_PUBLIC:
        response = lab.client().get(path, headers=json_headers)
        assert response.status_code == 401 and response.json()["banner"] == BANNER, path
    anonymous = lab.client()
    for path in ["/", "/login", "/health", "/static/app.css"]:
        response = anonymous.get(path)
        assert response.status_code == 200, path
    assert BANNER in anonymous.get("/").text and BANNER in anonymous.get("/login").text
    assert anonymous.get("/language/te?next=/", follow_redirects=False).status_code == 303      # the language switch stays open


def test_the_landing_page_comes_first_and_shows_no_working_tabs(lab):
    page = lab.client().get("/", headers={"accept": "text/html"})
    assert page.status_code == 200 and BANNER in page.text and 'href="/login"' in page.text
    for absent in ("workspace-nav", "data-tour-open", "data-sound-toggle", 'href="/queue"', 'href="/performance"',
                   'href="/lab"', "dropzone", "upload-panel"):
        assert absent not in page.text, absent
    for word in ("Resistant", "Susceptible", "Send for lab test", "technician", "reviewer", "admin"):
        assert word in page.text, word
    visible = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", page.text, flags=re.DOTALL)
    assert not re.search(r"\d", visible)                    # the landing page carries no numbers and no sample data
    login = lab.client().get("/login", headers={"accept": "text/html"}).text
    assert "workspace-nav" not in login and "data-tour-open" not in login        # no sidebar on the login form either


@pytest.mark.parametrize("role", ["technician", "reviewer", "admin"])
def test_after_login_every_role_gets_the_working_app_at_the_front_door(lab, role):
    client = lab.login(role)
    home = client.get("/", headers={"accept": "text/html"}).text
    assert "dropzone" in home and "workspace-nav" in home and "data-tour-open" in home and 'href="/login"' not in home
    study = ["/validation", "/performance", "/model-card", "/about", "/priority", "/panels"]
    for path in ["/queue", "/example.csv", "/health", *study]:
        expected = 403 if role == "technician" and path in study else 200        # D037: study pages are for reviewers
        assert client.get(path, headers={"accept": "text/html"}).status_code == expected, (role, path)


def test_pages_send_anonymous_visitors_to_the_login_form(lab):
    html = {"accept": "text/html"}
    client = lab.client()
    response = client.get("/lab", headers=html, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/login?next=/lab"
    response = client.get("/queue?batch=abc", headers=html, follow_redirects=False)
    assert response.headers["location"] == "/login?next=/queue%3Fbatch%3Dabc"
    response = client.post("/queue", headers=html, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/login"     # no "next" for a POST
    for path in FORMERLY_PUBLIC:
        if path.startswith(("/replay/", "/evidence/")) or path.endswith(".csv"):
            continue                                                                       # files and JSON are for programs
        response = client.get(path, headers=html, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"].startswith("/login?next="), path


@pytest.mark.parametrize("value, expected", [
    ("/lab", "/lab"), ("/queue?batch=a", "/queue?batch=a"), ("//evil.example", "/"),
    ("https://evil.example", "/"), ("/\\evil.example", "/"), ("javascript:alert(1)", "/"),
    ("/" + "a" * 400, "/"), (None, "/"), ("", "/")])
def test_only_local_paths_are_followed_after_login(value, expected):
    assert safe_next(value) == expected


def test_a_cross_site_request_with_a_session_cookie_is_refused(lab):
    client = lab.login("technician")
    evil = client.post("/api/lab/samples", json=PROBE_SAMPLES, headers={"Origin": "http://evil.example"})
    assert evil.status_code == 403
    assert any(r["action"] == "csrf_blocked" for r in audit_rows(lab))
    same = client.post("/api/lab/samples", json=PROBE_SAMPLES, headers={"Origin": "http://testserver"})
    assert same.status_code == 200
    bearer = lab.client().post("/api/lab/samples", json=PROBE_SAMPLES, headers={**lab.bearer("technician"),
                                                                              "Origin": "http://evil.example"})
    assert bearer.status_code == 200                                    # a token in a header is not sent by a browser on its own


# =========================================================================== rate limits
def test_login_is_rate_limited_with_retry_after_audit_and_recovery(lab):
    lab.limit(login=3)
    name, password = USERS["technician"]
    client = lab.client()
    for _ in range(3):
        assert client.post("/api/auth/login", json={"username": name, "password": "Bad-Guess-12345"}).status_code == 401
    blocked = client.post("/api/auth/login", json={"username": name, "password": password})   # even the right password
    assert blocked.status_code == 429
    assert 1 <= int(blocked.headers["retry-after"]) <= 60
    assert blocked.headers["x-research-use"] == BANNER and blocked.json()["banner"] == BANNER
    for _ in range(4):
        assert client.post("/api/auth/login", json={"username": name, "password": password}).status_code == 429
    assert len([r for r in audit_rows(lab) if r["action"] == "rate_limited"]) == 1       # one audit row, not a flood
    lab.clock.advance(61)
    assert client.post("/api/auth/login", json={"username": name, "password": password}).status_code == 200


def test_scoring_and_general_endpoints_are_limited_but_health_and_static_are_not(lab):
    lab.limit(heavy=2, api=3)
    headers = lab.bearer("technician")                    # one login counts towards its own bucket only
    client = lab.client()
    assert [client.post("/predict", json={"variants": []}, headers=headers).status_code for _ in range(3)] == [200, 200, 429]
    codes = [client.get("/api/auth/me", headers=headers).status_code for _ in range(5)]
    assert codes.count(429) >= 2 and codes[0] == 200
    for _ in range(20):
        assert client.get("/health").status_code == 200
        assert client.get("/static/app.css").status_code == 200
    lab.clock.advance(61)
    assert client.post("/predict", json={"variants": []}, headers=headers).status_code == 200


# =========================================================================== input validation
def samples_with(**overrides):
    return {"samples": [{"sample_id": "OK-1", "variants": [], **overrides}]}


BAD_INGEST = {
    "empty body": {}, "no samples": {"samples": []}, "samples not a list": {"samples": "x"},
    "too many samples": {"samples": [{"sample_id": f"S{i}", "variants": []} for i in range(201)]},
    "duplicate ids": {"samples": [{"sample_id": "A1", "variants": []}, {"sample_id": "A1", "variants": []}]},
    "path in id": samples_with(sample_id="../../etc/passwd"), "space in id": samples_with(sample_id="a b"),
    "long id": samples_with(sample_id="A" * 41), "numeric id": samples_with(sample_id=5),
    "extra field": samples_with(note="hello"), "bad gene": samples_with(variants=[{"gene": "rpoB", "mutation": "S450L", "frs": 1}]),
    "sql in mutation": samples_with(variants=[{"gene": "Rv0678", "mutation": "x'; DROP TABLE users;--", "frs": 1}]),
    "frs too big": samples_with(variants=[{"gene": "Rv0678", "mutation": "R50Q", "frs": 2.0}]),
    "frs text": samples_with(variants=[{"gene": "Rv0678", "mutation": "R50Q", "frs": "high"}]),
    "bad assay": samples_with(assay="made-up"), "bad prevalence": {**samples_with(), "prevalence": 0.9},
    "bad patient id": samples_with(patient_id="a/b"), "too many variants": samples_with(
        variants=[{"gene": "Rv0678", "mutation": "R50Q", "frs": 1}] * 501),
}


@pytest.mark.parametrize("label", list(BAD_INGEST))
def test_bad_sample_uploads_are_refused_without_echoing_the_input(lab, label):
    response = lab.login("technician").post("/api/lab/samples", json=BAD_INGEST[label])
    assert response.status_code == 422, (label, response.text)
    assert "DROP TABLE" not in response.text and "etc/passwd" not in response.text
    assert lab.ctx.store.list_samples() == []


def test_garbage_and_oversize_bodies_never_crash_the_app(lab):
    client = lab.login("technician")
    assert client.post("/api/lab/samples", content=b"{not json", headers={"content-type": "application/json"}).status_code == 422
    not_utf8 = client.post("/api/lab/samples", content=b"\xff\xfe\x00", headers={"content-type": "application/json"})
    assert not_utf8.status_code in (400, 422) and not_utf8.json()["banner"] == BANNER
    assert client.post("/api/lab/samples", content="x", headers={"content-type": "text/plain"}).status_code == 422
    big = client.post("/api/lab/samples", content=b"x" * (8 * 1024 * 1024 + 10), headers={"content-type": "application/json"})
    assert big.status_code == 413 and big.headers["x-research-use"] == BANNER
    assert client.get("/health").status_code == 200


BAD_REVIEWS = {
    "no reason": {"decision": "accept"}, "short reason": {"decision": "accept", "reason": "ok"},
    "blank reason": {"decision": "accept", "reason": "      "}, "long reason": {"decision": "accept", "reason": "x" * 501},
    "bad decision": {"decision": "approve", "reason": "looks fine to me"},
    "override without call": {"decision": "override", "reason": "plate result differs"},
    "override to the same call": {"decision": "override", "final_call": "U", "reason": "plate result differs"},
    "bad final call": {"decision": "override", "final_call": "X", "reason": "plate result differs"},
    "extra field": {"decision": "accept", "reason": "looks fine to me", "approved_by": "me"},
}


@pytest.mark.parametrize("label", list(BAD_REVIEWS))
def test_bad_reviews_are_refused_and_nothing_is_recorded(lab, label):
    lab.login("technician").post("/api/lab/samples", json=PROBE_SAMPLES)
    response = lab.login("reviewer").post("/api/lab/samples/LAB-U1/review", json=BAD_REVIEWS[label])
    assert response.status_code == 422, (label, response.text)
    assert lab.ctx.store.get_sample("LAB-U1")["reviews"] == []
    assert not [r for r in audit_rows(lab) if r["action"].startswith("review_")]


def test_unknown_samples_and_odd_ids_in_the_path(lab):
    reviewer = lab.login("reviewer")
    assert reviewer.post("/api/lab/samples/NOPE-1/review", json=REVIEW).status_code == 404
    assert reviewer.get("/api/lab/samples/NOPE-1").status_code == 404
    assert reviewer.get("/api/lab/samples/NOPE-1/report.pdf").status_code == 404
    assert reviewer.get("/api/lab/samples/bad%20id").status_code == 422
    assert reviewer.get("/api/lab/samples/%2e%2e").status_code in (404, 422)
    assert reviewer.get("/api/lab/queue?prevalence=7").status_code == 422


def test_admin_input_is_checked(lab):
    admin = lab.login("admin")
    for body in [{**NEW_USER, "password": "short"}, {**NEW_USER, "username": "a b"}, {**NEW_USER, "role": "root"},
                 {**NEW_USER, "password": "newbie_x-newbie_x"}, {**NEW_USER, "extra": 1}, {"username": "only_name"}]:
        assert admin.post("/api/admin/users", json=body).status_code == 422, body
    assert admin.post("/api/admin/users", json=NEW_USER).status_code == 201
    assert admin.post("/api/admin/users", json=NEW_USER).status_code == 409
    me = USERS["admin"][0]
    assert admin.patch(f"/api/admin/users/{me}", json={"active": False}).status_code == 422     # no locking yourself out
    assert admin.patch(f"/api/admin/users/{me}", json={"role": "technician"}).status_code == 422
    assert admin.patch("/api/admin/users/ghost_user", json={"active": False}).status_code == 404
    assert admin.patch("/api/admin/users/x", json={"active": False}).status_code == 422
    assert admin.patch(f"/api/admin/users/{NEW_USER['username']}", json={"password": "short"}).status_code == 422


def test_forms_refuse_the_wrong_type_unknown_fields_and_big_bodies(lab):
    client = lab.client()
    assert client.post("/auth/login", json={"username": "a", "password": "b"}).status_code == 415
    assert client.post("/auth/login", data={"username": "a", "password": "b", "admin": "1"}).status_code == 422
    assert client.post("/auth/login", content="a=" + "x" * 20000,
                       headers={"content-type": "application/x-www-form-urlencoded"}).status_code == 413
    bad = client.post("/auth/login", data={"username": "tina_tech", "password": "wrong-password-1", "next": "//evil.example"})
    assert bad.status_code == 401 and "Wrong user name or password." in bad.text
    ok = client.post("/auth/login", data={"username": USERS["technician"][0], "password": USERS["technician"][1],
                                          "next": "https://evil.example"}, follow_redirects=False)
    assert ok.status_code == 303 and ok.headers["location"] == "/"                           # no open redirect


def test_a_server_fault_gives_a_generic_message_and_the_app_keeps_running(lab, monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("secret internal detail /home/user/key")

    monkeypatch.setattr("discern.lab.routes.service.queue", boom)
    client = lab.login("technician")
    response = client.get("/api/lab/queue")
    assert response.status_code == 500
    assert "secret internal detail" not in response.text and response.json()["banner"] == BANNER
    assert client.get("/health").status_code == 200
    assert client.get("/api/auth/me").status_code == 200


# =========================================================================== passwords, secrets, logs
def test_responses_never_expose_password_fields(lab):
    admin = lab.login("admin")
    users = admin.get("/api/admin/users").json()["users"]
    assert {frozenset(u) for u in users} == {frozenset({"username", "role", "active", "created_at", "updated_at"})}
    everything = json.dumps([users, admin.get("/api/admin/audit").json(), admin.get("/api/auth/me").json()])
    for forbidden in ("$2b$", "password_hash", "sample_key", *(p for _n, p in USERS.values())):
        assert forbidden not in everything, forbidden
    rejected = lab.client().post("/api/auth/login", json={"username": "x", "password": "Typed-Secret-123", "extra": 1})
    assert rejected.status_code == 422 and "Typed-Secret-123" not in rejected.text


def test_nothing_sensitive_reaches_the_logs(lab, caplog):
    caplog.set_level(logging.DEBUG)
    typed_wrong = "Distinct-Wrong-Pass-777"
    lab.client().post("/api/auth/login", json={"username": USERS["technician"][0], "password": typed_wrong})
    tech = lab.login("technician")
    tech.post("/api/lab/samples", json={"samples": [{"sample_id": "LEAKCHECK-ID-9", "variants": [
        {"gene": "Rv0678", "mutation": "141_ins_c", "frs": 1.0}]}]})
    lab.login("reviewer").post("/api/lab/samples/LEAKCHECK-ID-9/review",
                               json={"decision": "override", "final_call": "S", "reason": "LEAKCHECK-REASON-text"})
    tech.get("/api/lab/samples/LEAKCHECK-ID-9/report.pdf")
    tech.post("/api/auth/logout")
    token = lab.bearer("admin")["Authorization"].split()[1]
    # the test client's own `httpx` lines show URLs; what matters is what the server side writes
    ours = [r for r in caplog.records if r.name.split(".")[0] in {"discern", "uvicorn", "fastapi", "starlette"}]
    text = "\n".join(f"{r.name} {r.getMessage()} {r.exc_text or ''}" for r in ours)
    for secret in (typed_wrong, "LEAKCHECK-ID-9", "LEAKCHECK-REASON", "141_ins_c", token, *(p for _n, p in USERS.values()),
                   SECRET.decode()):
        assert secret not in text, secret


def test_the_server_access_log_is_switched_off_at_start_up(lab):
    logging.getLogger("uvicorn.access").disabled = False
    with TestClient(app):
        assert logging.getLogger("uvicorn.access").disabled is True


def test_sessions_are_not_cached_by_browsers(lab):
    client = lab.login("admin")
    for path in ["/api/auth/me", "/api/admin/users", "/lab", "/admin/audit", "/login"]:
        assert "no-store" in client.get(path).headers["cache-control"], path


# --- secrets: only from the environment; with login on, no key means no start -----------------------------------
GOOD_KEYS = {"DISCERN_SECRET_KEY": "s" * 40, "DISCERN_DATA_KEY": "A" * 43}


def test_login_on_without_keys_refuses_to_start_and_never_prints_a_key(tmp_path):
    for env in [{}, {"DISCERN_SECRET_KEY": "short-secret-value-123"}, {"DISCERN_SECRET_KEY": "s" * 40},
                {**GOOD_KEYS, "DISCERN_DATA_KEY": "not base64 !!"}, {**GOOD_KEYS, "DISCERN_DATA_KEY": "QUJD"}]:
        with pytest.raises(SecurityConfigError) as error:
            load_security(tmp_path, environ={"DISCERN_REQUIRE_LOGIN": "1", **env})
        for value in env.values():
            assert value not in str(error.value)
        assert "init_security.py" in str(error.value) or "bcrypt" in str(error.value) or "base64" in str(error.value)
    with pytest.raises(SecurityConfigError):
        load_security(tmp_path, environ={"DISCERN_REQUIRE_LOGIN": "0", "DISCERN_BCRYPT_ROUNDS": "2"})


def test_keys_are_read_from_the_environment_and_login_can_be_switched_off(tmp_path):
    config = load_security(tmp_path, environ={"DISCERN_REQUIRE_LOGIN": "1", **GOOD_KEYS, "DISCERN_BCRYPT_ROUNDS": "5"})
    assert config.require_login and config.bcrypt_rounds == 5 and len(config.data_key) == 32
    assert "s" * 40 not in repr(config)                                  # keys are left out of repr, so out of logs
    off = load_security(tmp_path, environ={"DISCERN_REQUIRE_LOGIN": "0"})
    assert not off.require_login and off.secret_key == b""


def test_the_real_app_fails_closed_at_start_up_without_keys(monkeypatch, tmp_path):
    monkeypatch.setenv("DISCERN_REQUIRE_LOGIN", "1")
    monkeypatch.setenv("DISCERN_ENV_FILE", str(tmp_path / "missing.env"))
    for name in GOOD_KEYS:
        monkeypatch.setenv(name, "x")
        monkeypatch.delenv(name)
    previous = getattr(app.state, "security", None)
    try:
        with pytest.raises(SecurityConfigError), TestClient(app):
            pass
    finally:
        if previous is not None:
            app.state.security = previous


def test_keys_can_come_from_an_env_file(monkeypatch, tmp_path):
    env_file = tmp_path / "keys.env"
    env_file.write_text("DISCERN_SECRET_KEY=" + "k" * 40 + "\nDISCERN_DATA_KEY=" + "B" * 43 + "\n", encoding="utf-8")
    for name in GOOD_KEYS:
        monkeypatch.setenv(name, "x")
        monkeypatch.delenv(name)                                          # load_dotenv writes os.environ; this undoes it
    monkeypatch.setenv("DISCERN_REQUIRE_LOGIN", "1")
    monkeypatch.setenv("DISCERN_ENV_FILE", str(env_file))
    assert load_security(tmp_path).require_login


def test_no_secret_is_committed_or_defaulted():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in ignored and "data/lab/" in ignored
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    for line in example.splitlines():
        if line.startswith(("DISCERN_SECRET_KEY=", "DISCERN_DATA_KEY=")):
            assert line.split("=", 1)[1] == ""                          # the template has no values
    section = (ROOT / "config.yaml").read_text(encoding="utf-8").split("security:", 1)[1].lower()
    assert "secret" not in section.split("#", 1)[0] and "data_key" not in section
    try:
        tracked = subprocess.run(["git", "ls-files", ".env", "data/lab"], cwd=ROOT, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git is not available")
    assert tracked.stdout.strip() == ""


def test_with_login_off_the_lab_workspace_is_unavailable_not_open():
    client = TestClient(app, raise_server_exceptions=False)               # default test mode: login off
    assert client.get("/lab", headers={"accept": "application/json"}).status_code == 503
    assert client.get("/api/lab/queue").status_code == 503
    assert client.get("/api/admin/audit").status_code == 503
    assert client.post("/predict", json={"variants": []}).status_code == 200      # the older open API still works in dev mode
