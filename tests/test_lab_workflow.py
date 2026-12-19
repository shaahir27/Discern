"""R3 (D034): reviewer accept/override with a reason, priority queue, lab report PDF, and the audit log."""
from __future__ import annotations

import json
import re
import sqlite3

import pytest
from lab_support import PROBE_SAMPLES, USERS

from discern.research import BANNER

REASON = "PLATE-CHECK-7 agrees with the repeat"
HTML = {"accept": "text/html"}
UPLOAD = (
    "sample_id,gene,mutation,frs\n"
    "E2E-R1,Rv0678,141_ins_c,1.0\n"
    "E2E-U1,pepQ,G197R,1.0\n"
    "E2E-U2,Rv0678,c-11a,1.0\n"
)


def seed(lab):
    tech = lab.login("technician")
    assert tech.post("/api/lab/samples", json=PROBE_SAMPLES).status_code == 200
    return tech


def audit(lab, **filters):
    return lab.ctx.store.list_audit(500, **filters)[0]


# =========================================================================== saving and the priority queue
def test_scored_samples_are_saved_and_a_second_upload_re_scores_them(lab):
    tech = seed(lab)
    first = tech.post("/api/lab/samples", json=PROBE_SAMPLES).json()["results"]
    assert {r["sample_id"]: r["outcome"] for r in first} == {"LAB-R1": "rescored", "LAB-U1": "rescored",
                                                            "LAB-U2": "rescored", "LAB-S1": "rescored"}
    stored = tech.get("/api/lab/samples/LAB-R1").json()
    assert stored["call"] == "R" and stored["created_by"] == USERS["technician"][0]
    assert stored["variants"][0]["variant"] == "Rv0678@141_ins_c" and stored["decision"]["status"] == "pending"
    ingest_rows = audit(lab, action="sample_ingest")
    assert len(ingest_rows) == 2 and ingest_rows[0]["detail"]["rescored"] == 4 and ingest_rows[1]["detail"]["created"] == 4
    assert "141_ins_c" not in json.dumps(ingest_rows)                       # sample IDs yes, variants no


def test_the_queue_ranks_unresolved_samples_by_probability_and_leaves_the_rest_unranked(lab):
    tech = seed(lab)
    queue = tech.get("/api/lab/queue").json()["queue"]
    ranked = [r for r in queue if r["rank"] is not None]
    assert [r["rank"] for r in ranked] == list(range(1, len(ranked) + 1)) and len(ranked) == 2
    assert all(r["final_call"] == "U" for r in ranked)
    assert ranked[0]["probability"] >= ranked[1]["probability"]
    assert {r["sample_id"] for r in ranked} == {"LAB-U1", "LAB-U2"}
    assert [r["sample_id"] for r in queue[:2]] == [r["sample_id"] for r in ranked]      # ranked samples come first
    assert all(r["rank"] is None for r in queue[2:]) and {r["system_call"] for r in queue[2:]} == {"R", "S"}


def test_the_stated_prevalence_changes_the_probability_but_not_the_order(lab):
    tech = seed(lab)
    low = tech.get("/api/lab/queue?prevalence=0.01").json()["queue"]
    high = tech.get("/api/lab/queue?prevalence=0.30").json()["queue"]
    assert [r["sample_id"] for r in low] == [r["sample_id"] for r in high]
    for a, b in zip(low, high, strict=True):
        assert b["probability"] > a["probability"] and 0 < a["probability"] < 1


def test_an_override_moves_a_sample_out_of_the_waiting_list(lab):
    seed(lab)
    reviewer = lab.login("reviewer")
    top = reviewer.get("/api/lab/queue").json()["queue"][0]["sample_id"]
    done = reviewer.post(f"/api/lab/samples/{top}/review", json={"decision": "override", "final_call": "R", "reason": REASON})
    assert done.status_code == 200
    queue = reviewer.get("/api/lab/queue").json()["queue"]
    assert [r["sample_id"] for r in queue if r["rank"]] != [] and top not in [r["sample_id"] for r in queue if r["rank"]]
    row = next(r for r in queue if r["sample_id"] == top)
    assert row["final_call"] == "R" and row["status"] == "overridden" and row["system_call"] == "U"
    assert [r["rank"] for r in queue if r["rank"]] == [1]                       # ranks close up


