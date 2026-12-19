"""C3, the opt-in loss-of-function expert rule (D030, E37), and the registered diagnosis behind it."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from discern.decision import Predictor
from discern.grammar import indel_length, is_truncating

ROOT = Path(__file__).resolve().parents[1]
E37 = ROOT / "results/approaches/who_agreement/e37_lof_rule"
E36 = ROOT / "results/approaches/who_agreement/e36_deferral_diagnosis"


def predictor(tmp_path: Path, rule: bool) -> Predictor:
    config = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    config["enhanced"]["lof_expert_rule"] = rule
    path = tmp_path / f"config_{rule}.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return Predictor(models_dir=ROOT / "models/lr_model", results_dir=ROOT / "results", config_path=path)


def test_the_rule_is_switched_on_in_the_shipped_config_by_the_owners_decision_d032():
    config = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    assert config["enhanced"]["lof_expert_rule"] is True
    assert Predictor(models_dir=ROOT / "models/lr_model", results_dir=ROOT / "results").lof_rule is True


@pytest.mark.parametrize("suffix, expected", [
    ("141_ins_c", 1), ("193_del_g", 1), ("57_ins_gtcgaacaga", 10), ("-3_del_ccc", 3), ("250_ins_3", 3),
    ("193_indel", None), ("del_0.81", None), ("135_minorindel", None), ("R50Q", None),
])
def test_indel_length_is_read_from_the_name(suffix, expected):
    assert indel_length(suffix) == expected


@pytest.mark.parametrize("gene, suffix, expected", [
    ("Rv0678", "250_ins_a", True), ("Rv0678", "Q131!", True), ("pepQ", "193_del_g", True), ("pepQ", "Q100!", True),
    ("Rv0678", "250_ins_aaa", False),   # in frame
    ("Rv0678", "R50Q", False), ("Rv0678", "c-11a", False), ("Rv0678", "S68S", False),
    ("atpE", "Q30!", False), ("atpE", "250_ins_a", False), ("mmpL5", "250_ins_a", False),
    ("Rv0678", "193_indel", False), ("Rv0678", "del_0.81", False),   # no length stated: left alone
])
def test_which_variants_the_rule_covers(gene, suffix, expected):
    assert is_truncating(gene, suffix) is expected


def test_rule_off_changes_nothing_and_rule_on_only_resolves_deferrals(tmp_path):
    off, on = predictor(tmp_path, False), predictor(tmp_path, True)
    cases = {
        "novel frameshift": ([{"gene": "Rv0678", "mutation": "250_ins_a", "frs": 1.0}], "U", "R"),
        "pepQ stop (residue 100 of pepQ is His)": ([{"gene": "pepQ", "mutation": "H100!", "frs": 1.0}], "U", "R"),
        "pepQ stop with a wrong residue stays unresolved": ([{"gene": "pepQ", "mutation": "Q100!", "frs": 1.0}], "U", "U"),
        "Rv0678 stop with a wrong residue stays unresolved": ([{"gene": "Rv0678", "mutation": "A100!", "frs": 1.0}], "U", "U"),
        "upstream (promoter) deletion is not a frameshift": ([{"gene": "Rv0678", "mutation": "-29_del_g", "frs": 1.0}], "U", "U"),
        "in-frame insertion": ([{"gene": "Rv0678", "mutation": "250_ins_aaa", "frs": 1.0}], "U", "U"),
        "c-11a": ([{"gene": "Rv0678", "mutation": "c-11a", "frs": 1.0}], "U", "U"),
        "known resistant 141_ins_c": ([{"gene": "Rv0678", "mutation": "141_ins_c", "frs": 1.0}], "R", "R"),
        "below the allele-fraction floor": ([{"gene": "Rv0678", "mutation": "250_ins_a", "frs": 0.05}], "S", "S"),
        "atpE stop": ([{"gene": "atpE", "mutation": "Q30!", "frs": 1.0}], "U", "U"),
        "no variant": ([], "S", "S"),
    }
    for name, (variants, expect_off, expect_on) in cases.items():
        a = off.predict(variants, sample_id="T")
        b = on.predict(variants, sample_id="T")
        assert a["call"] == expect_off, name
        assert b["call"] == expect_on, name
        assert "LOF_EXPERT_RULE" not in a["warnings"], name
        # the model score never depends on the rule
        assert a["model"]["probability_train_prevalence"] == b["model"]["probability_train_prevalence"], name
        assert ("LOF_EXPERT_RULE" in b["warnings"]) == (expect_off != expect_on), name
    flagged = on.predict(cases["novel frameshift"][0], sample_id="T")
    assert flagged["tier_a"]["lof_expert_rule_variants"] == ["Rv0678@250_ins_a"]


def test_the_rule_never_overrides_a_variant_specific_answer(tmp_path):
    on = predictor(tmp_path, True)
    # a known resistant truncation stays R without being labelled as rule-made
    known = on.predict([{"gene": "Rv0678", "mutation": "141_ins_c", "frs": 1.0}], sample_id="T")
    assert known["call"] == "R" and "LOF_EXPERT_RULE" not in known["warnings"]


@pytest.mark.skipif(not (ROOT / "data/processed/mutations.parquet").exists(), reason="processed data not present")
def test_name_based_rule_matches_the_data_columns_on_the_whole_cohort():
    m = pd.read_parquet(ROOT / "data/processed/mutations.parquet")
    m = m[m.GENE.isin(["Rv0678", "pepQ"]) & ~m.IS_SYN & ~m.IS_NULL]
    by_column = m.is_stop | (m.is_indel & m.INDEL_LENGTH.notna() & (m.INDEL_LENGTH.abs() % 3 != 0))
    by_name = pd.Series([is_truncating(g, s) for g, s in zip(m.GENE, m.suffix, strict=True)], index=m.index)
    differing = m[by_column != by_name]
    # the only intended differences: (D030) whole-gene-fraction deletions such as "del_0.55" state no length in
    # their name, so the rule leaves them alone even though the data column has a length for them; (D032) an indel
    # with a negative position lies upstream of the start codon, cannot shift the reading frame, and is not counted
    upstream = differing.suffix.str.match(r"^-\d")
    assert (differing.suffix.str.startswith("del_") | upstream).all()
    assert upstream.sum() > 0 and not by_name[differing.index[upstream.to_numpy()]].any()
    assert not (by_name & ~by_column).any()          # the name-based rule never adds a variant the column rule lacks


def test_e37_gates_are_consistent_with_its_table_and_g4_failure_is_reported():
    obs = json.loads((E37 / "results.json").read_text(encoding="utf-8"))["observed"]
    t = pd.read_csv(E37 / "candidates.csv")
    b = t[(t.cohort == "S1 CRyPTIC") & (t.candidate == "current catalogue")].iloc[0]
    c = t[(t.cohort == "S1 CRyPTIC") & (t.candidate == "C3 loss-of-function rule")].iloc[0]
    added, added_r = int(c.n_R_calls - b.n_R_calls), int(c.R_calls_lab_resistant - b.R_calls_lab_resistant)
    assert (obs["C3_CRyPTIC_added_R_calls"], obs["C3_CRyPTIC_added_R_lab_resistant"]) == (added, added_r)
    assert obs["C3_G4_added_R_share_at_least_0.80"] is bool(added_r / added >= 0.80)
    assert obs["C3_all_gates_pass"] is bool(obs["C3_lab_gates_G1_G3_pass"] and obs["C3_G4_added_R_share_at_least_0.80"])
    # the rule can only add R calls and remove deferrals
    pooled_b = t[(t.cohort == "S1 pooled") & (t.candidate == "current catalogue")].iloc[0]
    pooled_c = t[(t.cohort == "S1 pooled") & (t.candidate == "C3 loss-of-function rule")].iloc[0]
    assert pooled_c.n_R_calls >= pooled_b.n_R_calls and pooled_c.n_U <= pooled_b.n_U


def test_e36_diagnosis_numbers_are_internally_consistent():
    obs = json.loads((E36 / "results.json").read_text(encoding="utf-8"))["observed"]
    assert obs["n_resistant_no_core_variant"] / obs["n_resistant"] == pytest.approx(1 - obs["max_sensitivity_core_genes"])
    assert obs["n_who_R_discern_U_lab_resistant"] <= obs["n_who_R_discern_U"] <= obs["n_who_R"]
    # the prevalence needed to reach 0.80 follows from the likelihood ratio: odds 4 = prior odds x ratio
    lr = obs["rare_truncating_geometric_mean_likelihood_ratio"]
    prior_odds = obs["rare_truncating_prevalence_needed_for_0.80"] / (1 - obs["rare_truncating_prevalence_needed_for_0.80"])
    assert prior_odds * lr == pytest.approx(4.0)


def test_who_catalogue_really_holds_the_rules_the_diagnosis_relies_on():
    path = ROOT / "data/raw/tb-bdq-cat-main/catalogues/WHOv2/NC_000962.3_WHO-UCN-TB-2023.5_v2.0_GARC1_RFUS.csv"
    if not path.exists():
        pytest.skip("WHO catalogue not downloaded")
    bdq = pd.read_csv(path, low_memory=False).query("DRUG == 'BDQ'").set_index("MUTATION").PREDICTION
    for rule in ("Rv0678@*_fs", "Rv0678@*!", "pepQ@*_fs", "pepQ@*!"):
        assert bdq[rule] == "R"
    assert bdq["Rv0678@c-11a"] == "S"
    wild = json.loads((ROOT / "data/raw/tb-bdq-cat-main/wildcards/bdq_wildcards_no_mmpL5.json").read_text(encoding="utf-8"))
    assert not [k for k in wild if k.endswith(("_fs", "!"))]     # Discern's own wildcards have no such rule
