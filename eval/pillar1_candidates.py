"""Pillar 1 experiments 7 and 8: candidate feature settings on S1 under the D013 gate (D020 and D024).

Every candidate changes one setting of the golden F2 model. The control reproduces E04 exactly or the run stops.
Run: python eval/pillar1_candidates.py all
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")

import numpy as np
import pandas as pd
import yaml
from km_cohort import load_km_cohort
from sklearn.metrics import average_precision_score, log_loss, roc_auc_score
from sklearn.model_selection import GroupKFold

from discern.features import vocab_from
from discern.model import fit_nested, score, sens_at_spec
from discern.pillar1_data import mic_columns
from discern.pillar1_features import candidate_tables, design_matrix
from discern.results_io import write_result

APPROACH = "pillar1_posterior"
S1_AUC_GATE = 0.91354     # golden 0.90854 plus the 0.005 margin (D013)
KM_AUC_GATE = 0.868183    # golden KM AUC (D013)
LOWEST_RECORDED_FRS = 0.032

# id: (description, candidate_tables kwargs, design_matrix kwargs)
CONTROL = ("C0", "Control: floor 0.10, maximum, linear, product", {}, {})
EXP7 = [
    CONTROL,
    ("F02", "Floor 0.02 (equals 0.032, the lowest recorded)", {"frs_min": 0.02}, {}),
    ("F05", "Floor 0.05", {"frs_min": 0.05}, {}),
    ("F15", "Floor 0.15", {"frs_min": 0.15}, {}),
    ("F25", "Floor 0.25", {"frs_min": 0.25}, {}),
    ("AG1", "Capped sum aggregation", {"aggregation": "capped_sum"}, {}),
    ("AG2", "Noisy-OR aggregation", {"aggregation": "noisy_or"}, {}),
]
EXP8 = [
    CONTROL,
    ("EP1", "max(0, A - B) in place of A x B", {}, {"epistasis": "minus"}),
    ("EP2", "min(A, B) in place of A x B", {}, {"epistasis": "min"}),
    ("EP3", "max(0, A - B) and min(A, B)", {}, {"epistasis": "minus_and_min"}),
    ("H10", "Hill response K = 0.10", {"hill_k": 0.10}, {}),
    ("H25", "Hill response K = 0.25", {"hill_k": 0.25}, {}),
    ("SP", "pepQ and atpE class split", {}, {"split": True}),
]


def load():
    cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
    proc = Path(cfg["paths"]["processed"])
    s = pd.read_parquet(proc / "samples.parquet")
    m = pd.read_parquet(proc / "mutations.parquet")
    bands = mic_columns(s).mic_band.reset_index(drop=True)
    return cfg, s, m, bands


def run(cand, s, m, folds, cfg) -> np.ndarray:
    _, _, table_kwargs, design_kwargs = cand
    ids, y, g = s.UNIQUEID.values, s.y.values, s.SUBJID.values
    kwargs = {"frs_min": cfg["features"]["frs_min"], "dbd": tuple(cfg["features"]["dbd_range"]), **table_kwargs}
    core, a = candidate_tables(m, ids, **kwargs)
    P = np.zeros(len(y))
    for tr, te in folds:
        vocab = vocab_from(core, tr, 3)
        X = design_matrix(core, a, vocab, **design_kwargs).values
        final, platt, _ = fit_nested(X[tr], y[tr], g[tr], cfg["model"]["C"], 4000)
        P[te] = score(final, platt, X[te])[1]
    return P


def km_scores(cand, s, m, km_ids, km_muts, cfg) -> np.ndarray:
    """Fit on all golden training rows with nested calibration, then score the fixed KM cohort."""
    _, _, table_kwargs, design_kwargs = cand
    ids, y, g = s.UNIQUEID.values, s.y.values, s.SUBJID.values
    kwargs = {"frs_min": cfg["features"]["frs_min"], "dbd": tuple(cfg["features"]["dbd_range"]), **table_kwargs}
    core, a = candidate_tables(m, ids, **kwargs)
    vocab = vocab_from(core, np.arange(len(y)), 3)
    final, platt, _ = fit_nested(design_matrix(core, a, vocab, **design_kwargs).values, y, g, cfg["model"]["C"], 4000)
    km_core, km_a = candidate_tables(km_muts, km_ids, **kwargs)
    return score(final, platt, design_matrix(km_core, km_a, vocab, **design_kwargs).values)[1]


def metrics(P: np.ndarray, s: pd.DataFrame, bands: pd.Series) -> dict:
    y = s.y.values
    out = {"auc": float(roc_auc_score(y, P)), "auprc": float(average_precision_score(y, P)),
           "logloss": float(log_loss(y, np.clip(P, 1e-9, 1 - 1e-9)))}
    for src in ("CRyPTIC", "NICD"):
        mask = (s.SRC == src).to_numpy()
        out[f"auc_{src}"] = float(roc_auc_score(y[mask], P[mask]))
        keep = mask & (bands != "borderline").to_numpy()
        out[f"sens_at_spec98_nonborderline_{src}"] = float(sens_at_spec(y[keep], P[keep], 0.98))
    return out


def evaluate(candidates, s, m, bands, folds, cfg, oof, km) -> pd.DataFrame:
    km_frame, km_muts = km
    km_ids, km_y = km_frame.UNIQUEID.to_numpy(), km_frame.y.to_numpy()
    golden_km = json.loads(Path("results/approaches/external_km/e_km_validation/results.json").read_text(encoding="utf-8"))
    rows = []
    for cand in candidates:
        P = run(cand, s, m, folds, cfg)
        if cand[0] == "C0":
            reference = oof.set_index("UNIQUEID").p.reindex(s.UNIQUEID).to_numpy()
            gap = float(np.abs(P - reference).max())
            if abs(roc_auc_score(s.y.values, P) - roc_auc_score(s.y.values, reference)) > 1e-4:
                raise SystemExit(f"control does not reproduce E04 (max score gap {gap:.3g}); stopping")
        row = {"id": cand[0], "candidate": cand[1], **metrics(P, s, bands)}
        row["s1_gate_met"] = bool(row["auc"] > S1_AUC_GATE)
        km_p = km_scores(cand, s, m, km_ids, km_muts, cfg)
        row["km_auc"] = float(roc_auc_score(km_y, km_p))
        if cand[0] == "C0" and abs(row["km_auc"] - golden_km["observed"]["model_auc"]) > 1e-4:
            raise SystemExit(f"control does not reproduce the pinned KM AUC ({row['km_auc']:.6f}); stopping")
        row["km_gate_met"] = bool(row["km_auc"] >= KM_AUC_GATE)
        row["promotable"] = row["s1_gate_met"] and row["km_gate_met"]
        rows.append(row)
        print(f"{cand[0]}: AUC {row['auc']:.4f} AUPRC {row['auprc']:.4f} logloss {row['logloss']:.4f} "
              f"KM AUC {row['km_auc']:.4f}", flush=True)
    return pd.DataFrame(rows)


def record(test: str, table: pd.DataFrame, method: str, interpretation: str, supports: str, extra: dict) -> Path:
    control = table[table.id == "C0"].iloc[0]
    others = table[table.id != "C0"]
    best = others.loc[others.logloss.idxmin()]
    observed = {
        "control_auc": float(control.auc), "control_logloss": float(control.logloss),
        "best_candidate_by_logloss": str(best.id), "best_logloss": float(best.logloss),
        "best_logloss_gain_over_control": float(control.logloss - best.logloss),
        "candidates_meeting_s1_gate": [str(i) for i in others[others.s1_gate_met].id],
        "control_km_auc": float(control.km_auc),
        "candidates_meeting_km_gate": [str(i) for i in others[others.km_gate_met].id],
        "km_gate_evaluated": True, "promotable_candidates": [str(i) for i in others[others.promotable].id],
        "any_candidate_promotable": bool(others.promotable.any()),
    }
    return write_result(
        APPROACH, test, observed, tables={"candidates": table}, method=method, interpretation=interpretation,
        caveats="S1 holds out patients, not sites. The KM cohort has 792 isolates and 35 resistant, with an undocumented assay "
                "and critical concentration, and its AUC carries a wide interval. A candidate is promotable only if it clears "
                "both halves of the D013 gate. Differences between candidates are small relative to patient-level sampling "
                "noise and carry no interval here.",
        reproduce="python eval/pillar1_candidates.py " + test.split("_")[0], supports=supports, extra=extra)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", choices=("e31", "e32", "all"))
    args = parser.parse_args()
    cfg, s, m, bands = load()
    km = load_km_cohort(Path("data/external_cryptic_v34"), Path(cfg["paths"]["processed"]))
    folds = list(GroupKFold(n_splits=cfg["cv"]["n_splits"]).split(s, groups=s.SUBJID))
    oof = pd.read_parquet("results/oof_predictions.parquet")
    if args.experiment in ("e31", "all"):
        table = evaluate(EXP7, s, m, bands, folds, cfg, oof, km)
        print(record(
            "e31_floor_aggregation_sweep", table,
            "D020 experiment 7 under D024. Allele-fraction floors and the aggregation of distinct variants within a class, "
            "each changing one setting of the golden F2 model on the S1 patient-grouped folds with nested calibration.",
            "The lowest pooled log-loss decides among candidates. A candidate is promotable only with both halves of the D013 gate, and "
            "the golden floor of 0.10 and the maximum stay the default otherwise.",
            "Verify v3 section 12 experiment 7 and defect N5",
            {"untestable_floor_below": LOWEST_RECORDED_FRS, "s1_auc_gate": S1_AUC_GATE, "km_auc_gate": KM_AUC_GATE}))
    if args.experiment in ("e32", "all"):
        table = evaluate(EXP8, s, m, bands, folds, cfg, oof, km)
        print(record(
            "e32_epistasis_hill_split", table,
            "D020 experiment 8 under D024. Asymmetric epistasis columns, a concave Hill allele-fraction response and the "
            "pepQ and atpE class split, each changing one setting of the golden F2 model on the S1 folds.",
            "The D013 gate decides promotion. The golden features stay the default otherwise.",
            "Verify v3 section 12 experiment 8 and defects N1 and N5",
            {"s1_auc_gate": S1_AUC_GATE, "km_auc_gate": KM_AUC_GATE}))


if __name__ == "__main__":
    main()
