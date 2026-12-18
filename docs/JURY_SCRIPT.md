# Discern: jury presentation script and app flow

Research use only. Discern is a research triage aid for TB labs. It is not a diagnosis and it gives no treatment advice.

**Length:** about 10 minutes plus questions. **Every value below was produced by running the real app and reading the saved results** (see `results/`). Re-check them on screen during your rehearsal, because the live page is the source of truth.

---

## 0. Before you walk in (checklist)

1. Start the app from the project folder: `python -m uvicorn discern.api.app:app --app-dir src --host 127.0.0.1 --port 8000` (or `make app`, or `serve.ps1`). Open `http://127.0.0.1:8000`. No internet is needed.
2. In a second terminal run `python eval/verify.py`. It must end with **14/14 acceptance tests passed**. Keep that window ready.
3. Open these tabs: Check a sample, Review queue, Study results, Model card.
4. Have `demo/jury_demo.csv` ready to select in the file picker (Step 7).
5. Have `docs/PILLAR1_EXPLAINED.md` and `docs/PROJECT_WALKTHROUGH.md` open as backup.
6. Fallback if the app fails: show `results/INDEX.md` and `docs/RESULTS.md`, and run `python eval/verify.py`.

---

## 1. The 30-second pitch (say this first)

"TB that resists bedaquiline is hard to catch quickly. Reading the germ's DNA is fast, but many variants are rare or unclear. **Discern reads the DNA variants and returns one of three answers: Resistant, Susceptible, or Send for lab test.** A transparent catalogue makes the call. A small calibrated model only adds a probability and a ranking, and it never changes the call. Everything runs offline, and every number we show comes from a saved, reproducible evaluation. It is a research aid, not a diagnostic."

---

## 2. The idea in one picture (show or draw this)

```mermaid
flowchart LR
    A["DNA variants<br/>of one germ"] --> B["Tier A: catalogue<br/>makes the call"]
    A --> C["Tier B: calibrated model<br/>gives a probability"]
    B --> D["Final call:<br/>R, S or U"]
    C --> E["Probability at the lab's<br/>own prevalence, queue rank,<br/>disagreement warning"]
    D --> F["Result page with<br/>evidence and warnings"]
    E --> F
```

**Explain it:** "The call comes only from the catalogue, so it is easy to audit. The model never overrules it. It tells the lab how worrying an unsure case is, and it ranks the unsure cases so the lab tests the most worrying first."

---

## 3. The live demo (follow in this order)

Use the default prevalence of **5%**. It is a placeholder the lab must replace, and the page says so.

### Step 1. Home page, "Check a sample" (30 seconds)
- **Point out:** the research-use banner at the top, the menu on the left (Check a sample, Review queue, Study results, then Variant priorities, Panel coverage, Model card, About).
- **Say:** "Works offline. Nothing is sent anywhere, and request bodies are not logged."

### Step 2. A clear Resistant case (1.5 minutes)
- **Click:** "Quick manual entry (single isolate)". Gene `Rv0678`, Mutation `141_ins_c`, Allele fraction `1.0`. Click **Add variant**, then **Analyze sample**.
- **Expected on screen:** call **Resistant**. The live model probability at 5% prevalence is about **91.2%** (94.0% at the training prevalence). PPV if the call is R is about **66.8%** and NPV if S is about **99.1%**.
- **Say:** "`141_ins_c` is an insertion that breaks the Rv0678 gene. The catalogue knows it causes resistance, so the call is R. Notice the PPV: at a realistic prevalence an R call is **a flag to confirm in the lab**, not a final answer."

### Step 3. An unsure case, "Send for lab test" (2 minutes). The key teaching moment
- **Enter:** gene `Rv0678`, mutation `c-11a`, allele fraction `1.0`.
- **Expected:** call **Send for lab test**. Live model score about **4.2%**.
- **Open the carrier evidence. Expected:** CRyPTIC **1 of 74** resistant, NICD **37 of 73** resistant, pooled **38 of 147** (25.9%, 95% Wilson interval 19.5% to 33.5%).
- **Say:** "The two data sources disagree sharply. NICD is a South African set rich in resistant germs, so a pooled percentage would mislead. Discern shows the sources separately and refuses to guess. That is why it says 'send for lab test'. This same variant was studied in our Pillar 1 work: on its own it lowers the MIC by about 2.5 dilutions, which is why we call it a modifier candidate."
- **Caution:** the page's "What this means" box contains the words "Rank High". Do not read that line aloud. The probability is 4.2%, and the rank is only relative to the other unsure cases (about the 42nd percentile).

