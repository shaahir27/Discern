# E35 · Deferral Candidates

> **Approach:** `who_agreement` · **Test:** `e35_deferral_candidates` · **DESCRIPTIVE •**

Which resolution of the deferrals improves real accuracy without adding false resistant calls. WHO agreement alone is not used, because C1 copies WHO.

## Metrics

- **C1_S1_pooled_G1_spec_drop_ok:** `True`
- **C1_S1_pooled_G2_sens_not_lower:** `True`
- **C1_S1_pooled_G3_fewer_U:** `True`
- **C1_S1_CRyPTIC_G1_spec_drop_ok:** `True`
- **C1_S1_CRyPTIC_G2_sens_not_lower:** `True`
- **C1_S1_CRyPTIC_G3_fewer_U:** `True`
- **C1_all_gates_pass:** `True`
- **C2_S1_pooled_G1_spec_drop_ok:** `True`
- **C2_S1_pooled_G2_sens_not_lower:** `True`
- **C2_S1_pooled_G3_fewer_U:** `True`
- **C2_S1_CRyPTIC_G1_spec_drop_ok:** `True`
- **C2_S1_CRyPTIC_G2_sens_not_lower:** `True`
- **C2_S1_CRyPTIC_G3_fewer_U:** `True`
- **C2_all_gates_pass:** `True`

## Method
Catalogue deferrals (U) resolved two ways: C1 WHO v2 call at 0.1, C2 model p vs fold lo/hi. S1 patient-grouped out-of-fold; external cohort with production artefacts. Judged against the laboratory result; WHO agreement shown for information. Locked in D029 before the run.

## Novelty claim
Diagnosis and options for the R2 final-call miss (D029).

## Caveats / negative results
WHO v2 may include these CRyPTIC isolates, so C1 is optimistic on S1. External cohort has 35 resistant isolates. No production change.

## Reproduce
```bash
python eval/e35_deferral_candidates.py
```

## Provenance
- **Date (UTC):** 2026-12-19T04:21:09.872983+00:00
- **Git commit:** a485da2
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `candidates.csv`
