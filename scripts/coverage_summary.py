"""Turn the coverage run into a small evidence file (NFR check 2).

    make coverage          # runs the whole test suite with coverage, then calls this script

It reads coverage.json (written by pytest-cov), checks the total against the pass mark, and writes
docs/evidence/nfr/coverage_summary.json: the total over ALL of src/discern, the Phase-2 packages beside it, and the
least-covered files. Every figure comes from the run; nothing is typed in. Exit status 1 if the total is under the mark.
"""
from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "coverage.json"
OUT = ROOT / "docs" / "evidence" / "nfr" / "coverage_summary.json"
PASS_MARK_PERCENT = 60.0
# The code added in Phase 2: the lab workspace and security layer (R3, R4), the web app, the languages (R5), VCF upload (R1).
PHASE2 = {"lab (R3, R4)": ("discern/lab/",), "api (web app and API)": ("discern/api/",),
          "i18n (R5)": ("discern/i18n/",), "vcf (R1)": ("discern/vcf.py",)}


def percent(covered: int, statements: int) -> float:
    return round(100.0 * covered / statements, 1) if statements else 100.0


def add(files: dict[str, dict]) -> dict:
    statements = sum(f["summary"]["num_statements"] for f in files.values())
    covered = sum(f["summary"]["covered_lines"] for f in files.values())
    return {"files": len(files), "statements": statements, "covered": covered, "percent": percent(covered, statements)}


def summarise(raw: dict) -> dict:
    files = {name.replace("\\", "/"): data for name, data in raw["files"].items()}
    groups = {label: {n: f for n, f in files.items() if any(prefix in n for prefix in prefixes)} for label, prefixes in PHASE2.items()}
    phase2_files = {n: f for group in groups.values() for n, f in group.items()}
    lowest = sorted(files.items(), key=lambda kv: kv[1]["summary"]["percent_covered"])[:8]
    return {
        "what": "Statement coverage of the test suite over all of src/discern (NFR check 2)",
        "pass_mark_percent": PASS_MARK_PERCENT,
        "total": add(files),
        "phase2_packages": {**{label: add(group) for label, group in groups.items()}, "Phase-2 subtotal": add(phase2_files)},
        "least_covered_files": [{"file": n, "percent": round(f["summary"]["percent_covered"], 1),
                                 "statements": f["summary"]["num_statements"]} for n, f in lowest],
        "coverage_tool": raw.get("meta", {}).get("version"), "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
    }


def main() -> int:
    if not RAW.is_file():
        print("coverage.json not found. Run `make coverage` (it runs the tests with coverage first).")
        return 2
    report = summarise(json.loads(RAW.read_text(encoding="utf-8")))
    report["total"]["meets_pass_mark"] = report["total"]["percent"] >= PASS_MARK_PERCENT
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    total = report["total"]
    print(f"Total coverage of src/discern: {total['percent']}% ({total['covered']} of {total['statements']} statements); "
          f"pass mark {PASS_MARK_PERCENT:.0f}%: {'MET' if total['meets_pass_mark'] else 'NOT MET'}")
    for label, group in report["phase2_packages"].items():
        print(f"  {label:<24} {group['percent']:>5}%  ({group['covered']} of {group['statements']})")
    print(f"Wrote {OUT.relative_to(ROOT)}")
    return 0 if total["meets_pass_mark"] else 1


if __name__ == "__main__":
    sys.exit(main())