### Step 4. Prevalence slider (1 minute)
- **Do:** on the result page, move the prevalence slider from 7% down to 2%.
- **Expected for a catalogue R call:** PPV falls and NPV rises. For the c-11a case (verified by the API): at **7%** PPV about **74.2%**, NPV about **98.8%**. At **2%** PPV about **43.8%**, NPV about **99.7%**. Model probability at 7% is about 5.9% and at 2% about 1.7%.
- **Say:** "The same germ means different things in different places. In a low-prevalence setting most R calls will be false alarms, so they need confirmation. The tool corrects probabilities for the lab's own prevalence with Bayes' rule."

### Step 5. No variant found (30 seconds)
- **Do:** submit a sample with no variants (or choose a recorded sample that is called S).
- **Expected:** **Susceptible** with the warning `NO_VARIANT_INVISIBLE_RESISTANCE_POSSIBLE`.
- **Say:** "About 1 in 6 resistant germs (137 of 866) carry no known variant. So an S call is not an all-clear. The tool says so on the page."

### Step 6. Replay of recorded germs, honest accuracy (1.5 minutes)
- **Click:** "Open a study case", "Recorded sample" drop-down. These are held-out germs, shown with the **out-of-fold** result (made by a model that never saw them). The page labels this.
- **Pick** `site.02.subj.0943.lab.22A178.iso.1`: call **R**, lab result **Resistant**, a true positive. Variants: two Rv0678 deletions.
- **Pick** `site.02.subj.0141.lab.2013232142.iso.1`: call **R**, but the lab result is **Susceptible**. This is a false alarm. Variant: `Rv0678@192_ins_g`.
- **Say:** "We show both on purpose. In this small sample of 12, three of the four R calls were lab-susceptible. That is exactly why we say R calls are flags to confirm. The cross-validation figures for the whole cohort are on the Study results page."

### Step 7. Upload the demo file and review the queue (2 minutes)
- **Click:** "Check a sample", "Choose file", select `demo/jury_demo.csv` (5 samples; contents in section 9), leave the sequencing method on auto-detect, click "Check file". You land on the **Review queue** for the uploaded batch.
- **Expected:** "Uploaded batch", upload quality **100% complete, 5 of 5 rows valid**. Order: **#1 DEMO-U1** (Send for lab test, 4.2%), **#2 DEMO-U2** (Send for lab test, 2.6%), then DEMO-R1 (Resistant, 91.2%), DEMO-R2 (Resistant, 14.0%), DEMO-S1 (Susceptible, 1.3%). Only the unsure samples get a rank.
- **Say:** "The lab uploads its own variant table. Unsure samples are listed first, ranked by model probability, so limited lab capacity goes to the most worrying first. The calls themselves come from the catalogue and are not changed by the ranking."
- **Point at the quality box:** "Bad rows are reported by line and column, and the data is never repeated back."
- **Click DEMO-R2** and show the `LOW_EVIDENCE` warning (only 3 carriers): "A call can rest on thin evidence, and the tool says so." **Click DEMO-S1** and show the no-variant warning: "Susceptible is not an all-clear."
- **Optional, recorded set:** go back to Review queue and click "Unresolved" to show the 4 recorded unsure germs in the order about 0.419, 0.411, 0.060, 0.021 (all four were lab-Susceptible).
- **Optional:** the same box accepts vendor exports (TB-Profiler JSON, Deeplex, AmPORE).

### Step 8. Study results, Variant priorities, Panel coverage, Model card (1.5 minutes)
- **Study results:** every evaluation table with intervals, each read from `results/`.
- **Variant priorities:** among the 661 unsure cases in cross-validation there are 332 distinct variant sets. The largest is `Rv0678@c-11a` with 102 samples (8.8% resistant). It tells labs which variants are worth testing first.
- **Panel coverage:** which sequencing assays can even see these genes.
- **Model card:** the intended use, data, metrics and limits, all generated from saved results.

### Step 9. Reproducibility (30 seconds)
- **Show** the terminal: `python eval/verify.py` prints **14/14 acceptance tests passed**.
- **Say:** "Anyone can re-check our saved numbers against the pre-registered targets."

