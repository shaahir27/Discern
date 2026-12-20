"""Time the real upload paths on 100 samples (NFR check 1; R1 check 4). Offline, CPU only, no network.

    python scripts/perf_batch.py                # prints a table and writes docs/evidence/nfr/batch100_timing.json
    python scripts/perf_batch.py --runs 5       # more repeats (default 3)
    python scripts/perf_batch.py --no-write     # print only

Three runs are timed on SYNTHETIC files (no real patient data):
  1. a multi-sample VCF of 100 samples uploaded to the review queue (the page a technician uses);
  2. the first 100 samples of the synthetic cohort CSV posted to /batch (the API a program uses);
  3. the whole cohort CSV (300 samples, three times the requirement), shown only as headroom.
The app runs in this process (login and rate limits off, because this measures scoring, not the security layer), with
the same model, catalogue and annotation code as the live server. The pass mark is the requirement's: 100 samples in under
60 seconds. The script exits with status 1 if a 100-sample run misses it (the 300-sample line is reported, not required). Every figure in the JSON file comes from this run.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import platform
import statistics
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
PASS_MARK_SECONDS = 60.0
EXPECTED_SAMPLES = 100
VCF = ROOT / "demo" / "synthetic_100_samples.vcf"
CSV = ROOT / "demo" / "synthetic_cohort.csv"
EVIDENCE = ROOT / "docs" / "evidence" / "nfr" / "batch100_timing.json"

# This measures scoring speed, so the sign-in and rate-limit layers are off (they are tested elsewhere).
os.environ["DISCERN_REQUIRE_LOGIN"] = "0"
os.environ["DISCERN_RATE_LIMIT"] = "0"
sys.path.insert(0, str(ROOT / "src"))


def csv_sample_ids(payload: bytes) -> list[str]:
    """Distinct sample ids in file order."""
    return list(dict.fromkeys(row["sample_id"] for row in csv.DictReader(io.StringIO(payload.decode("utf-8")))))


def first_samples(payload: bytes, n: int) -> bytes:
    """The header and every row of the first n samples."""
    keep = set(csv_sample_ids(payload)[:n])
    rows = list(csv.DictReader(io.StringIO(payload.decode("utf-8"))))
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(r for r in rows if r["sample_id"] in keep)
    return out.getvalue().encode("utf-8")


def timed(call, runs: int) -> list[float]:
    seconds = []
    for _ in range(runs):
        started = time.perf_counter()
        call()
        seconds.append(time.perf_counter() - started)
    return seconds


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--runs", type=int, default=3, help="repeats per path (default 3)")
    parser.add_argument("--no-write", action="store_true", help="print only; do not write the evidence file")
    args = parser.parse_args()
    for needed in (VCF, CSV):
        if not needed.is_file():
            print(f"Missing {needed.relative_to(ROOT)}. Make it with scripts/make_synthetic_vcf.py or scripts/make_synthetic_cohort.py.")
            return 2

    from fastapi.testclient import TestClient

    from discern.api.app import app
    from discern.vcf import parse_vcf

    vcf_bytes, cohort_bytes = VCF.read_bytes(), CSV.read_bytes()
    n_vcf, n_cohort = len(parse_vcf(vcf_bytes)["sample_ids"]), len(csv_sample_ids(cohort_bytes))
    if n_vcf != EXPECTED_SAMPLES or n_cohort < EXPECTED_SAMPLES:
        print(f"Expected {EXPECTED_SAMPLES} samples in the VCF and at least that many in the CSV, found {n_vcf} and {n_cohort}.")
        return 2
    csv_100 = first_samples(cohort_bytes, EXPECTED_SAMPLES)

    started = time.perf_counter()
    with TestClient(app) as client:                      # start-up loads the model, catalogue and evidence once
        startup = time.perf_counter() - started

        def upload_vcf() -> None:
            body = urlencode({"csv": vcf_bytes.decode("utf-8"), "assay": "wgs", "filename": VCF.name})
            reply = client.post("/queue", content=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
            assert reply.status_code == 200 and "VCF reading summary" in reply.text, reply.status_code

        def post_csv(payload: bytes, n: int):
            def call() -> None:
                reply = client.post("/batch", content=payload, headers={"Content-Type": "text/csv"})
                assert reply.status_code == 200, reply.status_code
                assert len(list(csv.DictReader(io.StringIO(reply.text)))) == n
            return call

        cases = []
        for name, path, n, call, required in (
                ("VCF upload to the review queue", VCF, EXPECTED_SAMPLES, upload_vcf, True),
                ("CSV batch through /batch", CSV, EXPECTED_SAMPLES, post_csv(csv_100, EXPECTED_SAMPLES), True),
                ("CSV batch, whole cohort (headroom)", CSV, n_cohort, post_csv(cohort_bytes, n_cohort), False)):
            runs = timed(call, args.runs)
            cases.append({"path": name, "file": str(path.relative_to(ROOT)).replace("\\", "/"), "samples": n,
                          "required_by_the_document": required, "seconds_per_run": [round(s, 3) for s in runs],
                          "median_seconds": round(statistics.median(runs), 3), "slowest_seconds": round(max(runs), 3),
                          "passes": max(runs) < PASS_MARK_SECONDS})

    report = {
        "what": "Time to score a batch of 100 samples through the real upload paths (NFR check 1, R1 check 4)",
        "pass_mark_seconds": PASS_MARK_SECONDS, "runs_per_path": args.runs, "startup_seconds": round(startup, 3),
        "cases": cases, "all_pass": all(c["passes"] for c in cases if c["required_by_the_document"]),
        "data": "synthetic, no real patient data", "login_and_rate_limits": "off (this measures scoring)",
        "machine": {"python": platform.python_version(), "system": f"{platform.system()} {platform.release()}",
                    "processor": platform.processor() or platform.machine(), "logical_cpus": os.cpu_count(), "gpu_used": False},
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    print(f"Start-up (model, catalogue and evidence load): {startup:.2f} s")
    for c in cases:
        print(f"{c['path']:<38} {c['samples']:>3} samples  median {c['median_seconds']:>6.2f} s   slowest {c['slowest_seconds']:>6.2f} s   "
              f"{'PASS' if c['passes'] else 'FAIL'} (mark: under {PASS_MARK_SECONDS:.0f} s)")
    if not args.no_write:
        EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
        EVIDENCE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {EVIDENCE.relative_to(ROOT)}")
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
