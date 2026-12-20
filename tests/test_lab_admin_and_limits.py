"""Remaining R3/R4 behaviour: first-admin bootstrap, the admin forms, the rate limiter on its own, and page chrome."""
from __future__ import annotations

import re
import sqlite3
from html import unescape

import pytest
from lab_support import DATA_KEY, PROBE_SAMPLES, SECRET, USERS, FakeClock

from discern.i18n import COOKIE, catalog
from discern.lab.auth import enforce, require_role
from discern.lab.context import SecurityContext
from discern.lab.passwords import verify_password
from discern.lab.ratelimit import RateLimiter, classify
from discern.lab.settings import SecurityConfig
from discern.research import BANNER

HTML = {"accept": "text/html"}


def fresh_config(tmp_path):
    return SecurityConfig(require_login=True, rate_limit_enabled=False, bcrypt_rounds=4, db_path=tmp_path / "boot.db",
                          secret_key=SECRET, data_key=DATA_KEY)


# =========================================================================== first admin (Docker start-up)
def test_the_first_admin_can_come_from_the_environment_once(tmp_path):
    env = {"DISCERN_ADMIN_USER": "first_admin", "DISCERN_ADMIN_PASSWORD": "First-Admin-Pass-1"}
    ctx = SecurityContext(fresh_config(tmp_path), environ=env)
    row = ctx.store.get_user("first_admin")
    assert row["role"] == "admin" and row["active"] and verify_password("First-Admin-Pass-1", row["password_hash"])
    assert "First-Admin-Pass-1" not in repr(ctx.store.list_audit(50)) and ctx.store.list_audit(50)[0][0]["action"] == "user_create"
    again = SecurityContext(fresh_config(tmp_path), environ={**env, "DISCERN_ADMIN_USER": "second_admin"})
    assert again.store.count_users() == 1 and again.store.get_user("second_admin") is None   # only when the database is empty


def test_a_weak_bootstrap_password_stops_start_up_and_no_variables_means_no_account(tmp_path):
    with pytest.raises(ValueError):
        SecurityContext(fresh_config(tmp_path), environ={"DISCERN_ADMIN_USER": "first_admin", "DISCERN_ADMIN_PASSWORD": "short"})
    assert SecurityContext(fresh_config(tmp_path / "other"), environ={}).store.count_users() == 0


# =========================================================================== admin forms
def test_the_admin_can_change_a_role_disable_and_reset_a_password_from_the_page(lab):
    admin = lab.login("admin")
    tech_name, tech_password = USERS["technician"]
    page = admin.post(f"/admin/users/{tech_name}", data={"role": "reviewer", "active": "", "password": ""}, headers=HTML)
    assert page.status_code == 200 and f"User {tech_name} updated." in page.text
    assert lab.ctx.store.get_user(tech_name)["role"] == "reviewer"
    admin.post(f"/admin/users/{tech_name}", data={"role": "", "active": "", "password": "Brand-New-Pass-2026"}, headers=HTML)
    assert lab.client().post("/api/auth/login", json={"username": tech_name, "password": tech_password}).status_code == 401
    assert lab.client().post("/api/auth/login", json={"username": tech_name, "password": "Brand-New-Pass-2026"}).status_code == 200
    admin.post(f"/admin/users/{tech_name}", data={"role": "", "active": "0", "password": ""}, headers=HTML)
    assert lab.client().post("/api/auth/login", json={"username": tech_name, "password": "Brand-New-Pass-2026"}).status_code == 401
    changes = [r["detail"] for r in lab.ctx.store.list_audit(50, action="user_update")[0]]
    assert {frozenset(c["changed"]) for c in changes} == {frozenset({"role"}), frozenset({"password"}), frozenset({"active"})}
    assert "Brand-New-Pass" not in repr(changes)


def test_users_table_opens_one_account_editor(lab):
    admin = lab.login("admin")
    technician = USERS["technician"][0]
    default = admin.get("/admin/users", headers=HTML)
    editor = admin.get(f"/admin/users?edit={technician}", headers=HTML)
    assert f'action="/admin/users/{technician}"' not in default.text
    assert editor.status_code == 200
    assert editor.text.count(f'action="/admin/users/{technician}"') == 1
    assert f'action="/admin/users/{USERS["reviewer"][0]}"' not in editor.text