---

## 4. The numbers to quote (all from saved results)

| What | Value |
|---|---|
| Training cohort | 11,868 germs, 866 resistant (CRyPTIC 10,704 with 83 resistant; NICD 1,164 with 783 resistant) |
| Catalogue, patient-grouped 5-fold cross-validation | 94.4% get a firm call. Among firm calls: sensitivity 79.2%, specificity 98.4%. 661 germs unsure, of which 206 resistant |
| Model, same cross-validation | AUC 0.909, AUPRC 0.684 |
| Published WHO v2 catalogue as-is (unsure counted as S) | Sensitivity 49.7% (cut 0.75) and 67.9% (cut 0.1) |
| Outside cohort (KMVALIDATION2025, never used in training) | 792 isolates, 35 resistant. Catalogue: 77.5% firm calls, sensitivity among firm 79.2%, specificity among firm 98.8%, 178 unsure. Model AUC 0.868 |
| Across sources | Train CRyPTIC, test NICD: AUC 0.910. Train NICD, test CRyPTIC: AUC 0.828 |
| Leave-one-site-out | Pooled sensitivity 0.788, specificity 0.954 |
| Prevalence correction | Calibration error falls from 0.288 to 0.013 (NICD to CRyPTIC) |
| Invisible resistance | 137 of 866 resistant germs have no known variant (about 1 in 6) |
| Epistatic pump veto on the outside cohort | Changed 0 calls |
| Novel variants | Structure features give an AUC of only about 0.55, so the tool abstains on new variants |

**Allowed phrases:** "reproduces the published catalogue performance level", "about 79 to 84% sensitivity and 95 to 98% specificity by cross-validation", "cross-lab sensitivity ranged from about 63% to 84%", "about 1 in 6 resistant germs carry no known variant", "R calls are flags for confirmation at realistic prevalence", "research use only".

**Never say:** that it diagnoses, recommends treatment, was validated in hospitals, works on Indian patients, saves money, predicts new variants, or beats the WHO or Oxford catalogues.

---

## 5. Two numbers that look inconsistent (prepare for this)

1. **PPV at 5% prevalence.** The result page shows about **66.8%** (computed from the audited call rates of the production policy). The Study results table (E13) shows **72.2%** for the catalogue (from cross-validated sensitivity and specificity). Both are correct and both are labelled. Quote the one on the screen you are showing, and name its source.
2. **c-11a.** **25.9%** resistant is across all 147 carriers in the archive. **8.8%** is among the 102 c-11a samples that landed in the unsure group during cross-validation. Different groups, different numbers.

---

## 6. Expected jury questions and honest answers

**Is it a diagnostic?** No. It is a research triage aid. Calls need laboratory confirmation, and the banner says so on every page.

**Why not just use deep learning?** The call must be auditable. A catalogue is transparent. Our model is a small logistic regression and adds calibrated probability and ranking only. Larger models and tuned versions were tested, and none beat the current one under a rule fixed in advance (S1 AUC above 0.91354 and outside-cohort AUC at least 0.868183).

**Does the model change the call?** Never. It only supplies the probability, the ranking, and a warning when it strongly disagrees.

**What is the "pump veto"?** If a high-confidence Rv0678 knock-out is found together with a pump gene (`mmpL5` or `mmpS5`) knock-out, resistance becomes doubtful. In that case an R call may be downgraded to **U, never to S**. On the outside cohort it changed no calls.

**What did Pillar 1 do?** It tried to anchor estimates on MIC readings, share strength between similar variants, and report uncertainty. It did not beat the current model on the main test, so it was not adopted. It survives as an optional, off-by-default descriptive note on evidence cards. (Full lesson: `docs/PILLAR1_EXPLAINED.md`.)

**How do you know you did not tune to the test?** Splits are by patient, nothing is fitted on test rows, plans and pass marks were written down and committed before experiments ran (decisions D001 to D027 in `docs/DECISIONS.md`), and a failed target stops the work instead of being tuned.

**Is it validated in hospitals? Does it work in India?** No independent clinical validation exists. We have not claimed validation for any specific country. The numeric site we suspect is India is unverified and has too few resistant germs for any sensitivity claim.

**What can it not do?** It cannot judge variants it has never seen (it says send for lab test). About 1 in 6 resistant germs have no known variant. Sensitivity varies by lab. It needs a variant table as input.

