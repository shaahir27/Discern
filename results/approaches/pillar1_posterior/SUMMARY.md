# Pillar 1 — assay-anchored posterior experiments

> **Type:** analysis · **Approach:** `pillar1_posterior` · **0/8 tests pass** ❌

## Tests in this approach

| Test | Status | Headline | Detail |
|---|---|---|---|
| E25 · MIC of genotype-invisible resistant isolates | — | CRyPTIC_invisible_resistant_with_mic=26 | [report](e25_invisible_mic/REPORT.md) |
| E26 · Wild-type MIC baseline by lineage | — | n_lineage1=517 | [report](e26_lineage_baseline/REPORT.md) |
| E27 · Leave-one-site-out class interval coverage | — | qualifying_cells=11 | [report](e27_class_site_coverage/REPORT.md) |
| E28 · Held-out test of the pepQ and atpE demotions | — | pepQ_missense_heldout_patients=178 | [report](e28_demotion_holdout/REPORT.md) |
| E29 · c-11a MIC shift against wild-type | — | primary_shift_log2=-2.4764 | [report](e29_c11a_modifier/REPORT.md) |
| E30 · Source-stratified against pooled class ratios | — | coverage_pooled=0.4545 | [report](e30_stratified_vs_pooled/REPORT.md) |
| E31 · Floor Aggregation Sweep | — | control_auc=0.9085 | [report](e31_floor_aggregation_sweep/REPORT.md) |
| E32 · Epistasis Hill Split | — | control_auc=0.9085 | [report](e32_epistasis_hill_split/REPORT.md) |

## E25 · MIC of genotype-invisible resistant isolates — DESCRIPTIVE •

Noise explanation not supported under the registered condition. Failed: CRyPTIC: 26 isolates with an MIC, borderline share 0.35; NICD: 29 isolates with an MIC, borderline share 0.48

| Metric | Value |
|---|---|
| `CRyPTIC_invisible_resistant_with_mic` | 26 |
| `CRyPTIC_invisible_borderline_share` | 0.3462 |
| `NICD_invisible_resistant_with_mic` | 29 |
| `NICD_invisible_borderline_share` | 0.4828 |

- **noise_explanation_supported:** `False`

_Caveats: NICD reports an MIC for 612 of 1,164 isolates, so its invisible group may be too small to decide. Resistant here means MIC above the assay cutoff, so every invisible isolate is at least one dilution above it._

## E26 · Wild-type MIC baseline by lineage — DESCRIPTIVE •

A lineage term is kept only where the shift is at least 0.5 dilution and its interval excludes zero.

| Metric | Value |
|---|---|
| `n_lineage1` | 517 |
| `n_lineage2` | 3615 |
| `n_lineage3` | 682 |
| `n_lineage4` | 4834 |

- **include_term_lineage1:** `True`
- **include_term_lineage3:** `False`

_Caveats: Wild-type here means no variant in Rv0678, atpE or pepQ, so a resistant mechanism outside those genes would sit in this group. CRyPTIC contamination is about 0.2%. Plate floors hide the lowest MICs, which the censored fit handles but cannot recover._

## E27 · Leave-one-site-out class interval coverage — DESCRIPTIVE •

Coverage is below 80%, so the engine is descriptive display only.

| Metric | Value |
|---|---|
| `qualifying_cells` | 11 |
| `coverage_primary_tau` | 0.4545 |
| `coverage_pooled_tau_0.5` | 0.3636 |
| `coverage_pooled_tau_0.85` | 0.4545 |
| `coverage_pooled_tau_1.2` | 0.4545 |

- **verdict:** `demote_to_descriptive`

_Caveats: Site 10 pools CRyPTIC South Africa with NICD, so its cells mix two assays. Cells are not independent: several classes share a site and a lab. The predictive interval ignores lineage structure._

## E28 · Held-out test of the pepQ and atpE demotions — DESCRIPTIVE •

pepQ_missense: pass; atpE_other: inconclusive

| Metric | Value |
|---|---|
| `pepQ_missense_heldout_patients` | 178 |
| `pepQ_missense_heldout_resistant_patients` | 1 |
| `pepQ_missense_upper95` | 0.0264 |
| `atpE_other_heldout_patients` | 0 |
| `atpE_other_heldout_resistant_patients` | 0 |

- **pepQ_missense_verdict:** `pass`
- **pepQ_missense_heldout_CRyPTIC_resistant:** `0/176`
- **pepQ_missense_heldout_NICD_resistant:** `1/7`
- **atpE_other_upper95:** `None`
- **atpE_other_verdict:** `inconclusive`
- **atpE_other_heldout_CRyPTIC_resistant:** `0/2`

_Caveats: The demotion was identified after viewing the data. Pooled bounds count patients, not isolates. A verdict of inconclusive means too few held-out carriers to show a 5% bound even with no resistant isolate._

## E29 · c-11a MIC shift against wild-type — DESCRIPTIVE •

The decision uses the CRyPTIC plate. A modifier term is warranted only if the shift is at least one dilution downward.

| Metric | Value |
|---|---|
| `primary_shift_log2` | -2.4764 |
| `primary_ci_low` | -2.6876 |
| `primary_ci_high` | -2.2664 |
| `primary_n_solo` | 57 |
| `primary_n_comparator` | 188 |

- **c11a_is_modifier:** `True`

_Caveats: c-11a occurs only in sublineage 2.2.1, so a lineage-matched comparator matters. Wild-type here means no variant in Rv0678, atpE or pepQ. NICD uses a different assay and is reported separately._

## E30 · Source-stratified against pooled class ratios — DESCRIPTIVE •

Pooling is compared with stratification directly. The oracle variant uses held-out labels, so it bounds the benefit of a prevalence offset and is not a deployable estimate.

| Metric | Value |
|---|---|
| `coverage_pooled` | 0.4545 |
| `coverage_oracle_prevalence` | 0.9091 |
| `oracle_gain` | 0.4545 |
| `classes_with_pooled_vs_stratified_gap` | 2 |
| `variants_flagged_lowers_resistance` | 1 |
| `variants_with_source_conflict` | 1 |

- **improves:** `True`

_Caveats: The oracle prevalence includes the held-out cell's own outcomes. Two sources give one degree of freedom for source heterogeneity._

## E31 · Floor Aggregation Sweep — DESCRIPTIVE •

The lowest pooled log-loss decides among candidates. A candidate is promotable only with both halves of the D013 gate, and the golden floor of 0.10 and the maximum stay the default otherwise.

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

_Caveats: S1 holds out patients, not sites. The KM cohort has 792 isolates and 35 resistant, with an undocumented assay and critical concentration, and its AUC carries a wide interval. A candidate is promotable only if it clears both halves of the D013 gate. Differences between candidates are small relative to patient-level sampling noise and carry no interval here._

## E32 · Epistasis Hill Split — DESCRIPTIVE •

The D013 gate decides promotion. The golden features stay the default otherwise.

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

_Caveats: S1 holds out patients, not sites. The KM cohort has 792 isolates and 35 resistant, with an undocumented assay and critical concentration, and its AUC carries a wide interval. A candidate is promotable only if it clears both halves of the D013 gate. Differences between candidates are small relative to patient-level sampling noise and carry no interval here._
