"""E40: source-adjusted model (M1) and balanced Youden point (T1) on the real data (docs/DECISIONS.md D031).

Grid: B0 current model + pooled Youden | B1 current + T1 | M1T0 source-adjusted + pooled Youden | M1T1 source-adjusted + T1.
S1 patient-grouped five folds (saved fold file); every vocabulary, coefficient, calibrator and threshold uses the
training fold only. KM is confirmation only and never used to choose. Agreement with WHO is reported, not used.
Support rule (reference = laboratory phenotype), fixed in D031:
  (i) S1 balanced J rises by >= 0.02 and its patient-bootstrap 95% interval excludes 0,
  (ii) neither within-source AUC falls by more than 0.01, (iii) KM J does not fall.
Controls: B0 must reproduce the E04 flags and the pinned KM AUC 0.868183, or this script stops.
"""
import sys
from pathlib import Path

sys.path.insert(0, "src")
import numpy as np
import pandas as pd
import piezo
import yaml
from km_cohort import load_km_cohort
from sklearn.metrics import roc_auc_score

from discern.catalogue import who_as_is
from discern.features import design, sample_tables, vocab_from
from discern.metrics import agreement_with_reference
from discern.model import fit_nested, score, thresholds
from discern.prevalence import ece
from discern.results_io import write_result
from discern.source_adjust import (
    CELL_LABELS,
    CELL_SCORE,
    CELLS,
    add_source_column,
    at_reference,
    balanced_youden,
    evaluate_cells,
    fit_nested_source,
    run_fold,
)

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
raw, proc = Path(cfg["paths"]["raw"]), Path(cfg["paths"]["processed"])
C, MAX_ITER = cfg["model"]["C"], cfg["model"]["max_iter"]
N_BOOT, SEED = 500, cfg["seeds"]["bootstrap"]
PINNED_KM_AUC = 0.868183

s = pd.read_parquet(proc / "samples.parquet")
m = pd.read_parquet(proc / "mutations.parquet")
y = s.y.to_numpy()
ids = s.UNIQUEID.to_numpy()
g = s.SUBJID.to_numpy()
e = (s.SRC.to_numpy() == "NICD").astype(int)
folds = np.load(proc / "s1_folds.npy")
core, a = sample_tables(m, ids, cfg["features"]["frs_min"], tuple(cfg["features"]["dbd_range"]))

# ------------------------------------------------------------------ S1 outer folds
n = len(s)
P = {k: np.zeros(n) for k in ("p_base", "p_m_own", "p_m_ref")}
T = {c: np.zeros(n) for c in CELLS}
src_coef = []
for k in range(5):
    te, tr = folds == k, folds != k
    vocab = vocab_from(core, tr, cfg["features"]["vocab_min_count"])
    X = design(core, a, vocab, "F2").values
    out = run_fold(X[tr], y[tr], g[tr], e[tr], X[te], e[te], C, MAX_ITER)
    for key, arr in P.items():
        arr[te] = out[key]
    for c in CELLS:
        T[c][te] = out["t"][c]
    src_coef.append(out["coef_source"])
    print(f"fold {k}: " + "  ".join(f"{c} t={out['t'][c]:.4f}" for c in CELLS), flush=True)

# ---- control 1: B0 reproduces E04
oof = pd.read_parquet("results/oof_predictions.parquet").set_index("UNIQUEID").loc[ids]
th_e04 = pd.read_csv("results/models/lr_model/e04_s1_patient_cv/thresholds_per_fold.csv")
assert np.allclose(P["p_base"], oof.p.to_numpy(), atol=1e-9), "B0 scores differ from the saved E04 scores"
assert np.allclose(T["B0"], np.array([float(th_e04.iloc[int(k)]["t_bin"]) for k in folds]), atol=1e-12), \
    "B0 thresholds differ from E04"

within = pd.DataFrame(evaluate_cells(y, e, P, T))
within["cell_label"] = within.cell.map(CELL_LABELS)
bal = within.pivot(index="cell", columns="source", values="J").assign(balanced_J=lambda d: d.mean(axis=1))

# ------------------------------------------------------------------ patient bootstrap of the differences against B0
codes = pd.factorize(g)[0]
npat = codes.max() + 1
rng = np.random.default_rng(SEED)
un, en = e == 0, e == 1
flags = {c: P[CELL_SCORE[c]] >= T[c] for c in CELLS}


