# Decisions & Pre-registration — Discern

Convention (AGENTS.md rule 12): every ambiguity is resolved to the simplest option and logged
here. Every novelty experiment is pre-registered BELOW **before** it is run. No model is tuned
to hit a number; all rungs and negative results are reported.

---

## D001 — Environment & reproducibility (locked 2026-11-18T18:38Z)
- Python 3.12.16 (conda env `discern`). Direct interpreter used:
  `C:/Users/shaah/miniconda3/envs/discern/python.exe` (`conda run` hit a plugin error; bypassed).
- Exact versions: scikit-learn 1.9.1, pandas 3.1.1, numpy 2.5.5, scipy 1.18.1, pyarrow 26.0.1,
  catomatic 0.2.3, piezo 0.9.2. These are pinned in requirements.txt for cloud→local invariance.
- **Feature count is 120** (111 vocabulary + 9 biology aggregates) all-data; 91–97 per fold.
  The spec's "about 135" was inaccurate prose; all docs/latency claims use the measured 120.
- pandas 3.1.1 / numpy 2.5.5 are newer than the spec floor (>=2.2 / >=1.26). E01–E04 reproduced
  EXACTLY on these versions, so no drift; versions are pinned to keep it that way.
- Known warning: sklearn 1.9.1 deprecates `LogisticRegression(penalty=...)` (removed in 1.10).
  Results unaffected now (l2 is default). Cleanup item: drop the explicit `penalty="l2"` arg
  before upgrading sklearn past 1.9. Do NOT change it mid-experiment (would alter the fit path).

## D002 — Cohort definition (fixed)
- Production/training cohort = **11,868 samples / 866 resistant** (CRyPTIC QUALITY=HIGH 10,704/83
  + NICD 1,164/783), per AGENTS.md §5. The repo DST files hold 22,347 R/S IDs (incl. LOW/MEDIUM
  quality and SEQTREAT/CLIRES sources); the QUALITY=HIGH + genome inner-join yields 11,868.
  We do NOT silently switch cohorts. External cohorts are additional, never merged into training.

## D003 — Enhanced-mode isolation (hard rule)
- All novelty changes (mechanism features, epistatic veto, shrinkage, conformal) live behind
  config flags in `config.yaml:enhanced`, **default OFF**. Golden mode (flags off) must stay
  byte-identical to E01–E04. A test asserts golden outputs unchanged when flags are off.
- "Enhanced" results are reported as separate model folders, never overwriting golden results.

## D004 — G0 status: COMPLETE, 14/14 PASS ✅
- E01–E13 all within tolerance (see docs/PROGRESS.md gate table). Identical to the cloud run →
  cloud→local invariance confirmed on pandas 3.1.1 / numpy 2.5.5 / sklearn 1.9.1.
- Data manifest: 138 files, manifest_sha256 40a4ac904529c836… (data/raw/MANIFEST.json).

## D005 — Method-fidelity corrections during G0 (NOT tuning)
- `vocab_from`: `core[mask]` selects columns on integer indices in pandas 3.x → use `.iloc[mask]`.
- E10 ECE: adopt standard quantile binning (sklearn calibration_curve convention). Hand-rolled
  edges gave 0.142 vs 0.101; standard gives 0.101 exact. Brier matched throughout → probabilities
  were correct; only the binning convention differed. This is method fidelity, not number-chasing.
- E11 "1:1 balanced" means 1:1 RESAMPLING (undersample majority), not class_weight. class_weight
  keeps all data (AUPRC 0.684); resampling drops data (AUPRC 0.659 ≈ spec 0.653). Corrected.
- E08 subset = 312 samples / 143 sets (spec "about 328/170"); acceptance is the AUC range
  (0.50–0.65) → 0.593 passes. Subset-count variance noted; negative result unchanged.
- None of these changed a model to hit a target; they corrected the experimental method to match
  the spec's intent. All rungs and the E08 negative result are reported as-is.

---

# PRE-REGISTRATION (timestamp 2026-11-18T18:38:14Z)

At this timestamp `results/` contains ONLY G0 baseline runs (e01–e04). No E14/E15/E16/E17/EXT
result file exists. Each experiment below is locked before execution. Primary metrics and the
decision rule are fixed now; we will report whatever comes out, including failures.

## P-E16 — Mechanism biology + epistatic veto (G2)
- **Hypothesis:** position/reading-frame-aware truncation features (Snobre 2024) and a
  high-confidence mmpL5/S5 epistatic veto improve correctness of Rv0678 loss-of-function calls.
