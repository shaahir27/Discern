# E36 · Deferral Diagnosis

> **Approach:** `who_agreement` · **Test:** `e36_deferral_diagnosis` · **DESCRIPTIVE •**

Rare truncating variants have the same evidence strength in both sources; the raw rates differ because the sources differ in prevalence. At a 5% prevalence that evidence gives a probability below the 0.80 bar for calling R, so deferral is the prevalence-safe behaviour.

## Metrics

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

## Method
Descriptive diagnosis of the S1 out-of-fold catalogue calls against the WHO v2 call (cut 0.75): which isolates are deferred and why, the sensitivity ceiling of the three core genes, and the raw resistance rate against the likelihood ratio of rare Rv0678 truncating variants in each source (0.5 added to each cell).

## Novelty claim
Root cause of the R2 final-call miss (D029).

## Caveats / negative results
Descriptive only. Rare/recurrent groups use whole-dataset carrier counts. Likelihood ratios are crude (no site or lineage adjustment) and rest on small counts for the rare group. WHO v2 may include these isolates.

## Reproduce
```bash
python eval/e36_deferral_diagnosis.py
```

## Provenance
- **Date (UTC):** 2026-12-19T04:20:16.337907+00:00
- **Git commit:** a485da2
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `who_R_discern_U_by_class.csv`
- `who_S_discern_U_by_variant.csv`
- `rv0678_truncating_rate_vs_ratio.csv`
- `cryptic_mic_of_truncating_carriers.csv`
