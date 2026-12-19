# E39 · Synthetic test bed for the pipeline

> **Approach:** `source_confounding` · **Test:** `e39_synthetic_pipeline` · **DESCRIPTIVE •**

Method behaviour under stated assumptions only. S-1 checks that the pipeline recovers a known answer without selection. S-2 shows what a source-confounded table does to a neutral variant and what M1 and T1 change. S-3 checks that M1 does no harm when only the intercept differs.

## Metrics

| Metric | Value |
|---|---|
| `replicates` | 20 |
| `bayes_auc_unselected` | 0.8357 |
| `bayes_J_unselected` | 0.6646 |
| `s1_auc_mean` | 0.8052 |
| `s1_auc_gap_to_bayes` | 0.0305 |
| `s1_ece_mean` | 0.0012 |
| `s1_J_mean` | 0.6495 |
| `s2_neutral_true_p_unselected` | 0.0040 |
| `s2_neutral_mean_p_base` | 0.0997 |
| `s2_neutral_mean_p_m1` | 0.0034 |
| `s2_neutral_flag_rate_B0` | 1.0000 |
| `s2_neutral_flag_rate_B1` | 0.2785 |
| `s2_neutral_flag_rate_M1T0` | 0.6378 |
| `s2_neutral_flag_rate_M1T1` | 0.0000 |
| `s2_source_coef_mean` | 4.3854 |
| `s3_auc_unselected_base` | 0.8164 |
| `s3_auc_unselected_m1` | 0.8034 |
| `s2_unselected_auc_B0` | 0.8195 |
| `s2_unselected_spec_B0` | 0.9591 |
| `s2_unselected_sens_B0` | 0.6959 |
| `s2_unselected_J_B0` | 0.6550 |
| `s2_unselected_auc_B1` | 0.8195 |
| `s2_unselected_spec_B1` | 0.9664 |
| `s2_unselected_sens_B1` | 0.6896 |
| `s2_unselected_J_B1` | 0.6560 |
| `s2_unselected_auc_M1T0` | 0.8103 |
| `s2_unselected_spec_M1T0` | 0.9625 |
| `s2_unselected_sens_M1T0` | 0.6926 |
| `s2_unselected_J_M1T0` | 0.6551 |
| `s2_unselected_auc_M1T1` | 0.8103 |
| `s2_unselected_spec_M1T1` | 0.9677 |
| `s2_unselected_sens_M1T1` | 0.6906 |
| `s2_unselected_J_M1T1` | 0.6584 |
| `diag_s1_gap_to_bayes_x1` | 0.0431 |
| `diag_s1_n_resistant_x1` | 83.6667 |
| `diag_s1_gap_to_bayes_x4` | 0.0110 |
| `diag_s1_n_resistant_x4` | 364.6667 |
| `diag_s1_gap_to_bayes_x16` | 0.0026 |
| `diag_s1_n_resistant_x16` | 1449.6667 |
| `diag_s1_gap_to_bayes_x64` | 0.0028 |
| `diag_s1_n_resistant_x64` | 5734.6667 |
| `diag_s3_gap_to_bayes_B0_x64` | 0.0005 |
| `diag_s3_gap_to_bayes_M1T0_x64` | 0.0035 |
| `s2_paired_auc_M1T0_minus_B0_mean` | -0.0092 |
| `s2_paired_auc_M1T0_minus_B0_se` | 0.0036 |
| `s3_paired_auc_M1T0_minus_B0_mean` | -0.0130 |
| `s3_paired_auc_M1T0_minus_B0_se` | 0.0036 |

- **s1_check_auc_within_0.01:** `False`
- **s1_check_ece_below_0.02:** `True`
- **s3_check_m1_auc_within_0.01:** `False`
- **s2_bayes_flagged_neutral:** `False`

## Method
Synthetic two-source generator with known class probabilities (discern.synthetic; parameters locked in D031). 20 replicates per scenario, patient-grouped five-fold, the production fit_nested and thresholds, candidate M1 (source indicator, scored at 0) and T1 (balanced Youden). Truth computed exactly.

## Novelty claim
D031: where the pipeline is sound and where source confounding bites.

## Caveats / negative results
Synthetic data. The generator's confounding of the neutral class is stronger than the real c-11a pattern (pooled resistant rate about 16% against a 7% pooled baseline, against 8.8% against 7.3% in the real data), so effect sizes here must not be read as real-data effects. One variant per isolate, no allele fractions, no site structure.

## Reproduce
```bash
python eval/e39_synthetic_pipeline.py
```

## Provenance
- **Date (UTC):** 2026-12-19T05:18:21.402260+00:00
- **Git commit:** a485da2
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `summary_by_cell.csv`
- `per_replicate.csv`
- `neutral_class.csv`
- `truth.csv`
- `posthoc_diagnostic.csv`