- **Method:** build `models/lof_effects.csv` from Rv0678 CDS (NC_000962.3:778,990–779,487, +,
  GTG start, 165 aa; ~200 nt 3' flank for alternative-reading-frame continuation). Classify each
  observed stop/indel: first-stop region (DBD ≤99 / mid 100–160 / late >160), ARF-conserved
  (≥90% identity over dimerization region). Veto fires only on HIGH-confidence LoF (frameshift/
  stop, not single-nt homopolymer indel); NEVER on atpE-driven R.
- **Primary outputs (descriptive FIRST):** carriers per first-stop class with n_resistant and
  fraction — does Snobre's 24.8% susceptible-frameshift replicate in THIS lineage mix? Report
  even if it contradicts. THEN ablation: catalogue+LR with mechanism features OFF vs ON, veto
  OFF vs ON, on S1 and cross-source. Enumerate EVERY call flip with its true label.
- **Decision rule:** ship enhanced only if it improves pre-registered primary metrics under
  patient-grouped CV without degrading external validation; otherwise report and keep golden.
- **Possible negative outcome:** few truncation carriers → negligible metric move; or Snobre
  fraction does not replicate → report the tension. Either is a valid result.
- **Caveats:** mmpL5 LoF calls are noisy (repeat-rich, 84,815 rows); veto may remove true R —
  audit flips. Small n → correctness claim, not an accuracy revolution.

## P-E14 — Conformal risk-controlled certificates (G3)
- **Hypothesis:** LTT/Bentkus risk control gives distribution-free abstention certificates,
  re-weighted to user prevalence, replacing hand-picked NPV/PPV thresholds.
- **Method:** on inner OOF calibrated scores, grid (t_S, t_R); certify S-zone error ≤α (0.015)
  and R-zone error ≤β (0.20) at δ=0.05 via Bentkus p-values; class-constant prevalence weights
  (Tibshirani 2019). Lineage as covariate only.
- **Primary metrics:** empirical S-zone/R-zone error vs targets; certified bound vs achieved;
  U-zone size + resistant-in-U; across S1 / LOSO / cross-source. Report where certificates
  BREAK under lab shift (expected; a result, not a failure).
- **Honest constraint:** ~170 positives/fold → R-zone bound is wide (report Bentkus bound, not
  the 0.80 point target). U-zone likely widens vs baseline. Pre-registered as acceptable.

## P-E15 — Value-of-information lab queue (G4)
- **Hypothesis:** info-gain ranking resolves more catalogue-U samples per phenotyped variant set
  than count-only ranking.
- **Method:** score(set) = n_U_carriers × expected beta-binomial entropy reduction after one
  label. Retrospective label-reveal simulation: for K=1,2,5,10,20,50 reveal existing labels of
  top-K sets, rebuild catalogue decisions, measure %U resolved. Baselines: count-only, random.
- **Primary output:** %U-resolved vs K curves for all three rankings. Report if info-gain barely
  beats count-only (valid negative).
- **Caveat:** retrospective, assumes catalogued variants transfer across lineages; not prospective.

## P-EXT — External validation (G5, the headline)
- **Hypothesis:** the tool generalizes to non-overlapping external cohorts.
- **Cohorts (assert ZERO training-ID overlap before testing):**
  - KMVALIDATION2025: 792 isolates / 35 R (CRyPTIC v3.4.0). Assay/CC UNDOCUMENTED (MEDIUM) →
    stratify SA vs China vs Italy; **sensitivity analysis, NOT headline proof.**
  - Sobol 2026 KZN: 423 with BDQ pDST, MGIT 1.0 (assay-matched to NICD). Get EXACT pDST-R count
    from supplement (paper's "89" is GENOTYPIC, not pDST). Strongest external anchor.
  - Choi 2026 Korea: 49 isolates; breakpoint ≥0.5 ≠ WHO CC → reclassify at 1.0 / 0.25 first.
- **Primary metrics:** sens/spec per cohort + caveats; pooled only with assay stratification.
- **Hard limit:** NO Indian external resistant isolates exist in public data → NO Indian-
  sensitivity claim, ever. Indian audit = false alarms only.
- **Possible negative outcome:** external spec collapse (cf. Rojas-Fuertes 88%→47.5%). Report
  honestly; still the first external evaluation for a BDQ triage tool.

## P-E17 — Borderline-MIC label-noise audit (G6)
- **Pre-registered as a SENSITIVITY ANALYSIS, not a model change.** Samples with MIC within ±1
  two-fold dilution of CC (CRyPTIC plate 0.25; MGIT 1.0): n, n_resistant, share of positives;
  E04 metrics recomputed excluding them, side-by-side. Production model keeps ALL rows. A
  margin-weighted fit may be shown as a third column but is NEVER promoted from this audit alone.

## P-G7 — Same-data head-to-heads
- vs WHO v2 as-is on identical 11,868 (binary AND ternary at matched FRS conventions; note our
  ternary 0.735 does NOT yet beat WHO at FRS 0.25 = 0.769).
- vs Adlard under BOTH shuffled (their protocol) and patient-grouped (ours).
- vs Ghosh ONLY if their 632 isolates are reconstructable from Tables S9/S10; check training
  overlap first; if infeasible, say so. NEVER compare AUC across different cohorts.

---

## Claims guardrails (binding)
- ALLOW: "beat WHO v2 binary sensitivity on identical data"; "first phenotype-weighted tNGS
  panel coverage audit (to our knowledge)"; "validated on N non-overlapping external isolates
  [cohorts, assay caveats]"; "first predictive integration of truncation-position/ARF reasoning
  for BDQ (to our knowledge)"; "audited epistatic downgrade rule".
- FORBID: "first lineage-deconfounded" (Kulkarni/catomatic prior art); "first ML/minor-allele/
  probability model" (Ghosh/Adlard); "catalogues ignore context"; "works on Indian patients";
  "predicts new variants"; "doubled PPV" (realistic ~50→60 at 2%); any cross-dataset "beat";
  unqualified "first externally validated"; guaranteed NPV/PPV without bound+δ; rupee savings.
- Sensitivity ceiling ~84% (731/866 carry a known-gene variant; ~16% invisible). Never promise beyond.

## No-tuning commitment
We will not adjust models, thresholds, or feature sets to hit a target number after seeing
results. The ladder (M0 baseline → M1 mechanism → M2 veto → M3 shrinkage → M4 conformal) is
ablated rung-by-rung; the highest rung that improves the pre-registered primary metrics under
patient-grouped CV AND does not degrade external validation is shipped. If none beats baseline,
we report that and ship baseline + external validation + certificates. Every number in the UI,
README, and model card is read from results/*.json via results/index.json — never hand-typed.

---

## D006 — Per-model production artefacts (root `models/`)
Root `models/` holds the RUNNABLE production artefacts (metrics live in `results/`). Layout is
**per-model** so retraining never overwrites an earlier model:
`models/<model_name>/{<model>.joblib, metadata.json, catalogue_bdq.csv, catalogue_version.json}`.
`metadata.json` carries versions, manifest hash, training prevalence (866/11868), thresholds
`lo`/`hi`/`t_bin`, feature names, and hashes of cited results files. The product loads the chosen
folder via a metadata pointer; default production pick = golden LR (F2) unless a higher ladder rung
wins under the no-tuning rule. P-E16's `lof_effects.csv` lives at `models/lr_mechanism/lof_effects.csv`.

## D007 — Step A model-class ablation (exploratory, a priori configs, NOT tuned)
Same F2 features, S1 patient-grouped 5-fold, nested patient-grouped Platt + thresholds as E04.
Generalized runner `nested_oof_est` reproduces golden E04 exactly (LR-L2 AUC 0.908539 == E04).
Fixed a priori hyperparameters: LR-L1 C=0.3 liblinear; RandomForest 300 trees min_samples_leaf=5
max_features=sqrt; HistGradientBoosting 200 iters lr=0.1 15 leaves l2=1.0; linear SVM C=0.3
(decision_function → Platt). Results (results/models/<name>/e05b_model_cv, descriptive):

| model | AUC | AUPRC | binary sens/spec | sens@spec0.985 |
|---|---|---|---|---|
| rf_model | 0.9094 | 0.6818 | 0.8337/0.9548 | 0.6594 |
| lr_model (golden) | 0.9085 | 0.6836 | 0.8349/0.9481 | 0.6039 |
| lr_l1 | 0.9053 | 0.6753 | 0.8395/0.9455 | 0.5993 |
| hgb_model | 0.9052 | 0.6787 | 0.8372/0.9528 | 0.6259 |
| svm_model | 0.8953 | 0.6829 | 0.7979/0.9766 | 0.6732 |

**Decision:** no candidate beats golden LR by >0.005 AUC (RF +0.0008, within noise). KEEP golden
LR (F2) as production. SVM trades AUC for higher sens@spec0.985 (0.673) and specificity (0.977) —
noted as an operating-point alternative, not a winner. match != beat; no tuning.

## D008 — Concurrent-agent collision (resolved)
A Codex run built the verifier milestone (recomputing `eval/verify.py`, `tests/test_verify.py`
7 tests, `Makefile`) before Step A. Qoder accidentally overwrote `eval/verify.py` and restored it
from the git index (`git show :eval/verify.py`). Confirmed green: verify 14/14 acceptance pass,
pytest 7/7 (the earlier "7 errors" was a `--basetemp` permission artifact, not a test failure).
User confirmed Codex stopped; Qoder continues solo. Added `eval/run_all.py` (ordered pipeline
orchestrator; runs all or a named subset). Codex's verifier/Makefile/tests kept intact.

## D009 — G5 external validation: characterization DONE, genotype pipeline BLOCKED
Verified from local data (eval/ext_validate.py): KMVALIDATION2025 BDQ = 792 isolates / 35 R
(prevalence 0.0442), all MEDIUM quality, METHOD_3/METHOD_CC UNDOCUMENTED, ZERO training-ID overlap;
lineage L2=559/L4=198/mixed=20/L1=9/L3=6 (R: L2=22/L4=9/L1=4). Sobol = 744 SA run accessions
(423 pDST subset + exact pDST-R count NOT verifiable locally; paper's "89" is genotypic). Choi = 49
Korea accessions (breakpoint >=0.5 != WHO CC; reclassify first).
**BLOCKER:** external variant calls are NOT local. The CRyPTIC v3.4 parquets present are
phenotype/metadata only (DST_MEASUREMENTS, DST_SAMPLES, GENOMES, WGS_SAMPLES); the schema documents
a MUTATIONS table that was not downloaded. Sobol/Choi are accession lists only (need ENA raw reads
PRJNA1257273 / PRJNA1301050 + variant calling + supplement pDST counts). No documented fetch URL in
the repo. **No external sens/spec fabricated.** To finish G5: acquire CRyPTIC MUTATIONS (BDQ genes)
for the 792 KM isolates (and/or ENA reads for Sobol/Choi), then run catalogue+model. KM remains a
sensitivity analysis (assay undocumented), NOT headline proof. NO Indian external R exists ever.

## D010 — E18 expanded-training: NEGATIVE result (more data does NOT beat metrics)
Downloaded full CRyPTIC v3.4.0 MUTATIONS (Zenodo 15680920). Tested richer training (KM held out):
- HIGH+MEDIUM expanded (23,441 / 1,046 R, +182 new R): S1 AUC **0.838** (golden 0.909);
  NICD->CRyPTIC sens collapsed to 0.332 (golden 0.675); KM external AUC 0.864 (golden prod 0.868).
- HIGH-only expanded (16,923 / 201 R, CRyPTIC only — NICD is MEDIUM so excluded): S1 AUC **0.667**;
  KM external AUC 0.863.
**Conclusion:** the golden pooled AUC 0.909 is a COHORT-COMPOSITION effect — NICD (783 R, high
prevalence, clear resistance) dominates the signal. Adding CRyPTIC isolates (low prevalence, harder
borderline/invisible resistance) dilutes it; CRyPTIC-only resistance is intrinsically hard (AUC 0.667).
Naive data expansion does NOT improve metrics. KM external generalization (~0.86) is stable regardless.
Golden baseline + production UNTOUCHED. Genuine improvement levers: assay-matched resistant-rich data
(e.g. Sobol KZN MGIT 1.0, like NICD) for diversity, and mechanism biology for hard CRyPTIC cases —
not quantity. No tuning; negative result reported honestly. `models/lr_expanded/e18*`.

## Acceptance verifier

Use the index as the registry of saved reports. Recompute each check from the reported
observations, targets, and tolerances, then compare the outcome with the saved flags.
Show descriptive records separately and exclude them from the acceptance count. A run
with no indexed acceptance checks fails. Write a full-precision failure report when a
value exceeds its tolerance.

## D011 — E19 production ship decision (veto rule locked 2026-11-19T05:51:21Z)

> Adopt the epistatic veto as a Tier A production catalogue modifier ONLY IF on the
> KM external cohort: (a) spec_firm(veto) >= spec_firm(golden) [no external specificity
> degradation]; AND (b) every veto flip is R->U with ZERO true-R->S [never misses a
> resistant as susceptible]; AND (c) the S1 sens_firm reduction <= 0.005 [D007 noise
> margin; actual -0.00063 passes]. Otherwise KEEP the golden catalogue and report the
> veto as an audited descriptive safety rule. Model class stays golden L2 LR regardless.

### Recorded outcome

**Production uses golden L2 LR (F2) and the golden catalogue in `models/lr_model/`,
with the audited Tier A veto enabled in `config.yaml`.** Setting
`enhanced.epistatic_veto: false` selects golden mode. The enabled predictor uses the
existing E16 high-confidence annotations in `models/lr_mechanism/lof_effects.csv`
because live requests carry variant names and fractions. The modifier acts on
annotated variants and sends affected R calls for lab testing.

| Rung | Outcome |
|---|---|
| M0 golden | Retained. E21 found no candidate that cleared the joint D013 gate. Golden KM model AUC was 0.868183. |
| M1 mechanism | AUC gain 0.000249 fell below the S1 margin. Sensitivity at 98.5% specificity rose 0.012702. The S1 result resolved the ship decision. |
| M2 veto | Adopted under D011. KM firm specificity stayed 0.988136 and firm sensitivity stayed 0.791667. KM had zero flips, so the external safety condition passed without observing a downgrade. S1 firm sensitivity fell 0.000631, within the 0.005 margin. Of the 41 S1 R-to-U downgrades, 2 were truly resistant and 39 truly susceptible. |
| M3 shrinkage | Evidence-card analysis only. The saved audit covered 1,042 variants and recorded 48 grade flips. |
| M4 conformal | Report the certificates and observed lab-shift failures. At delta 0.05 the R-zone bound was 0.196307 against a 0.20 target. The best S-zone bound was 0.015516 against a 0.015 target. The full policy would raise unresolved calls from 630 to 11,617 and stays disabled. |

The KM cohort is a sensitivity analysis with 35 resistant isolates, medium-quality
phenotypes, and undocumented assay and critical concentration. The certificates
and observed transfer failures motivate per-lab prevalence reporting.
[KM veto audit](../results/approaches/ship_decision/e19_km_veto/results.json) ·
[Ladder summary](../results/approaches/ship_decision/e19_ladder_summary/results.json) ·
[E21 comparison](../results/approaches/head_to_head/e21_comparison/results.json)

Production SHA-256 values at E19

| File | SHA-256 |
|---|---|
| `models/lr_model/catalogue_bdq.csv` | `a514efec80a9a63aafb76032c669d5916ebd84db135683714154b6ce186a7e3d` |
| `src/discern/decision.py` | `83cc79bc0d7b3dffb3b3fd816c87c137c8317588b7bd2c1f441d4c84260a46c3` |
| `src/discern/mechanism.py` | `8157ed7aee13edee5cd698e0950b0c9122e5f8d1b883144025f44c1e30bf1730` |
| `config.yaml` | `4bf1717f2c90757725be2f2cbb5263efab8df63ec110e1105483affcc30cbfd2` |
| `models/lr_mechanism/lof_effects.csv` | `d8b4ea377199b28f2960d21be3577ed036b4793064cab4e0f1f90c9603629ac4` |

_Amended by D019: the live predictor now takes the high-confidence flag from the audited live policy (`verify_v3_fixes/veto_policy`), not from this file. The pinned file keeps its E19 hash and is not edited._

## D012 — E21 tuning grids and evaluation protocol (locked before fitting)

Compare five classifiers on the golden F2 features and saved S1 folds. In each outer
training fold, learn the vocabulary from variants with at least three training carriers.
Select by mean ROC AUC using `GridSearchCV` with patient-grouped `GroupKFold(3)`
and `n_jobs=-1`. The estimator seed is 1 where applicable.

| Model | Fixed settings | Grid |
|---|---|---|
| `lr_l2_tuned` | LogisticRegression, penalty=l2, max_iter=4000 | C: 0.03, 0.1, 0.3, 1.0, 3.0 |
| `lr_l1_tuned` | LogisticRegression, penalty=l1, solver=liblinear, max_iter=4000, random_state=1 | C: 0.03, 0.1, 0.3, 1.0, 3.0 |
| `rf_tuned` | RandomForestClassifier, random_state=1, n_jobs=-1 | n_estimators: 300, 600; min_samples_leaf: 1, 3, 5, 10; max_features: sqrt, 0.5 |
| `hgb_tuned` | HistGradientBoostingClassifier, random_state=1 | learning_rate: 0.05, 0.1; max_leaf_nodes: 15, 31; l2_regularization: 0, 1, 5; max_iter: 200, 400 |
| `svm_tuned` | SVC, probability=False, max_iter=4000, gamma=scale | C: 0.1, 0.3, 1, 3; kernel: linear, rbf |

Refit the selected setting on the same three inner training splits for held-out
raw scores. Fit Platt scaling (logistic regression with C=1e6) on those scores,
using logit probability or the SVM margin. Use the golden threshold procedure
on calibrated inner scores (Youden, NPV ≥0.985, PPV ≥0.80, minimum 20 rows).
Refit on the full outer training set and score the held-out fold. Pool S1 scores
for AUC, AUPRC and sensitivity at specificity 0.95, 0.97 and 0.985. Use each
fold's training thresholds for binary sensitivity/specificity and ternary coverage.

Repeat selection, calibration and refit on all golden training samples, then score
the fixed KM cohort after checking for zero isolate-ID overlap. Report KM AUC,
sensitivity/specificity at the training Youden threshold, and ROC sensitivity at
specificity 0.95. The latter describes the held-out ROC curve. KM has undocumented
assay and critical concentration and is a sensitivity analysis. All E21 metrics
are descriptive.

Execution note, added before inspecting held-out scores. The first launch
left liblinear's random state implicit. The comparison was rerun with the
registered seed explicitly applied to that solver. The grids and rule stayed fixed.

## D013 — E21 decision rule (locked before fitting)

Rank candidates independently by unrounded S1 AUC and KM AUC, alongside the golden
LR references from E04 and the production KM evaluation. A candidate qualifies if
its S1 AUC improvement exceeds the existing D007 margin of 0.005 and its unrounded
KM AUC is at least the golden KM AUC. Keep golden LR if no candidate qualifies.
Record every candidate meeting the rule for separate E19 review. Log all settings
and outcomes. Keep the production decision with E19.

## D014 — G8 research explorer

The browser and CLI retrieve saved results for the bundled held-out records. The
upload accepts either recorded IDs or complete archived variant profiles. Profile
matching uses the original rows and allele fractions and ignores row order.
The interface shows the catalogue call, saved score, and laboratory finding first.
Study provenance, carrier evidence, and prevalence estimates remain accessible on
the result page. The Docker image uses the archived data and excludes trained
inference artifacts.

The uncertainty report resamples patients from the existing S1 predictions and
computes Wilson intervals from the saved KM firm-call denominators. It preserves
all E01–E21 result records and uses the seed already registered in the configuration.

## D015 — Backend validation and predictive-value reporting

The explorer returns typed upload errors with locations when the CSV provides
enough information. Replay derives its reference prevalence from the other
folds of the saved S1 cohort and marks individual uncertainty and call traces as
unavailable. The legacy engine defers calls on catalogue processing errors.

The prevalence control uses the archived probabilities of each firm call across
the full cohort. The legacy engine uses E03 rates in golden mode and E16 rates
when the veto is enabled. This corrects PPV and NPV reporting while preserving
saved calls, scores, and evaluation records.

## D016 — Epistatic veto allele-frequency linkage and scientific literature alignment

1. **Epistatic Veto Allele-Frequency Linkage (WHO Catalogue v3 / TB-Profiler v6.6.5)**:
   The epistatic pump downgrade rule (`mmpL5`/`mmpS5` LoF vetoing `Rv0678` resistance) requires allele-frequency linkage:
   `FRS(pump_LoF) >= FRS(Rv0678_LoF) - 0.20`. A minor subclone pump LoF (e.g. 10%) cannot inactivate efflux in a dominant (e.g. 95%) resistant clone.
2. **Prior Art & Novelty Alignment**:
   WHO catalogue guidance and TB-Profiler are relevant prior art. Discern reports its archived evaluation of a downgrade to laboratory referral. The archived comparison does not establish clinical validity or validate the open live-path issues.
3. **Snobre 2024, Schön 2025, and Köser 2024 Framing**:
   Frameshift-susceptibility rates reported by Snobre et al. (AAC 2024) are interpreted alongside Schön et al. (AAC 2025), which demonstrated laboratory-specific MGIT MIC shifts in the underlying cohorts. Discern's multi-source cross-validation across CRyPTIC + NICD provides an independent benchmark on this active debate. Furthermore, `Rv0678@c-11a` (our canonical unresolved case) is explicitly framed as conferring borderline hypersusceptibility/low-level MIC shift (Köser et al., ERJ 2024), warranting laboratory culture testing (`U`) rather than a binary call.

## D017 — Live upload sessions and dated visits

The local single-worker app keeps completed uploads in a bounded in-memory cache. Live links carry a batch identifier and require the uploading browser's session cookie. Replay URLs without a batch identifier open the saved case and use its recorded score. A prevalence explicitly selected in the result form takes priority over a converged batch estimate.

Serial charts require comparable dates. Undated observations remain visible in the batch. A patient with a mix of calendar dates and day offsets has no common time axis until the input uses a single date convention. Batch prevalence uses the earliest dated isolate per patient and uses sample ID to break ties.

## Result evidence and archived evaluations

A saved referral with no recorded rationale shows the missing reason explicitly. A live catalogue failure is distinct from an unresolved catalogue observation. Variant counts from each study source are primary. The pooled interval remains available in a disclosure. A phase limitation is shown separately when a profile contains several variants.

E10 uses known target prevalence from archived labels. E15 uses equal numbers of variant sets, so its comparisons can consume different numbers of lab labels. Its new count of unrevealed samples counted as resolved is the archived total minus the number of revealed labels. Both reports retain their existing archived metrics.

The live software checks use known archived inputs and an empty profile with a new upload identifier. Neither establishes accuracy for a biologically unseen isolate. The understanding study is specified in [the comprehension study protocol](RESULT_REVIEW_PROTOCOL.md).

## D018 — Verify v3 bug-fix comparisons

Use `5e3432e` as the baseline and the existing data manifest, S1 patient folds, and recorded cross-source definitions. Pin the golden model, registered acceptance artifacts, and replay data by SHA-256. Golden calls and scores retain their recorded values. Live changes require a recorded cause and separately verified output. Run experimental evaluations in a scratch output root. Keep the historical E16 candidate screen separate from the production predictor policy.

For B7, reconcile raw rows to cohort exclusion, synonymous, null, below scoring floor, or eligible. Record source, gene, and notation category as aggregate counts. Compare B7, B8, and B3 independently against the pinned baseline before combining. For catalogue changes, report R/S/U transitions, true labels, firm sensitivity and specificity, coverage, and referrals by source on S1 and both cross-source directions. Review the fixed KM cohort under D011. Missing evidence stays explicit. Use the frozen catalogue without the revised modifier if a candidate fails its promotion gate. D013 applies to new scoring models.

Compute the B11 panel comparison from distinct resistant isolate gene sets under the unchanged E24 scoring floor. Report a corrected descriptive record separately from the old report. For N3, use fold-specific thresholds and report the out-of-fold band risk without changing either threshold. For N4, assess raw and anchored values from the same held-out site predictions, with sites of at least 100 cohort isolates as specified in the PDF comparison. Require both MAE and RMSE to be no worse before promoting the anchored estimator. Flag boundary collapse under either method and preserve manual precedence.

For N6, use the same archived U universe, compare strategies at equal numbers of unique tests, and measure incremental proxy resolution above the zero-test state. Estimate priors only from firm-case evidence. Preserve the legacy E15 report. The revised result is retrospective and does not drive the live queue.

## D019 — Verify v3 final implementation decisions

1. **B3 modifier indels.** An `mmpL5` indel is never an eligible modifier. The package holds no `mmpL5` coding sequence and no read phasing, so net reading-frame and 30 bp combination rules cannot be evaluated. An uncertain modifier is insufficient, so the call stays as the frozen catalogue gave it. Eligible modifiers are an `mmpL5` stop (codon 1 to 964) or a full deletion, with modifier FRS above 0.90 and at least driver FRS minus 0.20. The downgrade is R to U only. `mmpS5` raises an investigational warning and never downgrades. Only an `atpE` missense variant scored at FRS 0.1 or above bypasses the downgrade (N1).
2. **B4 unlisted truncations.** An `Rv0678` stop or indel that the archive does not list gets a reference-derived annotation when the stated residue or deleted bases match the `Rv0678` reference. It is marked `reference_derived`. Names that cannot be resolved are marked unverified. The annotation informs the evidence card and the late-truncation note. It never grades a variant and never extends the audited downgrade set, because the deployed rule must stay paired with the metrics that audited it.
3. **B8 homopolymer flag.** The case-insensitive reference is applied through the audited policy set (105 high-confidence variants). The pinned `lof_effects.csv` has 119 because of 14 homopolymer single-base insertions, and it stays byte-identical. Live cards override its flag from the audited set.
4. **B9 assay precedence.** The form assay applies when it is not the default `wgs`. Otherwise the vendor-inferred assay applies. A per-row `assay` column in a Discern CSV overrides both. An unknown or conflicting value raises a typed error. An explicit `wgs` cannot override vendor inference.
5. **B10 scoring floor.** An assay can report a variant below the model scoring floor. The panel audit marks that gene `mutated_below_scoring_floor` and adds `PANEL_FINDING_BELOW_SCORING_FLOOR`. The call is unchanged. Only the Deeplex floor (0.03) can trigger it.
6. **B14 asymmetry.** A live catalogue exception returns U with `CATALOGUE_EVALUATION_FAILED`. The offline baseline functions keep exception to S because they reproduce the published WHO v2 evaluation. The two paths answer different questions.
7. **N3 reporting.** Report two views and change neither threshold. Fold-specific bands describe each fold. The shipped thresholds give a pooled band with `t_bin` 0.0230 below `lo` 0.0549, 157 isolates and 24 resistant. The model card states both figures from `verify_v3_fixes/statistics`.
8. **N4 estimator.** The Beta(1.5, 28.5)-anchored estimator is promoted because its MAE and RMSE are both no worse than the raw estimator. A boundary-collapse flag is reported for either method. A manual prevalence still takes precedence.
9. **Deferred.** N2 (shrinkage kappa is uncapped, and shrinkage stays disabled in `config.yaml`), N5, N7, N8, N9 and N10 belong to the later research phases in the plan. B11 against the gitignored cohort table cannot be verified without the raw data.

## D020 — Pillar 1 pre-registration: assay-anchored, mechanism-resolved posterior (locked 2026-12-18T13:40:42Z)

Registered before any Pillar 1 experiment ran. Source: Verify v3 specification §4, §5 and §12. Pillar 1 adds analysis and a new scoring candidate behind flags. It changes no Tier A call, no golden artefact and no default.

**What was inspected before this record.** Data schema, join coverage, lineage and MIC availability, and whether each recorded phenotype follows one cutoff per assay. No genotype-to-phenotype relationship, no MIC of any genotype group and no model score was examined.

| Fact | Value |
|---|---|
| Cohort isolates with lineage in CRyPTIC v3.4.0 | 11,581 of 11,868 |
| Cohort isolates with an MIC, CRyPTIC / NICD | 10,704 / 612 |
| CRyPTIC label rule | resistant if MIC > 0.25 mg/L (broth microdilution plate), 0 mismatches in 9,077 exact MICs |
| NICD label rule | resistant if MIC > 1.0 mg/L (MGIT 960), 0 mismatches in 577 exact MICs |
| Sites | 11 (10 plate sites, 1 MGIT site shared with NICD) |

**Definitions (fixed).**
1. Estimand: probability of phenotypic resistance at assay a and cutoff CC_a given genotype in covered loci, lineage and stratum. It is not clinical failure.
2. Borderline: plate MIC in {0.12, 0.25, 0.5} mg/L, MGIT MIC in {0.5, 1, 2} mg/L. Clear-S is below the borderline range and clear-R is above it. Censored MICs ("<=", ">") are assigned by the bound.
3. Classes: Rv0678_lof (indel or stop), Rv0678_missense_dbd (codons 34 to 99), Rv0678_missense_other, Rv0678_promoter, pepQ_lof, pepQ_missense (missense, promoter and other), atpE_missense, atpE_other, with mmpL5 loss of function and c-11a as modifiers. No exceptions list is added. The pepQ and atpE splits were identified after viewing the data, so they are tested on held-out sites (experiment 5).
4. Retained variant: non-synonymous, non-null, FRS at or above the scoring floor, as in the golden model. Genotype-invisible resistant isolates have no retained core-gene variant.
5. Splits: S1 patient-grouped five-fold, leave-one-site-out over 11 sites, leave-source-out in both directions, and leave-lineage-out. Nothing is fitted on held-out rows.
6. Thresholds marked * in the specification are adopted as written because no replacements were supplied. Replace them and re-run if you hold different values.

**Gate for every scoring change (D013).** S1 AUC above 0.91354 and KM AUC at least 0.868183. A candidate that misses either stays off, and the golden model stays the default. Calls never change.

| # | Experiment | Pass | Kill or fallback |
|---|---|---|---|
| 1 | MIC of genotype-invisible resistant isolates against the wild-type tail, by source | Descriptive. Noise is supported if at least half of invisible isolates with an MIC sit in the borderline-resistant bin (plate 0.5, MGIT 2) | Otherwise report missed mechanism and prioritise allele-fraction and structural-variant work |
| 3 | Wild-type location by lineage (L1, L3 against L4), censored-normal maximum likelihood per assay | Include a lineage term if the difference is at least 0.5 dilution* with a patient-bootstrap interval excluding 0 | Drop the lineage term |
| 4 | Leave-one-site-out coverage of 90% class-level predictive intervals from a class-by-site logit random-effects model, tau at 0.5, 0.85 and 1.2 | Observed rate inside the interval in at least 85%* of cells with at least 20 carriers | Below 80%*: the engine is descriptive display only. Fewer than 10 qualifying cells is reported as inconclusive, not as a pass |
| 5 | pepQ_missense and atpE_other, demotion rule derived from training sites only, applied to the held-out site | Patient-clustered bootstrap upper 95% bound of the resistant rate among demoted carriers at most 5%* | Drop the demotion. The NICD-held-out cell is reported separately |
| 6 | Solo c-11a MIC against sublineage 2.2.1 wild-type of the same assay (secondary: all lineage 2 wild-type); loss-of-function carriers with and without c-11a | A downward shift of at least 1 dilution makes c-11a a modifier term | Otherwise a neutral marker |
| 7 | Allele-fraction floor (0.02, 0.05, 0.10, 0.15, 0.25) and aggregation (maximum, capped sum, noisy-OR) per assay on S1 | Lowest held-out log-loss and the D013 gate | Keep 0.10 and maximum. A floor below the lowest recorded allele fraction is untestable and is reported as such |
| 8 | Asymmetric epistasis max(0, A - B) and min(A, B) against A times B, and Hill response A/(A + K), K in {0.1, 0.25} | D013 gate | Keep the current features |
| 9 | Beta-anchored label shift | Satisfied under D018 (promoted, both errors no worse) | n/a |
| 10 | Threshold-inversion guard | Satisfied under D018 and D019 (band risk reported) | n/a |
| 11 | Audit-sampling replay | Pillar 2 | n/a |
| 12 | Source-stratified (Mantel-Haenszel) against pooled class likelihood ratios | Coverage in experiment 4 improves | Keep pooled with a warning |
| 13 | Regression: golden artefacts and calls | Byte-identical, no call changes | Block the merge |

**Implementation contract.** New code lives in `transport.py`, `posterior.py`, `tiers.py` and `passenger.py`. Artefacts live under `models/transport/`. The posterior uses the exact Student-t scale-mixture integral and is checked against adaptive quadrature. Shrinkage uses a logit random-effects model with a capped pseudo-count, and a hyperparameter whose prior-to-posterior contraction is below 0.2 is tagged prior-driven. Decision labels never include Susceptible. Features sit behind a feature-set flag, so the golden F2 matrix is unchanged. Any product exposure is off by default.

## D021 — Pillar 1 operational definitions (locked 2026-12-18T13:53:20Z, before experiments 1 to 8 ran)

These fix the details D020 left open. They were written after the modules in `posterior.py`, `transport.py`, `tiers.py` and `passenger.py` passed their arithmetic tests and before any experiment touched genotype and phenotype together.

**Arithmetic parameters.** The pseudo-count is capped at 100 isolates. The between-group spread tau has a half-normal prior with scale floored at 0.3 on a 60-point log grid from 0.05 to 3. Results are shown at tau 0.5, 0.85 and 1.2. A tau whose posterior contraction is below 0.2 is tagged prior-driven. The Student-t prediction uses 4 degrees of freedom and 40 generalised Gauss-Laguerre nodes, checked against adaptive quadrature to 1e-4.

**MIC readings.** A reading x on the dilution grid means log2 MIC in (log2 x - 1, log2 x]. "<=x" is open below and ">x" is open above. Bands use the reading's dilution distance from the cutoff, with censored readings placed at their bound.

**Isolate class.** An isolate's dominant class is the class of its highest-allele-fraction retained variant. Ties go to the first in this order: Rv0678_lof, atpE_missense, pepQ_lof, Rv0678_missense_dbd, Rv0678_promoter, Rv0678_missense_other, atpE_other, pepQ_missense. Isolates with no retained core variant are wild-type.

**Decision labels.** Resistant-probable needs P at least 0.90, interval floor at least 0.50 and stability across tau. Likely, confirm needs P at least 0.50 and a floor below 0.50. A posterior at least 0.50 that meets neither is Indeterminate. Below 0.50, an upper bound under 0.05 is Low concern, an upper bound at or above the capacity threshold is Possible, and anything else is Indeterminate. With no capacity given the threshold is 0.05. Only Low concern does not refer. No label is Susceptible.

**Passenger candidates.** A variant is a candidate for lowering resistance if it has at least 20 carriers, at least two sources with five or more carriers each, and a Mantel-Haenszel likelihood ratio whose 95% interval lies below 1.

**Experiment procedures.**
1. Invisible resistant isolates are resistant isolates with no retained core variant at the 0.10 floor. Report their MIC band counts per source. Noise is supported only if both sources, each with at least 20 such isolates carrying an MIC, have at least half in the borderline-resistant bin (plate 0.5, MGIT 2).
3. Wild-type isolates are CRyPTIC isolates with no retained core variant, using the plate MIC only. Lineage comes from CRyPTIC v3.4.0. Mixed lineages are excluded and each lineage needs at least 30 isolates. Location is the censored-normal maximum likelihood estimate, with a Student-t sensitivity check. Intervals use 1,000 patient-clustered bootstrap resamples with the bootstrap seed in `config.yaml`.
4. A cell is a class and a held-out site with at least 20 carriers. The model is fitted on the other sites, which need at least two sites carrying that class. The 90% predictive interval is the central interval of the predictive distribution of the held-out carrier count. Coverage is the share of cells whose observed count is inside it.
5. A class is demoted for a held-out site when the Clopper-Pearson upper 95% bound of its resistant rate over the other sites is at most 5%. Held-out carriers of a demoted class are pooled across sites and the upper 95% bound uses a patient-clustered bootstrap.
6. Solo c-11a isolates have c-11a as their only retained core variant. The comparator is wild-type sublineage lineage2.2.1 in the same assay, with all wild-type lineage 2 as the secondary comparator. Loss-of-function carriers with and without c-11a are compared in the same way. Shifts are differences of censored-normal locations in log2 units.
7. and 8. Candidates use the S1 patient-grouped five-fold protocol with nested calibration, the golden hyperparameters and the golden thresholds rule. The held-out score is log-loss on calibrated probabilities. A floor below the lowest allele fraction present in the data is reported as untestable. D013 needs the KM cohort. If the KM cohort cannot be built, the gate fails and the candidate is not promoted.
12. Compare the exp 4 coverage of the pooled class-by-site model with a variant whose centre carries the transport offset for the held-out site's own observed prevalence. That prevalence is an oracle that deployment does not have, so the comparison bounds the benefit and is labelled that way. Report pooled and Mantel-Haenszel class likelihood ratios side by side.

## D022 — Pillar 1 experiment addendum (locked 2026-12-18T13:56:22Z, before experiments 1 to 6 and 12 ran)

The analysis table reproduced three figures quoted in the specification before this record: 137 genotype-invisible resistant isolates, 102 solo c-11a carriers with 9 resistant, and 147 c-11a carriers with 38 resistant. That check used no experiment outcome. This addendum fixes the choices D020 and D021 left open.

1. **Experiment 4 primary setting.** The pass or kill decision uses tau 0.85. Coverage at tau 0.5 and 1.2 is reported beside it and does not decide. The result is conclusive only with at least 10 qualifying cells. The predictive interval is the central 90% interval of the predicted carrier count, with the class mean integrated out.
2. **Experiment 5 carriers.** A carrier of a class has that class as the only class among its retained core variants. A demotion applies to an isolate only when the demoted finding is its sole finding. The primary test holds out one site at a time. Leaving one source out (CRyPTIC to NICD and NICD to CRyPTIC) is a secondary report. NICD shares site 10 with CRyPTIC South Africa, so the site-10 cell mixes both sources, and the source-level report is the clean NICD cell.
3. **Resampling.** Every bootstrap uses 1,000 patient-clustered resamples with the bootstrap seed in `config.yaml`.
4. **Experiment 1 verdict.** The verdict is "supported" only under the literal condition in D021. Otherwise it is "not supported" and the result names the failed condition.
5. **Experiment 6 assays.** The pass or kill decision uses the CRyPTIC plate. NICD is reported separately and only if at least 20 isolates carry an MIC.
6. **Experiments 7 and 8.** If the KM cohort cannot be built, only the S1 half of the D013 gate is computed, the gate is recorded as not met, and no candidate is promoted.

## D023 — Correction to the experiment 5 bound (locked 2026-12-18T13:58:12Z, before experiment 5 ran)

D022 item 3 gave a patient-clustered bootstrap for the upper 95% bound in experiment 5. That bootstrap is degenerate when no carrier is resistant: every resample returns 0, so the bound is 0 and the test would pass on three carriers. Experiment 5 instead collapses carriers to patients and takes the Clopper-Pearson upper 95% bound, with the same 5% limit. The result is inconclusive when fewer than 72 held-out patients carry a demoted class, because that is the smallest number that can show a 5% bound with no resistant carrier. D022 items 1, 2, 4, 5 and 6 are unchanged, and the bootstrap still applies to experiments 3 and 6.

## D024 — Candidates for experiments 7 and 8 (locked 2026-12-18T14:02:55Z, before any candidate model was fitted)

All candidates change one setting of the golden F2 model (logistic regression, C 0.3, nested Platt calibration, vocabulary of variants seen in at least 3 training isolates) and use the S1 patient-grouped five folds. A control that reproduces E04 must come first. If its AUC differs from E04 by more than 1e-4, the run stops.

| Id | Candidate | Experiment |
|---|---|---|
| C0 | Control: floor 0.10, maximum, linear, product epistasis | gate reference |
| F05, F15, F25 | Allele-fraction floor 0.05, 0.15, 0.25 | 7 |
| F02 | Floor 0.02 | 7. The lowest recorded allele fraction is 0.032, so this equals a floor of 0.032 and is reported as untestable |
| AG1, AG2 | Capped sum and noisy-OR in place of the maximum | 7 |
| EP1, EP2, EP3 | max(0, A - B), min(A, B), and both, in place of A times B | 8 |
| H10, H25 | Hill response f / (f + K) with K 0.10 and 0.25 | 8 |
| SP | Class split: pepQ_lof and pepQ_missense in place of pepQ_any, atpE_missense and atpE_other in place of atpE_any (defect N1, N5; experiment 5 tests the demotions on held-out sites) | 8 |

**Reported for each candidate.** S1 AUC, average precision, log-loss of the calibrated probabilities, AUC within each source, and sensitivity at specificity of at least 98% within each source after removing borderline isolates. Isolates without an MIC stay in. The selection criterion for experiment 7 is the lowest pooled S1 log-loss.

**Promotion.** A candidate is promotable only if S1 AUC exceeds 0.91354 and KM AUC is at least 0.868183 (D013). The KM cohort needs the full CRyPTIC v3.4.0 mutation table. While that table is incomplete, the KM half cannot be evaluated, the gate is recorded as not met, and no candidate is promoted. The S1 result is still reported. The golden model stays the default whatever S1 shows.

## D025 — Pillar 1 outcome and integration (2026-12-18, after experiments 1 to 8 ran)

**KM half of the D013 gate.** The complete CRyPTIC v3.4.0 `MUTATIONS.parquet` arrived after D024 was locked, so the rule in D022 item 6 (gate recorded as not met when the KM cohort cannot be built) no longer applied. Experiments 7 and 8 were re-run with the KM cohort scored for every candidate, using the promotion rule exactly as D024 states it. The control reproduces the pinned KM AUC of 0.868183 to six places (0.8681827), and the control still reproduces E04 on S1, or the run stops.

**Result.** No candidate exceeds the S1 AUC of 0.91354, so none is promotable whatever its KM result. Six candidates (F02, F05, AG1, AG2, H10, H25) reach the KM line. F02, F05 and AG2 differ from the control by less than 0.0002 and are ties. H10 and H25 raise KM AUC by about 0.017 and lower S1 log-loss, but the KM cohort has 35 resistant isolates and S1 AUC falls slightly. This is recorded as a lead for a larger external cohort. It is not a basis for changing the model.

**Experiment 4.** The class by site predictive engine missed its pre-registered coverage line, so it is demoted to descriptive display. It never acts on a call, a score, a warning or the queue order.

**Integration.** The held-out findings that survived (the lineage 1 wild-type MIC shift, the c-11a modifier, the pepQ missense class with 1 resistant of 178 held-out patients, and the passenger candidates) are stored in `models/transport/parameters.json` with the hash of each source report. `Pillar1Context` reads that file and adds descriptive notes to evidence cards. The switch is `enhanced.pillar1_context` in `config.yaml`. It defaults to off and `config.yaml` is not edited, because D011 pinned its hash. Tests show that turning it on changes only the evidence cards.

**Still blocked.** The veto-policy audit needs `data/processed/rv0678_cds.fasta` and the per-fold catalogue caches, which are not on this machine. The audit was not re-run, and the committed result stands unverified here.

## D026 — Veto-policy audit reproduced, and a PDB numbering offset found (2026-12-18)

**Veto-policy audit.** The audit needed `data/processed/rv0678_cds.fasta` and the per-fold catalogue caches. They came from an archive kept by the project owner. Before use, the FASTA was checked against the CDS in `discern.indel_canon` (identical, 498 nt, GTG start, TGA stop, no internal stop) and against the translated protein. Three catalogues (S1 fold 0 and both cross-source directions) were rebuilt from the prepared data and were byte-identical to the archive's files. The audit's own assertion that the five S1 caches reproduce the committed out-of-fold catalogue calls also passed. The audit was then re-run into a scratch folder. Its observed values, `transitions.csv` and `cohort_metrics.csv` equal the committed `veto_policy` result. The committed result is unchanged. Only the FASTA and the seven cache files used by the audit were installed in `data/processed/`, which is git-ignored.

**Open issue: Rv0678_WT.pdb numbering.** AGENTS.md section 11.1 assumes the PDB residue numbers equal the gene's amino-acid numbers. They do not. Translating the Rv0678 CDS and comparing it with chain A gives 0 mismatches over all 149 residues when PDB number = gene number + 2, and at least 135 mismatches for every other offset from -4 to +4. `src/discern/structure.py` looks residues up by gene position without an offset. The distances to DNA, burial, dimer distance and the recognition-helix range therefore refer to a residue two positions away from the one named. This affects the structure features in E08, E22 and E23. Those results are pinned and have not been changed or re-run. Correcting it needs its own pre-registered re-run and a decision on how the pinned results are replaced.

## D027 — Correct the Rv0678 PDB numbering and re-run E08, E22 and E23 (locked 2026-12-18T15:02:26Z, before the fix and before any re-run)

**Change.** `structure.parse_pdb` will key residues by gene amino-acid number, which is the PDB residue number minus 2 (D026: 0 mismatches over 149 residues). Nothing else changes. The features, models, seeds, folds, data and thresholds are as they were. The recognition-helix range (62, 68) is left as it is. Its comment cites the motif NSIRRRTA, which does not occur in the translated gene, so its source is unverified. In the PDB file the fourth helix is residues 66 to 78, which is gene 64 to 76. That is recorded as an open question and is not changed here.

**Which results can move.** E08 uses the structure table only for `min_dna_dist`, `max_burial` and `outside_structure`. `auc_region_count`, `auc_plus_biophysics` and `auc_full_novel` use none of them, so they must be **identical to the pinned values**, and a difference there means something else changed. Only `auc_plus_structure` may move. In E22 only the enhanced model can move, through `min_dna_dist` and `max_burial`. The baseline cannot. E23 does not import the structure code, so its outputs must be identical.

**Controls, run before the fix.** E08 must reproduce the pinned file (all four AUCs within 1e-4). E22 must give S1 AUC 0.90578 enhanced and 0.90854 baseline, and AUPRC 0.68166 and 0.68364. E23 must give S1 AUC 0.91531 and KM AUC 0.89355 against 0.86818. If a control misses by more than the last printed digit, the fix is not applied until the cause is understood.

**Decision rules.**
1. The corrected values replace the pinned E08 values and become the E22 record. The comparison with the old values is registered, not hidden.
2. E08 keeps its acceptance rule (`auc_plus_structure` 0.57 within 0.08, and AGENTS.md section 11 range 0.50 to 0.65). If the corrected value falls outside it, write `results/ACCEPTANCE_FAILURES.md` and do not tune.
3. No production artefact depends on these features. The model, catalogue, thresholds and out-of-fold predictions must stay byte-identical, and the full test suite must pass.
4. Whatever E22 shows, nothing is promoted. The D013 gate still applies to any scoring change.
5. Docs that quote the old figures are regenerated or corrected from the registered results.

**Known and unchanged.** The pinned E08 subset has 312 samples and 143 variant sets. AGENTS.md section 11.1 expects about 328 and 170. That gap predates this change and is not addressed here.

### D027 addendum — E22 control miss (locked 2026-12-18T15:06:09Z, before the fix was applied)

The controls ran with the code unchanged. E08 reproduced the pinned file exactly. E23 reproduced S1 AUC 0.91531 and KM AUC 0.89355 against 0.86818. The E22 baseline reproduced 0.90854 and 0.68364, and the KM baseline 0.86818. The **E22 enhanced arm did not reproduce the documented figures**: it gives S1 AUC 0.90636 and AUPRC 0.68201 where the codebase guide says 0.90578 and 0.68166. KM AUC is 0.86611.

What was checked. A second run is identical to the first. The library versions equal those of the pinned runs. `structure.py` and `e22_biophysics_full_cohort.py` have not changed functionally since they were committed. The regenerated S1 folds equal the committed out-of-fold folds. Four variants of the enhanced feature set (adding `min_dimer_dist`, removing `max_charge`, removing all structure columns, using all ten) gave 0.90608 to 0.90640 and none reproduced 0.90578. E22 never wrote a result file, so the documented figures have no run behind them. The cause was not found.

Decision. The documented E22 enhanced figures are treated as **not reproducible** and are replaced by registered values. The fix is judged by comparing this repository's own unfixed run (0.90636) with the fixed run on identical code, data, folds and seeds. That comparison does not depend on the documented figure. The pre-registered rule is amended for that reason and no other. Every other rule in D027 stands. Dropping the structure columns changes S1 AUC by 0.00004 in this setup, so a large change from the fix is not expected.

### D027 outcome (after the fix and the re-runs)

`parse_pdb` now keys residues by gene amino-acid number (PDB number minus 2). `tests/test_structure_numbering.py` checks the conversion on a toy structure, checks the real structure against the translated gene (149 of 149 residues, gene positions 13 to 161), and checks that offsets of -2, -1, 0, 1, 3 and 4 fail.

| Result | Before | After |
|---|---|---|
| E08 region and count AUC | 0.5451 | 0.5451 |
| E08 plus structure AUC | 0.5932 | 0.5467 |
| E08 plus biophysics AUC | 0.6876 | 0.6876 |
| E08 full novel AUC | 0.6694 | 0.6694 |
| E22 S1 AUC, baseline | 0.90854 | 0.90854 |
| E22 S1 AUC, with biophysics | 0.90636 | 0.90628 |
| E22 S1 AUPRC, with biophysics | 0.68201 | 0.68526 |
| E22 KM AUC, with biophysics (baseline 0.86818) | 0.86611 | 0.87215 |
| E23 S1 and KM AUC | 0.91531 and 0.89355 | identical |

**The pre-registered predictions held.** The E08 metrics that do not use the structure table are identical to the last digit. The E22 baseline and all of E23 are identical. E08 stays inside its acceptance range (0.57 within 0.08). The corrected structure value, 0.5467, is no better than region and count alone (0.5451), so the old value of 0.5932 overstated what the structure columns add. The conclusion that structure does not rescue prediction for unseen missense variants stands, and is now stronger.

**E22 does not meet D013.** The biophysical model's S1 AUC does not rise (it is 0.00226 lower), so nothing is promoted, whatever KM shows. The KM rise of 0.004 is on 35 resistant isolates. The previous statement that these features "reduced" AUPRC and showed "noisy signal dilution" is withdrawn: AUPRC is now slightly higher, and none of these differences carries an interval.

**E22 now writes a registered result.** The old before-values are kept beside each record as `before_offset_fix.json`. The documented E22 figures (0.90578 and 0.68166) are not reproducible and are replaced.

**Still open.** The recognition-helix range (62, 68) has no verified source (D027). It feeds `rec_helix` in E08 and E22 and the alpha4 label in the interface. Replacing it needs a pre-registered decision about which range is correct. E08's subset (312 samples, 143 sets) still differs from the roughly 328 and 170 in AGENTS.md section 11.1.


## D028 — R2 pre-registration: agreement with the WHO v2 catalogue, and calibration (locked 2026-12-19T03:58:36Z, before any WHO-agreement number was computed)

**Question.** Hackathon requirement R2 asks for "sensitivity ≥ 90% and specificity ≥ 90% vs the WHO mutation catalogue on held-out data", a calibration plot, contributing variants per prediction, and flags for unknown variants.

**Reading chosen (decided with the user): the reference is the WHO v2 catalogue's own call.** This is *concordance with WHO*, not accuracy against the lab. Accuracy against lab phenotype is reported next to it, separately labelled, and is not replaced by it (E03, E04, E_km).

**Definitions (fixed now).**
1. WHO call per isolate: the E02 rule (`who_as_is`): non-synonymous, non-null variants with allele fraction ≥ cut; R if any variant R, else U if any U, else S; an exception counts as S.
2. Primary cut: **0.75**. It is the stricter major-allele reading and the first listed in E02. Secondary cut: **0.1**. Both are reported; the primary is not changed after seeing results.
3. Reference classes: WHO R and WHO S. Isolates with WHO U have no reference label and are excluded from the primary figures (their number is reported).
4. Discern outputs compared:
   - **A. Final call** (the catalogue call that Discern issues): S1 out-of-fold calls from `results/oof_predictions.parquet`; external cohort: production catalogue. Sensitivity = P(call R | WHO R). Specificity = P(call S | WHO S). **A Discern U counts as a disagreement** (primary, conservative). Secondary: firm calls only (U excluded).
   - **B. Risk model, two-class**: p ≥ t_bin. S1: the t_bin of each fold (`thresholds_per_fold.csv`, chosen on that fold's training data). External cohort: the production t_bin. Sensitivity = P(model R | WHO R); specificity = P(model S | WHO S).
5. Held-out data: S1 patient-grouped out-of-fold (11,868 isolates; also split by source) and the external KM cohort (792 isolates, zero training overlap).
6. Pass mark: sensitivity ≥ 0.90 **and** specificity ≥ 0.90, judged on the primary (cut 0.75, U counted as disagreement), for output A and for output B separately, on S1. The external cohort is reported as a check. Wilson 95% intervals.
7. **No threshold, model, catalogue or feature change is allowed to reach a pass mark.** If a figure is below 0.90 it is reported as below 0.90.

**Caveats written in advance.** (a) WHO v2 may have been built from data that includes CRyPTIC isolates in these samples, so agreement is not an independent accuracy test. (b) Discern's catalogue is built with the same method family on the same kind of data, so high concordance is expected and says little about clinical correctness. (c) The lab-phenotype sensitivity is below 90% (E03, E04) and stays so.

**Calibration (fixed now).** 10 quantile bins of the S1 out-of-fold calibrated probability (the ECE convention of E10), observed resistance rate per bin, pooled and per source, plus ECE and Brier. Probabilities hold at the training prevalence only (section 10 of AGENTS.md); the plot says so. Pooled binned reliability error must be below 0.03 (AGENTS.md test 6); if it is not, report it.


## D029 — Why the final call misses the WHO pass mark, and which fixes are tested (locked 2026-12-19T04:16:43Z, before the candidates were run)

**Diagnosis (descriptive, from the data, before any candidate).**
1. 97 of 571 WHO-resistant held-out isolates are returned as U by Discern; 73 of the 97 (75%) are lab-resistant. Most carry one-off Rv0678 frameshifts (57) or stops (16), pepQ indels (11) or atpE missense (8). Each variant is too rare for the per-variant catalogue to settle.
2. Ceiling: 137 of 866 resistant isolates (15.8%) carry no variant in the three core genes, so no genotype-only method on these genes can exceed 84.2% sensitivity against the lab.
3. The raw resistance rate of rare Rv0678 truncating variants differs by source (CRyPTIC 3/18, NICD 46/47), but the likelihood ratio does not (about 26 against about 22). The rate follows each source's prevalence (0.8% against 67%). At a 5% prevalence a ratio near 24 gives a posterior near 56%, below the 0.80 bar Discern uses to call R.
4. 220 isolates the WHO catalogue calls S are U in Discern; they carry mainly Rv0678 c-11a and pepQ missense variants. The WHO catalogue treats an unlisted variant as susceptible by default, so agreement penalises deferral in both directions.

**Candidates (parameters fixed now; none is tuned to the WHO pass mark).**
- **C1, WHO back-off:** if the Discern catalogue says U, use the WHO v2 call at allele fraction 0.1 (Discern's own cut) when it is R or S; otherwise stay U.
- **C2, model resolves U:** if the catalogue says U, call R when p ≥ hi and S when p ≤ lo, using the thresholds already stored for the fold (production thresholds for the external cohort); otherwise stay U. This is the E09 rule.

**Reference for judging a candidate: the laboratory result, not WHO.** Agreement with WHO is reported as before (D028) but is not used to accept a candidate, because C1 copies WHO.
**Acceptance gates (all must hold, S1 pooled and CRyPTIC only):** (G1) specificity among firm calls falls by no more than 0.010 against the current catalogue; (G2) sensitivity with U counted as susceptible does not fall; (G3) the number of U isolates falls. The external cohort is shown as a check.
**Not allowed:** changing hi, lo, the WHO cut or the WHO treatment of U after seeing results. The production call and the pinned golden numbers stay unchanged whatever the outcome; adopting a candidate is a separate decision that needs the owner's approval.
**Caveat written in advance:** the WHO v2 catalogue may have been built partly from these isolates, so C1 on CRyPTIC held-out data is optimistic.

### D029 addendum — correction to the diagnosis wording (2026-12-19T04:21:12Z, after E35 and E36 ran)
The registered diagnosis (E36, 0.5 added to each cell) gives a likelihood ratio of **28.6 in CRyPTIC and 15.1 in NICD** for rare Rv0678 truncating variants (geometric mean 20.8), not "about 26 against about 22" as first written by hand. They are the same order of magnitude and far closer than the raw rates (17% against 98%), but not equal; the NICD figure rests on one susceptible carrier among 381. At a 5% prevalence the combined ratio gives a probability of 52%, and a prevalence of about 16% is needed to reach 0.80. The conclusion is unchanged. The registered numbers replace the hand-computed ones.


## D030 — Candidate C3: the loss-of-function expert rule (locked 2026-12-19T04:23:14Z, before C3 was run; added after C1 and C2 had been run)

**Disclosure.** C3 was thought of after seeing the C1 and C2 results, because inspecting the two catalogue files showed the cause: the WHO v2 file contains four expert wildcard rules (`Rv0678@*_fs` = R, `Rv0678@*!` = R, `pepQ@*_fs` = R, `pepQ@*!` = R) and also explicitly grades `Rv0678@c-11a` as S ("not associated with resistance, interim", literature-based). Discern's wildcard file (from the published pipeline) has no loss-of-function rule: indel and "?" variants default to U. This corrects D029 item 4: c-11a is an explicit WHO grading, not an unlisted default.

**C3 (fixed now).** After the catalogue has called each variant, a variant that the catalogue calls **U** and that is a frameshift (indel whose length is not a multiple of 3) or a stop codon in **Rv0678 or pepQ**, at allele fraction 0.1 or higher, becomes **R**. A variant-specific catalogue call (R or S) is never overridden. Sample calls then aggregate as before (R over U over S). Indels with no length in the data and large deletions are left as U (conservative).
**Integrity check:** the re-aggregated baseline must reproduce the stored out-of-fold calls exactly.
**Reference and gates:** the laboratory result, as in D029 (G1 specificity among firm calls falls by at most 0.010, G2 sensitivity with U as S does not fall, G3 fewer U; S1 pooled and CRyPTIC only), plus **G4 (Discern's own definition of an R call): among the R calls C3 adds, the lab-resistant share in the unselected source (CRyPTIC) must be at least 0.80**, the bar the project uses for `hi`. WHO agreement is reported but not used to accept.
**Expectation recorded in advance:** G4 is likely to fail, because rare truncating variants are only about 17% lab-resistant in CRyPTIC (E36). If it does, the result is reported as a trade-off for the owner, not adjusted.
**Not allowed:** changing the rule, the genes, the frame test or the allele fraction after the run. Production is not changed.


### D029/D030 outcome (after E35, E36 and E37 ran)
- **Diagnosis (E36).** 97 of 571 WHO-resistant held-out isolates are deferred and 73 of them are lab-resistant. The cause is a rule difference: the WHO v2 file has expert rules (frameshift or stop in Rv0678 or pepQ is R); Discern's wildcard file has none, so rare truncations stay U. 137 of 866 resistant isolates have no core-gene variant, so genotype-only sensitivity against the lab cannot exceed 84.2%.
- **C1** (WHO back-off) and **C2** (model resolves U) both pass the lab gates G1 to G3. C1 matches WHO by copying it. C2 reaches 92.3% / 96.9% against WHO, but the lower end of its sensitivity interval is 89.8%, it is worse on the external cohort, and 9 of the 59 R calls it adds in CRyPTIC were resistant.
- **C3** (loss-of-function rule) passes G1 to G3 and **fails G4** as recorded in advance: 8 of the 37 R calls it adds in CRyPTIC were lab-resistant (21.6%); the current catalogue's own R calls there are 33 of 200 (16.5%). On held-out patients it raises lab sensitivity (deferred counted as S) from 60.4% to 70.1% at 98.4% to 98.1% specificity among firm calls, and agrees with WHO at 97.5% (95.9% to 98.5%) sensitivity and 96.3% specificity.
- **Decision.** Nothing changes in production. C3 is implemented as the opt-in setting `enhanced.lof_expert_rule`, default **false**, so all calls and pinned numbers are unchanged. Turning it on is a decision for the owner, who should read the G4 result first. The external-cohort specificity against WHO (78.5%) stays below 90% either way.

## D031 — Where the model struggles, and a source-confounding fix (locked 2026-12-19T04:52:08Z, before E38, E39 and E40 were run as registered results)

**Disclosure.** The descriptive facts below were seen in scratch analysis before this entry was written, and candidate M1 was suggested by them. The test of M1 (E40) and the synthetic study (E39) were not run before this entry. Same pattern as D030.

**Facts seen (S1 patient-grouped out-of-fold, flag = p ≥ the fold's t_bin; KM = production model).**
1. Pooled figures hide two very different sources. CRyPTIC (10,704 isolates, 83 resistant): AUC 0.808, flag sensitivity 0.675, specificity 0.951. NICD (1,164, 783 resistant): AUC 0.907, sensitivity 0.852, specificity 0.874. KM external: AUC 0.868, sensitivity 0.857, specificity 0.773. Pooled AUC is 0.9085. The pooled sensitivity is mostly NICD's (783 of 866 resistant) and the pooled specificity is mostly CRyPTIC's (10,621 of 11,002 susceptible). A lab that sees unselected isolates should expect CRyPTIC-like or KM-like behaviour, not the pooled number.
2. Misses (false negatives) are almost all invisible resistance: 132 of 143 missed resistant isolates carry only mmpL5/mmpS5 variants and 5 carry none. Of the 866 resistant isolates 137 have no core-gene variant. The model flags essentially everything it can see.
3. False alarms come from four variant classes: Rv0678 truncating (173), Rv0678 missense (145), pepQ missense (137), Rv0678 promoter (96). In KM, 127 of 172 false alarms are `Rv0678@c-11a` alone.
4. **Source confounding (Simpson's paradox) for `c-11a` alone.** Resistant carriers: CRyPTIC 0 of 57 (baseline 0.8%), KM 2 of 130 (baseline 4.4%), NICD 9 of 45 (baseline 67%). In each source the carrier rate is at or below that source's baseline (odds ratio against the rest 1.10, 0.37 and 0.12). Pooled, it is 9 of 102 (8.8%) against a 7.3% pooled baseline, so the pooled model gives it p about 0.06, above the Youden point 0.023, and flags 129 of 130 KM carriers. For "any core variant" the odds ratio is about the same in every source (37.7, 38.7, 18.5), which is what outcome-dependent sampling predicts: the sources differ in intercept, and the model has no source term.
5. Headroom: the model's out-of-fold AUC is 0.9085. An in-sample oracle that knows each exact variant set's resistance rate reaches 0.9532 (optimistic, 871 sets). Capacity is not the limit.

**Diagnosis.** (a) A hard data ceiling: 84.2% sensitivity against the lab for any genotype-only method on these genes. (b) A rule gap with WHO for rare truncating variants (D029, D030). (c) **A modelling flaw: the source is a confounder that the pooled model and the pooled Youden point ignore.** (c) is the part that can be corrected without new data. (a) and (b) cannot.

**Registered results.**
- **E38** (descriptive): error anatomy by variant class and source, within-source performance, the c-11a table, the ceiling. No pass mark.
- **E39** (synthetic, method behaviour only): a generator with a known truth (below). It cannot show anything about the real data; it shows whether the pipeline code recovers a known answer and whether the confounding mechanism, and M1, behave as argued.
- **E40** (real data): candidates M1 and T1, in a 2 × 2 grid.

**Candidates (fixed now).**
- **M1, source-adjusted model.** Add one column to F2: `is_NICD` (1 if SRC is NICD). Nothing else changes (C = 0.3, L2, no class weights, vocabulary from training ids only, nested patient-grouped Platt calibration). Deployment scoring sets `is_NICD` to 0 (the unselected reference level). The Platt calibrator is fitted on inner out-of-fold scores obtained with each row's own source.
- **T1, balanced Youden point.** Choose the binary threshold that maximises the mean over the two sources of (sensitivity + specificity − 1), computed on the training fold's inner out-of-fold scores, each source separately; candidates are the unique `round(score, 4)` values; ties go to the smaller threshold (same convention as the existing rule). For M1 the inner out-of-fold scores are taken at `is_NICD = 0` so both sources share one scale.
- **Grid:** B0 = baseline + pooled Youden (must reproduce E04 flags); B1 = baseline + T1; M1T0 = M1 + pooled Youden; M1T1 = M1 + T1. lo and hi are not changed or evaluated here (binary flag only).

**Evaluation (fixed now).** S1 patient-grouped five folds with the saved fold file; every threshold, vocabulary and calibrator uses the training fold only. Within-source metrics for CRyPTIC and NICD: AUC, AUPRC, flag sensitivity and specificity, J = sensitivity + specificity − 1, and balanced J = mean of the two J. ECE (10 quantile bins) on CRyPTIC (scored at 0) and NICD (scored with its own indicator). Patient bootstrap, 500 replicates, seed 1, for differences against B0. External KM cohort as **confirmation only**, never used to choose: refit on all 11,868 isolates with the same procedure, control must reproduce the pinned KM AUC 0.868183 for B0. Agreement with WHO (E33 definitions) is reported for every cell and is **not** used to choose.

**Support rule (reference = laboratory phenotype).** A cell other than B0 is supported if all hold: (i) S1 balanced J rises by at least 0.02 and the bootstrap 95% interval of the rise excludes 0; (ii) neither within-source AUC (CRyPTIC, NICD) falls by more than 0.01; (iii) KM J does not fall. "Supported" is not "adopted". Production stays as it is, and adoption needs the owner's approval, because golden artefacts are pinned.
**Not allowed:** changing the candidate definitions, the support rule, the number of folds, the tolerance, or adding a candidate after seeing E40; using KM or WHO agreement to choose.

**Synthetic study (E39) fixed now.** Eight variant classes. Unselected-source class frequency and resistance probability (P(R|class)): none 0.9396 (0.0024), Rv0678 truncating 0.019 (0.173), Rv0678 missense 0.015 (0.106), pepQ missense 0.0165 (0.002), `c-11a`-like neutral 0.0053 (0.004), other promoter 0.002 (0.01), atpE 0.0018 (0.10), pepQ truncating 0.0008 (0.33). They are rounded from the CRyPTIC training rows; the study is illustrative. Enriched source (n = 1,164): class frequencies 0.38, 0.34, 0.17, 0.03, 0.04, 0.01, 0.02, 0.01 in the same order. Resistance in the enriched source is generated as logistic(logit P + ln 139), the pure outcome-dependent-sampling shift (the odds ratio between sources of the "none" class). Unselected source n = 10,704. 20 replicate datasets (seeds 0 to 19), patient-grouped five-fold, the production functions `fit_nested`, `thresholds`, the T1 rule and M1. The truth (Bayes-optimal AUC and J inside the unselected source) comes from the generator's class probabilities exactly.
Checks fixed now: **S-1** unselected source only (sanity of the code path): the pipeline AUC is within 0.01 of the Bayes AUC and the ECE is below 0.02. **S-2** two sources with the confounded class frequencies (above): report the baseline's mean p and flag rate for the neutral class in the unselected source against M1's, and unselected-source AUC, specificity and J for B0, B1, M1T0, M1T1. **S-3** same two sources but with the **same** class frequencies in both (pure outcome-dependent sampling, no confounding): M1's unselected AUC is within 0.01 of the baseline (the fix does no harm). All replicates are reported as mean and standard deviation; nothing is dropped.

### D031 outcome (after E38, E39 and E40 ran; numbers read from the registered results)
- **E38 (diagnosis).** Unselected CRyPTIC: AUC 0.808, flag sensitivity 67.5%, specificity 95.1%. NICD: AUC 0.907, 85.2%, 87.4%. External cohort: AUC 0.868, 85.7%, 77.3%. NICD supplies 90.4% of the resistant isolates and CRyPTIC 96.5% of the susceptible ones, so the pooled figures are mostly one source each. 137 of the 143 missed resistant isolates carry no core-gene variant. c-11a alone: 0/57 (CRyPTIC), 9/45 (NICD), 2/130 (external), each at or below its source's own rate; pooled 9/102 against a pooled 7.3%. It accounts for 127 of 172 external false alarms.
- **E39 (synthetic, method behaviour only).** Two registered checks were **missed** and are reported as missed. S-1: the pipeline AUC 0.805 is 0.031 below the exact optimum 0.836 (check: within 0.01); calibration error 0.0012 passes. A post-hoc diagnostic, added after the miss and labelled as such, shows the gap closing with more resistant isolates (84: 0.043; 365: 0.011; 1450: 0.003; 5735: 0.003), so it points to sample size and not to a coding error. S-2: a neutral variant with true probability 0.004 got mean probability 0.100 from the current model and 0.0034 from M1. S-3: M1 cost -0.013 AUC (standard error 0.004) when sources differ only in base rate, so the registered no-harm check was missed. The generator exaggerates the c-11a effect (pooled neutral-class rate about 16% against about 7% baseline, against 8.8% and 7.3% in the real data); sizes are not real-data effects.
- **E40 (real data, lab phenotype as reference).** Controls reproduced E04 and the pinned external AUC. M1 is **supported** by the rule fixed in D031 (cells M1T0 and M1T1); T1 alone (B1) is **not**. M1T1: balanced J +0.042 (95% interval +0.027 to +0.058); within-source AUC change -0.009 (unselected, interval -0.026 to +0.008) and +0.006 (enriched); external J 0.630 to 0.719. **Where the gain is:** enriched-source J +0.080, unselected-source J only +0.0046 (interval +0.0028 to +0.0062); sensitivity in the unselected source is unchanged (67.5%). External cohort: false alarms 172 to 40, specificity 77.3% to 94.7%, sensitivity 85.7% to 77.1% (3 more resistant isolates missed). Calibration error: unselected 0.0295 to 0.0019; enriched 0.273 to 0.062.
- **Not independent.** The idea for M1 came from looking at the external cohort's false alarms (disclosed above), so that cohort is not an independent test of it. The held-out-patient figures use training folds only.
- **Agreement with WHO (reported, not used to choose), cut 0.75.** Held-out / external, sensitivity then specificity: current flag 99.8% 96.7% / 100.0% 78.8%; M1T1 flag 100.0% 97.5% / 100.0% 96.7%. The external cohort has only 14 WHO-resistant isolates.
- **Decision.** Nothing changes in production. `discern.source_adjust` is research code and is not wired into the live scorer: the source-adjusted probability sits at the unselected level, so `lo`, `hi`, the MODEL_DISAGREES warning, the queue order and the prevalence conversion (training prevalence would become the unselected-source rate) would each need re-derivation and a new pre-registered test. Adoption is the owner's decision.

## D032 — The loss-of-function rule is switched on in this build (2026-12-19, owner's decision), and two corrections found on the way

**Decision.** The owner asked for `enhanced.lof_expert_rule` to be turned on after being shown the R2 status. I explained in the same message that it changes live calls and that its added R calls fail the stricter G4 check (D030). It is now `true` in `config.yaml`. Setting it back to `false` restores the catalogue-only call; the catalogue, the model, the thresholds and every pinned artefact are unchanged.

**What it changes (E37, corrected numbers, S1 held-out patients).** Isolates left as "Send for lab test": 661 to 547. Lab sensitivity with a U counted as susceptible: 60.4% to 70.1%; lab specificity among firm calls: 98.4% to 98.1%. Agreement with WHO: 97.5% sensitivity and 96.3% specificity. **G4 still fails**: 8 of the 36 R calls added in the unselected source were lab-resistant (22.2%), against 33 of 200 (16.5%) for the catalogue's own R calls there and the 80% bar. R calls at a low-prevalence laboratory are flags for confirmation, and every call the rule makes carries a "Resistant by rule" notice. On the external cohort, agreement with WHO on specificity stays 78.5%, below 90%.

**Correction 1: a bug in the rule's definition (found by the safety tests when the rule was switched on).** The first `is_truncating` counted an indel with a negative position (upstream of the start codon, for example `-7_ins_a` or `-29_del_g`) as a frameshift. A change upstream of the gene cannot shift the reading frame, so this contradicted the rule's own wording in D030 ("frameshift"). D030 said the rule may not change after the run. It was changed because it did not match its stated definition, and the effect is reported: 5 distinct names in 4 training isolates (2 lab-resistant) and 1 name in the external cohort. Corrected E37, before then after: S1 pooled U 546 to 547, R calls 812 to 811; CRyPTIC added R calls 37 to 36, lab-resistant share 21.6% to 22.2%; external specificity among firm calls 98.1% to 98.5%. Held-out agreement with WHO and lab sensitivity are unchanged at the precision shown. The gate verdicts do not change (G1 to G3 pass, G4 fails).

**Correction 2: the live rule applies only to a name that can be checked.** D019 item 2 says a name that cannot be verified is never turned into a resistant call, and the tests that pin it failed when the rule was switched on (for example a stop at a residue that is not that amino acid). The rule now applies only when the variant is in the archive's evidence store or its stated residue or bases match the gene's reference sequence. In the training data 0 of 219 truncating names are blocked, so no registered held-out number depends on this gate; it matters for typed or VCF input. A stop at a wrong residue (`A100!` in Rv0678, `Q100!` in pepQ) stays "Send for lab test".

**Tests.** `test_unlisted_stop_gets_a_reference_derived_annotation_and_no_grade` and the referral-reason test now hold the rule off explicitly, because they test annotation and catalogue evidence, not the rule; the four unverifiable-name tests run with the rule on and still pass. The default-off test became a default-on test. The whole-cohort test now expects the upstream names as a second intended difference.

**Things that stay as they were.** The replay view shows stored cross-validation calls, which were made without the rule. The agreement and lab-accuracy numbers on the validation page for "catalogue only" are the E33 and E35 figures. The model never changes a call.

## D033 - The source-adjusted model as a switchable live option, and the D013 check (locked 2026-12-19T06:32:21Z, before E41 was run)

**Why this entry exists.** The owner said "fix what you can now" after the R2 status. The one remaining fix with a real effect is to put the source-adjusted model (M1, D031 and E40) behind the live scorer. When I offered this I cited the D031 support rule and did not mention D013, which says that every new scoring model must clear S1 AUC above 0.91354 and external (KM) AUC of at least 0.868183, or it stays off. E40 already printed the M1 external AUC: 0.86565. So the D013 verdict is known in advance, and this entry records it instead of hiding it.

1. **D013 is applied as written.** Both halves are computed for the M1 reference-level score: S1 pooled AUC from the five outer folds (training-fold vocabulary, coefficients, calibrator), and KM AUC from the model fitted on all 11,868 rows. Expected verdict, stated before the run: **not met** (KM AUC 0.8657 is below 0.868183). Nothing is tuned to change that.
2. **Consequence.** M1 is built as a switch that is **off by default**: `enhanced.source_adjusted_model: false` in `config.yaml`. The golden artefacts (`bdq_lr.joblib`, `metadata.json`, the evidence store, the catalogue) are not edited. The M1 artefact sits beside them as `models/lr_model/bdq_lr_m1.joblib` with a small `bdq_lr_m1.json`. Making it the default would be an explicit override of D013 by the owner and would need its own entry (D034) that states what is being accepted.
3. **What the switch changes when it is on, and nothing else.** The probability (scored at the reference level 0 of the `is_NICD` column), the reference prevalence used to convert it to the lab's prevalence, the queue-rank percentile for unresolved samples, and the two cut-offs behind the `MODEL_DISAGREES` warning. **It never changes the final call, the evidence cards or any other warning.**
4. **Reference prevalence.** `pi_ref` is the resistant fraction of the unselected source in the training table (CRyPTIC), computed from the training data when the artefact is built. At a lab prevalence equal to `pi_ref` the adjusted probability equals the raw one.
5. **Cut-offs (fixed now, and no alternative was compared before fixing).** The AGENTS.md section 9 rules, unchanged (NPV at least 0.985 for `lo`, PPV at least 0.80 for `hi`, at least 20 unweighted rows, `hi >= lo + 1e-6`), applied to the reference-level inner out-of-fold scores with the section 10 reweighting to the target prevalence `pi_ref` (weight `pi_ref / pi_pooled` for resistant rows and `(1 - pi_ref) / (1 - pi_pooled)` for susceptible rows). The existing convention applies if no cut-off qualifies (`lo = -1`, `hi = 2`, meaning that warning cannot fire); that would be reported, not repaired. `t_bin` is the balanced Youden point (M1T1) and is informational, because `decision.py` does not use it. The unweighted version is reported afterwards as a descriptive comparison and is not used.
6. **E41 (registered result).** (a) The D013 check above. (b) Controls: the golden scores reproduce E04 and the golden KM AUC reproduces 0.868183, or the run stops. (c) Descriptive effect of the switch: how many catalogue-S samples reach the `hi` cut-off and how many catalogue-R samples fall to the `lo` cut-off, and how many of those are lab-resistant, for the golden model and for M1, on S1 held-out folds (cut-offs from the training fold only) and on KM. No pass mark; the numbers are read as they are. (d) Rv0678 c-11a alone: mean adjusted probability at 5% prevalence under each model, in each source.
7. **Software tests.** Switch off: the 300-sample synthetic cohort gives exactly the same probabilities, ranks and warnings as before. Switch on: every call equals the switch-off call; the probability at `pi_ref` equals the raw one; `hi > lo`; the unselected-source c-11a probability is lower than under the golden model.
8. **Not claimed.** That M1 is better in use. E40 is not an independent test (the idea came from the external cohort's false alarms), the external cohort has 35 resistant isolates, and the pooled AUC cost is small but real.

### D033 addendum - the cut-off rule in item 5 was degenerate, and is replaced before any effect table for the replacement was computed (2026-12-19T06:34:44Z)

**What happened.** The first E41 run used the item 5 rule exactly as locked. It produced `lo = 0.9532` and `hi = 2.0` (no value qualifies). The reason is structural, not a data accident: at the reference prevalence (0.78%) the chance that a sample is susceptible is already 99.2%, above the 0.985 target, so every score qualifies for the "no resistance" side and `lo` jumps to the top of the scale. In the first run's S1 held-out folds that cut-off would have raised `MODEL_DISAGREES` on 697 catalogue-R calls (523 lab-resistant), and `hi = 2.0` can never fire. A warning that fires on most true resistant calls is a defect, not a finding. For reference, the golden cut-offs are `lo = 0.0549`, `hi = 0.7273`.

**Replacement (chosen on this structural defect, not on any performance figure).** `lo` and `hi` are computed by the unchanged section 9 rules, unweighted, on the pooled reference-level inner out-of-fold scores: the same rule, on the same pooled training rows, as the golden model, with only the score changed to the reference-level score. A cut-off is then a statement about the pooled training data ("among training rows scoring at or above this, at least 80% were resistant"), exactly as it is for the golden model. The first run printed this version's two cut-offs as a descriptive comparison (`lo = 0.005`, `hi = 0.1716`); its effect on `MODEL_DISAGREES` had **not** been computed when this entry was written. The reweighted rule is kept as a descriptive number in E41 and is not used.

**What stays the same.** The D013 check, the controls, the default-off switch, the artefact layout and everything in items 1 to 4 and 6 to 8. The first run's D013 numbers (S1 AUC 0.9021 against the golden 0.9085; KM AUC 0.8657 against 0.8682) do not depend on the cut-offs and will not change.

### D033 outcome (after E41 ran; numbers read from the registered result)

- **D013: not met, on both halves, as stated in advance.** S1 pooled AUC 0.9021 for the source-adjusted model (golden 0.9085; the bar is above 0.91354). External AUC 0.8657 (golden 0.8682; the bar is at least 0.868183). Controls passed: the golden scores reproduce E04 and the golden external AUC reproduces 0.868183.
- **Built and left off.** `models/lr_model/bdq_lr_m1.joblib` and `bdq_lr_m1.json` sit beside the golden files, which are byte-for-byte unchanged. `enhanced.source_adjusted_model` is `false` in `config.yaml`. The Predictor, `/predict`, `/batch` and the pages use it when it is switched on; with it off the output is identical to before.
- **Cut-offs.** `lo = 0.005`, `hi = 0.1716` (golden 0.0549 and 0.7273), reference prevalence 0.78% (the unselected source). The reweighted rule first fixed in this entry gave `lo = 0.9532` and `hi = 2.0` and was replaced (see the addendum); that first rule's numbers are kept in the registered result as descriptive.
- **Effect of the switch (descriptive).** On held-out patients `MODEL_DISAGREES` would be raised on 7 catalogue-R calls (3 lab-resistant) against 5 (2 lab-resistant) now; no catalogue-S call reaches `hi` under either model. On the external cohort 1 catalogue-R call is raised under both (lab-resistant). A lone Rv0678 c-11a in the unselected source gets a mean probability of 1.3% at 5% prevalence under M1 against 4.4% now (57 isolates, none lab-resistant). So the switch mostly changes the probability shown and the queue order, and hardly changes the warning.
- **What this does not do.** It does not change any call, so none of the R2 agreement figures move. Making it the default is an override of D013 and would need its own entry (D034) from the owner.

## D034 - R3 (review workflow, queue, lab report, encrypted storage) and R4 (roles, validation, rate limits, audit) (locked 2026-12-19T09:46:40Z, before the code was written)

**Source of the pass rules.** The "Done when" lists for R3 and R4 in the Phase-2 requirements PDF. Nothing below is a model result; these are software requirements, so the evidence is automated tests plus a click-through, not a metric.

**Scope.** The research explorer's archive pages (replay, performance, validation, model card, about, health, static files) hold only the fixed public archive, so they stay public. Everything that takes in, stores or returns uploaded genomic data needs a login: `/predict`, `/batch`, the upload forms (`/review`, `/queue`, the longitudinal example), a result or queue opened from an upload, the patient timeline, and the whole new lab workspace. A setting (`security.require_login`, environment override `DISCERN_REQUIRE_LOGIN`) can switch login off for development and for the older tests; it is on by default, the app prints a warning when it is off, and the lab workspace refuses to run without it.

**Roles (nested).** `technician`: upload and score samples, see the queue and sample pages, download a report. `reviewer`: everything a technician can, plus accept or override a call. `admin`: everything a reviewer can, plus user management and the audit log. Not logged in gives 401; a logged-in user with too low a role gives 403. Limitation, stated openly: the admin is not separated from review duty.

**Authentication.** Passwords are stored as bcrypt hashes (the password is first reduced with SHA-256 so long passphrases work; bcrypt itself truncates at 72 bytes). A login returns a signed JWT (HS256, 8 hours, unique id) both as an HttpOnly, SameSite=Strict cookie and in the response body for API clients; a Bearer header is also accepted. Every request re-reads the user from the database, so disabling an account or changing a role takes effect at once. Logout revokes the token id. A cross-site POST (an `Origin` that does not match the host) with cookie authentication is refused. Login failures give one generic message, and a dummy hash is checked for unknown names so timing does not reveal which names exist.

**Secrets.** Only in the environment or a git-ignored `.env`: `DISCERN_SECRET_KEY` (token signing) and `DISCERN_DATA_KEY` (storage encryption). With login on and a key missing or too short, the app refuses to start (fail closed). `scripts/init_security.py` writes a `.env` with random keys and creates the first users; `.env.example` is committed with no real values.

**Encrypted storage.** One local SQLite file (`data/lab/discern_lab.db`, git-ignored). SQLCipher would need a compiled library that is awkward to ship offline on a laptop, so encryption is applied to every column that holds genomic or review content, using AES-256-GCM (key from `DISCERN_DATA_KEY`, a fresh random nonce per value, the table and row as authenticated context so a ciphertext cannot be swapped between rows). Sample IDs are looked up through a keyed hash (HMAC-SHA256 with a key derived from the data key), so the file holds no readable sample ID. Plaintext columns are limited to user names, roles, timestamps and the hashed passwords. A test reads the raw database file and fails if a sample ID, a variant name, a call or a review reason is readable. This protects the file at rest and a copied file; it does not protect a running machine whose key is in memory, and there is no key rotation.

**Review workflow.** Reviews are append-only. A review is `accept` (keeps the system call) or `override` (a different final call of R, S or U, which must differ from the system call). Both need a reason of 5 to 500 characters. The latest review decides the status (pending, accepted, overridden); the full history stays. A sample that already has a review cannot be re-scored over (409), so an audited decision is never silently replaced.

**Priority queue.** Ordered by the model's probability, highest first, among samples whose final call is still "Send for lab test" (these get ranks 1, 2, ...). Other samples follow, unranked. Ordering uses the stored probability at the training prevalence, which preserves order at any lab prevalence.

**Lab report.** One PDF per sample made offline with ReportLab: the research-use banner, sample ID, system call, the reviewer's decision and reason (or "not yet reviewed"), contributing variants with their evidence, warnings in plain words, probability and predictive values at the stated prevalence, versions, who generated it and when, and the claims-policy wording (no diagnosis, no treatment advice). English only for now; Telugu and Hindi belong to R5.

**Rate limits.** In memory, per client address, sliding one-minute window, from `config.yaml` (`security.rate_limits`): login 5, heavy endpoints (predict, batch, uploads, sample ingest) 30, everything else 120 (static files and health are excluded). Over the limit gives 429 with a `Retry-After` header. Limits are per process; a multi-worker deployment would need shared storage. Proxy headers are not trusted.

**Input validation and errors.** Strict pydantic models on every new endpoint (user names, passwords 10 to 128 characters, roles, sample IDs by the existing pattern, decisions, final calls, reasons), request-size caps, no free text where a notation is expected, and unexpected errors return a generic 500 with no detail. Responses never contain password hashes, keys or stack traces, and request bodies are never logged.

**Audit log.** Append-only table in the same database, viewable only by the admin. Each row stores time, user, role, action, outcome and an encrypted detail (the sample ID or the target account, never variants, calls' reasons or passwords), and a hash chaining it to the previous row, so an edited or deleted row is detected by a verify call. Recorded: login success and failure, logout, 401 and 403 refusals on protected actions, rate-limit hits (de-duplicated per client per minute), sample ingest and re-score, accept, override, report download, user create, disable, role change and password reset, audit view and audit verify.

**Acceptance (written now, checked by tests).** R3: (1) a reviewer can accept or override with a reason and every change is in the audit log; (2) the queue ranks unresolved samples by probability; (3) a PDF report is generated per sample; (4) the database file contains no readable genomic content. R4: (1) technician, reviewer and admin roles exist and a wrong role gets 403; (2) bad input is rejected, the main endpoints return 429 past the limit, and errors never crash the app; (3) passwords are hashed, secrets are only in the environment, and no hash, key or request body appears in a response or a log; (4) critical actions are in the audit log, which the admin can view. An end-to-end test walks upload, queue, review, report and audit.

**Not claimed.** This is a hackathon-grade local security layer for a research tool, not a certified clinical data system. There is no TLS (use a local reverse proxy), no multi-factor login, no account lockout beyond the rate limit, no key rotation, and the rate limiter is single-process.

### D034 outcome (R3 and R4 built; 160 new tests; recorded 2026-12-19)

Everything under "Acceptance" above is met by automated tests (`tests/test_lab_security.py`, `test_lab_storage.py`, `test_lab_workflow.py`, `test_lab_admin_and_limits.py`; 160 tests, 99% line coverage of `src/discern/lab`) and by a live click-through on a running server with three roles (login, 403 for a technician review, override and PDF by the reviewer, a 429 on the login limit, the audit log and its tamper check). No model, threshold, catalogue or result file was touched; the full suite still passes with the 14 acceptance checks unchanged.

**Where the build differs from the plan written above (each was found while building or testing, none changes an acceptance rule):**

1. **A reviewed sample that is uploaded again is reported as `locked_reviewed` inside a normal 200 response, not as a 409.** One upload can mix new, re-scored and locked samples, so a single status code cannot describe it. The stored result and the reviews are untouched, which is the intent.
2. **The audit chain is keyed, not a plain hash.** The plan said "a hash chaining it to the previous row". With a plain SHA-256, anyone who can write the database file can recompute a valid chain after editing it. The chain now uses HMAC-SHA256 with a key derived from the data key, and a test inserts a row with a recomputed plain hash and checks that it is caught.
3. **401 responses are not audited.** The plan said "401 and 403 refusals". Only 403 (`access_denied`), cross-site refusals (`csrf_blocked`) and rate-limit hits are written; anonymous traffic would otherwise fill the log. Failed logins are audited, and the user name is stored only when the account exists (a mistyped or unknown name is recorded as `unknown`, so a password typed in the wrong box is not kept).
4. **A path-pattern bug found by a test.** The sample-ID rule on URL paths was unanchored (pydantic's `pattern` is a search), so `a b` passed because `a` matched. It is now anchored; the same test checks `%20` and encoded dots.
5. **The server access log is switched off by the app.** Sample IDs travel in URLs, so `uvicorn.access` is disabled at start-up even if the server is launched without `--no-access-log` (a test checks it).
6. **`DISCERN_ENV_FILE` was added** so the keys can live outside a folder that is synced to the cloud (this project sits in OneDrive). `scripts/init_security.py --env-file` writes them there.
7. **Accounts created by `init_security.py` get random passwords shown once**; there are no default credentials in the code or the repository.

**Known limits, stated in `docs/SECURITY.md`:** no TLS, no multi-factor login, no lockout beyond the login rate limit (counted per address, so a shared address shares the budget), no key rotation, single-process rate limiter, a body sent without a `Content-Length` header is not stopped by the size check on the JSON endpoints, the admin is not separated from review duty, and the audit chain cannot show that the newest rows were removed unless the latest chain value was written down elsewhere. The Docker image changes were written but the image was not built here.

**Not run:** a coverage figure for the whole backend (only the new package was measured), and the Lighthouse, language and 360 px checks, which belong to R5.

## D035 - R5 (Telugu and Hindi, alerts that work without reading, 360 px layout, onboarding) (locked 2026-12-19T10:30:29Z, before the code was written)

**Source of the pass rules.** The four "Done when" checks for R5 in the Phase-2 requirements PDF. These are software requirements, not model results, so the evidence is automated tests, a headless-browser measurement and a Lighthouse run, not a metric.

**Languages and switch.** English (default), Telugu (te) and Hindi (hi). The choice is kept in a plain cookie (`discern_lang`, a preference only) and set by a link in the top bar on every page (`/language/{code}?next=`, `next` limited to a local path). The page `<html lang>` follows the choice, so screen readers and browsers pick the right voice and font. Texts live in three catalogues (`src/discern/i18n/en.json`, `te.json`, `hi.json`), keyed identically; a missing key falls back to English and a test fails if any key is missing, empty, has different `{placeholders}` between languages, or if a Telugu or Hindi text contains no Telugu or Devanagari letters (apart from a short allow-list of names that stay in Latin).

**What "all screens" means here (stated now so it cannot be bent later).** *Fully translated* (the main flow and every screen a lab user or admin works in): top bar, navigation, banner, check-a-sample, result, review queue, lab workspace, sample page, login, users, audit log, error page, onboarding, and the messages the scripts write. *Chrome only* (title, navigation, banner, and a note that the body is English): the study pages `validation`, `performance`, `model-card`, `about`, `priority`, `panels` and the patient-timeline body. These hold long statistical prose that I will not translate without a reviewer who can check the statistics wording. Gene names, variant names, sample IDs, file formats, data-source names (CRyPTIC, NICD, WHO) and units stay in Latin script. The API stays English (it is for programs); the HTML shows the call by code (R, S, U) mapped to translated labels.

**Pass mark for check 1.** For each fully-translated page, rendered in Telugu and in Hindi with realistic data, the visible text contains no Latin-letter word outside the allow-list above (a test extracts the text and fails on any leftover English word). English remains complete.

**Translation provenance, stated openly.** The Telugu and Hindi texts are drafted by the assistant. They have **not** been reviewed by a native speaker or a medical translator. The call labels (Resistant, Susceptible, Send for lab test) and the voice messages are safety-relevant and must be reviewed before any lab relies on them. `scripts/export_translations.py` writes a three-column CSV for that review; the model card and README say the translations are unreviewed.

**Alerts without reading (check 2).** Every call and every warning gets an icon, a colour and a word (never colour alone); the call is also shown as a large banner on the result page. Sound: a buzzer pattern made with the browser's Web Audio (distinct for R, U, S) and a spoken sentence through the Web Speech API in en-IN, hi-IN or te-IN. Browsers allow sound only after a user action, so the result page has a "Play sound" button and, if the user switches it on, tries once on load and shows the button if blocked. A "Sound alerts" switch is kept in local storage. The spoken text never contains a sample ID or a probability, only the call and the action. **Voice is limited by what is installed on the laptop:** this laptop has offline en-IN and hi-IN voices and **no Telugu voice**. The page detects this and says so; the buzzer always works. If a free offline Telugu voice can be found and its licence allows it, short fixed clips may be shipped as a fallback; if not, Telugu speech needs a Telugu voice installed in the operating system (or an online browser voice), and this is stated as a limit, not hidden.

**360 px and Lighthouse (check 3).** Page width measured in headless Edge at a 360 px viewport on these pages, in each of the three languages: `/`, `/result` (a recorded isolate), `/queue`, `/login`, `/lab`, a lab sample page, `/admin/users`, `/admin/audit`, `/performance`, `/validation`. **Pass: the document is not wider than the viewport** (wide tables scroll inside their own box). Lighthouse (accessibility category, mobile settings) on the same list in English: **pass is a score of 90 or more on every page**. The page list is fixed here; a failing page is fixed, or the failure is reported, not removed from the list. Telugu and Hindi are audited on the home page and the result page.

**Onboarding (check 4).** Five steps at most (upload, read the call, probability and warnings, lab workspace, language and sound). It opens by itself the first time (local storage flag), can be skipped, works by keyboard, and is replayed from a "Tour" control in the top bar on every page. Translated like everything else. A test checks the step count, the replay control on each page, and the step logic (Node's test runner on a small script with no page dependencies).

**Not claimed.** Reviewed translations; clinical-grade speech; testing with real screen readers beyond the Lighthouse and axe checks; an Android app (the requirement says "desktop app on a 360 px wide phone screen": this is a responsive web app); full Telugu and Hindi for the study pages.

### D035 outcome (R5 built; 29 new Python tests, 8 Node tests; recorded 2026-12-19)

The four R5 checks are met by automated tests and by browser measurements kept in `docs/evidence/r5/` (method and results in `docs/I18N.md`). Full suite: 635 passed (606 before R5 plus 29); 14 of 14 acceptance checks pass; the Node tests pass (8). No model, threshold, catalogue or result file was touched.

| Check | Result |
|---|---|
| 1. Three languages, switch, no hard-coded English on the main screens | Met for the screens listed as fully translated. 572 texts per language; te and hi pages checked for leftover English on the main and lab pages. The seven study pages are chrome-only, as planned. |
| 2. Alerts without reading | Met: icon, colour and word for every call, a distinct buzzer per call, a spoken sentence. Spoken Telugu is **not** available on this laptop (no Telugu voice); the page says so and the buzzer still plays. |
| 3. 360 px and Lighthouse | Met: 54 page checks (18 pages, three languages), 0 wider than 360 px; 25 Lighthouse accessibility audits plus 3 with the guide open, lowest score 100 (pass mark was 90). |
| 4. Onboarding of at most 5 steps, replayable | Met: five steps, opens once, replay button on every page (tested). |

**Where the build differs from the plan above (each found while building or testing):**

1. **The control is named "Guide", not "Tour".** Same behaviour (five steps, opens once, replay from the top bar on every page).
2. **The accent colour was changed.** The first Lighthouse run failed the colour-contrast audit on every page: `#0284c7` is 4.10 to 1 on white (rule: 4.5 to 1). It is now `#0369a1` (5.93 to 1), hover `#075985` (7.56 to 1). A small visual change on every page.
3. **Two layout regressions that I introduced were caught only by looking at screenshots, not by the width check**, which would still have passed: a rule that let queue status labels wrap broke Hindi labels into one letter per line, and a rule that let any word break at 400 px wide crushed table columns. Both were fixed (status labels in tables never wrap; ordinary word breaking only) and the 54 width checks were re-run afterwards. A width measurement alone cannot show crushed or wrapped text.
4. **The page lists were extended, not shortened.** The plan fixed 10 pages for width and Telugu and Hindi Lighthouse on home and result only. The final runs cover 18 pages for width, and Lighthouse in Telugu and Hindi on seven pages each (home, recorded result, queue, login, uploaded result, lab workspace, lab sample), plus the home page with the guide open. One early Lighthouse run scored 0 on three pages because my script used a wrong sample ID and measured the "not found" page; this was a mistake in my script, not in the app, and the script was corrected and re-run rather than the page being dropped.
5. **The leftover-English test excludes areas marked `lang="en"`** (and a short allow-list of Latin-script names). The plan's pass mark said no Latin-letter word outside the allow-list. The exempt areas are server-written messages with no fixed translation (quality-issue details, queue item reasons, recurrence-alert messages, batch prevalence notes, panel assay labels, the domain-track diagram, provenance fields, raw audit details). They are marked as English in the page so assistive software reads them in the right voice, and they are listed in `docs/I18N.md`. Fixed server messages (for example upload errors) are translated.
6. **Sound is on by default** and the page tries the cue once shortly after a result loads. Browsers usually block that until the first click, so the **Play sound** button and a status line are always present. The plan said it would try on load "if the user switches it on"; default-on was chosen so the alert works without anyone having to find a switch. The switch is remembered per browser.
7. **No Telugu voice clips were shipped.** The plan allowed recorded clips as a fallback only if a free offline Telugu voice with a suitable licence could be found; this was not built, and the gap is stated as a limit rather than hidden.
8. **`lab/routes.py` now passes notices as keys** (not English sentences) so they can be translated, and the fixed warning text moved into the catalogues. The API output is unchanged.
9. **The measurement scripts are in the repository** (`scripts/browser_checks/`), parameterised by environment variables, with no password in them. They need `puppeteer-core` and `lighthouse`, which are not repository dependencies.

**Known limits:** Telugu and Hindi text is a draft with no native-speaker or medical-translation review (`docs/translations_for_review.csv` is the review list); no real screen-reader testing; Lighthouse covers only its automatic rules; the phone-width screen is the web app in a narrow browser window, not a native app; study pages are English in the body; the Docker image changes (language files are inside `src`) were not built here.

## D036 - Landing page first, then login; everything else behind the login (locked 2026-12-19, before the code was written)

**Why.** The owner's design rule: the first thing anyone sees is a landing page, then they log in, and only then do the working tabs appear, each role seeing what it may use. D034 had kept the archive pages public so the demo needed no login; that made the sidebar (and a Log in link in it) show working tabs to people who were not signed in, and the upload form on the home page led to a login bounce. This decision replaces that part of D034.

**Rule (when login is on, which is the default).**
- Open to everyone: the landing page at `/`, `/login`, `/auth/login`, `/api/auth/login`, `/health`, `/language/{code}`, and the static files.
- Every other page and endpoint needs a signed-in user (technician or above). A browser page request is sent to `/login?next=<page>`; a program gets 401 with the banner, as before. This now also covers the recorded-example pages (`/result`, `/queue`, `/performance`, `/validation`, `/priority`, `/panels`, `/model-card`, `/about`) and the archive JSON and CSV endpoints (`/replay/...`, `/evidence/...`, `/example.csv`, `/replay-samples.csv`).
- When login is off (`DISCERN_REQUIRE_LOGIN=0`, used by the older tests and for a local read-only look) nothing changes: `/` is the check-a-sample page and nothing is gated.
- One check covers all pages (a global dependency using the existing `enforce` function), so a new page cannot be left open by mistake.

**Landing page (signed-out visitors, login on).** What Discern is in two sentences; the three calls with icon, colour and word; what each of the three roles can do; a Log in button; the language switch and the research banner. **No numbers**, no uploaded data, no sample names. No sidebar on the landing and login pages (the top bar has a Log in link); after login the sidebar appears and shows tabs by role exactly as before (Lab workspace for everyone signed in; Users and Audit log for admin only). Fully translated (te, hi) like the main screens, with the same "unreviewed draft" disclosure. After a successful login the default destination is `/` (check a sample, where the guide opens once); an explicit `next` still wins.

**Pass marks.**
1. Signed out, login on: `/` returns the landing page (200, banner, a link to `/login`, no sidebar links); every other page and endpoint in the old public list returns a redirect to the login form for a browser and 401 for a program; the open list above returns 200.
2. Signed in as each role: `/` is the check-a-sample page; the pages that were public open; the sidebar shows what the role may use (unchanged rules).
3. Login off: the old behaviour (the whole older test suite is the check).
4. Landing and login pages in en, te and hi: no leftover English (the existing text test), no page wider than 360 px, Lighthouse accessibility 90 or more.
5. Full suite and the 14 acceptance checks pass. Roles, rate limits, audit log, model, thresholds, catalogue and results are not touched.

**Not claimed.** That the landing text is reviewed in Telugu or Hindi (it is a draft, added to the review list).

### D036 outcome (built and checked; recorded 2026-12-19)

Every pass mark above is met. Full suite 639 passed (635 before D036 plus 4 new); 14 of 14 acceptance checks pass; `ruff` is clean on the touched files. No role, rate limit, audit rule, model, threshold, catalogue or result file was touched.

| Pass mark | Result |
|---|---|
| 1. Signed out: landing at `/`, login redirect or 401 elsewhere | Met. A test lists 13 pages and files that used to be open: each gives 401 (with the banner) to a program and, for pages, a redirect to `/login?next=...` for a browser. `/`, `/login`, `/health`, the language switch and the static files stay open. The landing page has the banner and a Log in link, no sidebar, no upload form and no digits. |
| 2. Signed in as each role | Met for technician, reviewer and admin: `/` is the check-a-sample page with the sidebar and guide, and the former archive pages open. The role rules for the sidebar are unchanged. |
| 3. Login off | Met: the older tests, which run with login off, pass unchanged. |
| 4. Landing and login in en, te, hi | Met: no English left (extended text test), 57 width checks at 360 px with none too wide, Lighthouse 100 on landing and login in all three languages. |
| 5. Suite and acceptance | Met (see above). |

**Where the build differs from the plan above:**

1. **The guide dialog, the Guide button and the Sound switch are also hidden for signed-out visitors**, not only the sidebar. They belong to the working app (the guide explains upload, result and lab workspace), and the landing page has nothing to play a sound for. They return after login.
2. **The old sidebar Log in link was removed** (the sidebar is no longer drawn for a signed-out visitor, so it could never show). The top bar carries the Log in link instead and hides it on the login form itself.
3. **Older tests were changed on purpose to the new rule**: the "archive stays public" test was rewritten, the default post-login page is now `/` (seven expectations of `/lab` changed, plus two in the workflow test), the "nav offers login" test now reads the landing page, and the "page chrome survives an unreadable user table" test now uses the landing page (and checks that a gated page fails closed with 500). 4 new tests were added (landing content and no sidebar; one working-app check per role).
4. **The numbers in the D035 outcome, the R5 progress entry and the first R5 changelog entry were measured before this decision and are superseded**: width checks are now 57 (19 pages, three languages), Lighthouse is now 28 pages plus 3 with the guide open (all 100), and the suite is 639 tests. `docs/I18N.md` and `docs/evidence/r5/` hold the current figures. The browser scripts were restructured (landing and login signed out; everything else signed in) and re-run in full, not only for the new pages.
5. **The landing text is a new unreviewed Telugu and Hindi draft** (14 new texts, in `docs/translations_for_review.csv`, now 586 texts). Role names on the landing page use the existing role labels, so they read in lower case in English.

**Stricter than before, by design:** the recorded-example JSON and CSV endpoints (`/replay/...`, `/evidence/...`, `/example.csv`, `/replay-samples.csv`) now need a login too. `/health` stays open (it returns the versions, mode and banner, as before) so that container and script health checks work.

**Cost to be aware of:** the recorded examples can no longer be shown without signing in. For the demo, sign in first (any of the three accounts).

**Not run:** the Docker image (the change is inside `src`, which the Dockerfile copies, but the image was not built here).

## D037 - Each role sees only what it may use, and a tidier sidebar and sign-in (locked 2026-12-19, before the code was written)

**Why.** The owner's rule: a signed-in user should see only what the role deserves, not even the option. After D036 every signed-in role still saw every tab (a technician saw the study pages, and a technician and a reviewer saw identical sidebars).

**Who may use what (nested roles, as before).**

| Page or action | technician | reviewer | admin |
|---|---|---|---|
| Check a sample, review queue, result pages, patient timeline, example and replay files | yes | yes | yes |
| Lab workspace, sample pages, PDF report | yes | yes | yes |
| Accept or override a call (form and button) | not shown, 403 | yes | yes |
| Study pages: Performance, Validation, Model card, Priority list, Panel coverage, About | not shown, 403 | yes | yes |
| Users, Audit log | not shown, 403 | not shown, 403 | yes |

The study pages are the evidence a reviewer weighs when deciding whether to override a call; the technician's job (upload, read the call, hand the sample on) does not need them. The research-use banner, the warnings and the evidence cards on the result page stay visible to every role.

**How.** The global check from D036 gets a minimum role per path (the six study paths need reviewer, everything else technician), so a page cannot be reached by typing its address: a wrong role gets 403 (an error page for a browser) and the refusal is written to the audit log, as for every 403. The page chrome gets a `can` set (study, lab, admin) computed once from the role; the sidebar, and any link inside a page that points to a study page, are drawn only when allowed. With login off nothing is hidden (development).

**Interface tidy-up (scope fixed now, so it is not open-ended).** Sidebar in three labelled groups (Work; Study, reviewer and admin only; Administration, admin only) instead of one mixed list; an account block with an initial, the user name and the role; the sign-in form as a centred card. No change to colours beyond what the existing styles use, no new libraries, no change to page content or numbers. New labels are translated (te, hi) and added to the review list.

**Pass marks.**
1. For each role, the sidebar contains exactly the links in the table (a test lists them per role); no page that a role may not open is linked from the sidebar or from the result page.
2. Every study path returns 403 for a technician (browser and program) and 200 for a reviewer and an admin; users and audit return 403 for technician and reviewer; each refusal is in the audit log.
3. Login off: the older tests pass unchanged.
4. Desktop screenshots for each role show no broken or crowded layout; 360 px width check (every page), no page wider than the screen; Lighthouse accessibility 90 or more on the pages whose layout changed, in English, Telugu and Hindi.
5. Full suite and the 14 acceptance checks pass. Roles' rank order, rate limits, audit rules, model, thresholds, catalogue and results are not touched.

**Accounts on the owner's laptop (not in the repository).** One account per role with a simple password that meets the existing length rule, named after team members seen in the project's commit history (assumption, easy to rename on the Users page by creating a new account). The keys and the database stay outside the OneDrive folder.

**Not claimed.** That a hidden link is a security control: the 403 check is. Hiding is only so a user is not offered what they cannot use.

### D037 outcome (built and checked; recorded 2026-12-19)

Every pass mark above is met. Full suite 673 passed (639 before D037); 14 of 14 acceptance checks pass; `ruff` is clean on the touched files. Rank order of the roles, rate limits, audit rules, model, thresholds, catalogue and results are unchanged.

| Pass mark | Result |
|---|---|
| 1. Sidebar per role = exactly the table | Met: a test compares the sidebar links with the expected set for each role (technician: Check a sample, Review queue, Lab workspace; reviewer: those plus the six study pages; admin: all plus Users and Audit log). A second test crawls the pages a technician can open (home, queue, lab, two sample pages, an uploaded result, a recorded result that used to link to Panel coverage) and finds no link to a study page. |
| 2. Wrong role gets 403, audited | Met: the endpoint matrix now holds the six study pages (reviewer) plus the queue and example file (technician), each tried signed out, as technician, reviewer and admin; a dedicated test checks that a technician is refused every study page with a plain error page, a sidebar that offers nothing extra, and an `access_denied` audit row naming the path and the needed role. |
| 3. Login off | Met: the older tests pass unchanged. |
| 4. Screenshots, 360 px, Lighthouse | Met: desktop screenshots of every role reviewed; 69 width checks at 360 px (23 pages in three languages), none too wide; Lighthouse accessibility 34 audits plus 3 with the guide open, all 100. |
| 5. Suite and acceptance | Met (see above). |

**Where the build differs from the plan above:**

1. **The refusal page now has its own title, "Access not allowed"** (translated), instead of "Error 403". Not in the plan; found while reviewing the screenshot.
2. **The Users page rows were compacted.** The edit controls stacked vertically and made each account row about 250 px tall; they now sit in one row. A layout fix found in the screenshot review, within the tidy-up the plan allowed.
3. **Lighthouse refuses to score any page that answers with an error status** (the same reason the 404 page scored 0 earlier). For the refusal page only, its `ignoreStatusCode` setting was used, so that score describes the page's content and layout. The first run without the setting gave 0 for exactly those three pages.
4. **Two role descriptions were reworded** to stay true: the landing text and the login hint now say that a reviewer also opens the study pages. 3 new texts and 2 changed texts in each language; all are unreviewed drafts (`docs/translations_for_review.csv`, now 589 texts).
5. **The figures in the D036 outcome (57 width checks, 28 Lighthouse audits, 639 tests) are superseded** by the ones above; `docs/I18N.md` and `docs/evidence/r5/` hold the current ones. The browser scripts were updated for the per-role pages (a technician is checked on the refusal page; the study pages are checked as admin) and re-run in full.
6. **Accounts:** the earlier two-account test database (only the two accounts and some test login rows, no saved samples) was replaced by a fresh one with three accounts named after the people in the commit history (admin, reviewer, technician). Assumption about who holds which role; rename by creating a new account on the Users page. The earlier test login history was discarded with that database.

**Limits:** a hidden link is not a control; the 403 check is, and it is what the tests exercise. A technician cannot read the model card or the validation page even though the banner and the warnings on every result still carry the main limits; whether a lab wants that stricter reading is a policy choice, and the minimum role per path is one line (`STUDY_PATHS` in `src/discern/api/app.py`).

## D038 - Landing page redesign and the Discern mark across the product (recorded 2026-12-19, after the build; the owner's brief was the pass mark)

**Why.** The owner judged the landing page generic and asked for a premium, context-aware design with a grid section under the hero, a different footer, and the supplied logo used across the product.

**What.**
1. The supplied logo was vectorised (colour-class masks, smoothing, potrace) and checked against the original by overlay; it is the single source for the page, favicon, top bar, README image, sign-in page, error page and the PDF report header.
2. The landing page keeps every D036 rule: its visible text has no digits, sample data or sample names; it names the three calls, the three roles and the banner; it has no working tabs, upload panel or links to pages behind the login.
3. Motion libraries are vendored (GSAP 3.15.1, Lenis 1.3.32; fonts Schibsted Grotesk and JetBrains Mono), so the page makes no network request and the CSP `default-src 'self'` stands. No inline style attributes.
4. Each drawing says only what the product does. The exploded diagram's "never changes a call" statement was checked against the code (the model supplies probability, rank and warnings; the call is the catalogue's), and so were the roles table (cumulative minimum roles) and the audit-log claim (hash-chained).

**Pass marks.** The existing landing, i18n and workflow tests pass unchanged; no horizontal overflow at 360 px; Hindi and Telugu pages contain no leftover English words; reduced motion honoured; no console errors; no route, model, threshold, catalogue or result file touched.

### D038 outcome (recorded 2026-12-19)

All met in headless Edge and pytest: no overflow at 1440 px or 360 px in English, Hindi and Telugu; no console errors; full suite 679 passed. The call tabs, keyboard arrows, autoplay, pause, pointer-driven read head, role switching and reduced motion were exercised by script. Lighthouse accessibility (mobile settings) on the landing and sign-in pages in all three languages: 100 on all six after one fix (the first run gave the landing page 97, because unread workflow steps were dimmed with opacity to 2.11:1 text contrast; they are now dimmed by colour). Only the other pages' Lighthouse audits were not re-run, and the Telugu and Hindi texts remain unreviewed drafts. Three defects were found by screenshot or audit and fixed: the low-contrast dimmed steps, an 8 px strip beside every full-width band (the app's no-nav sheet margin), and the Hindi and Telugu wordmark sitting off its baseline (the app sets a tall line-height on every element in those languages; the wordmark now resets it). Ruff findings that remain are in files this work did not touch (`features.py`, `prep.py`, `test_label_shift.py`).

## D039 - NFR: a timing script, a coverage measurement and a one-command start (locked 2026-12-20, before the timing script was run)

**Why.** The Phase-2 document's NFR has four checks: (1) 100 samples in under 1 minute; (2) tests cover the Phase-2 code, coverage of at least 60% of the main backend and logic, and run with one command; (3) at least one end-to-end or integration test of the main user flow; (4) one-command setup (docker compose up or a start script) and a README with run steps, environment variables and test commands. Its demo line asks us to run the performance script and the test suite, and to start the project from a clean machine with one command. Before this entry the repository had tests for checks 1 and 3, no performance script, no coverage figure, and a start script that assumed the dependencies were already installed.

**What.**
1. `scripts/perf_batch.py` times a 100-sample VCF upload to the review queue and a 100-sample CSV batch through `/batch`, on the real app code (in this process, with login and rate limits off, because it measures scoring), three runs each, and writes `docs/evidence/nfr/batch100_timing.json`. Synthetic data only.
2. Coverage is measured over all of `src/discern` with pytest-cov (`make coverage`). That is the broadest reading of "main backend and logic", chosen because it is the strictest one. The Phase-2 packages (`lab`, `api`, `i18n`, `vcf`) are reported next to the total and never instead of it. `scripts/coverage_summary.py` writes `docs/evidence/nfr/coverage_summary.json`.
3. `serve.ps1` (Windows) and `serve.sh` (macOS, Linux, Git Bash) install `requirements.txt` if a dependency is missing, run the one-time key and account setup if there is no key file, and start the app. `DISCERN_PORT` changes the port.
4. No `docker-compose.yml`. The document accepts "a start script" as the alternative, Docker is not installed on the development laptop, and a compose file that has never run would be a claim without evidence.
5. No model, threshold, catalogue or `results/` file is touched.

**Disclosure.** A first coverage run of the whole suite was started on 2026-12-20 before this entry was written, to see whether the check was within reach, and its result (85% of `src/discern`) was read before this text was. The definition above is the broadest available, so it could not have been chosen to flatter the figure; no module is left out. The timing script had not been run when this entry was written.

**Pass marks.** Timing: every run of both paths under 60 s. Coverage: the total of `src/discern` at or above 60%, enforced by `--cov-fail-under=60`. Start script: on a copy of the git files with no key file and no database, one command starts the app, creates the three accounts and `/health` answers (tested on a scratch copy on a spare port). All existing tests pass unchanged and ruff is clean on the files touched.

### D039 outcome (recorded 2026-12-20)

All pass marks met.
1. **Timing** (`docs/evidence/nfr/batch100_timing.json`, 3 runs per path, Windows 11, Python 3.14.2, 12 logical CPUs, no GPU). 100 samples as a VCF upload to the review queue: median 1.71 s, slowest 2.02 s. The first 100 samples of the cohort CSV through `/batch`: median 3.26 s, slowest 3.31 s. The whole 300-sample cohort: median 9.58 s, slowest 9.75 s. The mark is under 60 s.
2. **Coverage** (`docs/evidence/nfr/coverage_summary.json`, run by the same commands as `make coverage`, which exited 0 with `--cov-fail-under=60`). Total coverage of `src/discern`: 84.9% (4,474 of 5,271 statements, 56 files); the Phase-2 code: 96.0% (1,858 of 1,935), made of lab 98.5%, api 93.9%, i18n 98.0% and vcf 90.2%. The mark is 60%. The least covered files are `cli.py` 0%, `conformal.py` 0%, `metrics.py` 0%, `prep.py` 0%, `splits.py` 0%; they are in the total.
3. **One-command start.** On a copy of the git files with a brand-new empty virtual environment, no key file, no database and no data folders, `serve.ps1` (with `DISCERN_PORT=8013`) installed `requirements.txt`, wrote the key file, created the technician, reviewer and admin accounts, started the app, and `/health` answered. The key file and database it made were checked, and the three accounts were read back from the database (names and roles only). `serve.sh` was checked for syntax with `sh -n` only; it was not run on macOS or Linux.
4. **Not done, on purpose.** No `docker-compose.yml` (decision 4 above). The Docker image still has not been built, because Docker is not installed on this laptop.
5. No model, threshold, catalogue or `results/` file was touched.