def boot_stats(w):
    out = {}
    for c in CELLS:
        j, aucs, js = 0.0, {}, {}
        for name, sel in (("unselected", un), ("enriched", en)):
            wy, ws = w[sel] * (y[sel] == 1), w[sel] * (y[sel] == 0)
            f = flags[c][sel]
            js[name] = (wy * f).sum() / wy.sum() + (ws * (~f)).sum() / ws.sum() - 1.0
            j += js[name]
            aucs[name] = roc_auc_score(y[sel], P[CELL_SCORE[c]][sel], sample_weight=w[sel])
        out[c] = (j / 2, aucs["unselected"], aucs["enriched"], js["unselected"], js["enriched"])
    return out


boot = {c: [] for c in CELLS}
for _ in range(N_BOOT):
    w = np.bincount(rng.integers(0, npat, npat), minlength=npat)[codes].astype(float)
    r = boot_stats(w)
    for c in CELLS:
        boot[c].append(r[c])
boot = {c: np.array(v) for c, v in boot.items()}
delta_rows = []
for c in CELLS[1:]:
    d = boot[c] - boot["B0"]
    point = {
        "balanced_J": float(bal.loc[c, "balanced_J"] - bal.loc["B0", "balanced_J"]),
        "auc_unselected": float(within[(within.cell == c) & (within.source == "unselected")].auc.iloc[0]
                                - within[(within.cell == "B0") & (within.source == "unselected")].auc.iloc[0]),
        "auc_enriched": float(within[(within.cell == c) & (within.source == "enriched")].auc.iloc[0]
                              - within[(within.cell == "B0") & (within.source == "enriched")].auc.iloc[0]),
    }
    # J_unselected and J_enriched are a reporting addition made after the D031 support rule had been evaluated.
    # They do not enter the rule.
    point["J_unselected"] = float(bal.loc[c, "unselected"] - bal.loc["B0", "unselected"])
    point["J_enriched"] = float(bal.loc[c, "enriched"] - bal.loc["B0", "enriched"])
    for idx, name in enumerate(("balanced_J", "auc_unselected", "auc_enriched", "J_unselected", "J_enriched")):
        delta_rows.append({"cell": c, "metric": name, "difference_vs_B0": point[name],
                           "ci95_low": float(np.percentile(d[:, idx], 2.5)), "ci95_high": float(np.percentile(d[:, idx], 97.5))})
deltas = pd.DataFrame(delta_rows)

# ------------------------------------------------------------------ calibration inside each source
cal_rows = []
for name, sel, cell_p in (("unselected (CRyPTIC)", un, "p_m_ref"), ("enriched (NICD)", en, "p_m_own")):
    cal_rows.append({"source": name, "model": "current", "ece": float(ece(y[sel], P["p_base"][sel])),
                     "mean_p": float(P["p_base"][sel].mean()), "observed": float(y[sel].mean())})
    cal_rows.append({"source": name, "model": "M1 (own source level)" if "NICD" in name else "M1 (reference level)",
                     "ece": float(ece(y[sel], P[cell_p][sel])), "mean_p": float(P[cell_p][sel].mean()),
                     "observed": float(y[sel].mean())})
calibration = pd.DataFrame(cal_rows)

# ------------------------------------------------------------------ the c-11a-alone case study
vs = m[(~m.IS_SYN) & (~m.IS_NULL) & (m.FRSf >= 0.1) & m.GENE.isin(["Rv0678", "pepQ", "atpE"])]
c11 = set(vs[vs.MUT == "Rv0678@c-11a"].UNIQUEID) - set(vs[vs.MUT != "Rv0678@c-11a"].UNIQUEID)
is_c11 = np.isin(ids, list(c11))
case_rows = []
for name, sel in (("unselected (CRyPTIC)", un & is_c11), ("enriched (NICD)", en & is_c11)):
    row = {"source": name, "n": int(sel.sum()), "n_resistant": int(y[sel].sum()),
           "mean_p_current": float(P["p_base"][sel].mean()), "mean_p_M1_reference_level": float(P["p_m_ref"][sel].mean())}
    for c in CELLS:
        row[f"flag_rate_{c}"] = float(flags[c][sel].mean())
    case_rows.append(row)
c11_case = pd.DataFrame(case_rows)

