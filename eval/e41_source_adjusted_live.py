"""E41: the source-adjusted model (M1) as a switchable live option, and the D013 check (docs/DECISIONS.md D033).

Builds models/lr_model/bdq_lr_m1.joblib (+ bdq_lr_m1.json) beside the golden artefacts, which are not touched.
Rules fixed in D033 before this run:
  * D013 as written: S1 pooled AUC above 0.91354 AND external (KM) AUC of at least 0.868183, both for the
    reference-level M1 score. Expected verdict, stated in advance: NOT met (E40 printed KM AUC 0.8657).
  * lo / hi: section 9 rules, unweighted, on the pooled reference-level inner out-of-fold scores (D033 addendum). The
    first rule in D033 item 5 (reweighted to the reference prevalence) was degenerate: lo = 0.9532, hi = 2.0. It is
    kept below as a descriptive number only.
  * Controls: golden scores reproduce E04 and the golden KM AUC reproduces 0.868183, or the run stops.
Everything learned (vocabulary, coefficients, calibrator, cut-offs) uses the training rows of its own fold only.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
import joblib
import numpy as np
import pandas as pd
import piezo
import yaml
from km_cohort import load_km_cohort
from sklearn.metrics import roc_auc_score

from discern.catalogue import apply_catalogue
from discern.features import design, sample_tables, vocab_from
from discern.model import fit_nested, score, thresholds
from discern.prevalence import adjust
from discern.results_io import _versions, write_result
from discern.source_adjust import (
    add_source_column,
    at_reference,
    balanced_youden,
    fit_nested_source,
    reference_prevalence,
    thresholds_at_prevalence,
)

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
raw, proc = Path(cfg["paths"]["raw"]), Path(cfg["paths"]["processed"])
models_dir = Path(cfg["paths"]["models"]) / "lr_model"
C, MAX_ITER = cfg["model"]["C"], cfg["model"]["max_iter"]
FRS_MIN, DBD = cfg["features"]["frs_min"], tuple(cfg["features"]["dbd_range"])
D013_S1_AUC, D013_KM_AUC, PINNED_KM_AUC = 0.91354, 0.868183, 0.868183
PREVALENCE_SHOWN = 0.05

s = pd.read_parquet(proc / "samples.parquet")
m = pd.read_parquet(proc / "mutations.parquet")
y, ids, g = s.y.to_numpy(), s.UNIQUEID.to_numpy(), s.SUBJID.to_numpy()
e = (s.SRC.to_numpy() == "NICD").astype(int)
folds = np.load(proc / "s1_folds.npy")
core, a = sample_tables(m, ids, FRS_MIN, DBD)
pi_pooled, pi_ref_all = float(y.mean()), reference_prevalence(y, e)

# ------------------------------------------------------------------ S1 outer folds
n = len(s)
p_base, p_ref = np.zeros(n), np.zeros(n)
lo_g, hi_g, lo_m, hi_m = (np.zeros(n) for _ in range(4))
th_e04 = pd.read_csv("results/models/lr_model/e04_s1_patient_cv/thresholds_per_fold.csv")
for k in range(5):
    te, tr = folds == k, folds != k
    X = design(core, a, vocab_from(core, tr, cfg["features"]["vocab_min_count"]), "F2").values
    fin, platt, _ = fit_nested(X[tr], y[tr], g[tr], C, MAX_ITER)
    _, p_base[te] = score(fin, platt, X[te])
    lo_g[te], hi_g[te] = float(th_e04.iloc[k]["lo"]), float(th_e04.iloc[k]["hi"])
    Xs = add_source_column(X, e)
    fin2, platt2, _own, poof_ref = fit_nested_source(Xs[tr], y[tr], g[tr], C, MAX_ITER)
    _, p_ref[te] = score(fin2, platt2, at_reference(Xs[te]))
    th = thresholds(poof_ref, y[tr], cfg["thresholds"]["npv_target"], cfg["thresholds"]["ppv_target"],
                    cfg["thresholds"]["min_rows"])
    lo_m[te], hi_m[te] = th["lo"], th["hi"]
    print(f"fold {k}: golden lo/hi {lo_g[te][0]:.4f}/{hi_g[te][0]:.4f}   M1 lo/hi {th['lo']:.4f}/{th['hi']:.4f}", flush=True)

oof = pd.read_parquet("results/oof_predictions.parquet").set_index("UNIQUEID").loc[ids]
assert np.allclose(p_base, oof.p.to_numpy(), atol=1e-9), "golden scores differ from the saved E04 scores"
cat_s1 = oof.cat_call.to_numpy()

# ------------------------------------------------------------------ production fits on all training rows
vocab_all = vocab_from(core, np.ones(n, bool), cfg["features"]["vocab_min_count"])
golden = joblib.load(models_dir / "bdq_lr.joblib")
assert list(golden["vocab"]) == list(vocab_all), "vocabulary differs from the golden artefact"
X_all = design(core, a, vocab_all, "F2").values
Xs_all = add_source_column(X_all, e)
fin_m1, platt_m1, _own_all, poof_ref_all = fit_nested_source(Xs_all, y, g, C, MAX_ITER)
th_prod = thresholds(poof_ref_all, y, cfg["thresholds"]["npv_target"], cfg["thresholds"]["ppv_target"],
                     cfg["thresholds"]["min_rows"])
th_prod = {"lo": th_prod["lo"], "hi": th_prod["hi"]}
t_bin_m1 = balanced_youden(poof_ref_all, y, e)
th_reweighted = thresholds_at_prevalence(poof_ref_all, y, pi_ref_all)   # the first, degenerate rule: descriptive only

# ------------------------------------------------------------------ external cohort (D013 half 2 and effect on KM)
km, mk = load_km_cohort(Path("data/external_cryptic_v34"), proc)
ykm = km.y.to_numpy()
core_k, a_k = sample_tables(mk, km.UNIQUEID.to_numpy(), FRS_MIN, DBD)
X_km = design(core_k, a_k, vocab_all, "F2").values
_, p_km_g = score(golden["final"], golden["platt"], X_km)
_, p_km_m = score(fin_m1, platt_m1, at_reference(add_source_column(X_km, np.zeros(len(km)))))
auc_km_g, auc_km_m = float(roc_auc_score(ykm, p_km_g)), float(roc_auc_score(ykm, p_km_m))
assert abs(auc_km_g - PINNED_KM_AUC) < 1e-5, f"golden KM AUC {auc_km_g} != pinned {PINNED_KM_AUC}"
prod_rc = piezo.ResistanceCatalogue(str(models_dir / "catalogue_bdq.csv"))
cat_km = apply_catalogue(prod_rc, km[["UNIQUEID", "y"]], mk, frs_min=FRS_MIN)

auc_s1_g, auc_s1_m = float(roc_auc_score(y, p_base)), float(roc_auc_score(y, p_ref))
d013 = {"s1_auc_golden": auc_s1_g, "s1_auc_m1": auc_s1_m, "km_auc_golden": auc_km_g, "km_auc_m1": auc_km_m,
        "s1_half_met": bool(auc_s1_m > D013_S1_AUC), "km_half_met": bool(auc_km_m >= D013_KM_AUC)}
d013["met"] = bool(d013["s1_half_met"] and d013["km_half_met"])

# ------------------------------------------------------------------ the artefact (golden files untouched)
u_p = p_ref[cat_s1 == "U"]              # S1 held-out reference-level scores of catalogue-U samples (queue-rank scale)
golden_hash = hashlib.sha256((models_dir / "bdq_lr.joblib").read_bytes()).hexdigest()
joblib.dump({"final": fin_m1, "platt": platt_m1, "thresholds": {**th_prod, "t_bin": float(t_bin_m1)},
             "pi_ref": pi_ref_all, "u_p": u_p, "source_column": "is_NICD", "n_features": int(Xs_all.shape[1])},
            models_dir / "bdq_lr_m1.joblib")
meta = {"model": "lr_model_m1", "decision": "D033", "default": "off",
        "switch": "enhanced.source_adjusted_model in config.yaml", "scored_at": "is_NICD = 0 (unselected source)",
        "pi_ref": pi_ref_all, "pi_pooled": pi_pooled, "n_samples": int(n),
        "n_unselected": int((e == 0).sum()), "n_resistant_unselected": int(y[e == 0].sum()),
        "thresholds": {**th_prod, "t_bin": float(t_bin_m1)}, "thresholds_reweighted_rule_degenerate_descriptive": th_reweighted,
        "d013": d013, "golden_artefact_sha256": golden_hash, "package_versions": _versions()}
(models_dir / "bdq_lr_m1.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


# ------------------------------------------------------------------ descriptive effect of the switch
def disagreements(label, group, cat, p, lo, hi, yy, mask=None):
    mask = np.ones(len(yy), bool) if mask is None else mask
    s_hi = mask & (cat == "S") & (p >= hi)
    r_lo = mask & (cat == "R") & (p <= lo)
    return [{"cohort": label, "group": group, "kind": "catalogue S, model at or above hi",
             "n": int(s_hi.sum()), "n_lab_resistant": int(yy[s_hi].sum())},
            {"cohort": label, "group": group, "kind": "catalogue R, model at or below lo",
             "n": int(r_lo.sum()), "n_lab_resistant": int(yy[r_lo].sum())}]


rows = []
src = s.SRC.to_numpy()
for model, p, lo, hi in (("golden", p_base, lo_g, hi_g), ("source-adjusted", p_ref, lo_m, hi_m)):
    for grp, mask in (("pooled", None), ("CRyPTIC", src == "CRyPTIC"), ("NICD", src == "NICD")):
        rows += [{"model": model, **r} for r in disagreements("S1 held-out", grp, cat_s1, p, lo, hi, y, mask)]
for model, p, th in (("golden", p_km_g, golden["thresholds"]), ("source-adjusted", p_km_m, th_prod)):
    rows += [{"model": model, **r} for r in disagreements("External KM", "pooled", cat_km, p, th["lo"], th["hi"], ykm)]
effect = pd.DataFrame(rows)

vs = m[(~m.IS_SYN) & (~m.IS_NULL) & (m.FRSf >= FRS_MIN) & m.GENE.isin(["Rv0678", "pepQ", "atpE"])]
c11 = set(vs[vs.MUT == "Rv0678@c-11a"].UNIQUEID) - set(vs[vs.MUT != "Rv0678@c-11a"].UNIQUEID)
is_c11 = np.isin(ids, list(c11))
case = []
for name, sel in (("CRyPTIC (unselected)", is_c11 & (e == 0)), ("NICD (enriched)", is_c11 & (e == 1))):
    case.append({"source": name, "n": int(sel.sum()), "n_resistant": int(y[sel].sum()),
                 "mean_p_golden_at_5pct": float(adjust(p_base[sel], pi_pooled, PREVALENCE_SHOWN).mean()),
                 "mean_p_m1_at_5pct": float(adjust(p_ref[sel], pi_ref_all, PREVALENCE_SHOWN).mean())})
case = pd.DataFrame(case)

# ------------------------------------------------------------------ register
obs: dict = {"pi_ref": pi_ref_all, "pi_pooled": pi_pooled, "control_golden_E04_reproduced": True,
             "control_golden_KM_auc": auc_km_g, "d013_s1_auc_threshold": D013_S1_AUC, "d013_km_auc_threshold": D013_KM_AUC}
obs.update({f"d013_{k}": v for k, v in d013.items()})
obs["d013_expected_verdict_was_not_met"] = True
for tag, th in (("production", th_prod),):
    obs[f"m1_{tag}_lo"], obs[f"m1_{tag}_hi"], obs["m1_production_t_bin"] = th["lo"], th["hi"], float(t_bin_m1)
obs["golden_production_lo"], obs["golden_production_hi"] = float(golden["thresholds"]["lo"]), float(golden["thresholds"]["hi"])
obs["m1_reweighted_rule_lo_descriptive"], obs["m1_reweighted_rule_hi_descriptive"] = th_reweighted["lo"], th_reweighted["hi"]
for _, r in effect.iterrows():
    key = f"{r.cohort.split()[0].lower()}_{r.group.lower()}_{r.model.split('-')[0]}_{'S_hi' if 'S,' in r.kind else 'R_lo'}"
    obs[f"{key}_n"], obs[f"{key}_lab_resistant"] = int(r.n), int(r.n_lab_resistant)
for _, r in case.iterrows():
    tag = r.source.split()[0].lower()
    obs[f"c11a_{tag}_n"], obs[f"c11a_{tag}_mean_p_golden_at_5pct"] = int(r.n), float(r.mean_p_golden_at_5pct)
    obs[f"c11a_{tag}_mean_p_m1_at_5pct"] = float(r.mean_p_m1_at_5pct)

write_result(
    "source_confounding", "e41_source_adjusted_live", obs,
    tables={"effect_of_switch": effect, "c11a_alone": case,
            "d013_check": pd.DataFrame([{"half": "S1 pooled AUC", "threshold": D013_S1_AUC, "golden": auc_s1_g,
                                         "source_adjusted": auc_s1_m, "met": d013["s1_half_met"]},
                                        {"half": "External (KM) AUC", "threshold": D013_KM_AUC, "golden": auc_km_g,
                                         "source_adjusted": auc_km_m, "met": d013["km_half_met"]}])},
    method="D033. Source-adjusted model (is_NICD column scored at 0) built on all 11,868 samples with the golden "
           "vocabulary, C and nested calibration. Cut-offs lo/hi by the unchanged section 9 rules on the pooled reference-level "
           "inner out-of-fold scores (the reweighted rule first fixed in D033 was degenerate, see the addendum). D013 applied as written. "
           "Effect of the switch counted on S1 held-out folds (cut-offs from each training fold) and on the external cohort.",
    interpretation="The D013 verdict is in obs (d013_met). The switch stays off by default whatever the effect table shows. "
                   "The effect table is descriptive: it counts how many samples would raise MODEL_DISAGREES and how many "
                   "of those are lab-resistant. It does not choose between the models.",
    caveats="Not an independent test: the idea came from the external cohort's false alarms. The external cohort has 35 "
            "resistant isolates. The final call, evidence and other warnings are identical with the switch on or off. "
            "External catalogue calls here are catalogue-only (the loss-of-function rule is not applied).",
    reproduce="python eval/e41_source_adjusted_live.py",
    supports="D033: whether the source-adjusted model may become the default (D013) and what the switch changes.",
)
for k, v in obs.items():
    print(f"{k:56s} {v}")
print(effect.to_string(index=False))
print(case.round(5).to_string(index=False))
