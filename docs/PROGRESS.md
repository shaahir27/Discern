# Progress — Discern

## G0 — Baseline reproduction (AGENTS.md E01–E13): PASS ✅
Run 2026-11-18/19, env `discern` (Python 3.12.16; sklearn 1.9.1, pandas 3.1.1, numpy 2.5.5,
catomatic 0.2.3, piezo 0.9.2). Data manifest 40a4ac904529c836… (138 files).
**14/14 result files pass_all=True.** Identical to the cloud run → cloud→local invariance confirmed.

| Exp | Model / test | Key result | Expected | Pass |
|---|---|---|---|---|
| E01 | _data_prep/e01_prep | 11,868 / 866; all 11 counts exact | exact | ✅ |
| E02 | who_v2/e02_who_as_is_frs0.75 | sens_U_as_S 0.4965 | 0.497 ±0.005 | ✅ |
| E02 | who_v2/e02_who_as_is_frs0.1 | sens_U_as_S 0.6790 | 0.679 ±0.005 | ✅ |
| E03 | catalogue_tierA/e03_s1_catalogue_cv | firm 0.9443 / sens 0.7924 / spec 0.9835; 661 U / 206 R | 0.944/0.792/0.984 | ✅ |
| E04 | lr_f2_baseline/e04_s1_patient_cv | AUC 0.9085, AUPRC 0.6836, sens 0.8349 / spec 0.9481; ternary 0.7347/0.9889; n_feat 120 | 0.909/0.684/0.835/0.948 | ✅ |
| E05 | lr_f2_baseline/e05_ablation | F0 0.791/0.503, F1 0.905/0.672, F2 0.909/0.684, F2@0.75 0.799/0.548 | same ±0.015 | ✅ |
| E06 | lr_f2_baseline/e06_cross_source | C→N 0.910/0.844/0.963; N→C 0.828/0.675/0.953 | 0.91/0.844/0.963; 0.83/0.675/0.953 ±0.03 | ✅ |
| E07 | lr_f2_baseline/e07_loso | pooled sens 0.7875 / spec 0.9537; per-site spec(n≥300) 0.944–0.979 | 0.788/0.954 | ✅ |
| E08 | structure_novel_variant/e08_novel_variant | AUC region 0.545 / +structure 0.593 (NEGATIVE); n=312, 143 sets | AUC 0.50–0.65 | ✅ |
| E09 | hybrid_exploratory/e09_hybrid | AUC-in-U 0.744; resolves 173 S(17 R)/126 R(51 S); 362 remain(114 R) | 0.744; 173/126/362 ±15 | ✅ |
| E10 | prevalence_correction/e10_prevalence_shift | N→C ECE 0.288→0.013, Brier 0.102→0.017; C→N ECE 0.568→0.101, Brier 0.501→0.124 | same | ✅ |
| E11 | lr_f2_baseline/e11_imbalance_learning_curve | balanced(1:1 resample) 0.905/0.659/0.606; LC 0.896/0.905/0.905/0.907/0.909 | 0.904/0.653/0.592; LC ±0.01 | ✅ |
| E12 | priority_list/e12_variant_priority | 332 sets; top5/10/20/50 = 28/34/40/50%; largest c-11a 102 (8.8% R) | 332; 28/34/40/50 ±3 | ✅ |
| E13 | predictive_values/e13_ppv_npv | model PPV@1/2/5/10% = 14/25/47/65%; cat 33/50/72/85% | same | ✅ |

### Method-fidelity corrections made during G0 (NOT tuning — logged in DECISIONS.md)
1. `vocab_from` used `core[mask]` (column-select on integer indices in pandas 3.x) → fixed to `.iloc`.
2. E10 ECE: hand-rolled binning gave 0.142 vs 0.101; switched to standard quantile binning
   (sklearn calibration_curve convention) → 0.101 exact. Brier matched throughout (probabilities correct).
3. E11 "1:1 balanced": first tried class_weight (wrong intervention); spec means 1:1 RESAMPLING →
   corrected → 0.905/0.659/0.606 within tolerance.
4. E05 result-writer used attribute access on dicts → fixed to key access.

### Notes / caveats
- E08 subset is 312 samples / 143 sets (spec said "about 328 / 170"); the acceptance criterion is
  the AUC range (0.50–0.65), which passes. Subset-count variance logged; negative result holds.
- Feature count is **120** all-data (91–97 per fold), not the spec's "about 135".
- sklearn 1.9.1 `penalty=` deprecation warning is harmless; cleanup deferred (do not change mid-run).

## G1 — Pre-registration: DONE ✅
docs/DECISIONS.md pre-registers E14/E15/E16/E17/EXT/G7 (timestamp 2026-11-18T18:38Z, before any
novelty result). No-tuning commitment + claims guardrails locked.

## Next: G2 (mechanism biology) → G3 → G4 → G5 → G6/G7, then product build.

## Acceptance verifier session (2026-11-19)

Added an offline verifier for saved reports and tests using synthetic records. This run
checked the existing G0 result files. Step A and the subsequent experiment and product
milestones remain pending.

```powershell
make verify PYTHON=C:/Users/shaah/miniconda3/envs/discern/python.exe 'PYTEST_ARGS=-q --basetemp=.pytest_cache/verify-tmp'
```