def test_the_admin_forms_refuse_bad_changes_with_a_message_and_not_a_crash(lab):
    admin = lab.login("admin")
    me = USERS["admin"][0]
    cases = [
        (f"/admin/users/{me}", {"role": "reviewer", "active": "", "password": ""}, 422, "cannot disable or demote"),
        (f"/admin/users/{me}", {"role": "", "active": "0", "password": ""}, 422, "cannot disable or demote"),
        (f"/admin/users/{USERS['reviewer'][0]}", {"role": "", "active": "", "password": ""}, 422, "at least one"),
        (f"/admin/users/{USERS['reviewer'][0]}", {"role": "root", "active": "", "password": ""}, 422, ""),
        (f"/admin/users/{USERS['reviewer'][0]}", {"role": "", "active": "", "password": "short"}, 422, "10 to 128"),
    ]
    for path, data, status, text in cases:
        response = admin.post(path, data=data, headers=HTML)
        assert response.status_code == status and text in response.text and BANNER in response.text, (path, data)
    assert admin.post("/admin/users/ghost_user", data={"role": "reviewer", "active": "", "password": ""}, headers=HTML).status_code == 404
    assert admin.post(f"/admin/users/{me}", data={"role": "", "active": "", "password": "", "x": "1"}, headers=HTML).status_code == 422
    bad_new = [{"username": "a b", "password": "Newbie-Pass-2026!", "role": "technician"},
               {"username": "newbie_x", "password": "short", "role": "technician"},
               {"username": "newbie_x", "password": "Newbie-Pass-2026!", "role": "root"},
               {"username": "newbie_x", "password": "newbie_x-newbie_x", "role": "technician"}]
    for data in bad_new:
        assert admin.post("/admin/users", data=data, headers=HTML).status_code == 422, data
    assert lab.ctx.store.get_user("newbie_x") is None


def test_the_audit_page_filters_pages_and_refuses_odd_filters(lab):
    admin = lab.login("admin")
    for _ in range(3):
        lab.login("technician")
    page = admin.get("/admin/audit?action=login", headers=HTML)
    assert page.status_code == 200 and "login" in page.text and "review_override" not in page.text.split("<tbody>")[1]
    assert '<option value="login" selected>' in page.text
    assert '<option value="review_override"' not in page.text
    assert admin.get("/admin/audit?page=2", headers=HTML).status_code == 200
    assert admin.get("/admin/audit?action=x%3By", headers=HTML).status_code == 422
    assert admin.get("/admin/audit?page=0", headers=HTML).status_code == 422


def test_batch_audit_sample_ids_are_collapsed_without_losing_details(lab):
    admin = lab.login("admin")
    sample_ids = [f"BATCH-{i:03d}" for i in range(100)]
    detail = {"created": len(sample_ids), "rescored": 0, "locked_reviewed": 0, "sample_ids": sample_ids}
    lab.ctx.store.add_audit("probe", "technician", "sample_ingest", "ok", detail)
    lab.ctx.store.add_audit("probe", "technician", "sample_ingest", "ok", {"created": 1, "sample_ids": ["SINGLE-1"]})
    for lang in ("en", "te", "hi"):
        admin.cookies.set(COOKIE, lang)
        response = admin.get("/admin/audit?action=sample_ingest", headers=HTML)
        assert response.status_code == 200
        disclosure = re.search(r'<details class="audit-sample-ids">(.*?)</details>', response.text, re.DOTALL)
        assert disclosure is not None
        assert catalog(lang)["audit.view_sample_ids"].format(count=len(sample_ids)) in disclosure[1]
        assert all(f"<li>{sample_id}</li>" in disclosure[1] for sample_id in sample_ids)
        assert "<dd>SINGLE-1</dd>" in response.text
    assert detail in [row["detail"] for row in lab.ctx.store.list_audit(action="sample_ingest")[0]]
    assert lab.ctx.store.verify_audit()["ok"]