# ------------------------------------------------------------------ KM confirmation (refit on all training rows)
km, mk = load_km_cohort(Path("data/external_cryptic_v34"), proc)
all_rows = np.ones(n, bool)
vocab_all = vocab_from(core, all_rows, cfg["features"]["vocab_min_count"])
X_all = design(core, a, vocab_all, "F2").values
core_k, a_k = sample_tables(mk, km.UNIQUEID.to_numpy(), cfg["features"]["frs_min"], tuple(cfg["features"]["dbd_range"]))
X_km = design(core_k, a_k, vocab_all, "F2").values
fin, platt, poof = fit_nested(X_all, y, g, C, MAX_ITER)
_, p_km_base = score(fin, platt, X_km)
auc_control = float(roc_auc_score(km.y, p_km_base))
assert abs(auc_control - PINNED_KM_AUC) < 1e-5, f"KM control AUC {auc_control} != pinned {PINNED_KM_AUC}"
fin2, platt2, _poof_own, poof_ref = fit_nested_source(add_source_column(X_all, e), y, g, C, MAX_ITER)
_, p_km_m1 = score(fin2, platt2, at_reference(add_source_column(X_km, np.zeros(len(km)))))
t_km = {"B0": thresholds(poof, y)["t_bin"], "B1": balanced_youden(poof, y, e),
        "M1T0": thresholds(poof_ref, y)["t_bin"], "M1T1": balanced_youden(poof_ref, y, e)}
ykm = km.y.to_numpy()
km_rows, km_flags = [], {}
for c in CELLS:
    p_c = p_km_base if c in ("B0", "B1") else p_km_m1
    f = p_c >= t_km[c]
    km_flags[c] = f
    sens, spec = (f & (ykm == 1)).sum() / (ykm == 1).sum(), ((~f) & (ykm == 0)).sum() / (ykm == 0).sum()
    km_rows.append({"cell": c, "threshold": t_km[c], "auc": float(roc_auc_score(ykm, p_c)), "flag_sens": float(sens),
                    "flag_spec": float(spec), "J": float(sens + spec - 1), "n_false_alarms": int((f & (ykm == 0)).sum()),
                    "n_missed_resistant": int(((~f) & (ykm == 1)).sum())})
km_tab = pd.DataFrame(km_rows)

# ------------------------------------------------------------------ agreement with WHO (reported, not used to choose)
who_rc = piezo.ResistanceCatalogue(str(raw / "catalogues/WHOv2/NC_000962.3_WHO-UCN-TB-2023.5_v2.0_GARC1_RFUS.csv"))
who_rows = []
for cut in (0.75, 0.1):
    w_s1, _ = who_as_is(who_rc, s, m, cut)
    w_km, _ = who_as_is(who_rc, km[["UNIQUEID", "y"]], mk, cut)
    for c in CELLS:
        for lab, w, f in (("S1 pooled", w_s1, flags[c]), ("External KM", w_km, km_flags[c])):
            who_rows.append({"cut": cut, "cell": c, **agreement_with_reference(w, f, ~f, lab)})
who_tab = pd.DataFrame(who_rows)

# ------------------------------------------------------------------ support rule
obs: dict = {"replicates_bootstrap": N_BOOT, "source_coefficient_mean_over_folds": float(np.mean(src_coef)),
             "control_KM_auc_B0": auc_control, "control_E04_scores_reproduced": True}
for c in CELLS:
    obs[f"s1_balanced_J_{c}"] = float(bal.loc[c, "balanced_J"])
    obs[f"s1_J_unselected_{c}"] = float(bal.loc[c, "unselected"])
    obs[f"s1_J_enriched_{c}"] = float(bal.loc[c, "enriched"])
    for src in ("unselected", "enriched"):
        r = within[(within.cell == c) & (within.source == src)].iloc[0]
        obs[f"s1_{src}_auc_{c}"] = float(r.auc)
        obs[f"s1_{src}_sens_{c}"] = float(r.flag_sens)
        obs[f"s1_{src}_spec_{c}"] = float(r.flag_spec)
    r = km_tab[km_tab.cell == c].iloc[0]
    obs[f"km_J_{c}"], obs[f"km_auc_{c}"] = float(r.J), float(r.auc)
    obs[f"km_sens_{c}"], obs[f"km_spec_{c}"] = float(r.flag_sens), float(r.flag_spec)
    obs[f"km_false_alarms_{c}"] = int(r.n_false_alarms)
    obs[f"km_threshold_{c}"] = float(r.threshold)
