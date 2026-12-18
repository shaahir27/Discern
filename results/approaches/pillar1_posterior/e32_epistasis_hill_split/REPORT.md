# E32 · Epistasis Hill Split

> **Approach:** `pillar1_posterior` · **Test:** `e32_epistasis_hill_split` · **DESCRIPTIVE •**

The D013 gate decides promotion. The golden features stay the default otherwise.

## Metrics

| Metric | Value |
|---|---|
| `control_auc` | 0.9085 |
| `control_logloss` | 0.1305 |
| `best_logloss` | 0.1237 |
| `best_logloss_gain_over_control` | 0.0068 |
| `control_km_auc` | 0.8682 |

- **best_candidate_by_logloss:** `H10`
- **candidates_meeting_s1_gate:** `[]`
- **candidates_meeting_km_gate:** `['H10', 'H25']`
- **km_gate_evaluated:** `True`
- **promotable_candidates:** `[]`
- **any_candidate_promotable:** `False`

## Method
D020 experiment 8 under D024. Asymmetric epistasis columns, a concave Hill allele-fraction response and the pepQ and atpE class split, each changing one setting of the golden F2 model on the S1 folds.

## Novelty claim
Verify v3 section 12 experiment 8 and defects N1 and N5

## Caveats / negative results
S1 holds out patients, not sites. The KM cohort has 792 isolates and 35 resistant, with an undocumented assay and critical concentration, and its AUC carries a wide interval. A candidate is promotable only if it clears both halves of the D013 gate. Differences between candidates are small relative to patient-level sampling noise and carry no interval here.

## Reproduce
```bash
python eval/pillar1_candidates.py e32
```

## Provenance
- **Date (UTC):** 2026-12-18T14:12:03.699812+00:00
- **Git commit:** 03f7834
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `candidates.csv`
