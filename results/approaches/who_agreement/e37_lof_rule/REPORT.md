# E37 · Loss-of-function expert rule (C3)

> **Approach:** `who_agreement` · **Test:** `e37_lof_rule` · **DESCRIPTIVE •**

Tests whether the WHO-style loss-of-function rule, as the only addition to the data-driven catalogue, improves accuracy against the lab without adding R calls that fail Discern's own 0.80 definition.

## Metrics

| Metric | Value |
|---|---|
| `C3_CRyPTIC_added_R_calls` | 36 |
| `C3_CRyPTIC_added_R_lab_resistant` | 8 |
| `C3_CRyPTIC_added_R_resistant_share` | 0.2222 |

- **C3_S1_pooled_G1_spec_drop_ok:** `True`
- **C3_S1_pooled_G2_sens_not_lower:** `True`
- **C3_S1_pooled_G3_fewer_U:** `True`
- **C3_S1_CRyPTIC_G1_spec_drop_ok:** `True`
- **C3_S1_CRyPTIC_G2_sens_not_lower:** `True`
- **C3_S1_CRyPTIC_G3_fewer_U:** `True`
- **C3_G4_added_R_share_at_least_0.80:** `False`
- **C3_lab_gates_G1_G3_pass:** `True`
- **C3_all_gates_pass:** `False`

## Method
Per-fold cached catalogues (E03). Variant calls U that are frameshift or stop in Rv0678 or pepQ at allele fraction >= 0.1 become R; sample calls aggregate R>U>S. Baseline re-aggregation checked equal to the stored out-of-fold calls. Judged against the lab result. Locked in D030.

## Novelty claim
Root-cause test of the R2 final-call miss (D030).

## Caveats / negative results
Added after C1/C2 were seen (disclosed in D030). Rare truncating variants are about 17% lab-resistant in the unselected source, so G4 was expected to fail. External cohort has 35 resistant isolates. No production change.

## Reproduce
```bash
python eval/e37_lof_rule.py
```

## Provenance
- **Date (UTC):** 2026-12-19T06:05:50.975867+00:00
- **Git commit:** c2252d2
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `candidates.csv`
