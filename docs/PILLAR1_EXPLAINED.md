# Pillar 1: a complete lesson from zero

Research use only. Discern is a research aid for TB labs. It is not a diagnosis and it gives no treatment advice.

This is written for someone who has never heard of Pillar 1 or of this project. Read it top to bottom like a short course. Every number comes from the saved results in `results/approaches/pillar1_posterior/` and from the pre-registered plan in `docs/DECISIONS.md` (decisions D020 to D025).

---

## Lesson 0. The background you need

**TB and bedaquiline.** Tuberculosis (TB) is a bacterial disease. Bedaquiline (BDQ) is a key drug for drug-resistant TB. Some TB germs have become resistant to it.

**How a lab finds resistance.** There are two ways:

1. **Grow the germ with the drug** (a phenotype test). It is slow but it is the "truth". The germ either grows or it does not.
2. **Read the germ's DNA** (genotype). It is fast. We look for variants (small DNA changes) in a few genes: `Rv0678`, `atpE`, `pepQ`, plus the pump genes `mmpL5` and `mmpS5`.

**What Discern does.** It reads the variants and answers R (resistant), S (susceptible) or U (unsure, send for a lab test). A **catalogue** (a lookup table of variants) decides the answer. A small statistical model only adds a probability and a ranking.

**What is MIC?** MIC is the smallest drug concentration that stops the germ growing. It is a number, measured on a doubling scale: 0.06, 0.12, 0.25, 0.5, 1, 2... Each step is one "dilution". A higher MIC means a more resistant germ. A lab picks a **cutoff** and calls the germ resistant if its MIC is above it.

- Plate test (CRyPTIC data): resistant if MIC is above 0.25 mg/L.
- MGIT test (NICD data): resistant if MIC is above 1.0 mg/L.

Think of MIC as a thermometer reading and "R or S" as just "fever or no fever".

**The two data sources.** CRyPTIC is a large international set. NICD is a South African set with very many resistant germs, so it is not typical. Mixing them carelessly gives wrong answers. That fact matters a lot in Pillar 1.

---

## Lesson 1. The problems Pillar 1 set out to solve

After the first version of Discern was built, a review (called "Verify v3") listed weaknesses. Pillar 1 was the plan for the first group of them. There were four problems.

| # | Problem | Why it hurts |
|---|---|---|
| 1 | **Hidden resistance.** 137 resistant germs have no known variant. | If a germ is resistant but shows no variant, Discern would call it S. Is that a real hidden mechanism, or just the lab's MIC reading sitting right at the cutoff by chance? |
| 2 | **Rare variants.** Many variants have only a handful of germs. | Their "percent resistant" is unreliable. 2 of 3 resistant says very little. |
| 3 | **Different labs and tests.** Labs use different tests and cutoffs, and different TB lineages have different baseline MICs. | A probability learned on one set may not hold on another. |
| 4 | **Overconfident labels.** The model gives a single number. | A lab needs to know how sure we are, and a model that cannot see a mechanism must never say "safe". |

**The Pillar 1 idea in one sentence.** Use the MIC (not only R or S) as an anchor, group variants by how they damage the gene (mechanism), share strength between similar groups, report uncertainty, and never let the result say "Susceptible".

The full name is the **assay-anchored, mechanism-resolved posterior**. In plain words:

- **Assay-anchored**: tied to the actual lab test and its MIC readings.
- **Mechanism-resolved**: variants are grouped by what they do.
- **Posterior**: a probability that comes with a range of doubt.

```mermaid
flowchart LR
    A["Germ variants"] --> B["Sort into<br/>mechanism classes"]
    C["MIC readings from<br/>the lab test"] --> D["Anchor each class<br/>on the MIC scale"]
    B --> D
    D --> E["Small classes borrow<br/>from similar classes"]
    E --> F["Adjust for lab,<br/>test and lineage"]
    F --> G["Probability plus<br/>range of doubt"]
    G --> H["One of five labels"]
```

**How to read the picture (left to right).** The germ's variants are sorted into classes (top path). The MIC readings give the true strength of each class (second path). The two meet at the anchor box. Small classes then borrow information. The estimate is adjusted for the lab and test. The final answer is a probability with a range of doubt, turned into a label.

---

## Lesson 2. The building blocks, one at a time

### 2.1 Mechanism classes

Not all variants do the same thing, so Pillar 1 groups them.

