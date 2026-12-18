# Structure novel-variant test

> **Type:** model · **Approach:** `structure_test` · **1/2 tests pass** ❌

## Tests in this approach

| Test | Status | Headline | Detail |
|---|---|---|---|
| E08 · Novel-variant holdout (S4) | ✅ | n_samples=312 | [report](e08_novel_variant/REPORT.md) |
| E22 · Biophysical features on the full cohort (S1 and KM) | — | n_samples=11868 | [report](e22_biophysics_full_cohort/REPORT.md) |

## E08 · Novel-variant holdout (S4) — PASS ✅

Adding the structure columns gives AUC 0.5467 against 0.5451 for region and count alone, so structure does not rescue prediction for unseen missense variants (pre-registered negative baseline). The exploratory biophysical features give AUC 0.6876 on this small subset without external validation and are NOT in the production model. Before the numbering correction the structure value was 0.5932; the other three values did not change.

| Metric | Value | Expected | ±Tol | Status |
|---|---|---|---|---|
| `auc_plus_structure` | 0.5467 | 0.5700 | 0.0800 | ✅ |

| Metric | Value |
|---|---|
| `n_samples` | 312 |
| `n_distinct_sets` | 143 |
| `n_resistant` | 169 |
| `auc_region_count` | 0.5451 |
| `auc_plus_biophysics` | 0.6876 |
| `auc_full_novel` | 0.6694 |

_Caveats: DNA chains are a modeled complex. Grantham matrix captures radical vs conservative substitutions. Exploratory subset only; balanced class weighting deviates from production calibration. The recognition-helix range (62 to 68) has an unverified source (D027)._

## E22 · Biophysical features on the full cohort (S1 and KM) — DESCRIPTIVE •

Compares the golden model with and without the biophysical columns. Neither arm is promoted: D013 requires an S1 AUC above the golden value by more than 0.005 and a KM AUC no lower.

| Metric | Value |
|---|---|
| `n_samples` | 11868 |
| `n_resistant` | 866 |
| `auc_baseline` | 0.9085 |
| `auc_biophysics` | 0.9063 |
| `auprc_baseline` | 0.6836 |
| `auprc_biophysics` | 0.6853 |
| `sens_at_spec_0.985_baseline` | 0.6039 |
| `sens_at_spec_0.985_biophysics` | 0.6282 |
| `km_n_isolates` | 792 |
| `km_n_resistant` | 35 |
| `km_auc_baseline` | 0.8682 |
| `km_auc_biophysics` | 0.8721 |

- **km_evaluated:** `True`

_Caveats: Research evaluation only. The KM cohort has 35 resistant isolates. The structure is a modelled DNA complex. The recognition-helix range (62 to 68) has an unverified source. These features are not in the production model._
