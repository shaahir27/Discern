"""E39: synthetic test bed for the pipeline and for source confounding (docs/DECISIONS.md D031).

Method behaviour only. The generator (discern.synthetic) has a known truth, so we can ask whether the production
functions recover it, and whether a source-confounded training table distorts a neutral variant the way the real
data seem to. Nothing here is evidence about tuberculosis.

  S-1  one unselected source: the pipeline should recover the Bayes-optimal AUC and be calibrated.
  S-2  two sources, enriched source has its own class frequencies (confounded): compare the four cells.
  S-3  two sources, same class frequencies, intercept differs only: M1 should do no harm.
20 replicates (seeds 0 to 19). All are reported. Parameters were locked in D031 before this ran.
"""
import sys

sys.path.insert(0, "src")
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from discern import synthetic as sy
from discern.prevalence import ece
from discern.results_io import write_result
from discern.source_adjust import CELLS, evaluate_cells, run_fold

N_REP = 20
C, MAX_ITER = 0.3, 4000


def one_replicate(seed: int, two_sources: bool, confounded: bool, scale: float = 1.0) -> dict:
    rng = np.random.default_rng(seed)
    n_un, n_en = (10704, 1164) if two_sources else (11868, 0)
    df = sy.simulate(rng, n_unselected=int(n_un * scale), n_enriched=int(n_en * scale), confounded=confounded)
    X, y, e = sy.features(df), df.y.to_numpy(), df.enriched.to_numpy()
    groups = np.arange(len(df))
    n = len(df)
    P = {k: np.zeros(n) for k in ("p_base", "p_m_own", "p_m_ref")}
    T = {c: np.zeros(n) for c in CELLS}
    coef = []
    for tr, te in GroupKFold(5).split(X, y, groups):
        out = run_fold(X[tr], y[tr], groups[tr], e[tr], X[te], e[te], C, MAX_ITER)
        for k, arr in P.items():
            arr[te] = out[k]
        for c in CELLS:
            T[c][te] = out["t"][c]
        coef.append(out["coef_source"])
    rows = evaluate_cells(y, e, P, T)
    un = e == 0
    neutral = (df.cls.to_numpy() == sy.NEUTRAL) & un
    extra = {
        "neutral_n_unselected": int(neutral.sum()),
        "neutral_mean_p_base": float(P["p_base"][neutral].mean()) if neutral.any() else float("nan"),
        "neutral_mean_p_m1": float(P["p_m_ref"][neutral].mean()) if neutral.any() else float("nan"),
        "ece_unselected_base": float(ece(y[un], P["p_base"][un])),
        "ece_unselected_m1": float(ece(y[un], P["p_m_ref"][un])) if two_sources else float("nan"),
        "source_coef_mean": float(np.mean(coef)),
    }
    for c in CELLS:
        flag = P["p_base" if c in ("B0", "B1") else "p_m_ref"] >= T[c]
        extra[f"neutral_flag_rate_{c}"] = float(flag[neutral].mean()) if neutral.any() else float("nan")
    return {"rows": rows, "extra": extra}


def run(label: str, two_sources: bool, confounded: bool) -> tuple[pd.DataFrame, pd.DataFrame]:
    cell_rows, extra_rows = [], []
    for seed in range(N_REP):
        r = one_replicate(seed, two_sources, confounded)
        cell_rows += [{**row, "seed": seed, "scenario": label} for row in r["rows"]]
        extra_rows.append({"seed": seed, "scenario": label, **r["extra"]})
        print(f"{label} seed {seed} done", flush=True)
    return pd.DataFrame(cell_rows), pd.DataFrame(extra_rows)


def summarise(cells: pd.DataFrame) -> pd.DataFrame:
    g = cells.groupby(["scenario", "cell", "source"])
    agg = g[["auc", "auprc", "flag_sens", "flag_spec", "J", "flag_rate"]].agg(["mean", "std"])
    agg.columns = [f"{a}_{b}" for a, b in agg.columns]
    return agg.reset_index()


s1c, s1x = run("S-1 one unselected source", False, False)
s2c, s2x = run("S-2 two sources, confounded", True, True)
s3c, s3x = run("S-3 two sources, intercept only", True, False)
cells = pd.concat([s1c[s1c.cell == "B0"], s2c, s3c], ignore_index=True)
extras = pd.concat([s1x, s2x, s3x], ignore_index=True)
summary = summarise(cells)