def test_audit_search_finds_uploaded_sample_ids_and_review_entries(lab):
    tech = lab.login("technician")
    admin = lab.login("admin")
    # Check the final ID of a CSV batch beyond the old audit detail limit.
    csv = "sample_id,gene,mutation,frs\n" + "".join(f"SEARCH-{i:03d},pepQ,G197R,1.0\n" for i in range(201))
    uploaded = tech.post("/queue", data={"csv": csv, "filename": "search.csv"}, headers=HTML)
    assert uploaded.status_code == 200
    reviewer = lab.login("reviewer")
    assert reviewer.post("/api/lab/samples/SEARCH-200/review", json={"decision": "accept", "reason": "checked fully"}).status_code == 200
    for i in range(55):
        lab.ctx.store.add_audit("probe", "technician", "sample_ingest", "ok", {"sample_ids": [f"OTHER-{i}"]})
    lab.ctx.store.add_audit("probe", "admin", "user_update", "ok", {"target": "SEARCH-200"})

    query = {"sample_id": "search-200", "action": "sample_ingest"}
    response = admin.get("/admin/audit", params=query, headers=HTML)
    assert response.status_code == 200
    assert 'name="sample_id" value="search-200"' in response.text
    assert '<details class="audit-sample-ids" open>' in response.text
    assert response.text.index('<li class="audit-sample-match">SEARCH-200</li>') < response.text.index("<li>SEARCH-000</li>")
    assert "OTHER-" not in response.text
    assert outcome_cells(response.text) == [catalog("en")["out.sample_ingest.ok"]]

    params = {"sample_id": "h-200", "limit": 1}
    first = admin.get("/api/admin/audit", params=params).json()
    second = admin.get("/api/admin/audit", params={**params, "offset": 1}).json()
    assert first["total"] == second["total"] == 2
    assert first["entries"][0]["detail"]["sample_id"] == "SEARCH-200"
    assert second["entries"][0]["detail"]["sample_ids"][-1] == "SEARCH-200"
    assert tech.get("/admin/audit", params=query, headers=HTML).status_code == 403
    assert tech.get("/api/admin/audit", params=query).status_code == 403
    assert admin.get("/admin/audit?sample_id=bad%20id", headers=HTML).status_code == 422
    assert catalog("en")["audit.none"] in admin.get("/admin/audit?sample_id=ABSENT", headers=HTML).text
    assert lab.ctx.store.verify_audit()["ok"]


def test_audit_search_retains_filters_in_pagination(lab):
    admin = lab.login("admin")
    for i in range(51):
        lab.ctx.store.add_audit("probe", "technician", "sample_ingest", "ok", {"sample_ids": [f"BATCH-{i:03d}"]})
    params = {"sample_id": "batch", "action": "sample_ingest"}
    first = admin.get("/admin/audit", params=params, headers=HTML)
    assert first.status_code == 200
    assert '/admin/audit?page=2&amp;action=sample_ingest&amp;sample_id=batch' in first.text
    assert "<dd>BATCH-000</dd>" not in first.text
    second = admin.get("/admin/audit", params={**params, "page": 2}, headers=HTML)
    assert second.status_code == 200
    assert '<dd>BATCH-000</dd>' in second.text
    assert '/admin/audit?page=1&amp;action=sample_ingest&amp;sample_id=batch' in second.text
    assert admin.get("/admin/audit?action=&sample_id=batch", headers=HTML).status_code == 200


# every operation the app writes to the audit log: (action, outcome, the reason kept in its detail, if any)
AUDITED = [("login", "success", None), ("login", "failure", "bad_credentials"), ("login", "failure", "disabled"),
           ("logout", "ok", None), ("csrf_blocked", "refused", None), ("access_denied", "forbidden", None),
           ("rate_limited", "refused", None), ("report_generate", "ok", None), ("user_create", "ok", None),
           ("user_update", "ok", None), ("audit_view", "ok", None), ("audit_verify", "ok", None),
           ("audit_verify", "broken", None), ("sample_ingest", "ok", None), ("review_accept", "ok", None),
           ("review_override", "ok", None)]