# =========================================================================== accept and override
def test_accept_keeps_the_system_call_and_records_who_and_why(lab):
    seed(lab)
    reviewer = lab.login("reviewer")
    response = reviewer.post("/api/lab/samples/LAB-R1/review", json={"decision": "accept", "reason": REASON})
    assert response.status_code == 200
    entry = response.json()["review"]
    assert entry["final_call"] == "R" and entry["reviewer"] == USERS["reviewer"][0] and entry["role"] == "reviewer"
    assert entry["reason"] == REASON and response.json()["decision"]["status"] == "accepted"
    assert audit(lab, action="review_accept")[0]["detail"] == {"sample_id": "LAB-R1", "system_call": "R", "final_call": "R"}


def test_an_admin_can_review_and_a_technician_cannot(lab):
    seed(lab)
    body = {"decision": "accept", "reason": REASON}
    assert lab.login("technician").post("/api/lab/samples/LAB-S1/review", json=body).status_code == 403
    assert lab.login("admin").post("/api/lab/samples/LAB-S1/review", json=body).status_code == 200
    assert lab.ctx.store.get_sample("LAB-S1")["reviews"][0]["role"] == "admin"


def test_reviews_are_append_only_and_the_latest_decides(lab):
    seed(lab)
    reviewer = lab.login("reviewer")
    first = reviewer.post("/api/lab/samples/LAB-U1/review", json={"decision": "override", "final_call": "S", "reason": REASON})
    second = reviewer.post("/api/lab/samples/LAB-U1/review", json={"decision": "override", "final_call": "R",
                                                                  "reason": "second look: resistant on repeat"})
    assert first.status_code == second.status_code == 200
    sample = reviewer.get("/api/lab/samples/LAB-U1").json()
    assert [r["final_call"] for r in sample["reviews"]] == ["S", "R"]                # both kept, in order
    assert sample["reviews"][0]["reason"] == REASON
    assert sample["decision"]["final_call"] == "R" and sample["decision"]["status"] == "overridden"
    assert sample["call"] == "U"                                                      # the system call itself never changes


def test_a_reviewed_sample_is_not_silently_re_scored(lab):
    tech = seed(lab)
    lab.login("reviewer").post("/api/lab/samples/LAB-U1/review", json={"decision": "accept", "reason": REASON})
    again = tech.post("/api/lab/samples", json={"samples": [{"sample_id": "LAB-U1", "variants": [
        {"gene": "Rv0678", "mutation": "141_ins_c", "frs": 1.0}]}]}).json()["results"]
    assert again == [{"sample_id": "LAB-U1", "outcome": "locked_reviewed", "call": "R"}]     # the new call is reported but not stored
    stored = tech.get("/api/lab/samples/LAB-U1").json()
    assert stored["call"] == "U" and stored["variants"][0]["variant"] == "pepQ@G197R"


def test_reason_text_is_cleaned_and_kept_out_of_the_audit_log(lab):
    seed(lab)
    reviewer = lab.login("reviewer")
    messy = "  line one\r\nline two\x00\x07 <b>bold</b> & more  "
    response = reviewer.post("/api/lab/samples/LAB-S1/review", json={"decision": "override", "final_call": "U", "reason": messy})
    assert response.status_code == 200
    saved = response.json()["review"]["reason"]
    assert "\x00" not in saved and "\r" not in saved and "\n" not in saved and saved.startswith("line one")
    assert "bold" not in json.dumps(audit(lab))                                       # reasons stay in the encrypted review only


# =========================================================================== the lab report PDF
def has(pdf: bytes, text: str) -> bool:
    """Text as it appears in a PDF content stream, where parentheses are escaped."""
    return text.encode() in pdf or text.replace("(", r"\(").replace(")", r"\)").encode() in pdf


def pdf_for(client, sample_id, query=""):
    response = client.get(f"/api/lab/samples/{sample_id}/report.pdf{query}")
    assert response.status_code == 200, response.text
    return response


