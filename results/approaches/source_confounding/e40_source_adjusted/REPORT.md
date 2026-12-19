# E40 · Source-adjusted model and balanced threshold

> **Approach:** `source_confounding` · **Test:** `e40_source_adjusted` · **DESCRIPTIVE •**

See the support flags. Supported does not mean adopted: production and its pinned artefacts are unchanged and adoption needs the owner's approval. KM has 35 resistant isolates and is confirmation only.

## Metrics

| Metric | Value |
|---|---|
| `replicates_bootstrap` | 500 |
| `source_coefficient_mean_over_folds` | 4.5632 |
| `control_KM_auc_B0` | 0.8682 |
| `s1_balanced_J_B0` | 0.6757 |
| `s1_J_unselected_B0` | 0.6255 |
| `s1_J_enriched_B0` | 0.7259 |
| `s1_unselected_auc_B0` | 0.8082 |
| `s1_unselected_sens_B0` | 0.6747 |
| `s1_unselected_spec_B0` | 0.9508 |
| `s1_enriched_auc_B0` | 0.9073 |
| `s1_enriched_sens_B0` | 0.8519 |
| `s1_enriched_spec_B0` | 0.8740 |
| `km_J_B0` | 0.6299 |
| `km_auc_B0` | 0.8682 |
| `km_sens_B0` | 0.8571 |
| `km_spec_B0` | 0.7728 |
| `km_false_alarms_B0` | 172 |
| `km_threshold_B0` | 0.0230 |
| `s1_balanced_J_B1` | 0.6795 |
| `s1_J_unselected_B1` | 0.6006 |
| `s1_J_enriched_B1` | 0.7583 |
| `s1_unselected_auc_B1` | 0.8082 |
| `s1_unselected_sens_B1` | 0.6386 |
| `s1_unselected_spec_B1` | 0.9621 |
| `s1_enriched_auc_B1` | 0.9073 |
| `s1_enriched_sens_B1` | 0.8161 |
| `s1_enriched_spec_B1` | 0.9423 |
| `km_J_B1` | 0.6395 |
| `km_auc_B1` | 0.8682 |
| `km_sens_B1` | 0.6857 |
| `km_spec_B1` | 0.9538 |
| `km_false_alarms_B1` | 35 |
| `km_threshold_B1` | 0.0638 |
| `s1_balanced_J_M1T0` | 0.7174 |
| `s1_J_unselected_M1T0` | 0.6311 |
| `s1_J_enriched_M1T0` | 0.8036 |
| `s1_unselected_auc_M1T0` | 0.7991 |
| `s1_unselected_sens_M1T0` | 0.6747 |
| `s1_unselected_spec_M1T0` | 0.9564 |
| `s1_enriched_auc_M1T0` | 0.9138 |
| `s1_enriched_sens_M1T0` | 0.8404 |
| `s1_enriched_spec_M1T0` | 0.9633 |
| `km_J_M1T0` | 0.7186 |
| `km_auc_M1T0` | 0.8657 |
| `km_sens_M1T0` | 0.7714 |
| `km_spec_M1T0` | 0.9472 |
| `km_false_alarms_M1T0` | 40 |
| `km_threshold_M1T0` | 0.0033 |
| `s1_balanced_J_M1T1` | 0.7181 |
| `s1_J_unselected_M1T1` | 0.6301 |
| `s1_J_enriched_M1T1` | 0.8062 |
| `s1_unselected_auc_M1T1` | 0.7991 |
| `s1_unselected_sens_M1T1` | 0.6747 |
| `s1_unselected_spec_M1T1` | 0.9554 |
| `s1_enriched_auc_M1T1` | 0.9138 |
| `s1_enriched_sens_M1T1` | 0.8429 |
| `s1_enriched_spec_M1T1` | 0.9633 |
| `km_J_M1T1` | 0.7186 |
| `km_auc_M1T1` | 0.8657 |
| `km_sens_M1T1` | 0.7714 |
| `km_spec_M1T1` | 0.9472 |
| `km_false_alarms_M1T1` | 40 |
| `km_threshold_M1T1` | 0.0033 |
| `B1_delta_balanced_J` | 0.0038 |
| `B1_delta_balanced_J_ci_low` | -0.0240 |
| `B1_delta_balanced_J_ci_high` | 0.0268 |
| `B1_delta_J_unselected` | -0.0248 |
| `B1_delta_J_unselected_ci_low` | -0.0706 |
| `B1_delta_J_unselected_ci_high` | 0.0115 |
| `B1_delta_J_enriched` | 0.0325 |
| `B1_delta_J_enriched_ci_low` | 0.0020 |
| `B1_delta_J_enriched_ci_high` | 0.0601 |
| `B1_delta_auc_unselected` | 0.0000 |
| `B1_delta_auc_unselected_ci_low` | 0.0000 |
| `B1_delta_auc_unselected_ci_high` | 0.0000 |
| `B1_delta_auc_enriched` | 0.0000 |
| `B1_delta_auc_enriched_ci_low` | 0.0000 |
| `B1_delta_auc_enriched_ci_high` | 0.0000 |
| `M1T0_delta_balanced_J` | 0.0417 |
| `M1T0_delta_balanced_J_ci_low` | 0.0272 |
| `M1T0_delta_balanced_J_ci_high` | 0.0572 |
| `M1T0_delta_J_unselected` | 0.0056 |
| `M1T0_delta_J_unselected_ci_low` | 0.0042 |
| `M1T0_delta_J_unselected_ci_high` | 0.0072 |
| `M1T0_delta_J_enriched` | 0.0777 |
| `M1T0_delta_J_enriched_ci_low` | 0.0499 |
| `M1T0_delta_J_enriched_ci_high` | 0.1089 |
| `M1T0_delta_auc_unselected` | -0.0092 |
| `M1T0_delta_auc_unselected_ci_low` | -0.0260 |
| `M1T0_delta_auc_unselected_ci_high` | 0.0077 |
| `M1T0_delta_auc_enriched` | 0.0065 |
| `M1T0_delta_auc_enriched_ci_low` | -0.0027 |
| `M1T0_delta_auc_enriched_ci_high` | 0.0146 |
| `M1T1_delta_balanced_J` | 0.0425 |
| `M1T1_delta_balanced_J_ci_low` | 0.0271 |
| `M1T1_delta_balanced_J_ci_high` | 0.0578 |
| `M1T1_delta_J_unselected` | 0.0046 |
| `M1T1_delta_J_unselected_ci_low` | 0.0028 |
| `M1T1_delta_J_unselected_ci_high` | 0.0062 |
| `M1T1_delta_J_enriched` | 0.0803 |
| `M1T1_delta_J_enriched_ci_low` | 0.0497 |
| `M1T1_delta_J_enriched_ci_high` | 0.1113 |
| `M1T1_delta_auc_unselected` | -0.0092 |
| `M1T1_delta_auc_unselected_ci_low` | -0.0260 |
| `M1T1_delta_auc_unselected_ci_high` | 0.0077 |
| `M1T1_delta_auc_enriched` | 0.0065 |
| `M1T1_delta_auc_enriched_ci_low` | -0.0027 |
| `M1T1_delta_auc_enriched_ci_high` | 0.0146 |
| `c11a_unselected_n` | 57 |
| `c11a_unselected_mean_p_current` | 0.0649 |
| `c11a_unselected_mean_p_M1` | 0.0019 |
| `c11a_unselected_flag_rate_B0` | 0.9825 |
| `c11a_unselected_flag_rate_B1` | 0.4561 |
| `c11a_unselected_flag_rate_M1T0` | 0.0000 |
| `c11a_unselected_flag_rate_M1T1` | 0.0000 |
| `c11a_enriched_n` | 45 |
| `c11a_enriched_mean_p_current` | 0.0621 |
| `c11a_enriched_mean_p_M1` | 0.0019 |
| `c11a_enriched_flag_rate_B0` | 0.9556 |
| `c11a_enriched_flag_rate_B1` | 0.4222 |
| `c11a_enriched_flag_rate_M1T0` | 0.0000 |
| `c11a_enriched_flag_rate_M1T1` | 0.0000 |
| `ece_unselected_current` | 0.0295 |
| `ece_unselected_M1` | 0.0019 |
| `ece_enriched_current` | 0.2733 |
| `ece_enriched_M1` | 0.0619 |
| `who0.75_s1_sens_B0` | 0.9982 |
| `who0.75_s1_spec_B0` | 0.9666 |
| `who0.75_km_sens_B0` | 1.0000 |
| `who0.75_km_spec_B0` | 0.7877 |
| `who0.75_s1_sens_B1` | 0.9807 |
| `who0.75_s1_spec_B1` | 0.9748 |
| `who0.75_km_sens_B1` | 1.0000 |
| `who0.75_km_spec_B1` | 0.9693 |
| `who0.75_s1_sens_M1T0` | 0.9982 |
| `who0.75_s1_spec_M1T0` | 0.9756 |
| `who0.75_km_sens_M1T0` | 1.0000 |
| `who0.75_km_spec_M1T0` | 0.9666 |
| `who0.75_s1_sens_M1T1` | 1.0000 |
| `who0.75_s1_spec_M1T1` | 0.9754 |
| `who0.75_km_sens_M1T1` | 1.0000 |
| `who0.75_km_spec_M1T1` | 0.9666 |
| `who0.1_s1_sens_B0` | 0.9937 |
| `who0.1_s1_spec_B0` | 0.9906 |
| `who0.1_km_sens_B0` | 1.0000 |
| `who0.1_km_spec_B0` | 0.8203 |
| `who0.1_s1_sens_B1` | 0.9607 |
| `who0.1_s1_spec_B1` | 0.9958 |
| `who0.1_km_sens_B1` | 0.8710 |
| `who0.1_km_spec_B1` | 1.0000 |
| `who0.1_s1_sens_M1T0` | 0.9937 |
| `who0.1_s1_spec_M1T0` | 0.9999 |
| `who0.1_km_sens_M1T0` | 0.9677 |
| `who0.1_km_spec_M1T0` | 1.0000 |
| `who0.1_s1_sens_M1T1` | 0.9949 |
| `who0.1_s1_spec_M1T1` | 0.9999 |
| `who0.1_km_sens_M1T1` | 0.9677 |
| `who0.1_km_spec_M1T1` | 1.0000 |