| Class | Plain meaning |
|---|---|
| `Rv0678_lof` | Rv0678 gene knocked out (a stop codon or an insertion or deletion that breaks it) |
| `Rv0678_missense_dbd` | One-letter change in the DNA-binding part of Rv0678 (codons 34 to 99) |
| `Rv0678_missense_other` | One-letter change elsewhere in Rv0678 |
| `Rv0678_promoter` | Change in the switch in front of Rv0678 |
| `pepQ_lof`, `pepQ_missense` | Breaks versus one-letter changes in pepQ |
| `atpE_missense`, `atpE_other` | The same for atpE |
| modifiers | `mmpL5` loss of function and the variant `c-11a` |

A germ's **dominant class** is the class of its variant with the highest allele fraction. (Allele fraction is the share of the germ's DNA reads that carry the variant.) A germ with no variants is called **wild-type**. Code: `pillar1_data.variant_class`, `dominant_class`.

### 2.2 MIC readings as ranges (`transport.py`)

A reading such as "0.25" really means "somewhere in the step between 0.125 and 0.25". A reading such as "less than or equal to 0.06" is **censored**: it only tells us the value is below a limit. So the code stores each reading as a **range** on the log2 scale (`parse_mic`), and puts it in a band (`mic_band`):

- **clear S**: well below the cutoff
- **borderline**: within a step or two of the cutoff (plate 0.12, 0.25, 0.5; MGIT 0.5, 1, 2)
- **clear R**: well above it

To find the "typical" MIC of a group when many readings are only known as "below" or "above", the code uses a **censored fit** (`fit_censored_location`). It finds the centre that best explains all the ranges.

### 2.3 Why a heavy-tailed error model (`posterior.py`)

Real measurements sometimes land far from where they should. A bell curve underestimates those rare far values. So the maths uses a **Student-t** error, which has heavier tails. The code does the exact integral two ways, a slow exact one (`prob_above_exact`) and a fast one (`prob_above`), and the tests check that they agree. Three simpler shortcuts are kept in the code only to show they get the tail risk wrong. This tail matters because it answers: "if a group looks susceptible, what is the chance some of it is actually above the cutoff?" (`false_susceptible_risk`).

### 2.4 Shrinkage: small groups borrow strength (`posterior.py`)

Imagine a class seen in only 5 germs, 4 of them resistant. Is it really 80% resistant? Probably not. Shrinkage pulls such a noisy estimate toward the average of similar groups, and pulls hardest when there is little data.

- The model is a **logit random-effects model**. Each site's rate varies around a class average. The size of that variation is called **tau**.
- The pull is measured as an imaginary number of extra germs (a **pseudo-count**). It is **capped at 100**, so no class can be treated as fully known.
- tau is shown at three values, 0.5, 0.85 and 1.2, to show how much the answer depends on that assumption. If the data barely move the prior for tau (contraction below 0.2), it is tagged **prior-driven**, meaning "this answer rests on our assumption, not on data".

Code: `fit_logit_random_effects`, `tau_posterior`, `beta_pseudo_count`, `class_predictive`.

### 2.5 Comparing sources separately (`transport.py`, `passenger.py`)

If you simply add CRyPTIC and NICD together, NICD's huge share of resistant germs makes every variant look more resistant. The **Mantel-Haenszel ratio** (`mantel_haenszel_lr`) compares resistant and susceptible germs **inside each source** and then combines the results. A **pooled** version (`pooled_lr`) is kept to show the difference.

A **passenger candidate** is a variant that seems to ride along without causing resistance. To be flagged it needs at least 20 carriers, at least two sources with five or more carriers each, and a ratio whose 95% range lies fully below 1 (`passenger_candidates`). Thin evidence is never flagged.

### 2.6 Moving between labs: transport (`transport.py`)

A probability learned where 5% of germs are resistant is wrong where 30% are. `transport_logit` shifts the odds by the difference in prevalence between the lab and training, plus a class-specific shift (`class_shift`). `wildtype_contamination` estimates how many germs with no variant are nevertheless resistant, which tells us how much a test can miss.

### 2.7 Overlap bounds: Frechet bounds (`posterior.py`)

Suppose we know 40% of germs have an Rv0678 knock-out and 30% have a broken pump gene, but not which germs have both. The overlap could be anything from a minimum to a maximum. `frechet_bounds` gives that minimum and maximum, and `veto_state` compares them with a critical value to say whether the "pump veto" condition is certainly met, certainly not met, or unknown. (The veto is the older rule that can downgrade R to U when both are broken.)

### 2.8 The five labels (`tiers.py`)

The result is a probability with a range of doubt (an interval). Rules turn it into a label. **No label is "Susceptible"**, because a model that cannot see a mechanism must not clear a germ.

| Label | Rule | Asks for a lab test? |
|---|---|---|
| Resistant-probable | probability at least 0.90, interval floor at least 0.50, stable across tau | yes |
| Likely, confirm | probability at least 0.50, interval floor below 0.50 | yes |
| Possible, test if capacity | probability below 0.50, upper end of the interval reaches the capacity threshold | yes |
| Low concern | probability below 0.50 and even the upper end is below 0.05 | no |
| Indeterminate | everything else | yes |

