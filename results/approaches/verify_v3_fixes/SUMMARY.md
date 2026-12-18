# Verify v3 bug-fix audits

> **Type:** analysis · **Approach:** `verify_v3_fixes` · **0/4 tests pass** ❌

## Tests in this approach

| Test | Status | Headline | Detail |
|---|---|---|---|
| Intake | — | raw_rows=95076 | [report](intake/REPORT.md) |
| Queue | — | referred=661 | [report](queue/REPORT.md) |
| Statistics | — | band_n=114 | [report](statistics/REPORT.md) |
| Veto Policy | — | s1_sens_firm_reduction=0.0000 | [report](veto_policy/REPORT.md) |

## Intake — DESCRIPTIVE •

| Metric | Value |
|---|---|
| `raw_rows` | 95076 |
| `in_cohort` | 25554 |
| `numeric_indels` | 0 |
| `exclusion_changed` | 0 |

_Caveats: Source is assigned from the selected phenotype cohort. Rows outside it have no cohort source._

## Queue — DESCRIPTIVE •

| Metric | Value |
|---|---|
| `referred` | 661 |
| `zero_budget_proxy_resolution` | 127 |

_Caveats: This is a retrospective unlock proxy on a fixed archive. Live ranking remains probability-based._

## Statistics — DESCRIPTIVE •

| Metric | Value |
|---|---|
| `band_n` | 114 |
| `band_resistant` | 13 |
| `band_npv` | 0.8860 |
| `production_t_bin` | 0.0230 |
| `production_lo` | 0.0549 |
| `production_band_n` | 157 |
| `production_band_resistant` | 24 |
| `production_band_npv` | 0.8471 |
| `production_npv_at_or_below_lo` | 0.9849 |
| `raw_mae` | 0.0068 |
| `anchored_mae` | 0.0061 |
| `raw_rmse` | 0.0134 |
| `anchored_rmse` | 0.0115 |

_Caveats: Patients were held out within S1. Whole sites were not withheld during S1 training. Bootstrap intervals measure sampling variability under label-shift assumptions. The pooled production view applies thresholds fitted on all rows to scores from five fold models, so it describes the shipped thresholds and is not a held-out estimate._

## Veto Policy — DESCRIPTIVE •

| Metric | Value |
|---|---|
| `s1_sens_firm_reduction` | 0.0000 |
| `km_call_changes` | 0 |
| `annotation_eligibility_changes` | 14 |

- **promoted:** `True`

_Caveats: B7 has no numeric-length cases in these source inputs. Unverified or unphased modifier indels remain ineligible. KM has limited positives and undocumented assay information._