- **control_E04_scores_reproduced:** `True`
- **B1_rule_i_balanced_J_rise:** `False`
- **B1_rule_ii_no_auc_loss:** `True`
- **B1_rule_iii_km_J_not_lower:** `True`
- **B1_supported:** `False`
- **M1T0_rule_i_balanced_J_rise:** `True`
- **M1T0_rule_ii_no_auc_loss:** `True`
- **M1T0_rule_iii_km_J_not_lower:** `True`
- **M1T0_supported:** `True`
- **M1T1_rule_i_balanced_J_rise:** `True`
- **M1T1_rule_ii_no_auc_loss:** `True`
- **M1T1_rule_iii_km_J_not_lower:** `True`
- **M1T1_supported:** `True`
- **any_cell_supported:** `True`

## Method
S1 patient-grouped five folds, nested calibration, grid of four cells: current or source-adjusted model (M1: one is_NICD column, scored at 0) with a pooled or balanced (T1) Youden point. Within-source metrics, patient bootstrap (500, seed 1) of differences against B0, calibration per source, a c-11a-alone case study, KM confirmation (refit on all training rows) and WHO agreement. Support rule fixed in D031.

## Novelty claim
D031: does adjusting for the source help, and where.

## Caveats / negative results
Binary flag only: lo and hi are not changed or evaluated. M1 adds a parameter; the synthetic study (E39) found a small AUC cost inside the unselected source. The balanced point averages two sources, so it is a convention (equal weight), not an optimum for any one lab. KM has undocumented assay and critical concentration. WHO agreement is not accuracy.

## Reproduce
```bash
python eval/e40_source_adjusted.py
```

## Provenance
- **Date (UTC):** 2026-12-19T05:18:59.190418+00:00
- **Git commit:** a485da2
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `within_source.csv`
- `differences_vs_B0.csv`
- `km_confirmation.csv`
- `calibration.csv`
- `c11a_alone_case.csv`
- `who_agreement.csv`
- `bootstrap_balanced_J.csv`
