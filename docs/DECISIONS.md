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