def test_the_report_is_a_pdf_with_the_decision_the_reason_and_the_banner(lab):
    seed(lab)
    reviewer = lab.login("reviewer")
    reviewer.post("/api/lab/samples/LAB-U1/review", json={"decision": "override", "final_call": "S", "reason": REASON})
    response = pdf_for(reviewer, "LAB-U1")
    pdf = response.content
    assert pdf.startswith(b"%PDF") and pdf.rstrip().endswith(b"%%EOF")
    assert response.headers["content-type"] == "application/pdf"
    assert 'filename="discern-report-LAB-U1.pdf"' in response.headers["content-disposition"]
    assert "no-store" in response.headers["cache-control"]
    for text in ("LAB-U1", "Overridden by reviewer", "Susceptible (S)", "Send for lab test (U)", REASON.split()[0],
                 USERS["reviewer"][0], "pepQ@G197R", "Research use only", "No review yet"[:0] or "Review history"):
        assert has(pdf, text), text
    assert b"not a diagnosis" in pdf and b"no treatment advice" in pdf


def test_a_pending_sample_report_says_so_and_a_technician_may_download_it(lab):
    seed(lab)
    pdf = pdf_for(lab.login("technician"), "LAB-R1").content
    for text in ("Not yet reviewed", "No review yet", "Rv0678@141_ins_c", "Resistant (R)"):
        assert has(pdf, text), text


def test_the_report_uses_the_prevalence_asked_for_and_each_download_is_audited(lab):
    seed(lab)
    tech = lab.login("technician")
    five, twenty = pdf_for(tech, "LAB-U2").content, pdf_for(tech, "LAB-U2", "?prevalence=0.2").content
    assert b"5.0%" in five and b"20.0%" in twenty and five != twenty
    downloads = audit(lab, action="report_generate")
    assert len(downloads) == 2 and downloads[0]["detail"] == {"sample_id": "LAB-U2"}
    assert downloads[0]["username"] == USERS["technician"][0] and downloads[0]["ts"]


def test_odd_text_in_a_reason_cannot_break_the_report(lab):
    seed(lab)
    reviewer = lab.login("reviewer")
    reason = "<para><b>unclosed & \"quotes\" \u0c24\u0c46\u0c32\u0c41\u0c17\u0c41 caf\u00e9 </font></para>"
    assert reviewer.post("/api/lab/samples/LAB-S1/review",
                         json={"decision": "override", "final_call": "U", "reason": reason}).status_code == 200
    pdf = pdf_for(reviewer, "LAB-S1").content
    assert pdf.startswith(b"%PDF") and b"%%EOF" in pdf


def test_the_report_needs_a_real_sample_and_a_working_audit_log(lab, monkeypatch):
    seed(lab)
    tech = lab.login("technician")
    assert tech.get("/api/lab/samples/NOPE-1/report.pdf").status_code == 404
    assert lab.client().get("/api/lab/samples/LAB-S1/report.pdf").status_code == 401
    monkeypatch.setattr(lab.ctx.store, "add_audit", lambda *a, **k: (_ for _ in ()).throw(sqlite3.OperationalError("disk full")))
    blocked = tech.get("/api/lab/samples/LAB-S1/report.pdf")
    assert blocked.status_code == 500 and not blocked.content.startswith(b"%PDF")      # no unrecorded report leaves the system
    assert tech.get("/health").status_code == 200
    # a non-critical event (a login) must not be blocked just because the audit write failed
    assert lab.client().post("/api/auth/login", json={"username": USERS["admin"][0], "password": USERS["admin"][1]}).status_code == 200


# =========================================================================== audit log (R4 check 4)
def test_the_audit_log_records_who_did_what_and_when(lab):
    seed(lab)
    reviewer = lab.login("reviewer")
    reviewer.post("/api/lab/samples/LAB-U1/review", json={"decision": "override", "final_call": "S", "reason": REASON})
    pdf_for(reviewer, "LAB-U1")
    admin = lab.login("admin")
    admin.post("/api/admin/users", json={"username": "newbie_x", "password": "Newbie-Pass-2026!", "role": "technician"})
    lab.client().post("/api/auth/login", json={"username": USERS["technician"][0], "password": "wrong-password-1"})
    lab.login("technician").post("/api/lab/samples/LAB-U1/review", json={"decision": "accept", "reason": REASON})   # 403
    admin.get("/api/admin/audit")                                           # viewing the log is itself recorded
    entries = admin.get("/api/admin/audit?limit=500").json()["entries"]
    seen = {(e["action"], e["outcome"]) for e in entries}
    for expected in [("login", "success"), ("login", "failure"), ("sample_ingest", "ok"), ("review_override", "ok"),
                     ("report_generate", "ok"), ("user_create", "ok"), ("access_denied", "forbidden"), ("audit_view", "ok")]:
        assert expected in seen, expected
    for entry in entries:
        assert entry["username"] and entry["role"] and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d.*", entry["ts"])
    override = next(e for e in entries if e["action"] == "review_override")
    assert override["username"] == USERS["reviewer"][0] and override["detail"]["sample_id"] == "LAB-U1"
    text = json.dumps(entries)
    for private in (REASON, "PLATE-CHECK", "141_ins_c", "G197R", "Rv0678", "Newbie-Pass-2026!", "wrong-password-1"):
        assert private not in text, private