t_un_conf, t_en_conf, t_un_same = sy.truth(False, True), sy.truth(True, True), sy.truth(False, False)
truth_table = pd.DataFrame([
    {"source": "unselected", **{k: v for k, v in t_un_conf.items() if k != "flagged_classes"},
     "flagged_classes": ", ".join(t_un_conf["flagged_classes"])},
    {"source": "enriched (own class frequencies)", **{k: v for k, v in t_en_conf.items() if k != "flagged_classes"},
     "flagged_classes": ", ".join(t_en_conf["flagged_classes"])},
])


def m(scn, cell, source, col):
    r = summary[(summary.scenario == scn) & (summary.cell == cell) & (summary.source == source)].iloc[0]
    return float(r[col])


S1, S2, S3 = "S-1 one unselected source", "S-2 two sources, confounded", "S-3 two sources, intercept only"
x1 = s1x.mean(numeric_only=True)
x2 = s2x.mean(numeric_only=True)
obs = {
    "replicates": N_REP,
    "bayes_auc_unselected": t_un_conf["bayes_auc"], "bayes_J_unselected": t_un_conf["bayes_J"],
    # S-1: does the pipeline recover the truth?
    "s1_auc_mean": m(S1, "B0", "unselected", "auc_mean"),
    "s1_auc_gap_to_bayes": t_un_conf["bayes_auc"] - m(S1, "B0", "unselected", "auc_mean"),
    "s1_ece_mean": float(x1.ece_unselected_base),
    "s1_J_mean": m(S1, "B0", "unselected", "J_mean"),
    "s1_check_auc_within_0.01": bool(abs(t_un_conf["bayes_auc"] - m(S1, "B0", "unselected", "auc_mean")) <= 0.01),
    "s1_check_ece_below_0.02": bool(x1.ece_unselected_base < 0.02),
    # S-2: the confounded neutral class
    "s2_neutral_true_p_unselected": float(sy.P_UNSEL[sy.NEUTRAL]),
    "s2_neutral_mean_p_base": float(x2.neutral_mean_p_base),
    "s2_neutral_mean_p_m1": float(x2.neutral_mean_p_m1),
    "s2_neutral_flag_rate_B0": float(x2.neutral_flag_rate_B0),
    "s2_neutral_flag_rate_B1": float(x2.neutral_flag_rate_B1),
    "s2_neutral_flag_rate_M1T0": float(x2.neutral_flag_rate_M1T0),
    "s2_neutral_flag_rate_M1T1": float(x2.neutral_flag_rate_M1T1),
    "s2_source_coef_mean": float(x2.source_coef_mean),
    # S-3: no confounding, M1 must do no harm
    "s3_auc_unselected_base": m(S3, "B0", "unselected", "auc_mean"),
    "s3_auc_unselected_m1": m(S3, "M1T0", "unselected", "auc_mean"),
}
for cell in CELLS:
    obs[f"s2_unselected_auc_{cell}"] = m(S2, cell, "unselected", "auc_mean")
    obs[f"s2_unselected_spec_{cell}"] = m(S2, cell, "unselected", "flag_spec_mean")
    obs[f"s2_unselected_sens_{cell}"] = m(S2, cell, "unselected", "flag_sens_mean")
    obs[f"s2_unselected_J_{cell}"] = m(S2, cell, "unselected", "J_mean")
obs["s3_check_m1_auc_within_0.01"] = bool(abs(obs["s3_auc_unselected_m1"] - obs["s3_auc_unselected_base"]) <= 0.01)
obs["s2_bayes_flagged_neutral"] = bool("neutral_c11a_like" in t_un_conf["flagged_classes"])

