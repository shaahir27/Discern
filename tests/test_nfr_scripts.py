"""The NFR helpers: the 100-sample timing script, the coverage summary, the start scripts, and the evidence they write."""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs" / "evidence" / "nfr"


def load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------- check 1: 100 samples in under a minute
def test_the_timing_script_runs_on_the_real_upload_paths_and_meets_the_mark():
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "perf_batch.py"), "--runs", "1", "--no-write"],
                          capture_output=True, text=True, timeout=300, cwd=ROOT, check=False)
    assert done.returncode == 0, done.stdout[-800:] + done.stderr[-800:]
    assert done.stdout.count("PASS") == 3 and "FAIL" not in done.stdout
    assert "100 samples" in done.stdout and "300 samples" in done.stdout


def test_the_saved_timing_evidence_is_complete_and_under_the_mark():
    report = json.loads((EVIDENCE / "batch100_timing.json").read_text(encoding="utf-8"))
    required = [c for c in report["cases"] if c["required_by_the_document"]]
    assert len(required) == 2 and all(c["samples"] == 100 for c in required)
    assert all(max(c["seconds_per_run"]) < report["pass_mark_seconds"] == 60.0 for c in report["cases"])
    assert report["all_pass"] is True and report["data"].startswith("synthetic")


# ---------------------------------------------------------------- check 2: coverage of at least 60%
def test_the_coverage_summary_adds_up_and_groups_the_phase_2_packages():
    module = load_script("coverage_summary")

    def entry(statements: int, covered: int) -> dict:
        return {"summary": {"num_statements": statements, "covered_lines": covered,
                            "percent_covered": 100.0 * covered / statements}}

    raw = {"meta": {"version": "test"}, "files": {
        "src\\discern\\lab\\auth.py": entry(100, 90), "src/discern/api/app.py": entry(200, 100),
        "src/discern/i18n/__init__.py": entry(50, 50), "src/discern/vcf.py": entry(100, 80),
        "src/discern/prep.py": entry(50, 0)}}
    out = module.summarise(raw)
    assert out["total"] == {"files": 5, "statements": 500, "covered": 320, "percent": 64.0}
    groups = out["phase2_packages"]
    assert groups["lab (R3, R4)"]["percent"] == 90.0 and groups["api (web app and API)"]["percent"] == 50.0
    assert groups["Phase-2 subtotal"] == {"files": 4, "statements": 450, "covered": 320, "percent": 71.1}
    assert out["least_covered_files"][0]["file"] == "src/discern/prep.py"      # lowest first, slashes normalised


def test_the_saved_coverage_evidence_meets_the_mark_over_all_of_the_backend():
    report = json.loads((EVIDENCE / "coverage_summary.json").read_text(encoding="utf-8"))
    assert report["pass_mark_percent"] == 60.0 and report["total"]["meets_pass_mark"] is True
    assert report["total"]["percent"] >= 60.0 and report["total"]["files"] > 40        # all of src/discern, not a hand-picked part
    assert report["phase2_packages"]["Phase-2 subtotal"]["percent"] >= 60.0


# ---------------------------------------------------------------- check 4: one-command setup
def test_both_start_scripts_install_set_up_keys_once_and_start_the_app():
    for name in ("serve.ps1", "serve.sh"):
        text = (ROOT / name).read_text(encoding="utf-8")
        for needed in ("pip install -r requirements.txt", "scripts/init_security.py", "DISCERN_PORT", "discern.api.app:app", "--no-access-log"):
            assert needed in text, (name, needed)
        assert "127.0.0.1" in text and "0.0.0.0" not in text                       # stays on this machine
    assert b"\r" not in (ROOT / "serve.sh").read_bytes()                            # a Linux shell cannot read CRLF


@pytest.mark.skipif(shutil.which("sh") is None, reason="no POSIX shell")
def test_the_posix_start_script_has_valid_syntax():
    done = subprocess.run(["sh", "-n", str(ROOT / "serve.sh")], capture_output=True, text=True, timeout=30, check=False)
    assert done.returncode == 0, done.stderr


def test_the_makefile_has_the_start_timing_and_coverage_targets():
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    for target in ("start:", "perf:", "coverage:"):
        assert f"\n{target}\n" in makefile, target
    assert "--cov-fail-under=60" in makefile and "scripts/perf_batch.py" in makefile and "sh serve.sh" in makefile
    assert "pytest-cov" in (ROOT / "requirements.txt").read_text(encoding="utf-8")