def test_audit_log_can_be_filtered_and_paged_by_an_admin_only(lab):
    seed(lab)
    admin = lab.login("admin")
    only_logins = admin.get("/api/admin/audit?action=login&limit=2").json()
    assert only_logins["total"] >= 2 and len(only_logins["entries"]) == 2 and {e["action"] for e in only_logins["entries"]} == {"login"}
    page2 = admin.get("/api/admin/audit?action=login&limit=2&offset=2").json()["entries"]
    assert not {e["id"] for e in page2} & {e["id"] for e in only_logins["entries"]}
    assert admin.get("/api/admin/audit?action=login;drop").status_code == 422
    assert admin.get("/api/admin/audit?limit=100000").status_code == 422
    for role in ("technician", "reviewer"):
        assert lab.login(role).get("/api/admin/audit").status_code == 403


def test_the_chain_detects_an_edited_a_deleted_and_an_inserted_row(lab):
    seed(lab)
    for role in ("reviewer", "technician"):
        lab.login(role)
    lab.client().post("/api/auth/login", json={"username": "nobody", "password": "wrong-password-1"})
    admin = lab.login("admin")
    first = admin.get("/api/admin/audit/verify").json()
    assert first["ok"] and first["checked"] >= 5 and first["first_bad_id"] is None and len(first["latest_hash"]) == 64

    def change(sql, *args):
        with sqlite3.connect(lab.path) as con:
            con.execute(sql, args)
        return lab.ctx.store.verify_audit()

    with sqlite3.connect(lab.path) as con:
        rows = con.execute("SELECT id, username FROM audit ORDER BY id").fetchall()
    ids = [r[0] for r in rows]
    edited = change("UPDATE audit SET username = 'someone_else' WHERE id = ?", ids[2])
    assert not edited["ok"] and edited["first_bad_id"] == ids[2]
    assert change("UPDATE audit SET username = ? WHERE id = ?", rows[2][1], ids[2])["ok"]                 # put it back
    deleted = change("DELETE FROM audit WHERE id = ?", ids[3])
    assert not deleted["ok"] and deleted["first_bad_id"] == ids[4]
    assert not admin.get("/api/admin/audit/verify").json()["ok"]
    assert audit(lab, action="audit_verify")[0]["outcome"] == "broken"


def test_a_forged_row_fails_even_if_the_forger_recomputes_a_plain_hash(lab):
    import hashlib

    seed(lab)
    assert lab.ctx.store.verify_audit()["ok"]
    with sqlite3.connect(lab.path) as con:
        prev, = con.execute("SELECT hash FROM audit ORDER BY id DESC LIMIT 1").fetchone()
        parts = [prev, "2026-12-19T00:00:00+00:00", "intruder", "admin", "review_override", "ok", ""]
        plain = hashlib.sha256("\x1f".join(parts).encode()).hexdigest()          # what someone without the key can compute
        con.execute("INSERT INTO audit(ts, username, role, action, outcome, detail, prev_hash, hash) VALUES (?, ?, ?, ?, ?, NULL, ?, ?)",
                    (parts[1], "intruder", "admin", "review_override", "ok", prev, plain))
    verdict = lab.ctx.store.verify_audit()
    assert not verdict["ok"] and verdict["first_bad_id"] is not None


def test_audit_rows_cannot_be_edited_through_the_api(lab):
    admin = lab.login("admin")
    for method in ("put", "patch", "delete"):
        assert getattr(admin, method)("/api/admin/audit").status_code == 405
    assert admin.delete("/api/admin/audit/1").status_code in (404, 405)


