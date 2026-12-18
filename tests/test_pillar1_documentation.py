"""The Pillar 1 model-card section reads the registered reports and nothing else."""
import re
from pathlib import Path

import pytest

from discern.documentation import model_card, pillar1_findings
from discern.research import REPORTS, Reports

ROOT = Path(".")
KEYS = [k for k in REPORTS if k.startswith("p1_")]
needs_reports = pytest.mark.skipif(
    not (ROOT / "results/index.json").exists()
    or any(REPORTS[k] not in Reports(ROOT).paths for k in KEYS), reason="Pillar 1 reports are not registered")


@needs_reports
def test_each_finding_is_a_sentence_group_with_numbers_from_reports():
    findings = pillar1_findings(Reports(ROOT))
    assert len(findings) == 6
    assert all(re.search(r"\d", line) for line in findings)


@needs_reports
def test_the_card_section_is_present_and_promises_no_clinical_use():
    headings = {heading: text for heading, text in model_card(Reports(ROOT))}
    assert headings["Pillar 1 findings"]
    joined = " ".join(headings["Pillar 1 findings"]).lower()
    for forbidden in ("diagnos", "validated in hospitals", "works on indian", "recommend treatment", "saves money"):
        assert forbidden not in joined


@needs_reports
def test_the_numbers_in_the_card_match_the_saved_reports():
    reports = Reports(ROOT)
    findings = " ".join(pillar1_findings(reports))
    coverage = reports.observed("p1_coverage")
    assert f"{coverage['coverage_primary_tau']:.0%} of {coverage['qualifying_cells']} cells" in findings
    demotion = reports.observed("p1_demotion")
    assert f"{demotion['pepQ_missense_heldout_resistant_patients']} of {demotion['pepQ_missense_heldout_patients']}" in findings


def test_missing_reports_give_no_section(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "results/index.json").write_text('{"approaches": {}}', encoding="utf-8")
    assert pillar1_findings(Reports(tmp_path)) == []
