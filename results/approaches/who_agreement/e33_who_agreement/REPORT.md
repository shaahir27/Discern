# E33 · Agreement with the WHO v2 catalogue (held-out)

> **Approach:** `who_agreement` · **Test:** `e33_who_agreement` · **DESCRIPTIVE •**

Concordance with the WHO catalogue, NOT accuracy against the laboratory test. Accuracy against lab phenotype is E03/E04/E_km and stays below 90% sensitivity.

## Metrics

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

## Method
Reference = WHO v2 catalogue call per isolate (E02 rule, cut 0.75 primary, 0.1 secondary; WHO U excluded). Output A = Discern final catalogue call (S1: out-of-fold calls; KM: production catalogue; a U counts as a disagreement). Output B = calibrated model p >= t_bin (S1: per-fold t_bin; KM: production t_bin). Wilson 95% intervals. Locked in docs/DECISIONS.md D028 before this run.

## Novelty claim
Hackathon R2 check 1 (agreement with the WHO catalogue on held-out data).

## Caveats / negative results
WHO v2 may have been built partly from these CRyPTIC isolates, so agreement is not independent. Discern's catalogue uses the same method family on the same kind of data. No thresholds were tuned.

## Reproduce
```bash
python eval/e33_who_agreement.py
```

## Provenance
- **Date (UTC):** 2026-12-19T04:17:27.798361+00:00
- **Git commit:** a485da2
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `agreement.csv`