# =========================================================================== click-through with the HTML forms
def test_whole_workflow_through_the_pages_with_two_roles(lab):
    html = {"accept": "text/html"}
    tech = lab.client()
    login = tech.post("/auth/login", data={"username": USERS["technician"][0], "password": USERS["technician"][1]},
                      follow_redirects=False)
    assert login.status_code == 303 and login.headers["location"] == "/"                # D036: login leads to the working home
    page = tech.get("/lab", headers=html)
    assert page.status_code == 200 and BANNER in page.text and "No samples saved yet" in page.text
    assert "Log out" in page.text and "Audit log" not in page.text                      # a technician sees no admin links

    uploaded = tech.post("/queue", data={"csv": UPLOAD, "filename": "e2e.csv"}, headers=html)
    assert uploaded.status_code == 200 and "Saved to the lab workspace: 3 new" in uploaded.text

    page = tech.get("/lab", headers=html).text
    assert "E2E-U1" in page and "E2E-U2" in page and "E2E-R1" in page and BANNER in page
    assert page.index("E2E-U2") < page.index("E2E-U1") < page.index("E2E-R1")        # ranked unresolved first, then the rest
    sample = tech.get("/lab/samples/E2E-U1", headers=html)
    assert sample.status_code == 200 and "Your role can view this sample but not review it" in sample.text
    assert tech.post("/lab/samples/E2E-U1/review", data={"decision": "accept", "reason": REASON}, headers=html).status_code == 403
    assert tech.get("/admin/audit", headers=html).status_code == 403

    reviewer = lab.client()
    reviewer.post("/auth/login", data={"username": USERS["reviewer"][0], "password": USERS["reviewer"][1]})
    form = reviewer.get("/lab/samples/E2E-U1", headers=html).text
    assert "Review this call" in form and 'name="reason"' in form
    refused = reviewer.post("/lab/samples/E2E-U1/review", data={"decision": "override", "final_call": "", "reason": REASON}, headers=html)
    assert refused.status_code == 422 and "needs the final call" in refused.text
    refused = reviewer.post("/lab/samples/E2E-U1/review", data={"decision": "override", "final_call": "U", "reason": REASON}, headers=html)
    assert refused.status_code == 422 and "differs from the system call" in refused.text
    refused = reviewer.post("/lab/samples/E2E-U1/review", data={"decision": "accept", "reason": "no"}, headers=html)
    assert refused.status_code == 422 and "5 to 500 characters" in refused.text
    done = reviewer.post("/lab/samples/E2E-U1/review", data={"decision": "override", "final_call": "S", "reason": REASON},
                         headers=html, follow_redirects=False)
    assert done.status_code == 303 and done.headers["location"] == "/lab/samples/E2E-U1"
    page = reviewer.get("/lab/samples/E2E-U1", headers=html).text
    assert "overridden by" in page and REASON in page and "Review history" in page
    report = reviewer.get("/api/lab/samples/E2E-U1/report.pdf")
    assert report.status_code == 200 and report.content.startswith(b"%PDF")

    admin = lab.client()
    admin.post("/auth/login", data={"username": USERS["admin"][0], "password": USERS["admin"][1]})
    audit_page = admin.get("/admin/audit", headers=html)
    assert audit_page.status_code == 200 and "The chain is intact" in audit_page.text
    for action in ("review_override", "report_generate", "sample_ingest", "access_denied", "login"):
        assert action in audit_page.text, action
    assert REASON not in audit_page.text and "141_ins_c" not in audit_page.text
    users_page = admin.get("/admin/users", headers=html)
    assert users_page.status_code == 200 and USERS["reviewer"][0] in users_page.text and "$2b$" not in users_page.text
    created = admin.post("/admin/users", data={"username": "newbie_x", "password": "Newbie-Pass-2026!", "role": "technician"}, headers=html)
    assert created.status_code == 200 and "User newbie_x created" in created.text
    assert lab.client().post("/api/auth/login", json={"username": "newbie_x", "password": "Newbie-Pass-2026!"}).status_code == 200
    duplicate = admin.post("/admin/users", data={"username": "newbie_x", "password": "Newbie-Pass-2026!", "role": "technician"}, headers=html)
    assert duplicate.status_code == 409 and "taken" in duplicate.text

    out = tech.post("/auth/logout", headers=html, follow_redirects=False)
    assert out.status_code == 303 and out.headers["location"] == "/login"
    assert tech.get("/lab", headers=html, follow_redirects=False).status_code == 303