BARE_WORDS = {"ok", "success", "failure", "forbidden", "refused", "broken"}


TONES = {("login", "failure"): "bad", ("csrf_blocked", "refused"): "bad", ("access_denied", "forbidden"): "bad",
         ("rate_limited", "refused"): "bad", ("audit_verify", "broken"): "bad",
         ("review_override", "ok"): "change", ("user_create", "ok"): "change", ("user_update", "ok"): "change",
         ("audit_view", "ok"): "neutral", ("logout", "ok"): "neutral",
         ("login", "success"): "good", ("report_generate", "ok"): "good", ("sample_ingest", "ok"): "good",
         ("review_accept", "ok"): "good", ("audit_verify", "ok"): "good"}


def outcome_badges(page: str) -> list[tuple[str, str, str]]:
    """(colour group, icon path, text) of every badge in the Outcome column of the audit table, newest first."""
    body = page.split("<tbody>")[1].split("</tbody>")[0]
    found = re.findall(r'<span class="outcome outcome-(\w+)"><svg[^>]*><path d="([^"]+)"/></svg>([^<]*)</span>', body)
    return [(tone, path, unescape(text)) for tone, path, text in found]


def outcome_cells(page: str) -> list[str]:
    """The text of the Outcome column of the audit table."""
    return [text for _tone, _path, text in outcome_badges(page)]


def write_every_kind_of_row(lab) -> None:
    for action, outcome, why in AUDITED:
        lab.ctx.store.add_audit("probe", "admin", action, outcome, {"reason": why} if why else None)


def outcome_key(action: str, outcome: str, why: str | None) -> str:
    return f"out.{action}.{outcome}" + (f".{why}" if why else "")


def test_every_audited_operation_shows_a_plain_sentence_not_a_bare_outcome_word(lab):
    admin = lab.login("admin")
    write_every_kind_of_row(lab)
    cells = outcome_cells(admin.get("/admin/audit", headers=HTML).text)
    english = catalog("en")
    for action, outcome, why in AUDITED:
        key = outcome_key(action, outcome, why)
        assert key in english, key
        assert english[key] in cells, key
    assert not [c for c in cells if c.lower() in BARE_WORDS], cells
    stored = {(e["action"], e["outcome"]) for e in admin.get("/api/admin/audit?limit=500").json()["entries"]}
    assert {(a, o) for a, o, _ in AUDITED} <= stored            # what is stored (and chained) is still the short word


def test_outcomes_are_colour_coded_and_never_by_colour_alone(lab):
    admin = lab.login("admin")
    write_every_kind_of_row(lab)
    page = admin.get("/admin/audit", headers=HTML).text
    english = catalog("en")
    by_text = {text: (tone, path) for tone, path, text in outcome_badges(page)}
    for action, outcome, why in AUDITED:
        tone, _path = by_text[english[outcome_key(action, outcome, why)]]
        assert tone == TONES[(action, outcome)], (action, outcome, tone)
    icons = {tone: path for tone, path, _text in outcome_badges(page)}
    assert set(icons) == {"good", "bad", "change", "neutral"}
    assert len(set(icons.values())) == 4                       # four different icon shapes, so colour is never the only cue
    legend = page.split("<tbody>")[0]
    for tone in icons:
        assert f"outcome-{tone}" in legend                     # the colour key is printed above the table
    for text in (english["audit.tone.good"], english["audit.tone.change"], english["audit.tone.bad"], english["audit.tone.neutral"]):
        assert text in legend


@pytest.mark.parametrize("lang", ["te", "hi"])
def test_the_plain_outcome_sentences_also_exist_in_telugu_and_hindi(lab, lang):
    admin = lab.login("admin")
    admin.cookies.set(COOKIE, lang)
    write_every_kind_of_row(lab)
    cells = outcome_cells(admin.get("/admin/audit", headers=HTML).text)
    words = catalog(lang)
    for action, outcome, why in AUDITED:
        key = outcome_key(action, outcome, why)
        assert words[key] != catalog("en")[key] and words[key] in cells, key