```mermaid
flowchart TD
    P["Start: probability and its range of doubt"] --> Q{"Probability at least 0.90<br/>and lower end at least 0.50<br/>and stable?"}
    Q -->|"yes"| L1["Resistant-probable"]
    Q -->|"no"| R{"Probability at least 0.50?"}
    R -->|"yes, lower end under 0.50"| L2["Likely, confirm"]
    R -->|"yes, other cases"| L3["Indeterminate"]
    R -->|"no"| S{"Upper end under 0.05?"}
    S -->|"yes"| L4["Low concern"]
    S -->|"no"| T{"Upper end reaches the<br/>capacity threshold?"}
    T -->|"yes"| L5["Possible, test if capacity"]
    T -->|"no"| L3
```

**How to read it.** Start at the top. A high and confident probability is Resistant-probable. A middling one is Likely, confirm. A low one is Low concern only if even its worst case is tiny. Otherwise it is Possible if the lab has room for one more test, or Indeterminate. The **capacity threshold** (`tau_cap`) makes sure the lab is never referred more tests than it can run.

---

## Lesson 3. How we kept it honest

Pillar 1 followed the project's **pre-registration** rule: write down the plan and the pass marks first, then run, so nothing can be tuned after the fact.

```mermaid
flowchart LR
    A["D020<br/>Plan and<br/>pass marks"] --> B["D021<br/>Maths built<br/>and tested"]
    B --> C["D022<br/>Data table and<br/>weighted fit"]
    C --> D["D023<br/>Experiment<br/>runner"]
    D --> E["D024<br/>List of ideas<br/>to try"]
    E --> F["Run experiments<br/>E25 to E32"]
    F --> G["D025<br/>Outcome"]
```

**How to read it.** Each box is a numbered, dated entry in `docs/DECISIONS.md`. The plan (D020) was saved before any germ's genotype and MIC were looked at together. D021 fixed the details left open. D022 fixed choices such as which tau decides the result. D023 corrected a flaw in one test (a bootstrap that gives a bound of zero when nobody is resistant would "pass" with only three germs, so a Clopper-Pearson bound was used instead). D024 listed every candidate idea before any was fitted. Only then did the experiments run.

Two safeguards ran through everything:

- **The D013 gate.** Any change to the scoring model must beat the current model on the main cross-validation (S1 AUC above 0.91354) **and** keep the outside cohort score (KM AUC at least 0.868183).
- **Nothing changes by default.** Pillar 1 may not alter a call, a golden file or a default setting. It was checked that the golden files stayed byte-identical.

```mermaid
flowchart TD
    C["A candidate improvement"] --> G1{"Test 1: S1 AUC above 0.91354?"}
    G1 -->|"no"| X["Rejected: current model stays"]
    G1 -->|"yes"| G2{"Test 2: KM AUC at least 0.868183?"}
    G2 -->|"no"| X
    G2 -->|"yes"| OK["Adopted"]
```

**How to read it.** An idea must pass both tests, in order. Failing either one means the current model stays.

---

## Lesson 4. The experiments and what they found

Each experiment had a stated question, a pass line and a fallback, all fixed in advance.

| Exp. | Question | Pre-set rule | Result |
|---|---|---|---|
| **E25** | Are the 137 "invisible" resistant germs just noisy MIC readings near the cutoff? | Noise is supported only if at least half of the invisible germs (in both sources) fall in the borderline-resistant band | CRyPTIC: 26 had an MIC and 34.6% were borderline. NICD: 29 had an MIC and 48.3% were borderline. Both are under half, so **noise is not supported**. A missed mechanism is more likely |
| **E26** | Does the normal (wild-type) MIC differ by lineage? | Keep a lineage term if the gap is at least 0.5 dilution with an interval excluding 0 | Lineage 1 is about 0.83 dilutions lower than lineage 4, so **its term was kept**. Lineage 3 failed the rule, so **dropped** |
| **E27** | Can a class-by-site model predict how many carriers a new site will see? | At least 85% of cells inside the 90% interval. Below 80% it becomes display only. Fewer than 10 cells is inconclusive | Only 11 cells qualified and coverage was about 45%. So the engine was **demoted to descriptive display** |
| **E28** | Can pepQ missense and atpE "other" be safely demoted to low concern? | Upper 95% bound of the resistant rate among carriers at most 5%, and at least 72 held-out patients | pepQ missense: 1 resistant of 178 held-out patients, upper bound about 2.6%, so the **demotion passes**. atpE other: no held-out patients, so **inconclusive** |
| **E29** | Does the variant `c-11a` lower the MIC? | A drop of at least 1 dilution makes it a modifier | 57 carriers on their own (only c-11a) versus 188 comparators: a shift of about **-2.48 dilutions** (range -2.69 to -2.27). So **c-11a is a modifier candidate** |
| **E30** | Does comparing the sources separately (not pooled) help? | Coverage must improve | Pooled and separate ratios disagree for 2 classes. 1 variant is flagged as lowering resistance and 1 has a conflict between the two sources |
| **E31** | Would a different allele-fraction floor, or a different way of combining variants, improve the model? | Lowest log-loss, plus the D013 gate | Best log-loss: capped sum (AG1). **None passed Test 1** |
| **E32** | Would asymmetric epistasis, a Hill response, or splitting pepQ and atpE classes help? | The D013 gate | Best log-loss: Hill response K 0.10 (H10). **None passed Test 1** |