def test_a_bad_login_form_shows_a_generic_message_and_the_landing_page_offers_login(lab):
    client = lab.client()
    page = client.get("/", headers={"accept": "text/html"}).text           # D036: signed out, the landing page comes first
    assert 'href="/login"' in page and "Log out" not in page
    bad = client.post("/auth/login", data={"username": USERS["admin"][0], "password": "wrong-password-1"})
    assert bad.status_code == 401 and "Wrong user name or password." in bad.text and BANNER in bad.text
    assert "wrong-password-1" not in bad.text and 'name="username"' in bad.text


def test_uploads_while_signed_in_are_kept_but_anonymous_scoring_is_refused(lab):
    anonymous = lab.client()
    assert anonymous.post("/queue", data={"csv": UPLOAD}, headers={"accept": "text/html"}, follow_redirects=False).status_code == 303
    assert lab.ctx.store.list_samples() == []
    signed_in = lab.login("technician")
    page = signed_in.post("/review", data={"csv": UPLOAD}, headers={"accept": "text/html"}, follow_redirects=False)
    assert page.status_code in (200, 303)
    assert {s["snapshot"]["sample_id"] for s in lab.ctx.store.list_samples()} >= {"E2E-R1", "E2E-U1", "E2E-U2"}


@pytest.mark.parametrize("path", ["/lab", "/lab/samples/LAB-S1"])
def test_lab_pages_are_never_cached_and_carry_the_banner(lab, path):
    seed(lab)
    response = lab.login("technician").get(path, headers={"accept": "text/html"})
    assert response.status_code == 200 and "no-store" in response.headers["cache-control"] and BANNER in response.text


# =========================================================================== the older pages still work once signed in
def test_every_older_upload_page_works_when_signed_in_and_is_closed_when_not(lab):
    """The older tests run with login off. This walks the same pages with login ON."""
    from urllib.parse import parse_qs, urlparse

    tech = lab.login("technician")
    anon = lab.client()

    batch = tech.post("/batch", content=UPLOAD, headers={"content-type": "text/csv"})
    assert batch.status_code == 200 and batch.text.startswith("rank,sample_id") and "E2E-U1" in batch.text
    assert anon.post("/batch", content=UPLOAD, headers={"content-type": "text/csv"}).status_code == 401

    # one sample -> redirect to its result; the batch id travels in the address
    one = tech.post("/review", data={"csv": "sample_id,gene,mutation,frs\nSOLO-1,Rv0678,c-11a,1.0\n"}, headers=HTML, follow_redirects=False)
    assert one.status_code == 303
    result_url = one.headers["location"]
    batch_id = parse_qs(urlparse(result_url).query)["batch"][0]
    assert tech.get(result_url, headers=HTML).status_code == 200
    assert anon.get(result_url, headers=HTML, follow_redirects=False).status_code == 303          # sent to the login form
    assert tech.get(f"/queue?batch={batch_id}", headers=HTML).status_code == 200
    assert tech.get(f"/queue?batch={batch_id}&download=true").text.startswith("rank,sample_id")
    assert anon.get(f"/queue?batch={batch_id}", headers={"accept": "application/json"}).status_code == 401

    # the example timeline: upload, patient page, patient JSON
    example = tech.post("/longitudinal-example", headers=HTML, follow_redirects=False)
    assert example.status_code == 303
    patient_url = example.headers["location"]
    assert tech.get(patient_url, headers=HTML).status_code == 200
    patient_id = urlparse(patient_url).path.rsplit("/", 1)[1]
    query = urlparse(patient_url).query
    assert tech.get(f"/api/patient/{patient_id}?{query}").status_code == 200
    assert anon.get(f"/api/patient/{patient_id}?{query}").status_code == 401
    assert anon.post("/longitudinal-example", headers=HTML, follow_redirects=False).status_code == 303

    # a different signed-in user cannot open someone else's upload
    other = lab.login("reviewer")
    assert other.get(result_url, headers=HTML).status_code == 404
