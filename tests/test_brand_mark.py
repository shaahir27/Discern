"""The Discern mark: one traced SVG, drawn on the web pages and (by a small parser) in the PDF report."""
from __future__ import annotations

import re

from fastapi.testclient import TestClient

from discern.api.app import app
from discern.lab.report_pdf import MARK_SVG, _mark, build_report


def test_the_mark_svg_has_the_eight_traced_parts_and_only_absolute_move_line_curve_commands() -> None:
    svg = MARK_SVG.read_text(encoding="utf-8")
    paths = re.findall(r'<path fill="#[0-9A-Fa-f]{6}" d="([^"]+)"', svg)
    assert len(paths) == 8
    assert {c for d in paths for c in re.findall(r"[A-Za-z]", d)} <= {"M", "L", "C"}


def test_the_header_logo_and_favicon_use_the_standalone_mark() -> None:
    with TestClient(app) as client:
        response = client.get("/")
    brand = re.search(r'<a class="brand"[^>]*>(.*?)</a>', response.text, re.DOTALL)
    assert brand and '<img src="/static/discern-mark.svg?' in brand[1]
    assert '<link rel="icon" href="/static/discern-mark.svg?' in response.text


def test_the_pdf_mark_is_drawn_to_the_requested_height_from_the_same_svg() -> None:
    drawing = _mark(36)
    assert drawing is not None
    assert round(drawing.height) == 36
    assert 30 < drawing.width < 40          # the mark is close to square
    assert len(drawing.contents) == 8


def test_the_report_still_builds_with_the_mark_and_keeps_its_searchable_title() -> None:
    view = {"sample_id": "MARK-1", "assay": "test", "patient_id": None, "scored_at": "t", "created_by": "tech",
            "call_label": "Resistant", "call": "R", "decision": {"status": "pending", "final_label": "Resistant", "final_call": "R"},
            "rule_variants": [], "evidence": [], "variants": [], "prevalence": 0.05, "probability": 0.5, "warnings": [],
            "clinical_reflex": [], "reviews": [], "versions": {}}
    pdf = build_report(view, banner="Research use only.", generated_by="tech", role="technician", generated_at="t", ppv=0.5, npv=0.99)
    assert pdf.startswith(b"%PDF") and b"Discern bedaquiline resistance report" in pdf


def test_a_missing_mark_file_never_blocks_a_report(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr("discern.lab.report_pdf.MARK_SVG", tmp_path / "missing.svg")
    assert _mark(36) is None
