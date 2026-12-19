"""Telugu and Hindi support (R5, D035): the catalogues, the language switch, the guide and the sound-alert logic.

The page checks look for English left on a translated page. Gene and variant names, file formats, product names and
sample IDs stay in Latin letters on purpose; they are listed in KEEP. Anything a user typed is passed in as `typed`."""
from __future__ import annotations

import csv
import io
import json
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import ClassVar

import pytest
from fastapi.testclient import TestClient
from lab_support import USERS

from discern.api.app import app
from discern.i18n import (
    COOKIE,
    LANGS,
    PLACEHOLDER,
    catalog,
    local_path,
    script_texts,
    translator,
)
from discern.research import BANNER

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "src/discern/ui/templates"
TELUGU, DEVANAGARI = re.compile(r"[\u0C00-\u0C7F]"), re.compile(r"[\u0900-\u097F]")
SCRIPT_OF = {"te": TELUGU, "hi": DEVANAGARI}
KEEP = {
    "Discern", "CSV", "TSV", "JSON", "VCF", "GZ", "TB", "Profiler", "MiB", "UTC", "ID", "IDs", "PDF", "BDQ", "PPV", "NPV",
    "MLLS", "FRS", "DST", "MGIT", "MIC", "CI", "WGS", "CDS", "NICD", "CRyPTIC", "atpE", "pepQ", "ICMR", "NIRT", "MinION",
    "Deeplex", "Myc", "XL", "AmPORE", "POST", "LoF", "DNA", "JavaScript", "login", "review", "override", "frs", "sample",
    "CSRF", "MB", "QC", "aa", "UI", "OK", "HTTP", "API", "SNP", "mmpL", "mmpS", "tNGS", "ONT", "wf", "amr", "GenoScreen",
}
REASON = "Reviewed against the gel image"
UPLOAD = ("sample_id,gene,mutation,frs\nT-R1,Rv0678,141_ins_c,1.0\nT-U1,pepQ,G197R,1.0\nT-U2,Rv0678,c-11a,1.0\n"
          "T-S1,mmpL5,I948V,1.0\n")
HTML = {"Accept": "text/html"}


# ------------------------------------------------------------------ catalogues
def test_all_three_catalogues_have_the_same_keys_and_no_empty_text() -> None:
    en = catalog("en")
    for lang in ("te", "hi"):
        other = catalog(lang)
        assert set(other) == set(en), (lang, sorted(set(en) ^ set(other))[:10])
        assert not [k for k, v in other.items() if not v.strip()]
    assert len(en) > 300


def test_placeholders_are_the_same_in_every_language() -> None:
    en = catalog("en")
    for lang in ("te", "hi"):
        bad = [k for k, v in catalog(lang).items() if sorted(PLACEHOLDER.findall(v)) != sorted(PLACEHOLDER.findall(en[k]))]
        assert not bad, (lang, bad[:10])


def test_translated_text_uses_the_right_script() -> None:
    en = catalog("en")
    for lang, script in SCRIPT_OF.items():
        bad = []
        for key, text in catalog(lang).items():
            if key.startswith("x:") and not script.search(text):
                bad.append(key)
            elif not script.search(text):
                letters = re.sub(r"\{\w+\}", "", text)
                if re.search(r"[A-Za-z]{3,}", letters) and not all(w in KEEP or not w.isalpha() for w in re.findall(r"[A-Za-z]+", letters)):
                    bad.append(key)
        assert not bad, (lang, bad[:10])
    assert en["banner"] == BANNER                       # the notice on every page is the research-use banner, word for word


def test_every_text_key_used_by_a_template_exists() -> None:
    en = catalog("en")
    used: set[str] = set()
    for path in TEMPLATES.glob("*.html"):
        used |= set(re.findall(r"""\bt(?:\.opt|\.x)?\(\s*'([A-Za-z0-9_.:]+)'""", path.read_text(encoding="utf-8")))
    missing = sorted(k for k in used if not k.endswith(".") and k not in en)
    assert not missing, missing


