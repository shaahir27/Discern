# Source confounding and pipeline checks

> **Type:** analysis · **Approach:** `source_confounding` · **0/4 tests pass** ❌

## Tests in this approach

| Test | Status | Headline | Detail |
|---|---|---|---|
| E38 · Where the model struggles (error anatomy) | — | s1_pooled_n=11868 | [report](e38_error_anatomy/REPORT.md) |
| E39 · Synthetic test bed for the pipeline | — | replicates=20 | [report](e39_synthetic_pipeline/REPORT.md) |
| E40 · Source-adjusted model and balanced threshold | — | replicates_bootstrap=500 | [report](e40_source_adjusted/REPORT.md) |
| E41 · Source-adjusted model as a live option, and the D013 check | — | pi_ref=0.0078 | [report](e41_source_adjusted_live/REPORT.md) |

## E38 · Where the model struggles (error anatomy) — DESCRIPTIVE •

Pooled figures mix a resistance-enriched source (most of the resistant isolates, see share_of_resistant_from_NICD) with an unselected one (most of the susceptible isolates, see share_of_susceptible_from_CRyPTIC). The unselected source is the realistic deployment population and it behaves worse than the pooled figure. Missed resistance is almost all invisible. False alarms concentrate in four intermediate classes, and c-11a alone sits at or below baseline in every source while looking enriched when the sources are pooled.

| Metric | Value |
|---|---|
| `s1_pooled_n` | 11868 |
| `s1_pooled_n_resistant` | 866 |
| `s1_pooled_auc` | 0.9085 |
| `s1_pooled_flag_sens` | 0.8349 |
| `s1_pooled_flag_spec` | 0.9481 |
| `s1_cryptic_n` | 10704 |
| `s1_cryptic_n_resistant` | 83 |
| `s1_cryptic_auc` | 0.8082 |
| `s1_cryptic_flag_sens` | 0.6747 |
| `s1_cryptic_flag_spec` | 0.9508 |
| `s1_nicd_n` | 1164 |
| `s1_nicd_n_resistant` | 783 |
| `s1_nicd_auc` | 0.9073 |
| `s1_nicd_flag_sens` | 0.8519 |
| `s1_nicd_flag_spec` | 0.8740 |
| `km_n` | 792 |
| `km_n_resistant` | 35 |
| `km_auc` | 0.8682 |
| `km_flag_sens` | 0.8571 |
| `km_flag_spec` | 0.7728 |
| `share_of_resistant_from_NICD` | 0.9042 |
| `share_of_susceptible_from_CRyPTIC` | 0.9654 |
| `s1_false_negatives` | 143 |
| `s1_false_positives` | 571 |
| `s1_fn_only_pump_or_no_variant` | 137 |
| `c11a_alone_pooled_n` | 102 |
| `c11a_alone_pooled_resistant` | 9 |
| `pooled_baseline` | 0.0730 |
| `c11a_alone_CRyPTIC_n` | 57 |
| `c11a_alone_CRyPTIC_resistant` | 0 |
| `c11a_alone_CRyPTIC_odds_ratio` | 1.1002 |
| `c11a_alone_CRyPTIC_source_baseline` | 0.0078 |
| `c11a_alone_NICD_n` | 45 |
| `c11a_alone_NICD_resistant` | 9 |
| `c11a_alone_NICD_odds_ratio` | 0.1161 |
| `c11a_alone_NICD_source_baseline` | 0.6727 |
| `c11a_alone_KM_n` | 130 |
| `c11a_alone_KM_resistant` | 2 |
| `c11a_alone_KM_odds_ratio` | 0.3656 |
| `c11a_alone_KM_source_baseline` | 0.0442 |
| `km_false_positives` | 172 |
| `km_false_positives_c11a_alone` | 127 |
| `km_c11a_alone_mean_p` | 0.0593 |
| `km_t_bin` | 0.0230 |
| `resistant_without_core_variant` | 137 |
| `resistant_total` | 866 |
| `sensitivity_ceiling_core_genes` | 0.8418 |
| `auc_model_oof` | 0.9085 |
| `auc_in_sample_oracle_exact_variant_set` | 0.9532 |
| `n_distinct_variant_sets` | 871 |

_Caveats: Descriptive only. Whole-dataset carrier groups. Odds ratios are crude (no site or lineage adjustment). c-11a alone in KM rests on 2 resistant isolates. The oracle AUC is an in-sample upper bound, not a target._

## E39 · Synthetic test bed for the pipeline — DESCRIPTIVE •

Method behaviour under stated assumptions only. S-1 checks that the pipeline recovers a known answer without selection. S-2 shows what a source-confounded table does to a neutral variant and what M1 and T1 change. S-3 checks that M1 does no harm when only the intercept differs.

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

_Caveats: Synthetic data. The generator's confounding of the neutral class is stronger than the real c-11a pattern (pooled resistant rate about 16% against a 7% pooled baseline, against 8.8% against 7.3% in the real data), so effect sizes here must not be read as real-data effects. One variant per isolate, no allele fractions, no site structure._

## E40 · Source-adjusted model and balanced threshold — DESCRIPTIVE •

See the support flags. Supported does not mean adopted: production and its pinned artefacts are unchanged and adoption needs the owner's approval. KM has 35 resistant isolates and is confirmation only.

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

_Caveats: Binary flag only: lo and hi are not changed or evaluated. M1 adds a parameter; the synthetic study (E39) found a small AUC cost inside the unselected source. The balanced point averages two sources, so it is a convention (equal weight), not an optimum for any one lab. KM has undocumented assay and critical concentration. WHO agreement is not accuracy._

## E41 · Source-adjusted model as a live option, and the D013 check — DESCRIPTIVE •

The D013 verdict is in obs (d013_met). The switch stays off by default whatever the effect table shows. The effect table is descriptive: it counts how many samples would raise MODEL_DISAGREES and how many of those are lab-resistant. It does not choose between the models.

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

_Caveats: Not an independent test: the idea came from the external cohort's false alarms. The external cohort has 35 resistant isolates. The final call, evidence and other warnings are identical with the switch on or off. External catalogue calls here are catalogue-only (the loss-of-function rule is not applied)._