**How did you find the weaknesses?** A written audit (Verify v3) listed defects. They were fixed one by one with regression tests. We also found and fixed a protein-structure numbering offset (PDB numbers are gene numbers plus 2) and re-ran the affected experiments openly.

**Do the 12 recorded samples prove accuracy?** No. They are an illustration. The evidence is the cross-validation on 11,868 germs and the outside cohort of 792.

**Why are some R calls wrong?** At low prevalence even a very specific test produces many false alarms. That is why PPV is shown and why R is a flag to confirm.

---

## 7. Closing line (20 seconds)

"Discern gives labs a transparent call, honest uncertainty, and a ranked list of what to test first. It was built offline, with every number traceable to a saved, reproducible result, and with its limits stated on every page. It is a research aid, and laboratory confirmation remains the final word."

---

## 8. If something goes wrong

| Problem | Do this |
|---|---|
| Page does not load | Check the server terminal, restart the command from section 0, reload |
| A number differs slightly from this script | Trust the screen, and name its source (section 5) |
| Diagram or text will not render | Use `docs/PILLAR1_EXPLAINED.md` and `docs/PROJECT_WALKTHROUGH.md` as printed backup |
| `verify.py` fails | Say so honestly, show which check failed, and show `results/INDEX.md` |

---

## 9. Demo file and manual entries (verified through the running app)

**File to upload:** `demo/jury_demo.csv`. On "Check a sample" use "Choose file" (or "Paste file contents"), leave the sequencing method on auto-detect, and click "Check file". Its contents:

```
sample_id,gene,mutation,frs
DEMO-R1,Rv0678,141_ins_c,1.0
DEMO-U1,Rv0678,c-11a,1.0
DEMO-U2,pepQ,G197R,1.0
DEMO-R2,atpE,A63P,1.0
DEMO-S1,mmpL5,I948V,1.0
```

**This is the file used in Step 7. Expected on the Review queue** (default 5% prevalence, "Uploaded batch", upload quality 100% complete, 5 of 5 rows valid):

| Rank | Sample | Call | Model score | What to say |
|---|---|---|---|---|
| 1 | DEMO-U1 | Send for lab test | 4.2% | `c-11a`: 38 of 147 carriers resistant, but CRyPTIC 1/74 versus NICD 37/73. The sources disagree, so we refuse to guess |
| 2 | DEMO-U2 | Send for lab test | 2.6% | `pepQ@G197R`: 0 of 32 carriers resistant, yet the catalogue has not graded it, so it is sent for a lab test. The unsure cases are ranked by model score |
| none | DEMO-R1 | Resistant | 91.2% | `141_ins_c`: 187 of 234 carriers resistant. A clear R, still a flag to confirm |
| none | DEMO-R2 | Resistant | 14.0% | `atpE@A63P`: only 3 carriers (3 resistant). Warning `LOW_EVIDENCE`. Shows a call can stand on thin evidence, so the warning matters. Explain that a low model score does not change the call |
| none | DEMO-S1 | Susceptible | 1.3% | `mmpL5@I948V` is a pump-gene change outside the catalogue (0 carriers in the evidence store), so there is no catalogue variant. Warning `NO_VARIANT_INVISIBLE_RESISTANCE_POSSIBLE`: an S call is not an all-clear |

Only the unsure (U) samples get a rank. Click a sample to open its result page. The batch has fewer than 30 patients, so the page says it uses the default prevalence instead of estimating one. That is the intended behaviour.

**Manual entries (Quick manual entry, then "Add variant", then "Analyze sample"; allowed genes: Rv0678, atpE, pepQ, mmpL5, mmpS5):**

| Order | Gene | Mutation | Allele fraction | Expected call | Model at 5% |
|---|---|---|---|---|---|
| 1 | Rv0678 | `141_ins_c` | 1.0 | Resistant | 91.2% |
| 2 | Rv0678 | `c-11a` | 1.0 | Send for lab test | 4.2% |
| 3 | pepQ | `G197R` | 1.0 | Send for lab test | 2.6% |
| 4 | mmpL5 | `I948V` | 1.0 | Susceptible, with the no-variant warning | 1.3% |

Type the mutation exactly as shown (`c-11a` is lower case). An invalid gene or a free-text mutation is rejected with a clear error, which is a nice 10-second proof of the input guard.
