"""R2: WHO agreement (E33), calibration (E34), the validation page and novel-variant review."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from discern.api.app import app
from discern.research import BANNER
from discern.validation import reliability_svg

ROOT = Path(__file__).resolve().parents[1]
E33 = ROOT / "results/approaches/who_agreement/e33_who_agreement"
E34 = ROOT / "results/approaches/calibration/e34_calibration"
FORBIDDEN = ["validated in hospital", "works on indian", "diagnoses", "recommends treatment", "saves money",
             "predicts new variants", "more accurate than"]


def test_e33_headline_matches_its_table_and_pass_marks_are_not_bent():
    rec = json.loads((E33 / "results.json").read_text(encoding="utf-8"))["observed"]
    table = pd.read_csv(E33 / "agreement.csv")
    assert rec["pass_mark"] == 0.90 and rec["who_cut_primary"] == 0.75
    for tag, name in (("A", "A final call"), ("B", "B risk model")):
        row = table[(table.cut == 0.75) & (table.group == "S1 pooled") & (table.output == name)].iloc[0]
        assert rec[f"s1_{tag}_sens_vs_who"] == pytest.approx(row.sens)
        assert rec[f"s1_{tag}_spec_vs_who"] == pytest.approx(row.spec)
        assert rec[f"s1_{tag}_both_at_least_0.90"] == bool(row.sens >= 0.90 and row.spec >= 0.90)
        assert row.sens_lo <= row.sens <= row.sens_hi and row.spec_lo <= row.spec <= row.spec_hi
    # a Discern U is a disagreement: firm-only agreement can never be lower than the strict figure
    assert (table.sens_firm_only.fillna(1) >= table.sens - 1e-12).all()


@pytest.mark.skipif(not (ROOT / "data/processed/mutations.parquet").exists(), reason="processed data not present")
def test_e33_is_reproduced_independently_from_raw_data():
    import piezo
    import yaml

    from discern.catalogue import who_as_is

    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    raw, proc = ROOT / cfg["paths"]["raw"], ROOT / cfg["paths"]["processed"]
    rc = piezo.ResistanceCatalogue(str(raw / "catalogues/WHOv2/NC_000962.3_WHO-UCN-TB-2023.5_v2.0_GARC1_RFUS.csv"))
    s = pd.read_parquet(proc / "samples.parquet")
    m = pd.read_parquet(proc / "mutations.parquet")
    oof = pd.read_parquet(ROOT / "results/oof_predictions.parquet").reset_index(drop=True)
    s = s.set_index("UNIQUEID").loc[oof.UNIQUEID].reset_index()
    who, _ = who_as_is(rc, s, m, 0.75)
    cat = oof.cat_call.to_numpy()
    n_r, n_s = (who == "R").sum(), (who == "S").sum()
    row = pd.read_csv(E33 / "agreement.csv").query("cut == 0.75 and group == 'S1 pooled' and output == 'A final call'").iloc[0]
    assert (n_r, n_s) == (row.n_who_R, row.n_who_S)
    assert ((cat == "R") & (who == "R")).sum() / n_r == pytest.approx(row.sens)
    assert ((cat == "S") & (who == "S")).sum() / n_s == pytest.approx(row.spec)


def test_e34_calibration_table_accounts_for_every_isolate():
    table = pd.read_csv(E34 / "reliability.csv")
    rec = json.loads((E34 / "results.json").read_text(encoding="utf-8"))["observed"]
    assert table[table.group == "Pooled"].n.sum() == rec["n_isolates"]
    assert table[table.group == "Pooled"].n_resistant.sum() == round(rec["pooled_observed_rate"] * rec["n_isolates"])
    assert rec["pooled_ece"] < 0.03 and rec["pooled_ece_below_0.03"] is True
    assert (E34 / "reliability.png").stat().st_size > 10_000


def test_reliability_svg_is_self_contained_and_accessible():
    table = pd.read_csv(E34 / "reliability.csv")
    svg = reliability_svg(table, 1.0, "Predicted against observed")
    assert svg.startswith("<svg") and 'role="img"' in svg and "<title" in svg
    for forbidden in ("<script", "http://", "https://", "href="):
        assert forbidden not in svg.replace("http://www.w3.org/2000/svg", "")
    assert svg.count("<polyline") == 3


def test_validation_page_shows_registered_numbers_and_the_banner():
    rec = json.loads((E33 / "results.json").read_text(encoding="utf-8"))["observed"]
    with TestClient(app) as client:
        response = client.get("/validation")
    assert response.status_code == 200
    page = response.text
    assert BANNER in page or "esearch use" in page
    assert f"{rec['s1_A_sens_vs_who'] * 100:.1f}%" in page
    assert f"{rec['s1_B_sens_vs_who'] * 100:.1f}%" in page
    assert ("Not met" in page) == (not rec["s1_A_both_at_least_0.90"] or not rec["s1_B_both_at_least_0.90"])
    assert "<svg" in page and "Calibration" in page
    assert "not accuracy against the laboratory test" in page
    lowered = page.lower()
    assert not [phrase for phrase in FORBIDDEN if phrase in lowered]


def test_novel_variants_are_flagged_for_review_in_uploads():
    csv = "sample_id,gene,mutation,frs\nA1,Rv0678,L99P,1.0\nA1,Rv0678,141_ins_c,1.0\nA2,pepQ,G197R,1.0\n"
    body = urlencode({"csv": csv, "assay": "wgs", "filename": "x.csv"})
    with TestClient(app) as client:
        response = client.post("/queue", content=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    assert response.status_code == 200
    assert "novel variant(s) flagged for review" in response.text
    assert "Rv0678@L99P" in response.text
