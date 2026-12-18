# E31 · Floor Aggregation Sweep

> **Approach:** `pillar1_posterior` · **Test:** `e31_floor_aggregation_sweep` · **DESCRIPTIVE •**

The lowest pooled log-loss decides among candidates. A candidate is promotable only with both halves of the D013 gate, and the golden floor of 0.10 and the maximum stay the default otherwise.

## Metrics

| Metric | Value |
|---|---|
| `control_auc` | 0.9085 |
| `control_logloss` | 0.1305 |
| `best_logloss` | 0.1255 |
| `best_logloss_gain_over_control` | 0.0050 |
| `control_km_auc` | 0.8682 |

- **best_candidate_by_logloss:** `AG1`
- **candidates_meeting_s1_gate:** `[]`
- **candidates_meeting_km_gate:** `['F02', 'F05', 'AG1', 'AG2']`
- **km_gate_evaluated:** `True`
- **promotable_candidates:** `[]`
- **any_candidate_promotable:** `False`

## Method
D020 experiment 7 under D024. Allele-fraction floors and the aggregation of distinct variants within a class, each changing one setting of the golden F2 model on the S1 patient-grouped folds with nested calibration.

## Novelty claim
Verify v3 section 12 experiment 7 and defect N5

## Caveats / negative results
S1 holds out patients, not sites. The KM cohort has 792 isolates and 35 resistant, with an undocumented assay and critical concentration, and its AUC carries a wide interval. A candidate is promotable only if it clears both halves of the D013 gate. Differences between candidates are small relative to patient-level sampling noise and carry no interval here.

## Reproduce
```bash
python eval/pillar1_candidates.py e31
```

## Provenance
- **Date (UTC):** 2026-12-18T14:11:50.331055+00:00
- **Git commit:** 03f7834
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `candidates.csv`