def test_an_unknown_operation_or_reason_falls_back_to_the_older_wording(lab):
    admin = lab.login("admin")
    lab.ctx.store.add_audit("probe", "admin", "login", "failure", {"reason": "something_new"})
    lab.ctx.store.add_audit("probe", "admin", "mystery", "ok", None)
    badges = outcome_badges(admin.get("/admin/audit", headers=HTML).text)
    assert ("bad", "Sign-in failed") in [(tone, text) for tone, _path, text in badges]       # an unknown reason is still a failure
    assert ("neutral", "ok") in [(tone, text) for tone, _path, text in badges]               # an unknown operation is grey, not green


def test_unknown_samples_have_pages_that_say_so_and_bad_review_forms_are_refused(lab):
    reviewer = lab.login("reviewer")
    assert reviewer.get("/lab/samples/NOPE-1", headers=HTML).status_code == 404
    assert reviewer.post("/lab/samples/NOPE-1/review", data={"decision": "accept", "reason": "checked fully"}, headers=HTML).status_code == 404
    assert reviewer.post("/lab/samples/NOPE-1/review", json={"decision": "accept"}, headers=HTML).status_code == 415
    assert reviewer.post("/lab/samples/NOPE-1/review", data={"decision": "accept", "reason": "ok", "x": "1"}, headers=HTML).status_code == 422
    assert reviewer.post("/lab/samples/NOPE-1/review", content=b"\xff\xfe=1",
                         headers={**HTML, "content-type": "application/x-www-form-urlencoded"}).status_code == 422
    assert lab.client().post("/auth/login", data={"username": "", "password": ""}).status_code == 401      # empty form fields


def test_the_queue_page_in_an_empty_workspace_and_the_json_form_of_the_sample_view(lab):
    tech = lab.login("technician")
    assert "No samples saved yet" in tech.get("/lab", headers=HTML).text
    tech.post("/api/lab/samples", json=PROBE_SAMPLES)
    assert tech.get("/lab?prevalence=0.2", headers=HTML).status_code == 200
    assert tech.get("/lab?prevalence=2", headers=HTML).status_code == 422
    assert tech.get("/api/lab/samples/LAB-R1?prevalence=0.1").json()["prevalence"] == 0.1


# =========================================================================== page chrome and dependencies
SIDEBAR = re.compile(r'<aside class="workspace-nav">(.*?)</aside>', re.DOTALL)
WORK = {"/", "/queue", "/lab"}
STUDY = {"/performance", "/validation", "/priority", "/panels", "/model-card", "/about"}
ADMIN = {"/admin/users", "/admin/audit"}


def sidebar_links(html: str) -> set[str]:
    return set(re.findall(r'href="([^"]+)"', SIDEBAR.search(html).group(1)))


def test_navigation_shows_only_what_the_role_may_use(lab):
    """D037: each role is offered exactly its own links, not even the option for the rest."""
    expected = {"technician": WORK, "reviewer": WORK | STUDY, "admin": WORK | STUDY | ADMIN}
    for role in USERS:
        html = lab.login(role).get("/", headers=HTML).text
        assert sidebar_links(html) == expected[role], role
        assert "Log out" in html and f"Signed in as <strong>{USERS[role][0]}</strong>" in html
        assert 'class="avatar"' in html


def test_a_technician_is_refused_the_study_pages_with_a_plain_error_and_an_audit_row(lab):
    tech = lab.login("technician")
    for path in sorted(STUDY):
        page = tech.get(path, headers=HTML)
        assert page.status_code == 403 and "not allowed" in page.text and BANNER in page.text, path
        assert sidebar_links(page.text) == WORK, path                              # the refusal page offers nothing extra either
    denied = lab.ctx.store.list_audit(100, action="access_denied")[0]
    assert {r["detail"]["path"] for r in denied if r["username"] == USERS["technician"][0]} >= STUDY
    assert all(r["detail"]["needs"] == "reviewer" for r in denied if r["detail"]["path"] in STUDY)