def test_script_texts_exist_for_every_message_the_scripts_use() -> None:
    needed: set[str] = set()
    for name in ("app.js", "assist.js"):
        needed |= set(re.findall(r'\bT\("([a-z_A-Z]+)"', (ROOT / "src/discern/ui/static" / name).read_text(encoding="utf-8")))
    have = set(script_texts("en"))
    assert not {k for k in needed if k not in have and k not in {"issue_", "voice_"}}, needed - have
    assert {"issue_format", "issue_missing", "issue_duplicate", "voice_R", "voice_U", "voice_S"} <= have


def test_the_translator_falls_back_to_english_and_escapes_values() -> None:
    t = translator("te")
    assert t("nav.home") != translator("en")("nav.home")
    assert t("no.such.key") == "no.such.key"
    assert t.opt("no.such.key", "fallback") == "fallback"
    assert "<b>" not in t("users.created", name="<b>x</b>")
    assert t.x("not a known message") == "not a known message"


# ------------------------------------------------------------------ language switch
def test_choosing_a_language_sets_a_preference_cookie_and_returns_to_the_page() -> None:
    with TestClient(app) as client:
        response = client.get("/language/te", params={"next": "/queue?scope=unresolved"}, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"] == "/queue?scope=unresolved"
        cookie = response.headers["set-cookie"]
        assert f"{COOKIE}=te" in cookie and "HttpOnly" in cookie and "SameSite=lax" in cookie
        page = client.get("/", headers=HTML).text
        assert '<html lang="te">' in page and "తెలుగు" in page and catalog("te")["banner"] in page


@pytest.mark.parametrize("target", ["//evil.example/x", "https://evil.example/", "/\\evil.example", "javascript:alert(1)", ""])
def test_the_language_link_cannot_send_people_to_another_site(target: str) -> None:
    with TestClient(app) as client:
        response = client.get("/language/hi", params={"next": target}, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"] == "/"
    assert local_path(target) == "/"


@pytest.mark.parametrize("code", ["xx", "english", "TE", "te/../x", "%00"])
def test_an_unknown_language_is_refused(code: str) -> None:
    with TestClient(app) as client:
        assert client.get(f"/language/{code}", follow_redirects=False).status_code in (404, 422)


def test_a_broken_cookie_falls_back_to_english() -> None:
    with TestClient(app) as client:
        client.cookies.set(COOKIE, "klingon")
        page = client.get("/", headers=HTML).text
        assert '<html lang="en">' in page and BANNER in page


def test_every_language_shows_the_banner_on_every_kind_of_page() -> None:
    for lang in LANGS:
        with TestClient(app) as client:
            client.cookies.set(COOKIE, lang)
            banner = catalog(lang)["banner"]
            for path in ("/", "/queue", "/about", "/performance", "/validation", "/model-card", "/login", "/no-such-page"):
                page = client.get(path, headers=HTML)
                assert banner in page.text or "&#" in page.text and banner[:20] in page.text, (lang, path, page.status_code)


# ------------------------------------------------------------------ first-run guide and sound controls
def test_the_guide_has_at_most_five_steps_and_can_be_replayed_from_every_page() -> None:
    with TestClient(app) as client:
        for lang in LANGS:
            client.cookies.set(COOKIE, lang)
            for path in ("/", "/queue", "/about", "/performance", "/login"):
                page = client.get(path, headers=HTML).text
                assert page.count("data-tour-step=") <= 5 and page.count("data-tour-step=") == 5, (lang, path)
                assert 'data-steps="5"' in page and "data-tour-open" in page and "data-sound-toggle" in page, (lang, path)
    home = TestClient(app).get("/", headers=HTML).text
    assert "data-tour-auto" in home                       # opens by itself once, on the first page only
    assert "data-tour-auto" not in TestClient(app).get("/queue", headers=HTML).text


def test_a_result_offers_a_sound_cue_and_names_its_call_with_an_icon() -> None:
    with TestClient(app) as client:
        for call, csv in {"R": "sample_id,gene,mutation,frs\nA1,Rv0678,141_ins_c,1.0\n",
                          "U": "sample_id,gene,mutation,frs\nA2,pepQ,G197R,1.0\n"}.items():
            page = client.post("/review", data={"csv": csv}, headers=HTML, follow_redirects=True).text
            assert f'data-alert-call="{call}"' in page and "data-play-alert" in page and "data-alert-status" in page
            assert "status-icon" in page or "call-icon" in page


# ------------------------------------------------------------------ no English left on translated pages
class Visible(HTMLParser):
    """Visible words and label attributes, leaving out code, diagrams, scripts and anything marked lang="en"."""

    SKIP: ClassVar[set[str]] = {"script", "style", "svg", "code", "pre", "textarea", "head"}
    VOID: ClassVar[set[str]] = {"meta", "link", "input", "br", "img", "hr", "source", "path", "rect", "line", "circle", "stop", "col", "wbr"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.stack: list[tuple[str, bool]] = []
        self.quiet = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        attrs = dict(attrs)
        if tag == "title":
            self.stack.append((tag, False))
            return
        english = (attrs.get("lang") or "").lower().startswith("en") and tag != "html"
        quiet = tag in self.SKIP or english
        if not self.quiet:
            for name in ("aria-label", "placeholder", "title", "alt"):
                if attrs.get(name) and not quiet:
                    self.out.append(attrs[name])
        if tag not in self.VOID:
            self.stack.append((tag, quiet))
            self.quiet += quiet

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        while self.stack:
            name, quiet = self.stack.pop()
            self.quiet -= quiet
            if name == tag:
                break

    def handle_data(self, data: str) -> None:
        if not self.quiet and data.strip():
            self.out.append(data)


def leftovers(html: str, typed: tuple[str, ...] = ()) -> list[str]:
    parser = Visible()
    parser.feed(html)
    text = " ".join(parser.out)
    for item in typed:
        text = text.replace(item, " ")
    words = [w for w in text.split() if not re.search(r"[0-9_@./:=\\]", w)]       # IDs, variants, numbers, paths
    found = []
    for word in words:
        for token in re.findall(r"[A-Za-z]{2,}", word):
            if token not in KEEP:
                found.append(token)
    return sorted(set(found))


def replay_ids() -> list[str]:
    ids = [line.split(",")[0] for line in (ROOT / "demo/held_out_samples.csv").read_text(encoding="utf-8").splitlines()[1:]]
    return list(dict.fromkeys(ids))[:6]


@pytest.mark.parametrize("lang", ["te", "hi"])
def test_main_pages_have_no_english_left(lang: str) -> None:
    with TestClient(app) as client:
        client.cookies.set(COOKIE, lang)
        pages = {"home": client.get("/", headers=HTML), "queue": client.get("/queue", headers=HTML),
                 "unresolved": client.get("/queue", params={"scope": "unresolved"}, headers=HTML),
                 "login": client.get("/login", headers=HTML), "not found": client.get("/result", params={"sample_id": "nope"}, headers=HTML)}
        for sid in replay_ids():
            pages[f"replay {sid[:18]}"] = client.get("/result", params={"sample_id": sid}, headers=HTML)
        for name, csv in {"R": "sample_id,gene,mutation,frs\nA1,Rv0678,141_ins_c,1.0\n", "U": "sample_id,gene,mutation,frs\nA2,pepQ,G197R,1.0\n",
                          "S": "sample_id,gene,mutation,frs\nA3,mmpL5,I948V,1.0\n", "M": "sample_id,gene,mutation,frs\nA4,Rv0678,141_ins_c,0.4\n"}.items():
            pages[f"upload {name}"] = client.post("/review", data={"csv": csv}, headers=HTML, follow_redirects=True)
        pages["batch"] = client.post("/queue", data={"csv": UPLOAD}, headers=HTML)
        pages["bad upload"] = client.post("/review", data={"csv": "sample_id,gene\nx,y\n"}, headers=HTML, follow_redirects=True)
        report = {name: leftovers(page.text) for name, page in pages.items()}
        assert not {k: v for k, v in report.items() if v}, report


@pytest.mark.parametrize("lang", ["te", "hi"])
def test_lab_pages_have_no_english_left(lab, lang: str) -> None:
    tech, reviewer, admin = lab.login("technician"), lab.login("reviewer"), lab.login("admin")
    tech.post("/queue", data={"csv": UPLOAD, "filename": "t.csv"}, headers=HTML)
    reviewer.post("/lab/samples/T-U1/review", data={"decision": "override", "final_call": "S", "reason": REASON}, headers=HTML)
    typed = (REASON, USERS["technician"][0], USERS["reviewer"][0], USERS["admin"][0])
    pages = {}
    for who, client in (("tech", tech), ("reviewer", reviewer), ("admin", admin)):
        client.cookies.set(COOKIE, lang)
        pages[f"{who} /lab"] = client.get("/lab", headers=HTML)
        pages[f"{who} sample"] = client.get("/lab/samples/T-U1", headers=HTML)
        pages[f"{who} sample R"] = client.get("/lab/samples/T-R1", headers=HTML)
    pages["admin users"] = admin.get("/admin/users", headers=HTML)
    pages["admin audit"] = admin.get("/admin/audit", headers=HTML)
    pages["tech audit refused"] = tech.get("/admin/audit", headers=HTML)
    created = admin.post("/admin/users", data={"username": "newbie_x", "password": "A-Long-Pass-2026!", "role": "technician"}, headers=HTML)
    pages["user created"] = created
    pages["user taken"] = admin.post("/admin/users", data={"username": "newbie_x", "password": "A-Long-Pass-2026!", "role": "technician"}, headers=HTML)
    anonymous = lab.client()
    anonymous.cookies.set(COOKIE, lang)
    pages["login failed"] = anonymous.post("/auth/login", data={"username": "x", "password": "y"}, headers=HTML)
    pages["landing"] = anonymous.get("/", headers=HTML)
    pages["login form"] = anonymous.get("/login", headers=HTML)
    report = {name: leftovers(page.text, typed + ("newbie_x",)) for name, page in pages.items()}
    assert not {k: v for k, v in report.items() if v}, report
    assert catalog(lang)["audit.tamper"] in pages["admin audit"].text


def test_study_pages_say_that_their_body_is_english_only() -> None:
    with TestClient(app) as client:
        client.cookies.set(COOKIE, "te")
        for path in ("/about", "/performance", "/validation", "/model-card", "/priority", "/panels"):
            page = client.get(path, headers=HTML).text
            assert catalog("te")["base.english_body"] in page and 'class="page" lang="en"' in page, path
        home = client.get("/", headers=HTML).text
        assert catalog("te")["base.english_body"] not in home and 'class="page" lang="en"' not in home


def test_english_pages_still_read_as_before() -> None:
    with TestClient(app) as client:
        page = client.get("/", headers=HTML).text
        for text in ("Check a sample", "Upload a lab variant file", "Choose file", "Sequencing method", "Download a sample CSV"):
            assert text in page


# ------------------------------------------------------------------ alert and guide logic (Node)
@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_alert_and_guide_logic_in_node() -> None:
    done = subprocess.run(["node", "--test", str(ROOT / "tests/js/alerts-core.test.js")], capture_output=True, text=True, timeout=120, check=False)
    assert done.returncode == 0, done.stdout[-1500:] + done.stderr[-500:]


def test_the_translation_export_lists_every_key() -> None:
    export = ROOT / "scripts/export_translations.py"
    assert export.is_file()
    done = subprocess.run([sys.executable, str(export), "--stdout"], capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
    assert done.returncode == 0, done.stderr[-500:]
    rows = list(csv.reader(io.StringIO(done.stdout)))
    keys = json.loads((ROOT / "src/discern/i18n/en.json").read_text(encoding="utf-8"))
    assert rows[0][:4] == ["key", "english", "telugu", "hindi"] and {r[0] for r in rows[1:]} == set(keys)
    assert any(r[4] == "yes" for r in rows[1:])
