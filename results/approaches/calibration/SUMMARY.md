# Calibration of predicted probabilities

> **Type:** analysis · **Approach:** `calibration` · **0/1 tests pass** ❌

## Tests in this approach

| Test | Status | Headline | Detail |
|---|---|---|---|
| E34 · Calibration (reliability) of out-of-fold probabilities | — | n_isolates=11868 | [report](e34_calibration/REPORT.md) |

## E34 · Calibration (reliability) of out-of-fold probabilities — DESCRIPTIVE •

Pooled calibration at the training prevalence (7.3%). Per-source rows show that calibration does not transfer between a low-prevalence and a resistance-enriched source.

| Metric | Value |
|---|---|
| `n_isolates` | 11868 |
| `bins` | 10 |
| `pooled_ece` | 0.0075 |
| `pooled_brier` | 0.0338 |
| `pooled_mean_predicted` | 0.0728 |
| `pooled_observed_rate` | 0.0730 |
| `cryptic_ece` | 0.0295 |
| `cryptic_brier` | 0.0149 |
| `cryptic_mean_predicted` | 0.0373 |
| `cryptic_observed_rate` | 0.0078 |
| `nicd_ece` | 0.2733 |
| `nicd_brier` | 0.2077 |
| `nicd_mean_predicted` | 0.3994 |
| `nicd_observed_rate` | 0.6727 |

- **pooled_ece_below_0.03:** `True`

_Caveats: Valid only at the training prevalence; at another prevalence the probability must be corrected (see E10). NICD is enriched for resistance, so read per-source rows._