def test_no_page_a_technician_may_open_links_to_a_study_page(lab):
    tech = lab.login("technician")
    tech.post("/queue", data={"csv": "sample_id,gene,mutation,frs\nN1,Rv0678,141_ins_c,1.0\nN2,pepQ,G197R,1.0\n"}, headers=HTML)
    pages = [tech.get(p, headers=HTML).text for p in ("/", "/queue", "/lab", "/lab/samples/N1", "/lab/samples/N2")]
    recorded = tech.get("/result", params={"sample_id": "site.01.subj.DR0031.lab.DR0031.iso.1"}, headers=HTML)
    assert recorded.status_code == 200 and "coverage-panel" in recorded.text      # the page that used to link to Panel coverage
    pages.append(recorded.text)
    pages.append(tech.post("/review", data={"csv": "sample_id,gene,mutation,frs\nN3,Rv0678,141_ins_c,1.0\n"}, headers=HTML, follow_redirects=True).text)
    for html in pages:
        body = SIDEBAR.sub("", html)                                                 # the sidebar is covered by its own test
        for path in STUDY:
            assert f'href="{path}' not in body, path


def test_an_unknown_role_name_is_a_programming_error_not_a_silent_pass():
    with pytest.raises(ValueError):
        require_role("root")
    with pytest.raises(ValueError):
        enforce(None, "root")


def test_page_chrome_survives_an_unreadable_user_table(lab, monkeypatch):
    client = lab.login("technician")
    assert "Log out" in client.get("/", headers=HTML).text

    def locked(*_args):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(lab.ctx.store, "get_user", locked)
    page = client.get("/", headers=HTML)                           # the landing page still opens, as if signed out
    assert page.status_code == 200 and "Log in" in page.text and BANNER in page.text and "Log out" not in page.text
    assert client.get("/about", headers={"accept": "application/json"}).status_code == 500    # a gated page fails closed
    assert client.get("/api/lab/queue").status_code == 500          # a protected one fails closed with a generic message


# =========================================================================== the rate limiter on its own
def test_sliding_window_counts_and_forgets():
    clock = FakeClock()
    limiter = RateLimiter({"login": 2, "api": 3}, window=60, clock=clock)
    assert [limiter.hit("a", "login")[0] for _ in range(3)] == [True, True, False]
    assert limiter.hit("a", "login")[1] == 60
    assert limiter.hit("b", "login")[0] is True                        # another client has its own count
    assert limiter.hit("a", "api")[0] is True                          # and another bucket its own
    clock.advance(30)
    assert limiter.hit("a", "login") == (False, 30)
    clock.advance(31)
    assert limiter.hit("a", "login")[0] is True                        # the old hits have slid out
    limiter.reset()
    assert limiter.hit("a", "login")[0] is True


def test_the_limiter_logs_a_refusal_once_per_window_and_cleans_up_after_itself():
    clock = FakeClock()
    limiter = RateLimiter({"api": 1}, window=60, clock=clock)
    assert limiter.first_refusal_this_window("a", "api") is True
    assert limiter.first_refusal_this_window("a", "api") is False
    clock.advance(61)
    assert limiter.first_refusal_this_window("a", "api") is True
    for i in range(1000):                                              # the 1000th call triggers the clean-up
        limiter.hit(f"client-{i}", "api")
    clock.advance(61)
    for i in range(1000):
        limiter.hit(f"again-{i}", "api")
    assert len(limiter._hits) <= 1001 and ("client-0", "api") not in limiter._hits


def test_disabled_or_unlisted_buckets_never_block_and_paths_are_classified():
    assert RateLimiter({"api": 1}, enabled=False).hit("a", "api") == (True, 0)
    assert RateLimiter({"api": 1}).hit("a", "unknown-bucket") == (True, 0)
    assert classify("POST", "/api/auth/login") == classify("POST", "/auth/login") == "login"
    assert classify("POST", "/predict") == classify("POST", "/api/lab/samples") == classify("POST", "/queue") == "heavy"
    assert classify("GET", "/lab") == classify("GET", "/api/admin/audit") == "api"
    assert classify("GET", "/health") is None and classify("GET", "/static/app.css") is None
