"""The one-page architecture diagram: the README copy matches its source, every file it names exists, the claims it makes
match the code, and the static SVG and PNG were drawn from the current source."""
from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "src" / "discern"
ASSETS = ROOT / "docs" / "assets"
SOURCE = ASSETS / "architecture.mmd"


def source_text() -> str:
    return SOURCE.read_text(encoding="utf-8").replace("\r\n", "\n")


def readme_block() -> str:
    readme = (ROOT / "README.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    section = readme.split("### The whole system on one page", 1)[1].split("### Inside the scoring engine", 1)[0]
    match = re.search(r"```mermaid\n(.*?)\n```", section, re.DOTALL)
    assert match, "the one-page section has no mermaid block"
    return match.group(1)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------- the README shows the source, not a copy that drifted
def test_readme_diagram_is_identical_to_the_source_file():
    assert readme_block() == source_text().rstrip("\n")


def test_the_scoring_engine_diagram_is_kept_under_its_own_heading():
    readme = read(ROOT / "README.md")
    assert readme.index("### The whole system on one page") < readme.index("### Inside the scoring engine")
    assert readme.count("```mermaid") == 2


# ---------------------------------------------------------------- every file the diagram names is real
def test_every_python_file_named_in_the_diagram_exists():
    named = set(re.findall(r"\b((?:[a-z_]+/)?[a-z_0-9]+\.py)\b", source_text()))
    assert len(named) >= 20, "the diagram should name its files"
    missing = sorted(name for name in named if not (PKG / name).is_file())
    assert missing == []


def test_folders_and_config_named_in_the_diagram_exist():
    text = source_text()
    for token, path in [("ui/templates", PKG / "ui" / "templates"), ("i18n/", PKG / "i18n"),
                        ("models/", ROOT / "models"), ("results/", ROOT / "results"),
                        ("config.yaml", ROOT / "config.yaml"), (".env key file", ROOT / ".gitignore")]:
        assert token in text, token
        assert path.exists(), path
    assert re.search(r"^\.env$", read(ROOT / ".gitignore"), re.MULTILINE), ".env must be git-ignored, as the diagram says"


# ---------------------------------------------------------------- the claims in the boxes match the code
def test_security_claims_match_the_code():
    text, auth, limiter = source_text(), read(PKG / "lab" / "auth.py"), read(PKG / "lab" / "ratelimit.py")
    assert "429" in text and "status_code=429" in auth and '"Retry-After"' in auth
    assert "401" in text and "HTTPException(401" in auth
    assert text.count("403") >= 2 and "HTTPException(403, \"Your role" in auth and "Cross-site request refused" in auth
    assert '"access_denied"' in auth and '"csrf_blocked"' in auth, "the diagram says refusals are audited"
    assert 'LOGIN' in limiter and 'HEAVY' in limiter and '"api"' in limiter, "three limit kinds"
    for schema in ("lab/schemas.py", "api/schemas.py"):
        body = read(PKG / schema)
        assert 'extra="forbid"' in body and "hide_input_in_errors=True" in body, schema


def test_roles_and_open_pages_match_the_code():
    auth, app = read(PKG / "lab" / "auth.py"), read(PKG / "api" / "app.py")
    assert 'ROLES = ("technician", "reviewer", "admin")' in auth
    assert "technician, reviewer or admin" in source_text()
    opened = re.search(r"OPEN_PATHS = frozenset\(\{(.*?)\}\)", app, re.DOTALL).group(1)
    assert {"/", "/login", "/health"} <= set(re.findall(r'"([^"]+)"', opened))
    assert "language/" in app, "the language switch is open without sign-in"
    routes = read(PKG / "lab" / "routes.py")
    assert "user: User | None = REVIEWER" in routes, "review needs the reviewer role"
    assert re.search(r"def api_report\(.*?user: User \| None = TECH", routes, re.DOTALL), "any signed-in role may make the PDF"


def test_storage_claims_match_the_code():
    crypto, store, settings = read(PKG / "lab" / "crypto.py"), read(PKG / "lab" / "store.py"), read(PKG / "lab" / "settings.py")
    assert "AES-256-GCM" in source_text() and "AESGCM" in crypto
    assert "def blind_index" in crypto and "def chain_mac" in crypto
    assert "hmac.new" in crypto
    assert "seal_json(snapshot" in store and 'seal_json(review' in store and 'seal_json(detail, "audit")' in store
    assert "revoked_tokens" in store and "password_hash" in store
    assert "SecurityConfigError" in settings and "bcrypt" in read(PKG / "lab" / "passwords.py")
    assert "reportlab" in read(PKG / "lab" / "report_pdf.py")


def test_ways_in_and_languages_match_the_code():
    text, cli = source_text(), read(PKG / "cli.py")
    for command in ("replay", "batch", "eval", "verify"):
        assert command in text and f'add_parser("{command}"' in cli, command
    assert "Telugu" in text and "Hindi" in text
    for code in ("en", "te", "hi"):
        assert (PKG / "i18n" / f"{code}.json").is_file()
    assert 'data-steps="5"' in read(PKG / "ui" / "templates" / "tour.html") and "5-step" in text
    assist = read(PKG / "ui" / "static" / "assist.js")
    assert "speechSynthesis" in assist and "AudioContext" in assist, "buzzer and voice"


# ---------------------------------------------------------------- the static copies were drawn from this source
def test_static_svg_is_valid_xml_and_was_drawn_from_the_current_source():
    svg_path = ASSETS / "architecture.svg"
    svg = read(svg_path)
    digest = hashlib.sha256(source_text().encode("utf-8")).hexdigest()
    assert f"source-sha256: {digest}" in svg, "architecture.svg is stale: re-render it from architecture.mmd"
    root = ET.fromstring(svg.split("?>", 1)[1])
    assert root.tag.endswith("svg") and root.get("viewBox")
    assert "<script" not in svg.lower() and "http://" not in re.sub(r'xmlns(:\w+)?="[^"]*"', "", svg)


def test_static_png_is_a_real_png():
    data = (ASSETS / "architecture.png").read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 50_000
    width, height = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    assert width >= 3000 and height >= 2500, "rendered at twice the page size so it stays readable when printed"