```text
"C:/Users/shaah/miniconda3/envs/discern/python.exe" eval/verify.py
Research use only
Status | Test | Checks
PASS | lr_model/e04_s1_patient_cv | 9 within tolerance
PASS | lr_model/e05_ablation | 8 within tolerance
PASS | lr_model/e06_cross_source | 6 within tolerance
PASS | lr_model/e07_loso | 2 within tolerance
PASS | lr_model/e11_imbalance_learning_curve | 8 within tolerance
PASS | structure_test/e08_novel_variant | 1 within tolerance
PASS | catalogue/e03_s1_catalogue_cv | 9 within tolerance
PASS | data_prep/e01_prep | 11 within tolerance
PASS | hybrid/e09_hybrid | 7 within tolerance
PASS | predictive_values/e13_ppv_npv | 16 within tolerance
PASS | prevalence_correction/e10_prevalence_shift | 8 within tolerance
PASS | priority_list/e12_variant_priority | 5 within tolerance
PASS | who_baseline/e02_who_as_is_frs0.1 | 4 within tolerance
PASS | who_baseline/e02_who_as_is_frs0.75 | 4 within tolerance
14/14 acceptance tests passed.
"C:/Users/shaah/miniconda3/envs/discern/python.exe" -m pytest tests/ -q --basetemp=.pytest_cache/verify-tmp
.......                                                                  [100%]
7 passed in 0.96s
```

## Step A — Model-class ablation: DONE ✅ (2026-11-19, Qoder solo)
`eval/e05b_model_comparison.py` on identical F2 features / S1 patient-grouped nested protocol.
Generalized runner reproduces golden E04 exactly (LR-L2 AUC 0.908539). A priori configs (D007),
not tuned. RF best AUC 0.9094 (<0.005 over LR, noise); SVM best sens@spec0.985 0.673.
**Decision: KEEP golden LR (F2).** Results: results/models/{lr_l1,rf_model,hgb_model,svm_model}/
e05b_model_cv (descriptive) + approaches/head_to_head/e05b_comparison. Added `eval/run_all.py`
(ordered orchestrator). Codex verifier restored intact; verify 14/14 + pytest 7/7 green.

## Next: G2 (mechanism biology, P-E16) → G3 → G4 → G5 → G6/G7, then product build.

## Novelty gates G2–G7 (2026-11-19, Qoder solo; all descriptive, no tuning; 14/14 acceptance intact)
- **G2 / P-E16 (mechanism):** Snobre susceptible-frameshift fraction REPLICATES: 0.2504 (162/647) vs
  reported 0.248. Mechanism features ΔAUC +0.0002 (negligible), sens@spec0.985 +0.0127. Epistatic veto
  (R→U) on S1: 41 flips = 39 true-S removed (benefit) + 2 true-R (harm); cross-source NICD→CRyPTIC 39
  flips. lof_effects.csv saved. Ship decision deferred to G5. `models/lr_mechanism/`, e16_lof_*.
- **G3 / P-E14 (conformal) + M3 shrinkage:** R-zone certifies (Bentkus bound 0.196 ≤ β0.20, achieved
  0.143); S-zone NOT certifiable at α0.015/δ0.05 (best achievable bound 0.0155) → certified policy
  abstains heavily (U 630→11617). Certificates BREAK under lab shift (C→N S-error 0.67 vs bound 0.0097;
  N→C R-error 0.98 vs bound 0.179) — motivates per-lab prevalence slider. Shrinkage: 1042 variants,
  mean|Δ| 0.143, 48 grade flips. `approaches/conformal/`, `models/lr_shrinkage/`.
- **G4 / P-E15 (VOI queue):** info-gain ≈ count-only (K10 Δ+0.000, K50 Δ+0.011), both ≫ random.
  Top-50 sets resolve ~53% of 661 referrals; top-10 ~38%. Valid negative on info-gain superiority.
  `approaches/voi_queue/`.