# ---- post-hoc diagnostics (added AFTER the registered checks s1_check_auc_within_0.01 and s3_check_m1_auc_within_0.01
# failed; they explain the failures and do not replace them). Same code path, larger n, 3 replicates each.
diag_rows = []
for scale in (1, 4, 16, 64):
    for seed in range(3):
        r1 = one_replicate(100 + seed, False, False, scale)
        b0 = next(x for x in r1["rows"] if x["cell"] == "B0" and x["source"] == "unselected")
        diag_rows.append({"scenario": "S-1 one unselected source", "scale": scale, "cell": "B0", "seed": seed,
                          "n": b0["n"], "n_resistant": b0["n_resistant"], "auc": b0["auc"],
                          "gap_to_bayes": t_un_conf["bayes_auc"] - b0["auc"]})
        r3 = one_replicate(100 + seed, True, False, scale)
        for cell in ("B0", "M1T0"):
            x = next(z for z in r3["rows"] if z["cell"] == cell and z["source"] == "unselected")
            diag_rows.append({"scenario": "S-3 two sources, intercept only", "scale": scale, "cell": cell, "seed": seed,
                              "n": x["n"], "n_resistant": x["n_resistant"], "auc": x["auc"],
                              "gap_to_bayes": t_un_same["bayes_auc"] - x["auc"]})
        print(f"diagnostic scale {scale} seed {seed} done", flush=True)
diag = pd.DataFrame(diag_rows)
dsum = diag.groupby(["scenario", "cell", "scale"]).agg(n=("n", "mean"), n_resistant=("n_resistant", "mean"),
                                                      auc=("auc", "mean"), gap_to_bayes=("gap_to_bayes", "mean")).reset_index()
for scale in (1, 4, 16, 64):
    r = dsum[(dsum.scenario.str.startswith("S-1")) & (dsum.scale == scale)].iloc[0]
    obs[f"diag_s1_gap_to_bayes_x{scale}"] = float(r.gap_to_bayes)
    obs[f"diag_s1_n_resistant_x{scale}"] = float(r.n_resistant)
for cell in ("B0", "M1T0"):
    r = dsum[(dsum.scenario.str.startswith("S-3")) & (dsum.cell == cell) & (dsum.scale == 64)].iloc[0]
    obs[f"diag_s3_gap_to_bayes_{cell}_x64"] = float(r.gap_to_bayes)
# paired difference M1T0 minus B0 at the registered size, S-3 and S-2
for lab, scn in (("s2", S2), ("s3", S3)):
    a = cells[(cells.scenario == scn) & (cells.source == "unselected")].pivot(index="seed", columns="cell", values="auc")
    d = a["M1T0"] - a["B0"]
    obs[f"{lab}_paired_auc_M1T0_minus_B0_mean"] = float(d.mean())
    obs[f"{lab}_paired_auc_M1T0_minus_B0_se"] = float(d.std(ddof=1) / np.sqrt(len(d)))

write_result(
    "source_confounding", "e39_synthetic_pipeline", obs,
    tables={"summary_by_cell": summary, "per_replicate": cells, "neutral_class": extras, "truth": truth_table,
            "posthoc_diagnostic": dsum},
    method="Synthetic two-source generator with known class probabilities (discern.synthetic; parameters locked in "
           "D031). 20 replicates per scenario, patient-grouped five-fold, the production fit_nested and thresholds, "
           "candidate M1 (source indicator, scored at 0) and T1 (balanced Youden). Truth computed exactly.",
    interpretation="Method behaviour under stated assumptions only. S-1 checks that the pipeline recovers a known "
                   "answer without selection. S-2 shows what a source-confounded table does to a neutral variant and "
                   "what M1 and T1 change. S-3 checks that M1 does no harm when only the intercept differs.",
    caveats="Synthetic data. The generator's confounding of the neutral class is stronger than the real c-11a "
            "pattern (pooled resistant rate about 16% against a 7% pooled baseline, against 8.8% against 7.3% in "
            "the real data), so effect sizes here must not be read as real-data effects. One variant per isolate, "
            "no allele fractions, no site structure.",
    reproduce="python eval/e39_synthetic_pipeline.py",
    supports="D031: where the pipeline is sound and where source confounding bites.",
)
for k, v in obs.items():
    print(f"{k:42s} {v}")
print()
print(truth_table.round(4).to_string(index=False))
print()
print(summary[summary.source == "unselected"].round(4).to_string(index=False))
print()
print("POST-HOC DIAGNOSTIC (after two registered checks failed)")
print(dsum.round(4).to_string(index=False))
