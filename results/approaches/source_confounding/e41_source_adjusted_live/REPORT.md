# E41 · Source-adjusted model as a live option, and the D013 check

> **Approach:** `source_confounding` · **Test:** `e41_source_adjusted_live` · **DESCRIPTIVE •**

The D013 verdict is in obs (d013_met). The switch stays off by default whatever the effect table shows. The effect table is descriptive: it counts how many samples would raise MODEL_DISAGREES and how many of those are lab-resistant. It does not choose between the models.

## Metrics

| Metric | Value |
|---|---|
| `pi_ref` | 0.0078 |
| `pi_pooled` | 0.0730 |
| `control_golden_KM_auc` | 0.8682 |
| `d013_s1_auc_threshold` | 0.9135 |
| `d013_km_auc_threshold` | 0.8682 |
| `d013_s1_auc_golden` | 0.9085 |
| `d013_s1_auc_m1` | 0.9021 |
| `d013_km_auc_golden` | 0.8682 |
| `d013_km_auc_m1` | 0.8657 |
| `m1_production_lo` | 0.0050 |
| `m1_production_hi` | 0.1716 |
| `m1_production_t_bin` | 0.0033 |
| `golden_production_lo` | 0.0549 |
| `golden_production_hi` | 0.7273 |
| `m1_reweighted_rule_lo_descriptive` | 0.9532 |
| `m1_reweighted_rule_hi_descriptive` | 2.0000 |
| `s1_pooled_golden_S_hi_n` | 0 |
| `s1_pooled_golden_S_hi_lab_resistant` | 0 |
| `s1_pooled_golden_R_lo_n` | 5 |
| `s1_pooled_golden_R_lo_lab_resistant` | 2 |
| `s1_cryptic_golden_S_hi_n` | 0 |
| `s1_cryptic_golden_S_hi_lab_resistant` | 0 |
| `s1_cryptic_golden_R_lo_n` | 3 |
| `s1_cryptic_golden_R_lo_lab_resistant` | 0 |
| `s1_nicd_golden_S_hi_n` | 0 |
| `s1_nicd_golden_S_hi_lab_resistant` | 0 |
| `s1_nicd_golden_R_lo_n` | 2 |
| `s1_nicd_golden_R_lo_lab_resistant` | 2 |
| `s1_pooled_source_S_hi_n` | 0 |
| `s1_pooled_source_S_hi_lab_resistant` | 0 |
| `s1_pooled_source_R_lo_n` | 7 |
| `s1_pooled_source_R_lo_lab_resistant` | 3 |
| `s1_cryptic_source_S_hi_n` | 0 |
| `s1_cryptic_source_S_hi_lab_resistant` | 0 |
| `s1_cryptic_source_R_lo_n` | 4 |
| `s1_cryptic_source_R_lo_lab_resistant` | 0 |
| `s1_nicd_source_S_hi_n` | 0 |
| `s1_nicd_source_S_hi_lab_resistant` | 0 |
| `s1_nicd_source_R_lo_n` | 3 |
| `s1_nicd_source_R_lo_lab_resistant` | 3 |
| `external_pooled_golden_S_hi_n` | 0 |
| `external_pooled_golden_S_hi_lab_resistant` | 0 |
| `external_pooled_golden_R_lo_n` | 1 |
| `external_pooled_golden_R_lo_lab_resistant` | 1 |
| `external_pooled_source_S_hi_n` | 0 |
| `external_pooled_source_S_hi_lab_resistant` | 0 |
| `external_pooled_source_R_lo_n` | 1 |
| `external_pooled_source_R_lo_lab_resistant` | 1 |
| `c11a_cryptic_n` | 57 |
| `c11a_cryptic_mean_p_golden_at_5pct` | 0.0444 |
| `c11a_cryptic_mean_p_m1_at_5pct` | 0.0127 |
| `c11a_nicd_n` | 45 |
| `c11a_nicd_mean_p_golden_at_5pct` | 0.0424 |
| `c11a_nicd_mean_p_m1_at_5pct` | 0.0129 |

- **control_golden_E04_reproduced:** `True`
- **d013_s1_half_met:** `False`
- **d013_km_half_met:** `False`
- **d013_met:** `False`
- **d013_expected_verdict_was_not_met:** `True`

## Method
D033. Source-adjusted model (is_NICD column scored at 0) built on all 11,868 samples with the golden vocabulary, C and nested calibration. Cut-offs lo/hi by the unchanged section 9 rules on the pooled reference-level inner out-of-fold scores (the reweighted rule first fixed in D033 was degenerate, see the addendum). D013 applied as written. Effect of the switch counted on S1 held-out folds (cut-offs from each training fold) and on the external cohort.

## Novelty claim
D033: whether the source-adjusted model may become the default (D013) and what the switch changes.

## Caveats / negative results
Not an independent test: the idea came from the external cohort's false alarms. The external cohort has 35 resistant isolates. The final call, evidence and other warnings are identical with the switch on or off. External catalogue calls here are catalogue-only (the loss-of-function rule is not applied).

## Reproduce
```bash
python eval/e41_source_adjusted_live.py
```

## Provenance
- **Date (UTC):** 2026-12-19T06:34:57.562456+00:00
- **Git commit:** c2252d2
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `effect_of_switch.csv`
- `c11a_alone.csv`
- `d013_check.csv`