for c in CELLS[1:]:
    d = deltas[deltas.cell == c].set_index("metric")
    j = d.loc["balanced_J"]
    cond_i = bool(j.difference_vs_B0 >= 0.02 and j.ci95_low > 0)
    cond_ii = bool(d.loc["auc_unselected"].difference_vs_B0 >= -0.01 and d.loc["auc_enriched"].difference_vs_B0 >= -0.01)
    cond_iii = bool(obs[f"km_J_{c}"] >= obs["km_J_B0"])
    obs[f"{c}_delta_balanced_J"] = float(j.difference_vs_B0)
    obs[f"{c}_delta_balanced_J_ci_low"], obs[f"{c}_delta_balanced_J_ci_high"] = float(j.ci95_low), float(j.ci95_high)
    for extra in ("J_unselected", "J_enriched", "auc_unselected", "auc_enriched"):
        obs[f"{c}_delta_{extra}"] = float(d.loc[extra].difference_vs_B0)
        obs[f"{c}_delta_{extra}_ci_low"], obs[f"{c}_delta_{extra}_ci_high"] = float(d.loc[extra].ci95_low), float(d.loc[extra].ci95_high)
    obs[f"{c}_rule_i_balanced_J_rise"], obs[f"{c}_rule_ii_no_auc_loss"], obs[f"{c}_rule_iii_km_J_not_lower"] = cond_i, cond_ii, cond_iii
    obs[f"{c}_supported"] = bool(cond_i and cond_ii and cond_iii)
obs["any_cell_supported"] = bool(any(obs[f"{c}_supported"] for c in CELLS[1:]))
for _, r in c11_case.iterrows():
    tag = "unselected" if r.source.startswith("unselected") else "enriched"
    obs[f"c11a_{tag}_n"] = int(r.n)
    obs[f"c11a_{tag}_mean_p_current"], obs[f"c11a_{tag}_mean_p_M1"] = float(r.mean_p_current), float(r.mean_p_M1_reference_level)
    for c in CELLS:
        obs[f"c11a_{tag}_flag_rate_{c}"] = float(r[f"flag_rate_{c}"])
for _, r in calibration.iterrows():
    obs[f"ece_{r.source.split()[0]}_{'M1' if r.model.startswith('M1') else 'current'}"] = float(r.ece)
for cut in (0.75, 0.1):
    for c in CELLS:
        for lab, tag in (("S1 pooled", "s1"), ("External KM", "km")):
            r = who_tab[(who_tab.cut == cut) & (who_tab.cell == c) & (who_tab.group == lab)].iloc[0]
            obs[f"who{cut}_{tag}_sens_{c}"], obs[f"who{cut}_{tag}_spec_{c}"] = float(r.sens), float(r.spec)

write_result(
    "source_confounding", "e40_source_adjusted", obs,
    tables={"within_source": within, "differences_vs_B0": deltas, "km_confirmation": km_tab, "calibration": calibration,
            "c11a_alone_case": c11_case, "who_agreement": who_tab, "bootstrap_balanced_J": pd.DataFrame(
                {c: boot[c][:, 0] for c in CELLS})},
    method="S1 patient-grouped five folds, nested calibration, grid of four cells: current or source-adjusted model "
           "(M1: one is_NICD column, scored at 0) with a pooled or balanced (T1) Youden point. Within-source metrics, "
           "patient bootstrap (500, seed 1) of differences against B0, calibration per source, a c-11a-alone case "
           "study, KM confirmation (refit on all training rows) and WHO agreement. Support rule fixed in D031.",
    interpretation="See the support flags. Supported does not mean adopted: production and its pinned artefacts are "
                   "unchanged and adoption needs the owner's approval. KM has 35 resistant isolates and is "
                   "confirmation only.",
    caveats="Binary flag only: lo and hi are not changed or evaluated. M1 adds a parameter; the synthetic study (E39) "
            "found a small AUC cost inside the unselected source. The balanced point averages two sources, so it is "
            "a convention (equal weight), not an optimum for any one lab. KM has undocumented assay and critical "
            "concentration. WHO agreement is not accuracy.",
    reproduce="python eval/e40_source_adjusted.py",
    supports="D031: does adjusting for the source help, and where.",
)
for k, v in obs.items():
    print(f"{k:46s} {v}")
for nm, tab in (("within_source", within.drop(columns="cell_label")), ("differences_vs_B0", deltas), ("km_confirmation", km_tab),
                ("calibration", calibration), ("c11a_alone_case", c11_case)):
    print("\n" + nm)
    print(tab.round(4).to_string(index=False))