**More on E31 and E32.** Six candidates reached the KM line: F02, F05, AG1, AG2, H10 and H25. Three of them (F02, F05, AG2) differ from the control by under 0.0002, so they are ties. H10 and H25 raise the KM AUC by about 0.017, but the KM cohort has only 35 resistant germs and the main S1 AUC fell slightly. We recorded this as **a lead for a larger outside cohort**, not as a reason to change the model.

**More on E28.** The rule needs at least 72 held-out patients because that is the smallest number that can show a bound under 5% when nobody is resistant. Fewer than that cannot prove anything, so it is reported as inconclusive rather than as a pass.

---

## Lesson 5. What ended up in the product

```mermaid
flowchart TD
    R["Pillar 1 experiments<br/>E25 to E32"] --> K{"Which findings<br/>survived on held-out data?"}
    K --> A["Lineage 1 MIC shift"]
    K --> B["c-11a modifier"]
    K --> C["pepQ missense: low risk"]
    K --> D["Passenger candidates"]
    A --> F["models/transport/parameters.json"]
    B --> F
    C --> F
    D --> F
    F --> G["Pillar1Context reads it"]
    G --> H["Adds a descriptive note to an evidence card"]
    G -.-> I["Never changes a call, a probability,<br/>a warning or the queue order"]
```

**How to read it.** The findings that held up on held-out data are saved in one small file, together with the hash of the report each came from (so every claim can be traced). A small class, `Pillar1Context` (file `pillar1_context.py`), reads that file and adds a plain sentence to the evidence card of a variant. For example, it can say that `c-11a` is a modifier candidate. The dotted line says what it does **not** do.

Facts about this feature:

- The switch is `enhanced.pillar1_context` in `config.yaml`. It is **off by default**.
- Tests show that turning it on changes only the evidence cards.
- The wording avoids forbidden claims, and it never uses the notes to support a "susceptible" call.
- The class-by-site engine (E27) is display only because it failed its coverage line.

---

## Lesson 6. The honest bottom line

1. Pillar 1 **did not improve** the calls or the probabilities. The trained model, the catalogue and the saved predictions are byte-identical to before.
2. It **did** teach us useful things:
   - Hidden resistance is probably a missed mechanism, not just measurement noise (E25).
   - Lineage 1 germs have a lower baseline MIC (E26).
   - `c-11a` strongly lowers the MIC, so it behaves like a modifier (E29).
   - pepQ missense changes look low risk (E28).
   - Pooling sources can mislead (E30).
3. It added tested maths (shrinkage, heavy-tail risk, overlap bounds, labels) that later work can reuse.
4. Its limits: only 11 class-by-site cells had enough data, the outside cohort has only 35 resistant germs, and pepQ and atpE class splits were first noticed after looking at the data, which is exactly why they were tested on held-out sites.
5. Pillar 2 (for example, replaying audit sampling) was left for later.

## Quick glossary

| Word | Meaning |
|---|---|
| Variant | A small DNA change |
| Allele fraction | Share of DNA reads carrying the variant |
| MIC | Lowest drug amount that stops growth |
| Dilution | One doubling step on the MIC scale |
| Censored reading | A reading known only as "below" or "above" a limit |
| Wild-type | A germ with no relevant variant |
| Phenotype | What the lab test shows (R or S) |
| Posterior | A probability together with its range of doubt |
| Shrinkage | Pulling a noisy estimate toward a group average |
| tau | How much sites differ from each other |
| Pseudo-count | Imaginary extra germs a prior is worth |
| Held-out | Data the model never saw |
| Pre-registration | Fixing the plan and pass marks before running |
| Gate | A pass or fail rule fixed in advance |

For the whole project story and every function, see `docs/PROJECT_WALKTHROUGH.md` (section 8, phase 6, and section 10.5).
