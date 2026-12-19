# Agreement with the WHO catalogue

> **Type:** validation · **Approach:** `who_agreement` · **0/1 tests pass** ❌

## Tests in this approach

| Test | Status | Headline | Detail |
|---|---|---|---|
| E33 · Agreement with the WHO v2 catalogue (held-out) | — | who_cut_primary=0.7500 | [report](e33_who_agreement/REPORT.md) |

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
