# E38 · Where the model struggles (error anatomy)

> **Approach:** `source_confounding` · **Test:** `e38_error_anatomy` · **DESCRIPTIVE •**

Pooled figures mix a resistance-enriched source (most of the resistant isolates, see share_of_resistant_from_NICD) with an unselected one (most of the susceptible isolates, see share_of_susceptible_from_CRyPTIC). The unselected source is the realistic deployment population and it behaves worse than the pooled figure. Missed resistance is almost all invisible. False alarms concentrate in four intermediate classes, and c-11a alone sits at or below baseline in every source while looking enriched when the sources are pooled.

## Metrics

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

## Method
Descriptive. S1 patient-grouped out-of-fold predictions (flag = p at or above the fold's t_bin) and the production model on the external KM cohort (production t_bin). Isolates are grouped by their most resistance-linked variant class. c-11a carriers are compared with each source's own baseline using an odds ratio against all other isolates of that source (0.5 added to each cell).

## Novelty claim
D031 diagnosis: where the model struggles.

## Caveats / negative results
Descriptive only. Whole-dataset carrier groups. Odds ratios are crude (no site or lineage adjustment). c-11a alone in KM rests on 2 resistant isolates. The oracle AUC is an in-sample upper bound, not a target.

## Reproduce
```bash
python eval/e38_error_anatomy.py
```

## Provenance
- **Date (UTC):** 2026-12-19T05:11:24.833645+00:00
- **Git commit:** a485da2
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `within_source.csv`
- `s1_false_negatives.csv`
- `s1_false_positives.csv`
- `class_by_source.csv`
- `c11a_by_source.csv`
- `km_false_positives_by_set.csv`
