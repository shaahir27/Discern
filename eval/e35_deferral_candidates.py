"""E35: two candidate ways to resolve the catalogue's deferrals, judged against the laboratory result.

Locked in docs/DECISIONS.md D029 before this script was run. Candidates (parameters fixed, none tuned):
  C1 WHO back-off   : catalogue U -> WHO v2 call at allele fraction 0.1 if that call is R or S
  C2 model resolves : catalogue U -> R if p >= hi, S if p <= lo (thresholds of the fold / production)
Gates, S1 pooled and CRyPTIC only, against the current catalogue (lab reference):
  G1 spec among firm calls falls by <= 0.010   G2 sens with U as S does not fall   G3 number of U falls
Nothing here changes production. Adopting a candidate is a separate decision.
"""
import sys
from pathlib import Path

sys.path.insert(0, "src")
import joblib
import numpy as np
import pandas as pd
import piezo
import yaml
from km_cohort import load_km_cohort

from discern.catalogue import apply_catalogue, who_as_is
from discern.features import design, sample_tables
from discern.metrics import agreement_with_reference, ternary_metrics
from discern.model import score
from discern.results_io import write_result

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
raw, proc = Path(cfg["paths"]["raw"]), Path(cfg["paths"]["processed"])
models_dir = Path(cfg["paths"]["models"]) / "lr_model"
who_rc = piezo.ResistanceCatalogue(str(raw / "catalogues/WHOv2/NC_000962.3_WHO-UCN-TB-2023.5_v2.0_GARC1_RFUS.csv"))


def candidates(cat, who01, p, lo, hi):
    cat = np.asarray(cat, dtype=object)
    u = cat == "U"
    c1 = cat.copy()
    c1[u & (who01 != "U")] = who01[u & (who01 != "U")]
    c2 = cat.copy()
    c2[u & (p >= hi)] = "R"
    c2[u & (p <= lo)] = "S"
    return {"current catalogue": cat, "C1 WHO back-off": c1, "C2 model resolves U": c2}


rows = []


def evaluate(cohort, y, calls_by_name, who075):
    for name, calls in calls_by_name.items():
        lab = ternary_metrics(y, calls)
        agree = agreement_with_reference(who075, calls == "R", calls == "S", cohort)
        r_calls = calls == "R"
        rows.append({
            "cohort": cohort, "candidate": name, "n": len(y),
            "n_U": lab["n_U"], "n_U_resistant": lab["n_U_resistant"], "firm": lab["firm"],
            "lab_sens_firm": lab["sens_firm"], "lab_spec_firm": lab["spec_firm"],
            "lab_sens_U_as_S": lab["sens_U_as_S"], "lab_spec_U_as_S": lab["spec_U_as_S"],
            "n_R_calls": int(r_calls.sum()), "R_calls_lab_resistant": int((r_calls & (y == 1)).sum()),
            "who_agree_sens": agree["sens"], "who_agree_sens_lo": agree["sens_lo"], "who_agree_sens_hi": agree["sens_hi"],
            "who_agree_spec": agree["spec"], "who_agree_spec_lo": agree["spec_lo"], "who_agree_spec_hi": agree["spec_hi"],
        })


# ------------------------------------------------------------------ S1 out-of-fold
s = pd.read_parquet(proc / "samples.parquet")
m = pd.read_parquet(proc / "mutations.parquet")
oof = pd.read_parquet("results/oof_predictions.parquet").reset_index(drop=True)
s = s.set_index("UNIQUEID").loc[oof.UNIQUEID].reset_index()
th = pd.read_csv("results/models/lr_model/e04_s1_patient_cv/thresholds_per_fold.csv")
lo = oof.fold.map(lambda k: float(th.iloc[int(k)]["lo"])).to_numpy()
hi = oof.fold.map(lambda k: float(th.iloc[int(k)]["hi"])).to_numpy()
who01, _ = who_as_is(who_rc, s, m, 0.1)
who075, _ = who_as_is(who_rc, s, m, 0.75)
cand = candidates(oof.cat_call.to_numpy(), who01, oof.p.to_numpy(), lo, hi)
y = oof.y.to_numpy()
src = oof.SRC.to_numpy()
evaluate("S1 pooled", y, cand, who075)
for label in ("CRyPTIC", "NICD"):
    sel = src == label
    evaluate(f"S1 {label}", y[sel], {k: v[sel] for k, v in cand.items()}, who075[sel])

# ------------------------------------------------------------------ external KM cohort (production artefacts)
km, mk = load_km_cohort(Path("data/external_cryptic_v34"), proc)
s_ext = km[["UNIQUEID", "y"]].copy()
prod_rc = piezo.ResistanceCatalogue(str(models_dir / "catalogue_bdq.csv"))
km_cat = apply_catalogue(prod_rc, s_ext, mk, frs_min=cfg["features"]["frs_min"])
art = joblib.load(models_dir / "bdq_lr.joblib")
core, a = sample_tables(mk, km.UNIQUEID.values, art["frs_min"], tuple(art["dbd"]))
_, P = score(art["final"], art["platt"], design(core, a, art["vocab"], "F2").values)
km_who01, _ = who_as_is(who_rc, s_ext, mk, 0.1)
km_who075, _ = who_as_is(who_rc, s_ext, mk, 0.75)
km_cand = candidates(km_cat, km_who01, P, art["thresholds"]["lo"], art["thresholds"]["hi"])
evaluate("External KM cohort", km.y.to_numpy(), km_cand, km_who075)

table = pd.DataFrame(rows)

# ------------------------------------------------------------------ gates (pre-registered)
obs: dict = {}
for name in ("C1 WHO back-off", "C2 model resolves U"):
    tag = name.split()[0]
    gate_ok = True
    for cohort in ("S1 pooled", "S1 CRyPTIC"):
        b = table[(table.cohort == cohort) & (table.candidate == "current catalogue")].iloc[0]
        c = table[(table.cohort == cohort) & (table.candidate == name)].iloc[0]
        g1 = bool(b.lab_spec_firm - c.lab_spec_firm <= 0.010)
        g2 = bool(c.lab_sens_U_as_S >= b.lab_sens_U_as_S)
        g3 = bool(c.n_U < b.n_U)
        obs[f"{tag}_{cohort.replace(' ', '_')}_G1_spec_drop_ok"] = g1
        obs[f"{tag}_{cohort.replace(' ', '_')}_G2_sens_not_lower"] = g2
        obs[f"{tag}_{cohort.replace(' ', '_')}_G3_fewer_U"] = g3
        gate_ok &= g1 and g2 and g3
    obs[f"{tag}_all_gates_pass"] = bool(gate_ok)

write_result(
    "who_agreement", "e35_deferral_candidates", obs, tables={"candidates": table},
    method="Catalogue deferrals (U) resolved two ways: C1 WHO v2 call at 0.1, C2 model p vs fold lo/hi. S1 patient-grouped "
           "out-of-fold; external cohort with production artefacts. Judged against the laboratory result; WHO "
           "agreement shown for information. Locked in D029 before the run.",
    interpretation="Which resolution of the deferrals improves real accuracy without adding false resistant calls. "
                   "WHO agreement alone is not used, because C1 copies WHO.",
    caveats="WHO v2 may include these CRyPTIC isolates, so C1 is optimistic on S1. External cohort has 35 resistant "
            "isolates. No production change.",
    reproduce="python eval/e35_deferral_candidates.py",
    supports="Diagnosis and options for the R2 final-call miss (D029).",
)
pd.set_option("display.width", 250)
print(table.round(3).to_string(index=False))
print(obs)
