# Pillar 1 explained in plain words

> **Research use only.** Discern is a research triage aid for TB laboratories. It is not a diagnostic test and it does not give treatment advice.

Pillar 1 is the "assay-anchored, mechanism-resolved posterior" research line (decisions D020 to D025 in `docs/DECISIONS.md`). Every number below comes from the saved results in `results/approaches/pillar1_posterior/`.

## The idea

Before Pillar 1, Discern asked one question about a variant: "How often were germs with this variant resistant?" That fails in two ways:

- **Rare variants** have too few germs to judge.
- **The lab's yes/no label can be shaky.** About 1 in 6 resistant germs carry no known variant. Is that real hidden resistance, or just noisy lab readings near the cutoff?

Pillar 1 tried to answer more carefully. It anchors on the **MIC** (how much drug the germ tolerates, a number, not just yes/no). It groups variants by **mechanism**, shares strength between similar variants, and reports **uncertainty**.

```mermaid
flowchart LR
    A[Germ's variants] --> B[Group by mechanism class<br/>e.g. Rv0678 stop, pepQ missense]
    C[MIC readings<br/>how strongly the drug fails] --> D[Anchor: where does<br/>this class sit on the MIC scale?]
    B --> D
    D --> E[Shrink small classes<br/>toward the class average]
    E --> F[Move between sites and assays<br/>transport offset]
    F --> G[Probability + 95% interval]
    G --> H[One of five labels]
```

**How to read it:** variants go into mechanism classes (top). MIC readings tell us how resistant each class really is. The two meet at the anchor step. Small classes borrow strength from the class average. The estimate is adjusted for site and assay differences. The output is a probability with an interval, then a label.

## The building blocks

| Piece | Plain meaning | File |
|---|---|---|
| MIC as an interval | A reading like `<=0.06` means "somewhere below", not an exact number | `transport.py` |
| Student-t scale mixture | Allows for heavy-tailed measurement error | `posterior.py` |
| Shrinkage | A class with 5 germs borrows from similar classes, with a capped "imaginary isolates" count | `posterior.py` |
| Mantel-Haenszel ratio | Compares CRyPTIC and NICD separately, then combines. NICD is rich in resistance and would otherwise skew things | `transport.py`, `passenger.py` |
| Transport offset | Moves a probability to another site or assay | `transport.py` |
| Fréchet bounds | If you know how many have Rv0678 loss of function and how many have pump loss of function, how many could have both? | `posterior.py` |
| Five labels | Resistant-probable, Likely (confirm), Possible (test if capacity), Low concern, Indeterminate | `tiers.py` |

None of the labels is "Susceptible". A model that cannot see a mechanism must not clear a germ.

```mermaid
flowchart TD
    P[Posterior p and 95% interval] --> Q{p ≥ 0.90 and<br/>interval floor ≥ 0.50<br/>and stable?}
    Q -- yes --> L1[Resistant-probable]
    Q -- no --> R{p ≥ 0.50?}
    R -- "interval reaches below 0.50" --> L2[Likely, confirm]
    R -- "otherwise" --> L3[Indeterminate]
    R -- "p below 0.50" --> S{Upper bound<br/>below 0.05?}
    S -- yes --> L4[Low concern]
    S -- no --> T{Upper bound reaches<br/>lab-capacity threshold?}
    T -- yes --> L5[Possible, test if capacity]
    T -- no --> L3
```

**How to read it:** start at the top with the probability and its interval. A confident, stable result becomes Resistant-probable. A middling one is "Likely, confirm". A low one is Low concern only if even the **upper** end of the interval is under 0.05. Otherwise the germ is worth testing if the lab has capacity. This is the logic of `assign_tier` in `tiers.py`. The capacity threshold (`tau_cap`) stops the lab being sent more tests than it can run.

## How it was done

Pillar 1 followed the project's pre-registration habit:

```mermaid
flowchart LR
    D20[D020: write the plan<br/>and success gates] --> D21[D021: arithmetic core + tests]
    D21 --> D22[D022: analysis table,<br/>weighted fit]
    D22 --> D23[D023: experiment runner]
    D23 --> D24[D024: candidate features]
    D24 --> RUN[Run experiments<br/>E25 to E32]
    RUN --> D25[D025: outcome]
```

**How to read it:** each step was written down and committed before the next ran, so the results could not be tuned after the fact.

## What we found

| Experiment | Finding |
|---|---|
| E25 | The idea that "invisible" resistance is just MIC noise is **not supported** |
| E26 | The wild-type MIC of lineage 1 is about 0.83 dilutions lower than lineage 4, so that term was kept. The lineage 3 term was dropped |
| E27 | Only 11 class-and-site cells had enough data, and the posterior covered about 45% of them. It was **demoted to descriptive** |
| E28 | pepQ missense: 1 resistant of 178 held-out patients, so the "low concern" demotion held. atpE "other" had no held-out patients and was inconclusive |
| E29 | `Rv0678@c-11a` alone shifts the MIC by about **-2.48 dilutions**, so it is a modifier candidate |
| E30 | Pooled and source-stratified ratios disagree for 2 classes, so stratifying matters |
| E31 and E32 | Six candidate feature sets cleared the KM gate. **None cleared the S1 gate**, so none was promoted |

```mermaid
flowchart TD
    C[Candidate improvement] --> G1{Beats S1 AUC 0.91354?}
    G1 -- no --> X[Rejected: golden model stays]
    G1 -- yes --> G2{KM AUC ≥ 0.868183?}
    G2 -- no --> X
    G2 -- yes --> OK[Promote]
```

**How to read it:** a change must pass **both** gates (D013). Every Pillar 1 candidate failed the first one (S1), so the production model did not change.

## The result

- Pillar 1 did **not** improve the calls or the probabilities. The golden model, catalogue and out-of-fold predictions are byte-identical.
- It survives as an **optional, descriptive note** on evidence cards (`pillar1_context.py`). For example, it can say that `c-11a` is a modifier candidate. The switch is `enhanced.pillar1_context` in `config.yaml`. It is **off by default**, and it never changes a call.
- Its main value is honest negative and partial results, plus tested arithmetic you can reuse. One example is that the pump veto's condition can be bounded when only totals are known.

For the whole project story and every function, see `docs/PROJECT_WALKTHROUGH.md` (section 8, phase 6, and section 10.5).
