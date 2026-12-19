# Agreement with the WHO catalogue

> **Type:** validation · **Approach:** `who_agreement` · **0/4 tests pass** ❌

## Tests in this approach

| Test | Status | Headline | Detail |
|---|---|---|---|
| E33 · Agreement with the WHO v2 catalogue (held-out) | — | who_cut_primary=0.7500 | [report](e33_who_agreement/REPORT.md) |
| E35 · Options for resolving catalogue deferrals (WHO back-off, model) | — |  | [report](e35_deferral_candidates/REPORT.md) |
| E36 · Why the final call defers (diagnosis) | — | n_who_R=571 | [report](e36_deferral_diagnosis/REPORT.md) |
| E37 · Loss-of-function expert rule (C3) | — | C3_CRyPTIC_added_R_calls=36 | [report](e37_lof_rule/REPORT.md) |

## E33 · Agreement with the WHO v2 catalogue (held-out) — DESCRIPTIVE •

Concordance with the WHO catalogue, NOT accuracy against the laboratory test. Accuracy against lab phenotype is E03/E04/E_km and stays below 90% sensitivity.

| Metric | Value |
|---|---|
| `who_cut_primary` | 0.7500 |
| `pass_mark` | 0.9000 |
| `s1_A_sens_vs_who` | 0.8301 |
| `s1_A_spec_vs_who` | 0.9627 |
| `km_A_sens_vs_who` | 0.7857 |
| `km_A_spec_vs_who` | 0.7850 |
| `s1_B_sens_vs_who` | 0.9982 |
| `s1_B_spec_vs_who` | 0.9666 |
| `km_B_sens_vs_who` | 1.0000 |
| `km_B_spec_vs_who` | 0.7877 |
| `s1_n_who_R` | 571 |
| `s1_n_who_S` | 10917 |
| `s1_n_who_U_excluded` | 380 |
| `s1_A_sens_vs_who_cut0.1` | 0.8340 |
| `s1_A_spec_vs_who_cut0.1` | 0.9903 |
| `s1_B_sens_vs_who_cut0.1` | 0.9937 |
| `s1_B_spec_vs_who_cut0.1` | 0.9906 |

- **s1_A_both_at_least_0.90:** `False`
- **s1_B_both_at_least_0.90:** `True`

_Caveats: WHO v2 may have been built partly from these CRyPTIC isolates, so agreement is not independent. Discern's catalogue uses the same method family on the same kind of data. No thresholds were tuned._

## E35 · Options for resolving catalogue deferrals (WHO back-off, model) — DESCRIPTIVE •

Which resolution of the deferrals improves real accuracy without adding false resistant calls. WHO agreement alone is not used, because C1 copies WHO.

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

_Caveats: WHO v2 may include these CRyPTIC isolates, so C1 is optimistic on S1. External cohort has 35 resistant isolates. No production change._

## E36 · Why the final call defers (diagnosis) — DESCRIPTIVE •

Rare truncating variants have the same evidence strength in both sources; the raw rates differ because the sources differ in prevalence. At a 5% prevalence that evidence gives a probability below the 0.80 bar for calling R, so deferral is the prevalence-safe behaviour.

| Metric | Value |
|---|---|
| `n_who_R` | 571 |
| `n_who_R_discern_U` | 97 |
| `n_who_R_discern_U_lab_resistant` | 73 |
| `who_R_discern_U_median_probability` | 0.8111 |
| `n_who_S_discern_U` | 220 |
| `n_who_S_discern_U_lab_resistant` | 63 |
| `n_resistant` | 866 |
| `n_resistant_no_core_variant` | 137 |
| `max_sensitivity_core_genes` | 0.8418 |
| `rare_truncating_CRyPTIC_raw_rate` | 0.1667 |
| `rare_truncating_CRyPTIC_likelihood_ratio` | 28.5538 |
| `rare_truncating_NICD_raw_rate` | 0.9787 |
| `rare_truncating_NICD_likelihood_ratio` | 15.1046 |
| `rare_truncating_geometric_mean_likelihood_ratio` | 20.7676 |
| `rare_truncating_probability_at_5pct` | 0.5222 |
| `rare_truncating_prevalence_needed_for_0.80` | 0.1615 |
| `cryptic_truncating_isolates` | 129 |
| `cryptic_truncating_resistant` | 18 |
| `cryptic_truncating_mic_exactly_0.25` | 32 |
| `cryptic_truncating_mic_at_or_below_0.015` | 41 |
| `cryptic_resistant_means_mic_above` | 0.2500 |
| `cryptic_192_ins_g_isolates` | 48 |
| `cryptic_192_ins_g_from_site_5` | 39 |
| `cryptic_192_ins_g_resistant` | 3 |

_Caveats: Descriptive only. Rare/recurrent groups use whole-dataset carrier counts. Likelihood ratios are crude (no site or lineage adjustment) and rest on small counts for the rare group. WHO v2 may include these isolates._

## E37 · Loss-of-function expert rule (C3) — DESCRIPTIVE •

Tests whether the WHO-style loss-of-function rule, as the only addition to the data-driven catalogue, improves accuracy against the lab without adding R calls that fail Discern's own 0.80 definition.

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

_Caveats: Added after C1/C2 were seen (disclosed in D030). Rare truncating variants are about 17% lab-resistant in the unselected source, so G4 was expected to fail. External cohort has 35 resistant isolates. No production change._