- **G5 / P-EXT (external):** KM cohort VERIFIED 792/35 (prev 0.0442), MEDIUM/undocumented assay, ZERO
  training overlap, lineage L2=559/L4=198. **KM external validation DONE** (downloaded CRyPTIC v3.4.0
  MUTATIONS.parquet, Zenodo 15680920 CC-BY 4.0; eval/ext_km_validate.py): production catalogue
  sens_firm 0.792 / spec_firm 0.988 (matches internal CV); model AUC 0.868, sens@spec0.95 0.686;
  lineage L2 sens 0.64 (weak spot), L1/L4 sens 1.0. Model raw binary threshold transfers poorly
  (spec 0.77) → validates catalogue-as-final-call design. Sobol 744 SA / Choi 49 Korea accessions
  inventoried; their sens/spec still BLOCKED on raw reads (#13). `approaches/external_km|external_sobol|external_choi/`.
- **G6 / P-E17 (MIC audit):** 454 borderline samples (191 R = 22% of positives); excl AUC 0.9085→0.9045.
  Sensitivity analysis only; production keeps all rows. `approaches/mic_audit/`.
- **G7 / P-G7 (head-to-heads):** WHO v2 ternary FRS0.25 sens_firm 0.768 > our model 0.735 (we do NOT beat).
  Adlard shuffled 0.7955 vs patient-grouped 0.7924 (grouping stricter). Ghosh infeasible (data not local).
  `approaches/head_to_head/g7_who_v2|g7_adlard`.

## Next: product build (production artefacts + decision/evidence + API + UI + tests + Docker + docs).

## E18 — Expanded-training richness test: NEGATIVE (2026-11-19; D010)
Downloaded full CRyPTIC v3.4.0 MUTATIONS (1.0 GB, Zenodo 15680920). Richer training (KM held out):
HIGH+MEDIUM (23,441/1,046 R) S1 AUC 0.838; HIGH-only CRyPTIC (16,923/201 R) AUC 0.667; both BELOW
golden 0.909. KM external AUC stable ~0.86. The golden AUC is NICD-composition-driven; more CRyPTIC
data dilutes it. More data != better metrics. Golden + production untouched. `models/lr_expanded/`.

## E21 — Tuned model-class comparison (2026-11-19)

Ran the D012 grids on the saved patient-grouped S1 folds and the fixed KM cohort.
Random forest led S1 AUC (0.910345) and histogram gradient boosting led KM AUC
(0.889224). Tuned L1 LR gained 0.000035 S1 AUC and 0.000830 KM AUC over golden.
The D013 rule retains golden LR (F2). All pre-existing result JSON and production
files checked matched their pre-run hashes.
[Rankings and full-training settings](../results/approaches/head_to_head/e21_comparison/comparison.csv)
and [decision](../results/approaches/head_to_head/e21_comparison/REPORT.md).

Ran `make verify PYTHON=C:/Users/shaah/miniconda3/envs/discern/python.exe`
with `PYTEST_ADDOPTS` pointing to a fresh workspace-local temporary directory for
the Windows sandbox. Verification output for E21 and the acceptance totals follows.

```text
DESCRIPTIVE | hgb_tuned/e21_km_external | no acceptance criteria
DESCRIPTIVE | hgb_tuned/e21_tuned_cv | no acceptance criteria
DESCRIPTIVE | lr_l1_tuned/e21_km_external | no acceptance criteria
DESCRIPTIVE | lr_l1_tuned/e21_tuned_cv | no acceptance criteria
DESCRIPTIVE | lr_l2_tuned/e21_km_external | no acceptance criteria
DESCRIPTIVE | lr_l2_tuned/e21_tuned_cv | no acceptance criteria
DESCRIPTIVE | rf_tuned/e21_km_external | no acceptance criteria
DESCRIPTIVE | rf_tuned/e21_tuned_cv | no acceptance criteria
DESCRIPTIVE | svm_tuned/e21_km_external | no acceptance criteria
DESCRIPTIVE | svm_tuned/e21_tuned_cv | no acceptance criteria
DESCRIPTIVE | head_to_head/e21_comparison | no acceptance criteria
14/14 acceptance tests passed.
"C:/Users/shaah/miniconda3/envs/discern/python.exe" -m pytest tests/ -q
........                                                                 [100%]
8 passed in 4.45s
```

## E19 — Final production decision (2026-11-19)

D011 passed. Ship the golden L2 LR (F2) and catalogue in `models/lr_model/`
with the audited Tier A veto enabled. KM had zero flips, with firm sensitivity
0.791667 and firm specificity 0.988136 in both modes. The S1 firm-sensitivity
reduction was 0.000631. The negative M1 result, descriptive M3 results, and M4
certificate and lab-shift results are recorded in the ladder summary.
[D011](DECISIONS.md#d011--e19-production-ship-decision-veto-rule-locked-2026-11-19t055121z) ·
[KM veto audit](../results/approaches/ship_decision/e19_km_veto/results.json) ·
[Ladder summary](../results/approaches/ship_decision/e19_ladder_summary/results.json)

All 53 pre-existing result JSON and model artifact hashes matched. The enabled
predictor reproduced the 41 recorded S1 downgrades without changing the model
outputs. With the flag off, all 51 checked prediction responses matched their
pre-change hashes. The smoke check used recorded inputs with variants. An empty
variant list already failed in the golden predictor before the E19 change.

Ran `make verify PYTHON=C:/Users/shaah/miniconda3/envs/discern/python.exe`
with `PYTEST_ADDOPTS` set to a fresh workspace-local temporary directory.

```text
DESCRIPTIVE | ship_decision/e19_km_veto | no acceptance criteria
DESCRIPTIVE | ship_decision/e19_ladder_summary | no acceptance criteria
14/14 acceptance tests passed.
"C:/Users/shaah/miniconda3/envs/discern/python.exe" -m pytest tests/ -q
........                                                                 [100%]
8 passed in 7.64s
```

## G8 — Offline research explorer (2026-11-19)

The CSV-first workflow accepts complete recorded profiles and lists of recorded
sample IDs. It presents the saved call, model score, and lab finding. Study
results, the review queue, and variant evidence use the archived data.
[Backend review](BACKEND_REVIEW.md) · [Demo](DEMO_SCRIPT.md)

The empty-variant regression now passes. The 51 prior flag-off response hashes
and 55 original result and model artifact hashes matched. The live HTTP and CLI
checks agreed on the saved outputs. Chrome selected the example file through the
file input and submitted it successfully. All seven pages rendered at desktop,
tablet, and mobile widths with the research banner and no page-level overflow.
Docker served the homepage and health endpoint with container networking disabled.

```text
14/14 acceptance tests passed.
"C:/Users/shaah/miniconda3/envs/discern/python.exe" -m pytest tests/ -q
23 passed, 2 warnings in 12.72s
```

## Laptop interface review (2026-11-19)

Replaced the sidebar with a compact header and centered the upload and real
example side by side. The result leads with the recorded call, lab finding, and
saved score, followed by per-variant study counts. The [backend review](BACKEND_REVIEW.md)
lists the data gaps that limit a call explanation.

Chrome rendered all seven pages at 1366 × 768, 1280 × 720, and 390 × 844 without
page-level horizontal overflow. The primary upload and result panels fit within
both laptop viewports. The file picker and drag-and-drop accepted the bundled CSV,
the file picker rejected a wrong extension, and the upload returned the matching
saved score. All 55 baseline result and model artifact hashes matched.

```text
14/14 acceptance tests passed.
23 passed, 2 warnings in 13.41s
```

## Backend hardening and predictive-value correction (2026-11-19)

Verified structured upload errors, CSV locations, HTTP status handling, and
omission of submitted values from errors. Replay now includes training-fold
prevalence and explicit statuses for missing call traces and individual score
uncertainty. The legacy engine defers catalogue processing failures and validates
complete mutation notation at its request schema boundary. [Backend review](BACKEND_REVIEW.md)

PPV and NPV now use actual call rates across the full cohort. Direct reweighting
of archived cases agreed with the explorer. The legacy engine uses the rates for
its selected archived policy. After substituting the old PPV and NPV solely for
comparison, all 51 golden response hashes matched. The enabled path still
reproduced all 41 downgrades, and all 55 baseline archived result and model
artifact hashes matched. The updated server passed live upload and replay checks.

```text
14/14 acceptance tests passed.
31 passed, 5 warnings in 14.03s
```

## Evidence-card browser verification

Installed Chromium and Playwright in the ignored workspace cache. Verified all
seven pages and their research-use banners in Chromium. The example CSV upload
matched the archived call, model score, lab result, and observed changes. The
prevalence control updated the summary estimates while keeping the saved score.
At widths of 1440, 768, and 390 pixels, the source breakdown opened by keyboard
and the result page had no horizontal overflow. Reduced motion disabled the
card entrance animation. The walkthrough detected no page errors or external
requests.

```text
14/14 acceptance tests passed.
31 passed, 5 warnings in 5.33s
```

## 5 Novel Clinical & Genomic Approaches: Completed & Verified (2026-11-20)

Implemented the 5 high-impact, test-driven additions without altering golden mode or retraining baseline models:
1. **Sequencing-Assay & tNGS Panel Blind-Spot Auditor (`src/discern/panels.py`, `eval/panel_audit.py`, `GET /panels`)**:
   - Profiles WGS, Deeplex Myc-TB, Deeplex Myc-TB XL, ONT AmPORE-TB, and ICMR-NIRT MinION.
   - Detects missing pump genes (epistatic veto blind), unsequenced core genes (atpE/pepQ), and homopolymer indels on Nanopore or at low VAF (<0.25).
   - Generates 5-gene coverage comparison table and inline 5-gene coverage strip.
2. **Unsupervised Batch Prevalence Estimation (MLLS / Saerens EM) (`src/discern/label_shift.py`)**:
   - Solves local prevalence estimation for regional labs lacking pDST using unlabeled isolate batches (N >= 30).
   - Computes 100-rep bootstrap 95% confidence intervals and deduplicates serial patient isolates.
   - Renders interactive inline SVG PPV curve (0.5%–25% prevalence) with shaded 95% CI band in `/queue` and dynamically updates slider.
3. **Longitudinal Serial-Isolate Tracking & Clonal-Ribbon Timeline (`src/discern/longitudinal.py`, `GET /patient/{patient_id}`)**:
   - Supports optional `patient_id` and `collection_date` (ISO or Day offset) columns in uploaded CSVs.
   - Computes clonal trajectories, detecting de novo emergence, rising minority subclones, and polyclonal competition.
   - Renders interactive inline SVG Muller plot with timeline scrubber and accessible fallback table.
4. **Native Lab-Export Importers & Mechanism-Stratified Reflex Guidance (`src/discern/importers.py`, `result.html`)**:
   - Ingests TB-Profiler JSON, Deeplex Myc-TB CSV, and AmPORE-TB TSV/CSV formats directly with HGVS-to-GARC variant normalization.
   - Maps resistance drivers to structural domains and provides actionable mechanism-stratified clinical reflex guidance (CFZ cross-resistance, pDST reflex, target protection).
5. **Lightweight Batch-Recurrence & Contamination Alert (`src/discern/surveillance.py`, `queue.html`)**:
   - Identifies identical rare variants across distinct patients to trigger WGS surveillance escalation.
   - Differentiates biological transmission from technical homopolymer sequencing artifacts (e.g., Rv0678 nt 192–198 poly-G runs).

```text
14/14 acceptance tests passed.
61 passed in 12.14s (0 warnings, 0 failures)
```

## Upload and interface review (2026-11-20)

Verified the five additions through the shared upload handler. The checks cover native export validation, panel report loading, dated timelines, independent browser sessions, and batch prevalence rendering. The release check read the saved evaluation artifacts.

```text
14/14 acceptance tests passed.
75 passed in 16.87s
```

Chrome checks at desktop, tablet, and phone widths exercised CSV and JSON intake, the queue filters, selectable timeline dates, and the performance comparison. The run recorded zero external requests or browser console errors. The local server responded on port 8000 under Python 3.12. The first container build timed out downloading dependencies, and a retry used the cached base layer.

## Prompt audit (2026-11-20)

Verified export units and filename handling, private queue downloads, replay assay selection, and timeline fractions. Regenerated the model card and checked separate duplicate diagnoses in JavaScript. The acceptance gate used the saved evaluation artifacts.

```text
14/14 acceptance tests passed.
81 passed in 13.06s
```

### Live-scoring issues found during the audit

- The veto eligibility filter can bypass the curated high-confidence annotations.
- A downgrade can change an independent resistant call as well as the intended call.

The prompt audit corrected when the veto warning appears. Commit `73b2019` fixed both decision issues and added regression tests. The archived acceptance checks do not validate these live paths. Discern remains a research-use tool, and clinical decisions require laboratory confirmation.

## Result evidence and evaluation review (2026-11-20)

Verified referral explanations, cohort counts, archive replay, and live upload behavior. A fresh upload identifier with an empty profile entered the real scoring path. Its displayed score matched an independent calculation at the selected prevalence. Controlled catalogue responses exercised unresolved and catalogue-failure messages.

Recomputed ROC AUC and average precision from the saved out-of-fold predictions and matched E04. E10 and E15 retain their original metrics. The E15 report now accounts separately for samples whose lab labels were revealed and unrevealed samples counted as resolved. E10 identifies the recorded lab labels as the source of target prevalence. E14 shows its failed certification and cross-source transfer limits.

```text
14/14 acceptance tests passed.
86 passed in 11.44s
```

Chromium verified replay and evidence display at desktop, tablet, and phone widths, plus a live upload and the E15 report. The checks recorded no external requests or browser console errors. The [comprehension study](RESULT_REVIEW_PROTOCOL.md) awaits reviewer responses.

## Combined verification (2026-11-20)

`make verify` covered the live decision fix and the upload, interface, and evaluation updates together.

```text
14/14 acceptance tests passed.
89 passed in 15.62s
```

## Verify v3 bug-fix gate

The work started from `5e3432e` with Python 3.12. The baseline passed all saved checks and the original pytest suite. The raw intake audit reconciles every source row. The updated panel report counts each resistant isolate once. The threshold-band, prevalence, and queue comparisons are registered as new descriptive reports.

The live catalogue candidate passed D011. The historical E16 snapshot, its reconstruction, the pinned live comparator, the individual fixes, and the combined result have separate rows in the transition audit. The revised modifier made no changes on KM. That cohort therefore provides no direct evidence about a revised downgrade. Live call rates use the revised policy audit.

Unverified modifier indels remain ineligible for automated downgrades. The supplied profiles do not establish phase or provide a validated modifier-locus reference for those records. Unlisted truncating notation can be surfaced as an unverified observation. The frozen catalogue supplies the grade.

Recomputed preparation matched the archived values. The fresh E04 run reproduced every archived out-of-fold probability and fold threshold. All pinned golden files were byte-identical except the registry indexes, which gained new reports. The demo profiles reproduced their pinned replay and live calls and scores.

```text
14/14 acceptance tests passed.
122 passed in 26.58s
All checks passed!
Offline container smoke passed: only loopback, app pages, replay, live JSON, CSV batch and upload.
```

[Audits](../results/approaches/verify_v3_fixes/SUMMARY.md) · [Panel report](../results/approaches/panel_audit/e24_distinct_isolate_coverage/REPORT.md) · [Implementation plan](VERIFY_V3_BUG_FIX_PLAN.md)

### Verify v3 audit pass (Python 3.14, no raw data on this machine)

A second pass compared the repository with the specification's defect register. It added reference-derived annotations for unlisted `Rv0678` truncations (B4), canonical names on the evidence endpoint (B1), a below-scoring-floor panel status (B10), mixed-lineage retention (B6), and the shipped-threshold band on the model card (N3). D019 records the final decisions and the deferred items.

This machine has Python 3.14 only and no `data/raw` or `data/processed` files. Two archive tests that read `samples.parquet` fail here and one indel-canonicalisation test is skipped. They need the gitignored cohort tables. The raw-data audits were not re-run. The container smoke check was not repeated.

```text
14/14 acceptance tests passed.
167 passed, 2 failed (missing data/processed), 1 skipped
All checks passed!
```

## Pillar 1 gate (2026-12-18, Python 3.14)

The CRyPTIC v3.4.0 files were downloaded from Zenodo record 15680920 and checked against the release page MD5 values: `GENOMES.parquet`, `DST_MEASUREMENTS.parquet` and `MUTATIONS.parquet` all match. The `tb-bdq-cat` manifest hash matches `models/lr_model/metadata.json`.

Experiments 1 to 8 ran under D020 to D024. The engine for held-out site coverage missed its pre-registered line and is descriptive only. No candidate feature setting cleared the D013 gate (none exceeds the S1 AUC line), so the golden model stays the default. D025 records the outcome.

The veto-policy audit was not re-run: `data/processed/rv0678_cds.fasta` and the per-fold catalogue caches are not on this machine.

```text
14/14 acceptance tests passed.
332 passed
All checks passed!
```

### Veto-policy audit follow-up (2026-12-18)

`rv0678_cds.fasta` and the catalogue caches were supplied and verified (see D026). The veto-policy audit was re-run into a scratch folder and reproduces the committed result exactly. D026 also records that the PDB residue numbers in `Rv0678_WT.pdb` run two higher than the gene's amino-acid numbers. That finding is open and no pinned result was changed.

```text
14/14 acceptance tests passed.
332 passed
```

### PDB numbering fix (2026-12-18)

The PDB residue numbers were converted to gene numbering and E08, E22 and E23 were re-run under D027. The controls run before the fix reproduced E08, E23 and the E22 baseline exactly. The E22 enhanced arm did not reproduce its documented figure, which has no saved run behind it (D027 addendum). Pre-registered predictions held: only the structure-dependent values moved. D027 lists before and after.

```text
14/14 acceptance tests passed.
342 passed
```

### Dataset tile removal

Verified that the running result page omits the three dataset tiles and renders both tracks and the pooled archive disclosure. The local configuration enables Pillar 1 context, which conflicts with the default-off assumption in two existing tests.

```text
14/14 acceptance tests passed.
2 failed, 340 passed in 49.93s
```

The focused result and API tests passed separately.

```text
13 passed in 8.74s
```

### R2 validation (WHO agreement, calibration, review lists)

Definition and pass marks were written into DECISIONS D028 before any WHO-agreement number was computed. Held-out patients, WHO cut 0.75, sensitivity and specificity both at least 0.90:

| Discern output | Sensitivity | Specificity | Pass mark |
|---|---|---|---|
| Final call (catalogue), a U counts as disagreement | 83.0% | 96.3% | not met |
| Risk model flag | 99.8% | 96.7% | met |

The final call misses on sensitivity because 97 of 571 WHO-resistant isolates are returned as "Send for lab test"; among firm calls agreement is 100%. This is agreement with a catalogue, not accuracy against the lab, which stays below 90% sensitivity. Pooled calibration error is 0.0075; per source it is 0.030 (CRyPTIC) and 0.273 (NICD).

```text
2 failed, 366 passed
14/14 acceptance tests passed.
```

The 2 failures are the Pillar 1 default-off tests, caused by `pillar1_context: true` committed in `config.yaml`.

### R2 follow-up: why the final call misses and the opt-in rule

Registered as D029 and D030 before running. Cause: WHO v2 has expert rules (frameshift or stop in Rv0678 or pepQ is R) that Discern's wildcard file lacks, so 97 of 571 WHO-resistant held-out isolates are deferred (73 lab-resistant). Candidate C3 adds that one rule (opt-in, default off): agreement with WHO 97.5% / 96.3% (interval 95.9% to 98.5% for sensitivity), lab sensitivity 60.4% to 70.1%. It fails the stricter check fixed in advance (8 of 37 added R calls in CRyPTIC were resistant). Production calls are unchanged.

```text
2 failed, 395 passed
```

The 2 failures are the Pillar 1 default-off tests, caused by `pillar1_context: true` in `config.yaml`.

### R2 follow-up 2: where the model struggles, and a source correction

Registered as D031 before E39 and E40 ran (E38 is the descriptive record). Findings: the pooled figures are mostly NICD's sensitivity and CRyPTIC's specificity; in the unselected CRyPTIC source the flag has AUC 0.808, sensitivity 67.5% and specificity 95.1%. Missed resistance is invisible resistance (137 of 143). Rv0678 c-11a looks enriched when the sources are pooled and is at or below baseline inside each (a Simpson's paradox), which gives 127 of 172 external false alarms.

| Held-out patients (S1), lab phenotype | Balanced J | Rule fixed in advance |
|---|---|---|
| Current model, pooled threshold (reference) | 0.676 | reference |
| Current model, balanced threshold (T1) | 0.679 | not supported |
| Source-adjusted model (M1), pooled threshold | 0.717 | supported |
| Source-adjusted model (M1), balanced threshold | 0.718 | supported |

Gain is concentrated in the enriched source (J +0.080) and the external cohort; in the unselected source it is +0.0046. Two registered synthetic checks were missed and are reported. The external-cohort figure is not an independent test, because the idea came from that cohort's false alarms. Not wired into the live scorer.

```text
2 failed, 407 passed
14/14 acceptance tests passed.
```

The 2 failures are the same Pillar 1 default-off tests (`pillar1_context: true` in `config.yaml`).

### R2 final status: the rule is switched on

Decision D032. Held-out patients against WHO (cut 0.75): final call with the rule 97.5% sensitivity and 96.3% specificity (mark met); catalogue only 83.0% and 96.3%. External cohort (14 WHO-resistant isolates): 92.9% and 78.5%, specificity below the mark. Two corrections made on the way (upstream indels were wrongly counted as frameshifts; the rule now needs a verifiable name). G4 still fails and is disclosed.

```text
415 passed
14/14 acceptance tests passed.
```

### Synthetic test cohort (software testing only)

300 made-up samples in 12 scenarios with an answer key built from documented behaviour. Every sample scores as the key says, with the loss-of-function rule on and off, through both `Predictor` and `/batch` (300 samples in a few seconds). The first run flagged 8 disagreements, all errors in the key, not the app. Synthetic data cannot support sensitivity or specificity claims and none are made.

```text
429 passed
14/14 acceptance tests passed.
```

### Source-adjusted model as a switch (D033, E41)

Built as an option and left off. It does not meet D013 (S1 AUC 0.9021 against a 0.91354 bar; external AUC 0.8657 against 0.868183), so the golden model stays the default and its artefacts are unchanged. With the switch on, only the probability, the reference prevalence, the queue rank and the `MODEL_DISAGREES` cut-offs change; calls never do. The cut-off rule first fixed was degenerate and was replaced before its effect was computed (D033 addendum).

```text
440 passed
14/14 acceptance tests passed.
```

### R3 and R4: lab workspace, login, roles, encrypted storage, audit (D034)

Built as pre-registered in D034, with seven recorded deviations (D034 outcome). Evidence is tests plus a live click-through, not a model metric.

| Requirement check | Result |
|---|---|
| R3.1 accept or override with a reason, changes audited | Met: append-only reviews, reason 5 to 500 characters, review and audit row in one transaction |
| R3.2 priority queue for phenotypic testing | Met: unresolved samples ranked by model probability; an override removes a sample from the list |
| R3.3 lab report PDF per sample | Met: offline ReportLab PDF; every download audited |
| R3.4 data encrypted on the laptop | Met: a test reads the raw database file and finds no sample ID, variant, call or reason |
| R4.1 roles, 403 for a wrong role | Met: every endpoint tested for every role (401, 403, allowed) |
| R4.2 validation, 429, no crashes | Met: 18 bad sample uploads and 9 bad reviews refused without echoing the input, plus the admin, form and oversize cases; login limit of 5 per minute gives 429 with `Retry-After` and recovers |
| R4.3 hashed passwords, secrets only in the environment, nothing sensitive in responses or logs | Met: bcrypt; app refuses to start without keys; response and log checks |
| R4.4 audit log viewable by admin | Met: contents, filters, admin only, edit, delete and forged-row detection |

Live run (three roles on a real server): anonymous `/predict` 401; browser `/lab` redirects to the login form; technician upload 200 and review 403; reviewer override 200 and PDF 200; admin reads 16 audit rows and the chain verifies; seven wrong passwords in a row give 401, 401, then 429 with `Retry-After`; the server log holds no password, sample ID or variant.

```text
606 passed
14/14 acceptance tests passed.
```

Not done here: R5 (language, voice cue, 360 px, onboarding), whole-backend coverage, building the Docker image.

### R5: Telugu and Hindi, alerts without reading, 360 px, onboarding (D035)

Built as pre-registered in D035, with nine recorded deviations (D035 outcome). Evidence is tests plus headless-browser measurements, not a model metric. The Telugu and Hindi text is an unreviewed draft.

| Requirement check | Result |
|---|---|
| R5.1 three languages, switch, no hard-coded English on the main screens | Met for the fully translated screens (main flow, lab pages, login, admin, errors, guide); the seven study pages keep an English body under a translated top bar and say so |
| R5.2 alerts clear without reading | Met: icon, colour and word for every call, a distinct buzzer per call, a spoken sentence; no Telugu voice on this laptop, stated on the page |
| R5.3 360 px and Lighthouse | Met: 54 width checks, 0 too wide; 25 audits plus 3 with the guide open, lowest score 100 (pass mark 90) |
| R5.4 onboarding of at most 5 steps, replayable | Met: five steps, opens once, replay button on every page |

```text
635 passed
14/14 acceptance tests passed.
```

Not done here: native-speaker review of the translations, spoken Telugu, real screen-reader testing, building the Docker image, whole-backend coverage.

### Landing page first, login behind it (D036)

Owner's design rule: first the landing page, then login, then the tabs each role may use. Built as pre-registered in D036 with five recorded deviations; it supersedes the "archive pages stay public" part of D034 and the browser figures in the R5 entry above (now 57 width checks and 28 Lighthouse audits plus 3 with the guide open).

| Check | Result |
|---|---|
| Signed out, login on: landing at `/`, everything else redirects (browser) or 401 (program) | Met: 13 formerly open pages and files tested; `/`, `/login`, `/health`, language switch and static files stay open |
| Signed in as technician, reviewer, admin | Met: `/` is the working home with sidebar and guide; former archive pages open |
| Login off | Met: older tests pass unchanged |
| Landing and login in en, te, hi: no English left, 360 px, Lighthouse 90 or more | Met: 57 width checks, none too wide; Lighthouse 100 on all |

```text
639 passed
14/14 acceptance tests passed.
```

Not done here: native-speaker review of the new landing text, building the Docker image.

### Each role sees only what it may use (D037)

Owner's rule: a signed-in user is offered only what the role deserves. Built as pre-registered in D037 with six recorded deviations; it supersedes the browser figures in the entries above (now 69 width checks and 34 Lighthouse audits plus 3 with the guide open).

| Check | Result |
|---|---|
| Sidebar per role is exactly the planned set | Met: technician 3 links, reviewer 9, admin 11 (tested) |
| Wrong role gets 403 and an audit row; no hidden link left on pages a technician can open | Met: 8 endpoints added to the role matrix, plus two dedicated tests |
| Login off | Met: older tests pass unchanged |
| Screenshots, 360 px, Lighthouse | Met: 69 width checks, none too wide; Lighthouse 100 on all 34 audits and the 3 first-run audits (refusal page scored with Lighthouse's `ignoreStatusCode` setting) |

```text
673 passed
14/14 acceptance tests passed.
```

Not done here: native-speaker review of the new labels, building the Docker image.

### Saved HTML design applied to the workbench

Applied the graphite, sage, cobalt, and amber design in the shared templates and styles. The intake uses local Motion Mini for upload feedback, and the queue sort controls work with the keyboard.

```text
14/14 acceptance tests passed.
674 passed, 37 warnings in 248.50s (0:04:08)
```

Chromium passed 80 layout checks, covering English, Telugu, and Hindi from 320 to 1440 pixels. The interaction checks covered sign-in, the guide, keyboard navigation and sorting, file-error recovery, normal and reduced motion, and offline asset loading. Nine axe checks reported no violations. The final focused run passed 51 Python tests and eight JavaScript tests. Screen-reader and Docker checks were outside this pass.

### Independent desktop scrolling

Chromium verified that the queue and study display scroll independently of the masthead and sidebar. Checks also covered keyboard scrolling, the desktop breakpoint with JavaScript disabled, stacked mobile scrolling, the public landing page, and print layout.

```text
14/14 acceptance tests passed.
674 passed, 36 warnings in 90.22s (0:01:30)
```

### Intake and administration refinement

The desktop sidebar stays static. Short windows open Study resources beside the rail. The intake uses one rounded upload panel with a plain replay and download row underneath. Users are edited one at a time, and the Audit log uses an action selector and responsive event rows.

```text
14/14 acceptance tests passed.
675 passed, 36 warnings in 272.47s (0:04:32)
```

The last layout and copy revision passed 67 focused Python tests. Chromium passed 27 layout checks and nine automated accessibility scans. Browser interactions covered the fixed sidebar, keyboard access to Study resources, audit filtering and column headings, account editing, and sample paste and file selection.

### Landing hero and closing section

Grouped the illustration and its controls in one figure. Shortened the entrance so the title and sign-in action are visible from the start. Playback pauses when the figure leaves view, and reduced motion presents a still illustration with working tabs. Removed the secondary footer band and its animation code.

```text
14/14 acceptance tests passed.
684 passed, 36 warnings in 124.31s (0:02:04)
```

After the footer removal, 54 focused Python tests passed. Chromium verified 12 layout and language combinations, two automated accessibility scans, keyboard control, pause and resume, offscreen pausing, reduced motion, and the sign-in link with JavaScript disabled.

### Standalone logo

The shared header, favicon, and README use the transparent Discern mark. Chromium verified the image on the dark landing page and the light workbench.

```text
14/14 acceptance tests passed.
685 passed, 36 warnings in 114.87s (0:01:54)
```

### NFR: timing script, coverage and one-command start (D039)

Plan and pass marks were locked in D039 before the timing script was run. All four checks in the Phase-2 document's NFR are met.

| NFR check | Result |
|---|---|
| 1. 100 samples in under 1 minute | Met. VCF upload (100 samples) median 1.71 s, slowest 2.02 s; CSV batch (100 samples) median 3.26 s, slowest 3.31 s; whole 300-sample cohort median 9.58 s. Mark 60 s. `scripts/perf_batch.py` writes `docs/evidence/nfr/batch100_timing.json`. |
| 2. Tests cover the Phase-2 code, coverage of at least 60%, one command | Met. 84.9% of all of `src/discern` (4,474 of 5,271 statements); Phase-2 code 96.0% (lab 98.5%, api 93.9%, i18n 98.0%, vcf 90.2%). One command: `make coverage` or `python -m pytest tests/ -q`. Evidence: `docs/evidence/nfr/coverage_summary.json`. |
| 3. An end-to-end test of the main flow | Met. `tests/test_lab_workflow.py` (upload, review, PDF report, audit log), `tests/test_upload_integration.py`, and the 100-sample VCF test in `tests/test_vcf.py`. |
| 4. One-command setup and a README with run steps, environment variables and test commands | Met with a start script (the document allows a start script instead of docker compose). `.\serve.ps1` or `sh serve.sh` installs the dependencies, sets up keys and accounts once, and starts the app. Tested on a clean copy with an empty virtual environment. The README has the run steps, the environment variable table and the test commands. |

```text
14/14 acceptance tests passed.
691 passed, 37 warnings in 822.99s (0:13:42)
```

The suite took 13 minutes 42 seconds this time because the laptop was heavily loaded (OneDrive was syncing the folder); the same suite without the 7 new tests took 2 minutes 34 seconds earlier the same day. The 7 new tests (`tests/test_nfr_scripts.py`) take about 23 seconds on their own. Ruff is clean on the files touched. No model, threshold, catalogue or `results/` file was touched.

Not done here: a `docker-compose.yml` and building the Docker image (Docker is not installed on this laptop), running `serve.sh` on macOS or Linux (its syntax was checked with `sh -n` only), and a CI workflow.

### Compact audit batch details

Batch sample IDs open from a count-labelled disclosure in the audit table. The list has a bounded height, and the stored audit details and verification chain retain their existing behaviour. The new disclosure text is available in English, Telugu and Hindi (draft translations).

```text
14/14 acceptance tests passed.
51 passed in 9.16s (admin and i18n tests)
All checks passed! (Ruff on the changed test)
```

### Audit sample-ID search

The admin audit log searches recorded sample IDs by case-insensitive substring, including the IDs inside encrypted batch details. Filtering precedes pagination, and the action filter can be combined with the search. Matching batches open with matching IDs at the top. New uploads record every sample ID, including those beyond the previous 200-ID limit. Older audit entries retain the IDs originally recorded. Regression tests exercised a signed-in CSV upload with 201 samples, review entries, search across pages, role checks and the intact audit chain. The new text is available in English, Telugu and Hindi (draft translations).

```text
14/14 acceptance tests passed.
221 passed in 40.43s (admin, i18n, lab workflow and security tests)
All checks passed! (Ruff on the changed Python files)
```

### One-page architecture diagram (README)

The Phase-2 submission list asks for a README with a one-page architecture diagram. The README had a diagram of the scoring engine only, with no login, roles, lab workspace, storage, audit log or languages. A system-level diagram was added above it; the older one stays under "Inside the scoring engine".

- Source: `docs/assets/architecture.mmd` (mermaid). The README block is a copy of it; GitHub draws it. Static `docs/assets/architecture.svg` and `docs/assets/architecture.png` were rendered from the same file with mermaid 11 in headless Edge (the SVG records the source hash).
- Every file named in a box exists, and the claims were checked against the code. Three corrections came out of that check: some pages are open without login (landing, login, health, language switch), only samples, reviews and audit details are AES-sealed (accounts hold bcrypt hashes), and the PDF report can be made without a review.
- Checked: the SVG parses as XML and shows all labels when loaded as an image; the PNG is 4238 x 3716 pixels.
- `tests/test_architecture_diagram.py`: 10 tests. Changing the source makes three of them fail (README copy, a claim, the stale SVG), which was tried and then undone.
- Documentation only. No model, threshold, catalogue or `results/` file was touched.
