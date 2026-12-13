# Discern — Complete Codebase Guide & Zero-to-Pro Reference

> **Research use only.** Discern is an offline research and laboratory triage-prioritization workbench for studying *Mycobacterium tuberculosis* resistance to **bedaquiline (BDQ)** from DNA variants. It is **not** a certified diagnostic device and does **not** recommend patient treatment. Every call must be interpreted alongside culture drug-susceptibility testing (DST) and national TB guidelines.

---

## Quick Navigation & Interactive Diagram Suite

Want to inspect the architecture visually alongside reading this guide? Open the standalone offline HTML suite inside `.archify/suite/` ([.archify/suite/index.html](.archify/suite/index.html)), or dive straight into the sections below:

| Who Are You Today? | Recommended Reading Order |
|---|---|
| **First-time visitor (5-minute overview)** | **Section 1** (Big Picture & Architecture) → **Section 4** (Auth & Live Request Flow) → **Section 8** (Worked Live Examples) |
| **Biologist or TB lab clinician** | **Section 2** (DNA → Bedaquiline → Epistasis → Panel Blind Spots, Beginner to Pro) → **Section 5.4–5.6** (Clinical Pipelines) |
| **ML Engineer or Data Scientist** | **Section 3** (Logits → Nested Platt → Bayes Shift → MLLS EM → Negative R&D Audits, Beginner to Pro) → **Section 9** (49-Experiment Ledger) |
| **Backend / Systems Engineer** | **Section 4** (Privacy Perimeter & Cookie ACL) → **Section 5** (All 7 Pipelines) → **Section 6** (Cross-File Function Calls) → **Section 7** (Database & Schema) → **Section 10** (Every File in Repo) |

---

## 1. The Big Picture: What Problem Does Discern Solve?

### 1.1 The 6-Week Culture Bottleneck vs. the Blind-Guessing Trap

Bedaquiline (BDQ) is a cornerstone antibiotic in modern regimens against multidrug-resistant tuberculosis (MDR-TB). To know whether a patient's TB strain resists bedaquiline, wet laboratories traditionally grow live bacteria in liquid culture (**MGIT960**) or broth microdilution plates (**UKMYC**) and measure growth against critical drug concentrations. Culture DST is the reference standard, **but *M. tuberculosis* divides only once every 18–24 hours**, so culture takes **6 to 8 weeks**.

Whole-genome or targeted DNA sequencing finishes in **hours to days**. Turning raw DNA variants into clinical triage, however, faces a dangerous asymmetry:

- **Cost of a False `Resistant` (`R`) call:** The patient may be pulled off bedaquiline unnecessarily onto longer, harsher, less effective regimens.
- **Cost of a False `Susceptible` (`S`) call:** The patient stays on a failing drug, risking disease progression and onward transmission of resistant TB.
- **Long-tail novel variants:** The main resistance locus (`Rv0678`) tolerates loss-of-function mutations almost anywhere across its 165-codon span. New rare substitutions keep appearing in clinics worldwide. An ordinary binary classifier forced to pick `R` or `S` will blindly guess on mutations it has never seen before.

Discern solves this with a strict **two-tier separation of duties** and three explicit outputs:

| Output Code | Label in UI / API | What It Means operationally | Who Decides It? |
|---|---|---|---|
| **`R`** | **Resistant** | A statistically supported catalogue resistance mutation is present (and was not downgraded by an efflux-pump epistatic veto). | **Tier A Catalogue + Epistatic Veto ONLY** |
| **`S`** | **Susceptible** | No known resistance rule fires (still carries an explicit caveat if zero core variants exist). | **Tier A Catalogue ONLY** |
| **`U`** | **Send for lab test** | Variants are novel, rare, inconclusive, or vetoed due to co-occurring `mmpL5`/`mmpS5` pump inactivation. **Discern intentionally abstains from guessing.** | **Tier A (or fail-closed error guard)**; **Tier B ranks `U` samples for priority wet-lab culture** |

### 1.2 Three Lanes in One Repo (Do Not Mix Them Up)

When browsing this repository, it helps to separate three strictly distinct lanes of code:

1. **Live Production Workbench (`src/discern/api/`, `decision.py`, `importers.py`, `panels.py`, `models/`):** Runs completely offline with zero network calls and `--no-access-log`. Loads frozen production weights and rules compiled on all `11,868` public isolates.
2. **Offline Evaluation & Verification Suite (`eval/`, `prep.py`, `splits.py`, `results/`):** Rebuilds datasets from raw gzip files, tests cross-validation splits `S1–S4`, executes experiments `E01–E24` plus external KM validation, checks all `14` acceptance tolerances (`eval/verify.py`), and auto-generates `docs/MODEL_CARD.md` and `docs/RESULTS.md` so no hand-typed number drifts.
3. **Audited & Preserved Exploratory R&D (`conformal.py`, `shrinkage.py`, `voi.py`, `structure.py`, `eval/e23_novel_pipeline.py`):** Scientifically tested and kept intentionally **out** of the live predictor after negative or non-superior pre-registered benchmark results (`E08`, `E14`, `E15`, `E21`, `E22`).

> **Subtle Configuration Truth (`config.yaml` vs Live `Predictor`):** In [config.yaml](config.yaml), `enhanced.lof_policy` is `"off"` and `mechanism_features` / `shrinkage` / `conformal` are `false` so offline acceptance verification reproduces baseline benchmarks (`E01–E13`). Meanwhile, `enhanced.epistatic_veto` is `true`: at live startup (`Predictor.__init__` in [src/discern/decision.py](src/discern/decision.py)), Discern loads `models/lr_mechanism/lof_effects.csv`, enables the high-confidence `mmpL5`/`mmpS5` epistatic veto (**downgrading `Rv0678`-only `R -> U`, never `R -> S`**), and reports the audited vetoed catalogue operating metrics from `e16_lof_ablation` (`sens = 0.7918`, `spec = 0.9872`).

### 1.3 System Architecture Diagram & Deep Explanation

```mermaid
flowchart TD
    subgraph CLIENTS["Air-Gapped Client Layer"]
        UI_USER["Clinician Browser (Localhost HTML / JS)"]
        API_USER["Lab Pipeline (JSON POST /predict or CSV POST /batch)"]
        CLI_USER["CLI User (discern replay / batch / eval / verify)"]
    end

    subgraph PERIMETER["FastAPI Privacy & Validation Perimeter (Zero Disk PHI, --no-access-log)"]
        APP["FastAPI Gateway (src/discern/api/app.py)"]
        SCHEMA["Strict Pydantic Schemas (schemas.py)"]
        IMPORTER["Multi-Assay Importer & HGVS Converter (importers.py)"]
        INDEL["Sequence Indel Canonicalizer (indel_canon.py)"]
        QC["Upload CSV Hygiene Scorer (quality.py)"]
    end

    subgraph CORE["Two-Tier Triage & Analytics Core"]
        TIERA["Tier A: piezo Binomial Catalogue + Epistatic Veto (decision.py, catalogue.py, mechanism.py)"]
        TIERB["Tier B: 120-Feature L2 LR + Nested Platt + Bayes Shift (features.py, model.py, prevalence.py)"]
        PANEL["Sequencing Panel Blind-Spot Audit (panels.py)"]
        ANALYT["Evidence Store, Patient Timelines & Recurrence Audit (evidence.py, longitudinal.py, surveillance.py, domains.py)"]
        MLLS["Unsupervised MLLS EM Prevalence Estimator (label_shift.py)"]
    end

    subgraph STORES["Immutable Read-Only Stores & Transient Memory Cache"]
        FROZEN["Frozen Model Artifacts (models/lr_model/*, models/lr_mechanism/lof_effects.csv)"]
        ARCHIVE["Evaluated Replay & Reports (results/oof_predictions.parquet, demo/held_out_samples.csv)"]
        LRU["Ephemeral In-Memory UploadedBatch LRU Cache (max 16, Owner Cookie ACL)"]
    end

    UI_USER -->|"GET / or POST /review / POST /queue"| APP
    API_USER -->|"POST /predict /batch"| SCHEMA --> APP
    CLI_USER -->|"discern batch / replay"| ARCHIVE

    APP -->|"Replay sample_id lookup"| ARCHIVE
    APP -->|"Parse CSV/TSV/TB-Profiler JSON"| IMPORTER --> INDEL --> QC
    QC --> TIERA
    QC --> TIERB

    FROZEN -->|"Read-only startup load"| TIERA
    FROZEN -->|"Read-only joblib weights"| TIERB
    FROZEN -->|"Read Wilson CI evidence cards"| ANALYT

    TIERA -->|"Owns authoritative R / S / U call"| ANALYT
    TIERA -.->|"Call drivers + pi_tr (never overrides Tier A)"| TIERB
    TIERB -->|"p_train, p_adj, queue percentile"| ANALYT
    QC --> PANEL --> ANALYT
    TIERB -->|"For batch n >= 30 patients"| MLLS --> ANALYT

    ANALYT -->|"Write owner-scoped session (no-store)"| LRU
    LRU -->|"GET /result, /queue, /patient/id"| UI_USER
```

#### How to Read This Architecture (Layer-by-Layer & Boundary-by-Boundary)

If you trace a clinical upload or research click from top to bottom in the diagram above, four strict engineering boundaries jump out:

1. **Top Layer — Three Strictly Offline Clients (`CLIENTS`):**
   - Clinicians use the server-rendered Jinja web workbench (`/`), bioinformaticians hit the headless REST API (`POST /predict` or `/batch`), and researchers run local reproducibility commands (`discern replay`, `batch`, `eval --all`, `verify`).
   - Every asset (`app.css`, `app.js`, `discern.svg`) is served locally with a file-mtime query parameter (`?v=...`) and strict CSP headers — **zero external fonts, zero CDN scripts, zero outbound telemetry**.

2. **Second Layer — Privacy & Validation Gatekeeper (`PERIMETER`):**
   - Nothing enters the biological engines until it crosses the FastAPI gatekeeper ([app.py](src/discern/api/app.py), [schemas.py](src/discern/api/schemas.py)).
   - Raw CSV uploads face a strict `16,384`-byte decoded limit (`MAX_CSV_BYTES`), PHI header blocking in `quality.py` (rejecting columns like `patient_name`, `mrn`, `dob`), HGVS syntax normalization (`p.Arg50Gln -> R50Q`), and DNA sequence canonicalization (`IndelIndex`) so equivalent homopolymer indels are recognized cleanly before triage begins.
   - If any row fails parsing or grammar validation, `UploadError` stops processing immediately and returns line/column coordinates with **zero echoed sample text** and **zero server access logging**.

3. **Third Layer — Split Decision Authority (`CORE`):**
   - Once clean, the sample splits across two independent lanes:
     - **Solid Authority (`Tier A + Epistatic Veto`):** `catalogue.py` + `mechanism.py` decide `R`, `S`, or `U`. Notice **no ML arrow ever overrides `Tier A`**.
     - **Advisory Analytics (`Tier B`, `Panel Audit`, `MLLS`, `Evidence`):** `Tier B` calculates the calibrated resistance score (`p_train`), shifts it via Bayes' law (`p_adj`), compares it to frozen thresholds to emit `MODEL_DISAGREES` if needed (dashed line), and computes `queue_rank_percentile` for unresolved `U` cases. Meanwhile, `panels.py` audits missing loci, and for multi-patient uploads (`n >= 30` distinct patients) `label_shift.py` estimates unlabeled batch resistance prevalence (`pi_hat`).

4. **Bottom Layer — Immutable Reference vs. Ephemeral Memory (`STORES`):**
   - There is **no SQL database** (`PostgreSQL`/`SQLite`) anywhere in runtime. Model weights (`bdq_lr.joblib`), rules (`catalogue_bdq.csv`), carrier counts (`evidence_store.csv`), truncation classifications (`lof_effects.csv`), and out-of-fold CV predictions (`oof_predictions.parquet`) are strictly **read-only files** loaded at startup.
   - **Two separate read paths never cross:** Bundled `demo/held_out_samples.csv` clicks read straight from `Archive` (`oof_predictions.parquet`, honest CV scores labeled `"held-out in cross-validation"`), while new uploads run through `Predictor` in memory and reside only in a bounded **`16`-entry RAM `OrderedDict`** (`UploadedBatch`) protected by an `HttpOnly` owner cookie. When slot `17` arrives — or the process exits — the oldest upload vanishes from RAM permanently.

---

## 2. Biological Foundations: From DNA Letters to Epistatic Pump Shutdown (Zero-to-Pro)

Whether you are a software engineer encountering genetics for the first time or a clinical microbiologist auditing Discern's edge cases, this section builds the complete biological stack from first principles up to the exact mechanistic rules in `src/discern/`.

### 2.1 Level 1 — The Basics: DNA, Proteins, and Why Mutations Are Spelled Like `Rv0678@141_ins_c`

Think of the *Mycobacterium tuberculosis* (**Mtb**) genome (reference strain **H37Rv**, GenBank accession `NC_000962.3`) as an instruction manual written in a 4-letter alphabet (**`A, T, G, C`**):

- **Coding Sequence (CDS):** A gene's text is read by cellular machinery three letters (**one codon**) at a time (`GTG`, `AGC`, `GTC`, ...). Each 3-letter word translates into one **amino acid** (**one protein building block**), using the genetic code lookup in [`src/discern/mechanism.py`](src/discern/mechanism.py) (`CODON`). Note a classic TB quirk implemented at line 38 of `mechanism.py`: unlike standard eukaryotes that almost always start with `ATG`, mycobacteria frequently start genes with **`GTG`** (or `TTG`), which still translates to Methionine (`M`) at codon 1 (`Rv0678` starts with `GTG` across its `498` nucleotides, yielding **`165` amino acids** plus stop codon `TGA` at position `166`).
- **Promoter:** A short stretch right *before* the start of a gene (`negative nucleotide numbers` like `-11` upstream of base `1`). Think of it as the volume knob / docking runway where transcription machinery lands to copy the gene.

Discern expects mutations in **GARC syntax** (`GENE@SUFFIX`), parsed into mathematical booleans by [`classify()` in `src/discern/grammar.py`](src/discern/grammar.py):

| Example Mutation | Plain-English Meaning | Analogy | Parsed Flags in `grammar.py` | Clinical Role |
|---|---|---|---|---|
| `Rv0678@R50Q` | Amino acid at position `50` swaps from Arginine (`R`) to Glutamine (`Q`). | Replacing one metal bolt in a hinge with plastic. | `is_mis=True, pos=50` | Evaluated in Tier A & Tier B (`rv_missense` + `rv_mis_dbd` since `34 <= 50 <= 99`). |
| `Rv0678@141_ins_c` | Insert letter `c` after DNA base `141`. | Deleting a space in `"THE CAT ATE"` shifts every word downstream into gibberish (**frameshift**). | `is_indel=True` | Destroys downstream protein; strong resistance signal (`rv_indel`). |
| `Rv0678@193_del_g` | Delete `g` starting at base `193`. | Same downstream frame scrambling (**frameshift**). | `is_indel=True` | Evaluated, with extra homopolymer caution flags. |
| `Rv0678@135_minorindel` | Subclonal low-frequency indel discovered in `MINOR_MUTATION`. | A small pocket of mutant bacteria inside the lesion. | `is_indel=True` | Included if `FRS >= 0.10`. |
| `Rv0678@Q131!` | Mutation turns codon `131` (`Q`) directly into a **STOP** signal (`!`). | Putting a period in the middle of a sentence. | `is_stop=True` | Truncates the protein early (`rv_stop`). |
| `Rv0678@c-11a` | Letter `c` changes to `a` `11` bases upstream of gene start. | Tweaking the gene's on/off volume switch. | `is_prom=True` | Most common unresolved variant (`102` U carriers, `8.8% R` in `E12`). |
| `Rv0678@S68S` | Letter changes at DNA level, but codon `68` still spells Serine (`S`). | Changing `"color"` to `"colour"` — exact same meaning. | **`IS_SYN=True`** (`suffix[0] == suffix[-1]`) | **Ignored cleanly** by rules, ML, and timelines (silent change). |
| `Rv0678@S68Z` | Sequencing depth too poor / ambiguous base call (`Z` suffix). | Ink smudge on page 68; unreadable letter. | **`IS_NULL=True`** (`suffix[-1] == "Z"`) | Excluded from calling; emits **`NULL_CALL`** warning. |

### 2.2 Level 2 — Drug Mechanism: How Bedaquiline Kills TB (and How TB Fights Back Across 5 Genes)

To understand why all five genes inside `GENES = {"Rv0678", "atpE", "pepQ", "mmpL5", "mmpS5"}` ([src/discern/domains.py](src/discern/domains.py)) work together as a biological circuit, visualize a bacterial cell under antibiotic assault:

1. **`atpE` (`Rv1305`, `81` amino acids) — The Antibiotic Target:** Every living cell needs energy (`ATP`). `atpE` encodes the membrane rotor subunit `c` of **ATP synthase** (transmembrane helices `5–25` and `57–77`, proton-binding site `E61`). **Bedaquiline directly binds `atpE`**, jamming the energy turbine and starving the bacterium. Mutating the binding pocket (`atpE@A63P`, `E61D`, `I66M`) blocks bedaquiline from latching on → **high-level target-site resistance (`R`)** that *cannot* be undone by efflux pump loss.
2. **`mmpL5` (`Rv0676c`, `964` aa) & `mmpS5` (`Rv0677c`, `142` aa) — The Efflux Bilge Pump:** `mmpL5` is a massive RND transmembrane transporter (helices + porter loop `394–614`), stabilized by accessory anchor `mmpS5`. Think of `mmpS5-mmpL5` as a **bilge pump** continuously pumping bedaquiline *out* of the bacterial cytoplasm if switched on.
3. **`Rv0678` (`mmpR5`, `165` amino acids) — The Padlock Repressor:** Normally, two copies of `Rv0678` snap together into a homodimer (**Dimerization domain `100–160`**) and clamp onto the operator DNA upstream of `mmpS5-mmpL5` using their **Winged-Helix DNA-Binding Domain (`DBD`, `34–99`)** and major-groove **α4 recognition helix (`62–68`, `NSIRRRTA`)**. That padlock keeps the bilge pump turned **OFF**. Break `Rv0678` (loss-of-function frameshift, early stop, or DBD deformation) → padlock falls off → pump overexpresses → BDQ gets pumped out (**efflux resistance `R`**, often conferring low-to-moderate MIC elevation and **clofazimine (CFZ) cross-resistance**!).
4. **`pepQ` (`Rv2535c`, `372` aa) — The Peptidase Modifier:** Cytoplasmic proline peptidase (`Creatinase N-term 6–134`, `Peptidase M24 142–344`). Certain `pepQ` mutations cause modest cross-resistance alongside efflux regulation and remain an unlinked core gene (not vetoed by `mmpL5`).

### 2.3 The Epistatic "Broken Padlock + Broken Pump" Circuit Diagram

```mermaid
flowchart LR
    subgraph NORMAL["Scenario 1: Wild-Type Strain"]
        N1["Rv0678 Repressor Intact"] -->|"Clamps operator DNA"| N2["mmpS5-mmpL5 Pump OFF"]
        N2 --> N3["BDQ stays inside -> Binds atpE -> Bacteria Die"]
        N3 --> N4(["Call: Susceptible S"])
    end

    subgraph EFFLUX["Scenario 2: Broken Padlock Alone"]
        E1["Rv0678 LoF Mutation"] -->|"Padlock falls off"| E2["mmpS5-mmpL5 Pump Overexpressed"]
        E2 -->|"Pumps BDQ out of cell"| E3["Bacteria Survive Moderate BDQ"]
        E3 --> E4(["Call: Resistant R + CFZ Cross-Res Reflex"])
    end

    subgraph TARGET["Scenario 3: Target-Site Mutation"]
        T1["atpE Binding-Site Mutation"] -->|"Alters E61/A63/I66 pocket"| T2["BDQ Cannot Bind ATP Synthase"]
        T2 --> T3["Efflux-Independent Bypass"]
        T3 --> T4(["Call: Resistant R - Never Vetoed"])
    end

    subgraph EPISTASIS["Scenario 4: Epistatic Pump Veto"]
        V1["Rv0678 High-Conf LoF"] --> V3{"Clonal Linkage & No atpE Check"}
        V2["mmpL5 or mmpS5 Truncating LoF"] --> V3
        V3 -->|"FRS pump >= FRS Rv0678 - 0.20 AND zero atpE"| V4["Pump Pipe Snapped -> BDQ Trapped -> Re-sensitized"]
        V4 --> V5(["Live Veto Downgrades R -> U Send for Lab Test"])
        V3 -->|"Unlinked minor subclone OR atpE present"| E4
    end
```

#### How to Read This Biological Circuit (Step-by-Step Across All 4 Scenarios)

To understand why Discern models **5 genes together instead of checking 1 mutation at a time**, follow the fate of a single bedaquiline (BDQ) molecule entering the TB bacillus across all four branches above:

1. **Scenario 1 — Wild-Type Strain (Everything Works Normally → `Susceptible S`):**
   - An intact `Rv0678` homodimer acts like a mechanical **padlock** clamped onto the operator DNA upstream of the `mmpS5-mmpL5` operon. Because transcription is blocked, very few efflux pumps sit in the cell membrane (`Pump OFF`). When bedaquiline enters the bacterium, it stays trapped inside, binds the proton-rotor `c`-ring encoded by **`atpE`**, shuts down cellular ATP energy production, and kills the germ (`Call: S`).

2. **Scenario 2 — Broken Padlock Alone (`Rv0678` Loss-of-Function → `Resistant R`):**
   - Now introduce a frameshift (`141_ins_c`), early stop (`Q131!`), or DNA-binding domain mutation in `Rv0678`. The repressor loses its grip on DNA (**padlock snaps open**). Immediately, the bacterium floods its outer membrane with `mmpS5-mmpL5` bilge pumps. Even though bedaquiline still enters the cell, those over-expressed pumps spit it back out faster than it can saturate `atpE`. Because `mmpL5` exports **both** BDQ and clofazimine (CFZ), `decision.py` automatically appends a clinical reflex note flagging likely CFZ cross-resistance and recommends liquid MGIT960 MIC confirmation (`Call: R`).

3. **Scenario 3 — Target-Site Mutation (`atpE` Pocket Mutated → `Resistant R`, Immune to Veto):**
   - Look at the third lane: instead of pumping the drug out, mutations right inside `atpE`'s binding cleft (`E61D`, `A63P`, `I66M`) physically deform the lock so bedaquiline cannot bind ATP synthase at all. Even if the cell's efflux pumps were completely missing or destroyed, BDQ still cannot bind its target! That is why Discern encodes an **unbreakable bypass rule**: whenever *any* retained `atpE` mutation is present, the `mmpL5`/`mmpS5` epistatic veto is **completely disabled** (`Call: R`).

4. **Scenario 4 — The Epistatic "Broken Padlock + Broken Pump" Trap (`Rv0678` LoF + `mmpL5`/`mmpS5` LoF → Downgraded `R -> U`):**
   - What happens if evolution breaks the `Rv0678` padlock **AND** breaks the `mmpL5` or `mmpS5` bilge pump pipe in the *same* cell? Unlocking a broken pump accomplishes nothing — BDQ remains trapped inside, leaving the bacterium phenotypically **hypersusceptible**.
   - Look at the diamond decision node (`Clonal Linkage & No atpE Check`): Discern only triggers the veto when **three strict biological checks hold simultaneously**: (i) the `Rv0678` mutation is one of `119` pre-audited `high_conf` truncations (excluding noisy single-nt homopolymer indels), (ii) zero `atpE` variants coexist, and (iii) the `mmpL5`/`mmpS5` LoF frequency (`FRS`) is within `0.20` of `Rv0678`'s `FRS` (`FRS_pump >= FRS_Rv0678 - 0.20`) so we don't mistakenly confuse an unrelated minor `10%` pump subclone with a `95%` dominant resistant clone.
   - **Critical Clinical Safety Guard:** Even when all three checks pass, Discern conservatively downgrades **`R -> U` (`Send for lab test`) rather than `R -> S`**, because standard unphased short reads cannot 100% guarantee *cis* linkage on the same DNA molecule vs two mixed subpopulations in sputum!

### 2.4 Level 3 — Pro Clinical Genetics: Five Subtle Phenomena Coded Directly into Discern

1. **Subclonal Heteroresistance (`FRS >= 0.10` vs `0.75`):**
   Inside a patient's lung cavity, resistant mutant clones often start small (`10%–50%` of bacterial DNA reads). Traditional variant callers filtered out calls below **`FRS = 0.75`** (Variant Allele Frequency `75%`). Discern's `E02` and `E05` experiments proved why lowering the threshold to **`FRS >= 0.10`** is decisive:
   - WHO v2 catalogue sensitivity among firm calls jumps from **`0.561`** (`FRS >= 0.75`) to **`0.801`** (`FRS >= 0.10`).
   - Feature ablation `E05` AUC jumps from **`0.799`** (`FRS >= 0.75`) to **`0.909`** (`FRS >= 0.10`).
   - When Discern detects any non-synonymous core variant between `0.10 <= FRS < 0.75`, it emits **`HETERORESISTANCE_SUBCLONAL`** (warning that a fast 14-day plate test may look borderline before outgrowing in slow MGIT960); if *all* contributing variants are `< 0.90`, it emits **`MINOR_ALLELE_ONLY`**.

2. **Conservative Clonal-Linkage Epistasis (`mechanism.py:veto_flags`, `decision.py:126-137`):**
   In mixed infections, suppose a sputum sample has `Rv0678@141_ins_c` at `95%` frequency (`FRS = 0.95`) and an unrelated subclone carrying `mmpL5` LoF at `10%` frequency (`FRS = 0.10`). Notice `10%` of cells having broken pumps cannot re-sensitize the dominant `95%` resistant clone! Therefore `veto_flags()` enforces the clonal-linkage criterion (WHO Catalogue 3rd Ed. 2026 / Snobre et al. 2024):
   $$\text{FRS}(\text{mmpL5 or mmpS5 LoF}) \ge \text{FRS}(\text{Rv0678 high-conf LoF}) - 0.20$$
   And Discern implements two crucial safety locks:
   - Only pre-audited **`high_conf`** truncating `Rv0678` variants in `models/lr_mechanism/lof_effects.csv` (excluding error-prone single-nucleotide homopolymer indels) can be vetoed;
   - Any co-occurring `atpE` variant immediately disables the veto (`~flags.atpE_present`), and **`apply_veto()` downgrades `R -> U` ("Send for lab test"), NEVER `R -> S`**, so a patient is never cleared as Susceptible without wet-lab confirmation (`e16_lof_ablation`: `41` S1 flips — `39` true susceptibles rescued, `2` true resistants protected from `S` miss — raising catalogue firm specificity from `0.9835` to `0.9872`).

3. **Truncating Domain Rules & Snobre Function-Preservation (`mechanism.py:classify_truncating`):**
   Using the real `498`-nt `Rv0678` coding sequence (`NC_000962.3:778990-779487`), `classify_truncating()` simulates the mutated DNA sequence (`apply_indel()`), scans for the first premature stop codon (`first_stop_aa`), and classifies it into **`DBD`** (`<= 99`), **`mid`** (`100–160`), **`late`** (`> 160`), or **`full_del`** (`length <= -400`).
   - Late stops (`> aa 160`) preserve the entire DNA-binding and dimerization helices (`late_preserved = True`), triggering Discern's reflex note referencing Snobre et al. (2024) and Schön et al. (2025) MIC shift caution.
   - Across `647` frameshift carriers in `e16_lof_descriptive`, Discern independently replicated Snobre's observation: **`25.04%` (`162 / 647`)** of frameshift carriers tested phenotypically susceptible (`24.8%` reported in literature).

4. **The Homopolymer Indel Alignment Trap (`indel_canon.py:IndelIndex`):**
   `Rv0678` contains dense poly-G and poly-C homopolymer stretches (e.g., `GGGGGG` at coding nucleotides `193–198`, `CCCCCC` around `139–144`). Inserting one `G` anywhere inside six `G`s produces the **exact same physical DNA sequence**, yet CRyPTIC/GARC calls the left side (`192_ins_g`) while HGVS/TB-Profiler calls the right side (`c.198dupG`). Without DNA-sequence canonicalization, `c.198dupG` looks like a `NOVEL_VARIANT`! `IndelIndex` pre-edits `RV0678_CDS` for every training variant, indexes by mutated DNA sequence, and maps any equivalent HGVS/GARC spelling right back to the exact known training name (`sequence_match`). Furthermore, `_is_homopolymer()` flags single-nucleotide indels inside `>= 3`-nt runs so Nanopore assays (`ampore_tb`, `icmr_nirt_minion`) emit **`HOMOPOLYMER_ARTIFACT_RISK`**.

5. **The `15.8%` Invisible Resistance Ceiling & Sequencing Panel Ceilings (`panels.py`, `E24`):**
   Out of `866` resistant isolates in `results/approaches/panel_audit/e24_panel_coverage/results.json`, **`729` (`84.18%`)** carry at least one mutation in `{Rv0678, atpE, pepQ, mmpL5, mmpS5}` while **`137` (`15.82%`)** are resistant with **zero mutations in all five genes** (mechanisms such as `glpK`, efflux-independent metabolic tolerance, or unsequenced loci). That is why clearing a wild-type isolate always triggers `NO_VARIANT_INVISIBLE_RESISTANCE_POSSIBLE`, and why single-gene panels (`deeplex_myc_tb`, `icmr_nirt_minion`) cap at **`74.48%`** overall sensitivity (`88.48%` of known-locus R) and emit **`EPISTATIC_VETO_BLIND`** + **`UNSEQUENCED_CORE_LOCI`**.

---

## 3. Machine Learning & Clinical Biostatistics (Zero-to-Pro)

Every statistical algorithm in `src/discern/` exists to prevent a specific real-world medical ML failure.

### 3.1 Level 1 — How Tier B Actually Computes a Score (No Black Box)

Tier B is an **L2-regularized Logistic Regression** model (`C = 0.3, penalty = "l2", max_iter = 4000`, **zero** class weighting) built over **`120` sparse continuous features** bounded in `[0, 1]` (`features.py`, `metadata.json`):

- **`111` Vocabulary Variant Columns (`F0`):** One column per exact `GENE@MUTATION` in `{Rv0678, atpE, pepQ}` appearing in `>= 3` training isolates (`vocab_min_count = 3`), taking max `FRSf` (`0.0` if absent). *Why `>= 3`?* So one-off sequencing noise doesn't get memorized.
- **`+7` Biological Class Aggregates (`F1`):** `rv_missense`, `rv_mis_dbd` (missense inside `34..99`), `rv_indel`, `rv_stop`, `rv_prom`, `atpE_any`, `pepQ_any`. *Why?* Even if a brand-new `Rv0678` frameshift wasn't among the `111` exact columns, `rv_indel` automatically gives it structural risk credit (`E05`: AUC jumps from **`0.7910`** in `F0` to **`0.9045`** in `F1`!).
- **`+2` Epistatic Efflux Aggregates (`F2` → `120` Total):** `mmpL5_LoF` (max `FRSf` over `mmpL5` indel or stop) and the multiplicative interaction **`rv_x_L5LoF = rv_any * mmpL5_LoF`** (`F2` AUC hits **`0.9085`**, AUPRC **`0.6836`**). That product term lets the linear equation assign a negative interaction weight when *both* repressor and pump are broken!

Mathematically, the base logistic model computes a weighted sum (`z_raw = w0 + sum(wi * xi)`) and squashes it through the sigmoid `1 / (1 + exp(-z_raw))` into `score_raw`. Regularization (`C = 0.3`, inverse penalty strength) gently pulls rare-variant weights toward zero so rare mutations don't produce overconfident `0.999` spikes.

### 3.2 How the Tier B Scoring, Calibration & Prevalence Engine Works (`flowchart LR`)

```mermaid
flowchart LR
    RAW["Variant Table + FRS >= 0.10"] --> DESIGN["features.design: 120-Col F2 Vector X (111 vocab + 7 domain + 2 epistatic)"]
    DESIGN --> LR["L2 LogisticRegression C=0.3 (No class_weight) -> score_raw"]
    LR --> LOGIT["Clip to 1e-6..1-1e-6 -> z = ln(p / (1-p))"]
    LOGIT --> PLATT["Nested GroupKFold Platt Scaler (C=1e6) -> p_train (at pi_tr = 7.30%)"]
    PLATT --> DISAGREE{"p_train vs Tier A Thresholds (lo=0.0549, hi=0.7273)"}
    DISAGREE -->|"Cat=S & p>=hi OR Cat=R & p<=lo"| WARN["Emit MODEL_DISAGREES Flag"]
    PLATT --> RANK["Empirical Percentile vs 661 OOF U Scores -> queue_rank_percentile"]
    PLATT --> SHIFT["Bayes Odds Shift: odds' = odds(p_train) / odds(pi_tr) * odds(pi_clinic)"]
    SHIFT --> PADJ["Prevalence-Adjusted Risk p_adj (at 5% placeholder, user slider, or MLLS pi_hat)"]
    MLLS["Batch >= 30 Patients: Saerens EM MLLS (label_shift.py) + 200 Bootstrap CIs"] -.->|"Supplies unlabeled pi_hat"| SHIFT
```

#### Reading the Tier B Mathematical Pipeline Left-to-Right (8 Simple Steps)

Follow an isolate moving through Tier B from left to right in the flowchart above:

1. **Step 1 — Feature Vector Construction (`features.design`):** Any non-synonymous, non-null variant with allele fraction `FRS >= 0.10` enters the `120`-column `F2` vector (`111` binary/continuous slots for recurring exact `CORE` variants seen `>= 3` times in training + `7` `Rv0678`/`atpE`/`pepQ` structural class maximums + `2` pump-epistasis terms: `mmpL5_LoF` and `rv_x_L5LoF`). Even a brand-new unseen variant activates the appropriate class column (`rv_stop`, `rv_indel`, `rv_mis_dbd`, etc.) so information is never lost.
2. **Step 2 — Unweighted Regularized Log-Odds (`LogisticRegression C=0.3`):** The linear model multiplies each active feature by its learned coefficient, sums them, and applies the sigmoid to produce `score_raw`. Regularization (`C = 0.3`) shrinks rare-mutation weights slightly toward zero so sparse evidence never creates reckless `0.9999` spikes, and deliberately omitting `class_weight` prevents synthetic inflation (`E11`).
3. **Step 3 — Numerical Safety Clipping + Inverse Sigmoid (`model.score`):** `score_raw` is clipped cleanly to `[1e-6, 1 - 1e-6]` and mapped back to raw log-odds `z = ln(p / (1 - p))` via `logit()`, preventing `log(0)` crashes before calibration.
4. **Step 4 — Nested `GroupKFold` Platt Calibration (`Platt C=1e6`):** A 1-D calibration slope and intercept — learned strictly on **inner patient-grouped out-of-fold predictions** during training — rescales `z` into **`p_train`**, a true calibrated probability anchored at the combined training resistance prevalence (`pi_tr = 7.30%`).
5. **Step 5A — Top Output Branch (`MODEL_DISAGREES` Sanity Check):** `p_train` is compared directly against the two frozen training-prevalence cutoffs (`lo = 0.0549` for `>= 98.5%` NPV; `hi = 0.7273` for `>= 80%` PPV). Note this check intentionally uses **`p_train` rather than `p_adj`** so a clinic's prevalence slider cannot arbitrarily manufacture disagreement alerts when Tier A (`S`) disagrees sharply with Tier B (`p_train >= 0.7273`) or vice versa (`R` while `p_train <= 0.0549`).
6. **Step 5B — Middle Output Branch (`queue_rank_percentile`):** `p_train` is compared against the frozen distribution of all `661` S1 cross-validated unresolved (`U`) isolates (`oof_predictions.parquet`), returning an intuitive percentile (`0–100%`) showing how risky this unresolved isolate looks relative to every ambiguous case in the global archive.
7. **Step 5C — Bottom Output Branch (`Bayes Odds-Ratio Prevalence Shift`):** Because `7.30%` is merely an artifact of combining low-prevalence CRyPTIC (`0.78%`) and high-prevalence NICD (`67.3%`), Discern rescales `p_train`'s odds using the prior odds ratio odds(pi_clinic) / odds(pi_tr) to report **`p_adj`**, tailored to a lab's actual clinic prevalence.
8. **Optional Dashed Input (`MLLS` EM Loop):** When a lab uploads a multi-sample batch containing **`>= 30` unique patients**, Saerens Expectation-Maximization (`label_shift.py`) iteratively estimates that clinic's unlabeled local prevalence `pi_hat` (with 200 bootstrap CIs) solely from the calibrated score distribution — helping labs that don't know their true resistance prevalence pick an evidence-based setting.

### 3.3 Level 2 & 3 — Pro Statistical Engineering (Step-by-Step Math)

#### A. Why Accuracy Lies & Why Resampling (`class_weight="balanced"`) Hurts (`E11`)
In our `11,868`-isolate training cohort, only **`866` (`7.30%`)** are resistant. A trivial model predicting "Everyone is Susceptible" achieves **`92.7%` accuracy** while killing patients! That is why Discern evaluates **AUPRC** (Area Under the Precision-Recall Curve = **`0.6836`**), sensitivity at strict specificity operating points (`sens@spec=0.95/0.97/0.98/0.985` = **`0.830 / 0.782 / 0.652 / 0.604`**), and ternary coverage.

Furthermore, naive tutorials often advise `class_weight="balanced"` (1:1 oversampling). Experiment `E11` tested 1:1 balancing directly and proved **it degrades AUPRC (`0.6836 -> 0.6587`) and breaks probability calibration**, because synthetic 50/50 weights tell the sigmoid the clinic has 50% drug resistance instead of 7.3%! Discern trains strictly unweighted and repairs prevalence shifts explicitly via Bayes' rule.

#### B. Anti-Leakage Cross-Validation (`splits.py`: `S1`, `S2`, `S3`, `S4`)
Suppose Patient `P42` gave sputum samples in January and March carrying the same `Rv0678@R50Q` mutation. A random row split can put January in Train and March in Test — letting the model cheat on patient memory (`g7_adlard` showed naive shuffled CV inflated firm sensitivity from `0.7924` to `0.7955`). Discern uses **four leak-proof splits**:
- **`S1`:** `GroupKFold(5)` grouped by patient `SUBJID` (`vocab_from`, LR weights, Platt calibration, and `lo`/`hi` cutoffs ALL fit inside training IDs only).
- **`S2`:** Leave-One-Site-Out (`SITEID` — tests geographic transfer; avoids misleading pooled LOSO AUC across 23 separate calibrations).
- **`S3`:** Cross-Source (`CRyPTIC 0.78% R` ↔ `NICD 67.3% R`).
- **`S4`:** Variant-Set grouping (`"|".join(sorted(MUT))`) for `E08`, ensuring test isolates share zero identical mutation combinations with training folds.

#### C. Nested `GroupKFold` Platt Scaling (`model.py:fit_nested`)
Fitting a calibrator directly on in-sample training predictions overfits because `final.predict_proba(X_train)` is already slightly optimistic. So `fit_nested()` divides training samples again into `min(5, n_groups)` inner patient-grouped folds, collects **out-of-fold raw scores** (`oof`), converts them to log-odds `z = logit(oof)`, and fits an unregularized 1-D logistic curve (`LogisticRegression(C=1e6)`) mapping `z -> y`. Test isolates run through `final` → `platt` → **`p_train`** (valid at `pi_tr = 0.072969`).

#### D. Odds-Ratio Prevalence Shift Correction (`prevalence.py:adjust`)
CRyPTIC (`0.78%` R) and NICD (`67.3%` R) span an **86-fold jump in prior resistance prevalence**. Under Bayes' theorem, when phenotype feature likelihoods $P(X \mid Y)$ stay comparable while prior prevalence shifts from $\pi_{\text{tr}}$ to $\pi_{\text{clinic}}$, the true post-test odds multiply exactly by the prior odds ratio:

$$\text{odds}(p) = \frac{p}{1 - p}, \qquad \text{odds}_{\text{adj}} = \frac{\text{odds}(p_{\text{train}})}{\text{odds}(\pi_{\text{tr}})} \times \text{odds}(\pi_{\text{clinic}}), \qquad p_{\text{adj}} = \frac{\text{odds}_{\text{adj}}}{1 + \text{odds}_{\text{adj}}}$$

**Exact Worked Arithmetic (`Rv0678@141_ins_c`, `frs=0.92`, clinic `pi = 0.05`):**
1. Training baseline odds: $\text{odds}(0.072969) = 0.072969 / 0.927031 = 0.078713$.
2. Target clinic odds (`5%`): $\text{odds}(0.05) = 0.05 / 0.95 = 0.052632$. (Ratio = `0.66865`).
3. Live model output at training prevalence: `score_raw = 0.840964` → Platt gives **`p_train = 0.900611`** ($\text{odds} = 9.06148$).
4. Shift odds: $9.06148 \times 0.66865 = 6.05897$.
5. Back to probability: **`p_adj = 6.05897 / 7.05897 = 0.858336` (`85.8%`)**.

On `E10`, this single analytical adjustment cuts 10-bin Expected Calibration Error (**ECE**) from **`0.2882 -> 0.0128`** (`NICD -> CRyPTIC`) and **`0.5684 -> 0.1012`** (`CRyPTIC -> NICD`), and cuts Brier Score from `0.1020 -> 0.0169` and `0.5009 -> 0.1238` respectively!

#### E. Threshold Selection (`model.py:thresholds`) & Bayes PPV/NPV (`prevalence.py:archived_predictive_values`)
From nested out-of-fold probabilities `poof` (evaluated across rounded unique candidates `np.unique(np.round(poof, 4))`), Discern picks three operational thresholds frozen in [models/lr_model/metadata.json](models/lr_model/metadata.json):
- **`t_bin = 0.0230`:** Maximizes Youden's $J = \text{sens} + \text{spec} - 1$ for binary benchmarking.
- **`lo = 0.0549`:** Largest cutoff with `>= 20` isolates below it whose $\text{NPV} \ge 0.985$ (`98.5%`).
- **`hi = 0.7273`:** Smallest cutoff with `>= 20` isolates above it whose $\text{PPV} \ge 0.80$ (`80.0%`).

Even with **`spec_firm = 0.9872`** (`E16` audited catalogue), look at Bayes' law (`E13` / `archived_predictive_values()`): at a low clinic prevalence of **`2%`**, roughly half of `R` calls can still be false positives (`PPV ~ 50.2%`) purely because resistant cases are 49x rarer than susceptible ones! That is why UI sliders let labs enter their local prevalence cleanly.

#### F. Unsupervised Batch Prevalence via Saerens EM MLLS (`label_shift.py`)
What if a clinic uploads `30+` unique patients on `/queue` without knowing its local BDQ resistance rate `pi`? After deduplicating serial visits down to each patient's **earliest chronological isolate** (`deduplicate_patient_probabilities()`), `estimate_prevalence_mlls()` initializes $\hat{\pi} = \pi_{\text{tr}}$ and runs iterative **Saerens Expectation-Maximization** (`MAX_ITER = 200`, `TOL = 1e-7`, `MIN_BATCH_N = 30`):
- **E-step:** Compute posterior weights $q_i = \frac{w_1 p_i}{w_1 p_i + w_0 (1 - p_i)}$ where $w_1 = \hat{\pi}/\pi_{\text{tr}}$ and $w_0 = (1 - \hat{\pi}) / (1 - \pi_{\text{tr}})$.
- **M-step:** Set new $\hat{\pi} = \text{clip}(\frac{1}{N}\sum q_i, 10^{-4}, 0.99)$ (`PI_MIN = 1e-4`, `PI_MAX = 0.99`).
- Compute uncertainty with **`n_bootstrap = 200`** patient-resampling replicates (`rng(42)`). If fewer than `30` distinct patients exist in an upload, MLLS cleanly returns `"insufficient_n"` rather than guessing a noisy local prevalence.

#### G. Wilson CIs & Why Four Promising Ideas Did *Not* Ship
- **Wilson Score Interval (`evidence.py`, `shrinkage.py`):** Normal `p +/- 1.96*sqrt(p(1-p)/n)` gives nonsense `[0, 0]` intervals on `3/3` resistant carriers; Wilson's asymmetric closed-form interval handles small carrier counts honestly.
- **Why Bentkus Conformal Risk Control (`conformal.py`, `E14`) was rejected:** Target `S`-zone error was `<= 0.015`, yet empirical baseline hit `0.0146`, LTT conformal best hit `0.0155` (`r` bound exceeded limit), and `CRyPTIC -> NICD` S-error hit `0.671`.
- **Why Empirical-Bayes Shrinkage (`shrinkage.py`, `E14`) & VOI Entropy (`voi.py`, `E15`) stayed descriptive:** Shrinkage flipped grades on `48 / 1042` variants descriptively; Beta-entropy VOI tied simple carrier count (`info_gain = count` across `K = 1, 2, 5, 10, 20, 50`).
- **Why 3D PDB Biophysics (`structure.py`, `E08` / `E22`), E23 & RF/HGB (`E21`) stayed out:** Biophysics boosted the `n=312` novel-missense subset (`0.593 -> 0.688`), yet dropped full-cohort `11,868`-isolate S1 AUC (`0.90578` vs `0.90854` baseline). Similarly, `E23`'s standalone `log2(MIC)` + rare `mmpL5` + `L2/L4` prototype raised S1 AUC slightly (`0.91531` vs `0.90854`) and KM AUC (`0.89355` vs `0.86818`), while tuned Random Forest (`0.9103` S1, `0.8675` KM) and Tuned HGB (`0.9058` S1, `0.8892` KM) failed pre-registered rule **D013** (`> +0.005` S1 gain AND `>=` KM non-inferiority). All remain cleanly documented offline rather than cluttering runtime triage.

---

## 4. Auth, Privacy Perimeter & Request Lifecycle

Although Discern is a single-node local workbench without multi-user login passwords, it enforces strict **session ownership isolation**, **fail-closed validation**, and **zero payload persistence**.

```mermaid
sequenceDiagram
    autonumber
    participant Client as "Lab Browser or API Caller"
    participant Gate as "FastAPI Gate (CSP, no-store, 16KiB cap)"
    participant Importer as "importers.py + indel_canon.py + quality.py"
    participant Engine as "Predictor (Tier A + Veto + Tier B)"
    participant Store as "Archive (OOF) OR UploadedBatch LRU (<=16)"

    Client->>Gate: "POST /review or POST /queue (CSV/TSV/JSON + optional discern_upload cookie)"
    Gate->>Gate: "Check content-type & <= 3*16 KiB raw form ceiling"
    Gate->>Importer: "detect_and_parse_upload(raw, assay_override)"
    alt "Malformed bytes, >16 KiB, invalid FRS or invalid mutation"
        Importer-->>Gate: "Raise UploadError (line + col, ZERO raw input echo)"
        Gate-->>Client: "413 or 422 JSON / error.html (Cache-Control: no-store)"
    else "Matches bundled demo/held_out_samples.csv IDs"
        Gate->>Store: "Archive.replay / queue (read frozen oof_predictions.parquet)"
        Store-->>Gate: "Zero-leakage CV records (label: held-out in cross-validation)"
        Gate-->>Client: "200 /result?sample_id=... or 303 Redirect"
    else "Live clinical upload"
        Importer-->>Gate: "Normalized samples + CSV quality report + inferred assay"
        Gate->>Engine: "score_upload -> Predictor.predict() per isolate"
        Engine->>Engine: "Tier A piezo -> high-conf mmpL5/S5 R->U veto -> Tier B 120-feat LR + Platt + Bayes shift"
        Engine-->>Gate: "Ranked rows + timelines + MLLS pi_hat + recurrence alerts"
        Gate->>Store: "Allocate UploadedBatch in OrderedDict (evict oldest if len > 16) + 24-byte token"
        Gate-->>Client: "303 See Other -> /result?batch=<id> + Set-Cookie: discern_upload (HttpOnly, SameSite=Strict)"
        Client->>Gate: "GET /result?batch=<id> or GET /patient/{id}?batch=<id> (with discern_upload cookie)"
        Gate->>Store: "uploaded_batch(): require batch.owner == cookie owner"
        alt "Cookie missing or owner mismatch"
            Store-->>Client: "404 Batch not found (anti-enumeration; does not confirm existence)"
        else "Owner verified"
            Store-->>Client: "200 HTML with inline SVG tracks & Cache-Control: no-store"
        end
    end
```

#### Step-by-Step Sequence Trace (Steps 1–13 Explained Simply)

Read the sequence diagram vertically from `Step 1` at the top to `Step 13` at the bottom — each `alt` block is a strict mutually exclusive fork in how Discern protects patient privacy and prevents training-data leakage:

1. **Ingress Shield (`Steps 1–3`):** Whether the user submits a paste box or file upload on `/review` or `/queue`, `form_csv()` verifies `Content-Type == application/x-www-form-urlencoded`, streams at most `3 * 16 KiB + 3 * 255 + 64` bytes (allowing worst-case percent-encoding of a `16,384`-byte CSV without ever buffering huge uploads into RAM), checks UTF-8 encoding strictly, validates filename hygiene (`<= 255` bytes, no `/`, `\`, or NUL), and delegates to `detect_and_parse_upload()`.
2. **Fork 1 — Fail-Closed Input Rejection (`Steps 4–5`):** If headers look like Protected Health Information (`patient_name`, `mrn`, `dob`, etc.), columns fail schema checks, or an allele fraction falls outside `[0, 1]`, `UploadError` aborts immediately. Crucially, error messages report only sanitized hints (`line` + `column`) — **never echoing back raw cell strings** so accidental PHI cannot bounce into browser history or HTTP logs, and `Cache-Control: no-store` forbids browser disk caching.
3. **Fork 2 — Held-Out Archive Replay Route (`Steps 6–8`):** If every `sample_id` in an uploaded standard CSV matches the bundled replay roster (`demo/held_out_samples.csv`), Discern **bypasses the live `Predictor` completely** and reads frozen cross-validated records from `Archive` (`oof_predictions.parquet`). Why? Because the production model was trained on all `11,868` samples; scoring a bundled sample with the production model would display optimistic in-sample fit rather than honest out-of-fold generalization!
4. **Fork 3 — Ephemeral Live Scoring & Owner Cookie Isolation (`Steps 9–13`):**
   - For real lab uploads (`Step 9`), FastAPI offloads CPU-bound scoring onto Starlette's threadpool (`run_in_threadpool(score_upload, ...)`), executing Tier A (`piezo` + high-conf `mmpL5` veto) and Tier B (`120`-feat LR + Platt + Bayes shift), plus batch timeline/MLLS/recurrence analysis.
   - `Steps 10–11` allocate a fresh `18`-byte random URL-safe `batch_id` (`token_urlsafe(18)`) paired with an `HttpOnly`, `SameSite=Strict` owner cookie (`discern_upload` = existing `owner` or fresh `token_urlsafe(24)`). If `app.state.uploads` exceeds **`16` batches**, `.popitem(last=False)` immediately evicts the oldest batch from RAM.
   - When the browser follows the `303 See Other` redirect to `/result?batch=<id>` (`Step 12`), `uploaded_batch()` checks `batch.owner == request.cookies["discern_upload"]` (`Step 13`). Any mismatch — or missing cookie from a different browser/tab — receives a generic **`404 Batch not found`** (anti-enumeration: an attacker cannot even tell whether that random batch ID existed!).

### Privacy & Security Invariants Enforced in `src/discern/api/app.py`
1. **Strict Security Headers on Every Response (`app.py:87-95`):** Every HTTP response carries `X-Research-Use: Research use only...`, `X-Content-Type-Options: nosniff`, and `Content-Security-Policy: default-src 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self'` (blocking inline script injection, third-party CDNs, and iframe clickjacking). Furthermore, any `POST` response or `batch` / `/result` / `/patient/` / `/api/patient/` route enforces **`Cache-Control: no-store`**.
2. **Owner-Scoped In-Memory LRU (`UploadedBatch`, `app.py:60-71, 329-350, 486-495`):** Zero SQL database, zero temporary CSV files written to disk, max **`16`** batches in RAM cleared cleanly during shutdown (`api.state.uploads.clear()`).
3. **Strict API Input Validation (`schemas.py`) & Zero Payload Logging (`Makefile`, `serve.ps1`):** `POST /predict` enforces `ConfigDict(extra="forbid", hide_input_in_errors=True)` on `PredictRequest` and `Variant` (`gene` in `{Rv0678, atpE, pepQ, mmpL5, mmpS5}`, `mutation` validated by `valid_mutation`, `sample_id` regex `^[A-Za-z0-9_-]{1,40}$`, `0.001 <= prevalence <= 0.5`). Uvicorn runs with **`--no-access-log`**, and `FastAPI(..., docs_url=None, redoc_url=None, openapi_url=None)` disables schema introspection routes.

---

## 5. Every Pipeline in the Codebase (Complete Diagram Suite)

Every workflow in `Discern` — offline data curation, production building, benchmark verification, multi-assay parsing, live decision + veto, longitudinal/contamination surveillance, and exploratory R&D — is mapped below.

### 5.1 Pipeline 1 — Offline Data Curation & Leak-Free Splits (`prep.py`, `make_manifest.py`, `splits.py`, `e01_prep.py`)

```mermaid
flowchart TD
    RAW["tb-bdq-cat tarball: GENOMES, DST CRyPTIC, DST NICD, MUTATIONS_BDQ, WHOv2, Wildcards, Rv0678_WT.pdb"] --> MANIFEST["eval/make_manifest.py -> data/raw/MANIFEST.json (SHA-256 + byte sizes)"]
    RAW --> CRYP["Filter CRyPTIC QUALITY == HIGH (10,704 isolates, 83 R)"]
    RAW --> NICD["Keep All NICD MGIT960 (1,164 isolates, 783 R)"]
    CRYP --> DEDUP["Stack & sort_values: prefer PHENOTYPE==R, non-null METHOD_MIC; drop_duplicates UNIQUEID"]
    NICD --> DEDUP
    DEDUP --> JOIN["Inner join GENOMES on UNIQUEID -> add SITEID & SUBJID (11,868 isolates, 11,611 SUBJID)"]
    JOIN --> MUT["Restrict MUTATIONS_BDQ -> build MUT = GENE@MUTATION, FRSf (minor vs 1.0), classify IS_SYN/IS_NULL/pos"]
    MUT --> PARQ["Write data/processed/samples.parquet (11,868) & mutations.parquet (25,554 rows)"]
    PARQ --> E01["eval/e01_prep.py -> Assert exact E01 counts (11,868 / 866 / 11,611 / 25,554)"]
    PARQ --> SPLITS["src/discern/splits.py -> S1 SUBJID 5-fold, S2 23-Site LOSO, S3 Cross-Source, S4 Variant-Set Key"]
```

#### How Pipeline 1 Works (Step-by-Step)
1. **Cryptographic Provenance (`make_manifest.py`):** Before touching phenotypes, Discern walks `tb-bdq-cat-main/{data,catalogues,wildcards}`, records every file's byte size and SHA-256 hash into `MANIFEST.json`, and locks `40a4ac90...` into every downstream evaluation JSON and model metadata file. Anyone can immediately prove which exact raw data built a model.
2. **Asymmetric Quality Filtering (`prep.py:load_samples`):** Why does `CRyPTIC` keep **only `QUALITY == "HIGH"`** (`10,704` isolates, `83 R`) while `NICD` keeps all `1,164` rows (`783 R`)? Because CRyPTIC plate MICs contain `MEDIUM`/`LOW` uncertain dilution reads that blur the resistance boundary (`E18` confirmed adding `MEDIUM` rows drops S1 AUC from `0.9085` down to `0.8381`), whereas NICD uses a single standardized liquid `MGIT960` protocol.
3. **Deterministic Isolate Deduplication:** Some `UNIQUEID`s appear multiple times in raw tables. Discern sorts rows cleanly (`PHENOTYPE == "R"` first, non-null `METHOD_MIC` next) and runs `.drop_duplicates(subset=["UNIQUEID"], keep="first")` — explicitly avoiding `groupby().apply()` whose semantics changed across pandas versions.
4. **Patient-Linked Join & Minor-Allele Expansion (`load_mutations`):** Inner-joining `GENOMES` maps `11,868` unique isolates to `11,611` unique patient IDs (`SUBJID`). In `MUTATIONS_BDQ`, whenever `IS_MINOR_ALLELE` is true (`1,115` rows, median `FRSf = 0.375`), `prep.py` pulls the variant suffix from `MINOR_MUTATION` instead of `MUTATION`, keeps its sub-clonal frequency `FRS`, and assigns `IS_SYN`, `IS_NULL`, `is_stop`, `is_indel`, `is_prom`, `is_mis`, and codon `pos`.
5. **Exact Zero-Tolerance Checkpoints (`E01`) & Fold Freezing (`splits.py`):** Every count (`11,868`, `866`, `11,611`, `25,554`, `1,115`, `11` null rows across `4` samples) is asserted with **zero tolerance** (`tol = 0`), then frozen into `s1_folds.npy` (`GroupKFold(5)` by `SUBJID`), `S2` (23-site LOSO), `S3` (cross-source), and `S4` (variant-set clusters) so no benchmark across `E03–E23` ever uses inconsistent splits.

### 5.2 Pipeline 2 — Production Model Build Pipeline (`eval/build_production.py` + `eval/e16_mechanism.py`)

```mermaid
flowchart LR
    PARQ["samples.parquet + mutations.parquet (ALL 11,868 Isolates)"] --> CAT["catalogue.build_catalogue (catomatic Binomial two-tail, frs=0.1, bg=0.1) + wildcards"]
    CAT --> CATCSV["models/lr_model/catalogue_bdq.csv (330 rules) + catalogue_version.json"]

    PARQ --> FEAT["features.sample_tables + vocab_from(all, min=3) -> F2 120 cols (111 vocab + 9 agg)"]
    FEAT --> FIT["model.fit_nested: 5-fold inner SUBJID OOF -> Platt LR(C=1e6) + Final LR(C=0.3)"]
    FIT --> TH["model.thresholds(poof, y) -> t_bin=0.0230, lo=0.0549, hi=0.7273"]
    TH --> JOB["models/lr_model/bdq_lr.joblib + metadata.json"]

    PARQ --> EV["Per-MUT Wilson 95% CI + Split CRyPTIC/NICD Counts -> evidence_store.csv (698 rows)"]
    PARQ --> LOF["eval/e16_mechanism.py -> mechanism.variant_effects (RV0678_CDS) -> models/lr_mechanism/lof_effects.csv (142 rows)"]

    E03["data/processed/e03_oof_calls.parquet"] --> OOF["results/oof_predictions.parquet (11,868 rows) + demo/held_out_samples.csv + example_batch.csv"]
    E04["data/processed/e04_oof.parquet"] --> OOF
```

#### How Pipeline 2 Works (4 Parallel Artifact Tracks)
1. **Track A — Statistical Tier A Catalogue (`catalogue_bdq.csv`):** Using all `11,868` isolates (excluding synonymous mutations, null `Z` calls, `FRS < 0.10`, and `mmpL5`/`mmpS5` pump genes), `catomatic.BinaryBuilder` runs a two-sided exact Binomial test against a `10%` background rate (`strict_unlock=True`) and compiles **`330` `piezo`-compatible rules** using `wildcards/bdq_wildcards_no_mmpL5.json` alongside provenance file `catalogue_version.json`.
2. **Track B — Calibrated Tier B Logistic Engine (`bdq_lr.joblib` + `metadata.json`):** `vocab_from()` collects every non-synonymous `CORE` variant carried by `>= 3` isolates (`111` exact variants) and binds the `9` domain/epistasis aggregates (`120` total `F2` columns). `fit_nested()` runs inner 5-fold patient-grouped cross-validation to train Platt scaling (`C = 1e6`) strictly on out-of-fold raw logits before fitting the final unweighted `LogisticRegression(C = 0.3)` on all `11,868` samples, and extracts `t_bin = 0.0230`, `lo = 0.0549`, and `hi = 0.7273`.
3. **Track C — Empirical Evidence & Epistasis Lookups (`evidence_store.csv` + `lof_effects.csv`):** For all **`698`** observed variants across `{Rv0678, atpE, pepQ, mmpL5, mmpS5}`, `build_production.py` precomputes raw carrier counts, Wilson 95% confidence intervals, and CRyPTIC-vs-NICD splits. Separately, `eval/e16_mechanism.py` translates all **`142`** `Rv0678` truncating variants on the `498`-nt reference `RV0678_CDS`, flags `119` non-homopolymer `high_conf` LoF targets, and freezes `models/lr_mechanism/lof_effects.csv`.
4. **Track D — Zero-Leakage Replay Archive (`results/oof_predictions.parquet`):** Crucially, `oof_predictions.parquet` does **not** come from the full-cohort model in Track B! It stitches together genuine held-out outer folds from `e03_oof_calls.parquet` and `e04_oof.parquet` so anyone testing the `demo/held_out_samples.csv` dropdown inspects true unseen cross-validation calls.

### 5.3 Pipeline 3 — Evaluation Harness, Ship Gates & Auto-Documentation (`eval/run_all.py`, `verify.py`, `generate_docs.py`)

```mermaid
flowchart TD
    RUN["eval/run_all.py (E01 -> E13 ordered subprocesses)"] --> RES["results_io.write_result -> results/{models,approaches}/**/results.json + CSVs + REPORT.md"]
    EXT["Extended Audits: e05b, e14..e22, panel_audit (E24), ext_km_validate, g8_context"] --> RES
    RES --> IDX["results_io.render_index -> results/index.json & results/INDEX.md (49 Entries, 14/49 pass=true)"]
    IDX --> VER["eval/verify.py (make verify) -> Check numeric diffs vs expected + tolerance -> 14/14 PASS"]
    IDX --> DOCS["eval/generate_docs.py (make docs) -> Generate docs/MODEL_CARD.md & docs/RESULTS.md directly from JSON"]
    S1["Ship Criterion D011 (e19_ship_decision.py)"] -->|"Veto raises S1 spec 0.9835->0.9872 & neutral/non-inferior on KM"| SHIP["epistatic_veto: true in live Predictor"]
    S2["Ship Criterion D013 (e21_tuned_comparison.py)"] -->|"No candidate clears >+0.005 S1 AUC + preserve KM >=0.8682"| KEEP["Keep Golden L2 LR (no RF/HGB replacement)"]
```

#### How Pipeline 3 Works (Closed-Loop Reproducibility & Governance)
1. **Ordered Baseline Execution & Extended Audits (`run_all.py` + standalone scripts):** `eval/run_all.py` runs `E01` through `E13` in deterministic order (`prep` -> `WHO` -> `Tier A CV` -> `Tier B CV` -> `ablations` -> `cross-source` -> `LOSO` -> `structure` -> `hybrid` -> `prevalence shift` -> `imbalance` -> `priority` -> `PPV/NPV`). Specialized audits (`E05b`, `E14–E22`, `panel_audit`, `ext_km_validate`, `g8_context`) write into the exact same folder layout under `results/{models,approaches}/`.
2. **Centralized Artifact Registry (`results_io.py`):** Every experiment writes a machine-readable `results.json`, table CSVs, and `REPORT.md`, then automatically rebuilds `results/index.json` (`49` registered tests across all approaches) and `results/INDEX.md` stamped with package versions, git commit, and raw `data_manifest_sha256`.
3. **Zero-Drift Tolerance Gate & Documentation (`verify.py` + `generate_docs.py`):** Per Rule 1 of `AGENTS.md`, humans never copy numbers manually into docs. `make verify` runs `eval/verify.py`, recalculating every `abs(observed - expected) <= tolerance` inequality (`14/14` pre-registered gates must pass; any discrepancy halts and writes `results/ACCEPTANCE_FAILURES.md`). `make docs` regenerates [docs/MODEL_CARD.md](docs/MODEL_CARD.md) and [docs/RESULTS.md](docs/RESULTS.md) verbatim from JSON.
4. **Binary Ship Rules (`D011` & `D013`):** The bottom two blocks turn numbers into strict ship/no-ship governance decisions: **`D011` (`e19_ship_decision.py`)** approved enabling `epistatic_veto: true` because it lifted S1 catalogue specificity (`0.9835 -> 0.9872`) with zero harm on external KM (`0` flips), whereas **`D013` (`e21_tuned_comparison.py`)** rejected swapping in `RF_tuned` or `HGB_tuned` because neither beat L2 LR by `> +0.005` S1 AUC *and* maintained KM non-inferiority simultaneously.

### 5.4 Pipeline 4 — Input Parsing, Vendor Import & Indel Canonicalization (`importers.py`, `indel_canon.py`, `quality.py`)

```mermaid
flowchart LR
    UP["Raw Upload Bytes (<= 16 KiB CSV / TSV / JSON)"] --> DEC{"importers.detect_and_parse_upload"}
    DEC -->|"JSON w/ dr_variants or other_variants"| TBP["Parse TB-Profiler JSON (protein/DNA + VCF freq / total_depth)"]
    DEC -->|"Deeplex headers (Gene, Mutation/AA, %)"| DPX["Parse Deeplex CSV (scale % /100 cleanly even when <1.0%)"]
    DEC -->|"AmPORE headers / wf-tb-amr TSV"| AMP["Parse AmPORE TSV/CSV (infer filename sample_id if missing)"]
    DEC -->|"Standard 4-col or 6-col Discern CSV"| STD["Read sample_id, gene, mutation, frs (+ patient_id, collection_date)"]

    TBP --> HGVS["importers.hgvs_to_garc: p.Arg50Gln -> R50Q, p.Gln131* -> Q131!, c.-11C>A -> c-11a"]
    DPX --> HGVS
    AMP --> HGVS
    STD --> INDEL

    HGVS --> INDEL["indel_canon.hgvs_indel_to_garc + IndelIndex.to_training_name on 498-nt RV0678_CDS"]
    INDEL --> VAL["grammar.valid_mutation & classify -> IS_SYN / IS_NULL / is_mis / is_indel / is_stop / is_prom / pos"]
    VAL --> HYG["quality.check_csv_quality -> Independent Upload Hygiene Metrics & Diagnostics"]
```

#### How Pipeline 4 Works (Translating Four Sequencing Formats Safely)
1. **Format Auto-Detection (`importers.detect_and_parse_upload`):** When a lab drops a file into `/` or `/queue`, Discern inspects bytes without trusting file extensions alone:
   - **JSON payloads** containing `"dr_variants"` or `"other_variants"` trigger the **TB-Profiler parser**, extracting nucleotide/protein annotations and computing `FRS` from `freq` or alternate/total read depth.
   - **CSV tables** with commercial headers (`Gene`, `Mutation`/`AA change`, `%`) route to the **Deeplex Myc-TB parser**. Notice `_fraction(..., table=True)` handles a notoriously tricky real-world quirk: `0.95` stays `0.95` (`95%`), while `45` divides by `100 -> 0.45`, and explicit `"%"` divides cleanly!
   - **TSV/CSV files** from Oxford Nanopore (`wf-tb-amr` / `AmPORE-TB`) strip headers cleanly and infer a valid `sample_id` from the sanitized filename if a column is omitted.
   - **Discern native CSVs** accept either 4 required columns (`sample_id,gene,mutation,frs`) or 6 longitudinal columns (`+ patient_id, collection_date`).
2. **Syntax Translation + DNA-Level Indel Reconciliation (`hgvs_to_garc` + `IndelIndex`):** First `hgvs_to_garc()` converts HGVS notation (`p.Arg50Gln -> R50Q`, `p.Glu13* -> Q13!`, `c.-11C>A -> c-11a`, `c.192dupG -> 192_ins_g`). Next, [`IndelIndex`](src/discern/indel_canon.py) edits the real `498`-nt `RV0678_CDS` sequence for every incoming indel and checks its SHA/sequence map against all pre-mutated sequences of training indels — so inserting `G` at either end of the `192–198` poly-G run maps to the exact same canonical GARC name instead of falsely firing `NOVEL_VARIANT`!
3. **Grammar Parsing & Independent Hygiene Score (`grammar.py` + `quality.py`):** `classify()` attaches `IS_SYN`, `IS_NULL`, domain flags, and amino-acid positions, while `check_csv_quality()` inspects raw bytes separately to catch PHI column headers (`patient_name`, `mrn`, `dob`), duplicate rows, invalid `FRS`, or unparseable dates without silently altering clinical predictions.

### 5.5 Pipeline 5 — Decision Call & Epistatic Veto State Machine (`stateDiagram-v2`, `decision.py` + `mechanism.py`)

```mermaid
stateDiagram-v2
    [*] --> ValidateInput: "Variants + FRS >= 0.10"
    ValidateInput --> FailClosedU: "piezo exception raised (CATALOGUE_EVALUATION_FAILED)"
    ValidateInput --> PerVariantEval: "Loop CORE non-syn, non-null muts"

    PerVariantEval --> RawS: "All CORE variants S or empty"
    PerVariantEval --> RawU: "No R, at least one U / unknown variant"
    PerVariantEval --> RawR: "At least one CORE variant is R"

    RawS --> FinalS: "Check NO_VARIANT_INVISIBLE_RESISTANCE_POSSIBLE & MODEL_DISAGREES"
    RawU --> FinalU: "Tier B ranks inside OOF U percentiles"

    RawR --> VetoCheck: "Does Rv0678 high-conf LoF trigger R?"
    VetoCheck --> FinalR: "atpE present OR no linked mmpL5/mmpS5 LoF"
    VetoCheck --> DowngradeCheck: "zero atpE AND mmpL5/S5 LoF FRS >= Rv0678 - 0.20"
    DowngradeCheck --> VetoedU: "Only Rv0678 drove R -> apply_veto sets R->U (EPISTATIC_PUMP_INACTIVATION)"
    DowngradeCheck --> FinalR: "Another R variant in atpE or pepQ preserves R"

    FinalS --> [*]
    FinalR --> [*]
    FinalU --> [*]
    VetoedU --> [*]
    FailClosedU --> [*]
```

#### How to Read Every State Transition & Terminal State (`stateDiagram-v2`)

Trace this state machine chronologically during every call to `Predictor.predict()`:

1. **Input Filter Gate (`ValidateInput`):** Mutations in the 5 allowed genes are normalized, classified for synonymous/null flags, and filtered at `FRS >= 0.10`. Note that *non-`CORE`* genes (`mmpL5`, `mmpS5`) bypass Tier A catalogue scoring (held aside solely for epistatic veto checking) while `CORE` mutations (`Rv0678`, `atpE`, `pepQ`) enter `PerVariantEval`.
2. **Fail-Closed Exception Path (`FailClosedU`):** If `piezo.ResistanceCatalogue.predict()` ever raises an unexpected exception or returns an unfamiliar symbol, Discern refuses to guess `S` or `R` — it sets `catalogue_failed = True`, skips vetoing, locks final **`call = "U"`**, and emits `CATALOGUE_EVALUATION_FAILED`.
3. **Initial Tier A Classification (`RawS`, `RawU`, `RawR`):** `_aggregate()` resolves individual variant calls via strict lattice dominance (`R > U > S`): zero `CORE` variants or all `S` yields `RawS`; any `U` without `R` yields `RawU`; one or more `R` variants yield `RawR`.
4. **The Epistatic Veto Branch Inside `RawR`:** Only when entering `RawR` does `decision.py` ask whether any **`R`-called `Rv0678` variant** is inside `self.veto_high_conf` (`119` verified non-homopolymer truncations). If **`veto_flags()` confirms all criteria** (`zero atpE variants present` + `mmpL5/mmpS5 LoF present` + `FRS_pump >= FRS_Rv0678 - 0.20`), `apply_veto()` rewrites those specific `Rv0678` calls from `R` to `U` (`role = "vetoed_R_to_U"`).
   - **Crucial Safeguard (`DowngradeCheck -> FinalR` vs `VetoedU`):** If the patient *also* carries a resistant mutation in `pepQ` (`or atpE` prevented entering here), `_aggregate()` sees that remaining `R` call and keeps the sample in **`FinalR`**! Only when `Rv0678` alone drove `R` does the isolate land in **`VetoedU`** (`Send for lab test`, `EPISTATIC_PUMP_INACTIVATION`).
5. **Post-Resolution Advisory Checks (`FinalS`, `FinalU`, `FinalR`):** Finally, Tier B supplies continuous probability & queue percentile for ranking **`FinalU`**, and `_warnings()` appends `NO_VARIANT_INVISIBLE_RESISTANCE_POSSIBLE` if ending in **`FinalS`** with zero retained variants, or `MODEL_DISAGREES` if Tier A (`S`/`R`) conflicts sharply with calibrated `p_train`.

### 5.6 Pipeline 6 — Batch Queue, MLLS Shift, Longitudinal Timelines & Recurrence Surveillance (`app.py`, `longitudinal.py`, `surveillance.py`, `label_shift.py`)

```mermaid
flowchart LR
    BATCH["Scored Batch Records (from /queue or /review)"] --> PATDEDUP["Deduplicate by patient_id (fallback sample_id) -> Earliest Chronological Visit"]
    PATDEDUP --> MLLS["estimate_prevalence_mlls(n>=30): Saerens EM (<=200 iter) + 200 Bootstraps -> pi_hat + 95% CI"]
    PATDEDUP --> SURV["surveillance.batch_recurrence_audit: Flag >=2 Distinct Patients w/ Same Mut"]
    SURV -->|"Homopolymer hotspot OR >=50 global carriers"| LABWARN["QC_CONTAMINATION_OR_ARTIFACT_RISK"]
    SURV -->|"Rare variant (<20 global carriers) in >=2 patients"| WGSWARN["RARE_VARIANT_WGS_ESCALATION (Suggest <=12-SNP WGS)"]
    SURV -->|"20..49 global non-homopolymer carriers"| NOTICEWARN["RECURRENT_VARIANT_NOTICE"]

    BATCH -->|"Has >=2 visits w/ patient_id & collection_date"| TL["longitudinal.analyze_patient_timelines -> Sort visits, max FRS per (visit, mut)"]
    TL --> TRAJ["Emit DE_NOVO_VARIANT_EMERGENCE / RISING_SUBCLONE_TRAJECTORY / POLYCLONAL_RV0678_COMPETITION / CLONAL_REPLACEMENT"]
    TRAJ --> MULLER["/patient/{patient_id}: Inline SVG Muller Clonal-Ribbon Chart + Time Scrubber"]
```

#### How Pipeline 6 Works (Three Population-Level Intelligence Streams)

Once `score_upload()` scores every isolate individually, Discern runs three higher-level cohort engines over the batch in RAM:

1. **Stream A — Unsupervised Clinic Prevalence (`label_shift.py`):** Because serial visits from the same patient share genetics, `deduplicate_patient_probabilities()` picks strictly the **earliest chronological visit** per `patient_id` (falling back to `sample_id` if no patient column exists). If **`n >= 30` unique patients** (`MIN_BATCH_N = 30`) remain, `_mlls_em()` runs Saerens Expectation-Maximization (capped at `200` iterations, clipped to `[1e-4, 0.99]`) over calibrated `p_train` scores plus `200` bootstrap resamples (`seed=42`) to return an unlabeled local prevalence estimate `pi_hat` and 95% CI, plus dynamically traced PPV/NPV curves (`app.py:469-479`). Fewer than 30 patients gracefully returns `"insufficient_n"`.
2. **Stream B — Contamination vs. Outbreak Surveillance (`surveillance.py`):** Grouping cleanly by unique `patient_id` (`entity_id`), `batch_recurrence_audit()` flags any non-synonymous variant at `FRS >= 0.10` appearing in **`>= 2` distinct patients** across the upload and separates biological epidemiology from wet-lab artifacts:
   - If the mutation sits in a known poly-G/C homopolymer (`138–144` or `192–198`) **or** is very common globally (`n_global_carriers >= 50`), it raises **`QC_CONTAMINATION_OR_ARTIFACT_RISK`** (suspect sequencing error or lab cross-contamination before diagnosing an outbreak).
   - If the variant is globally **rare (`n_global_carriers < 20`)** across `>= 2` patients, it raises **`RARE_VARIANT_WGS_ESCALATION`**, reminding teams that 5-gene amplicon panels cannot prove transmission alone and recommending whole-genome `<= 12`-SNP clustering.
   - Intermediate common non-homopolymer variants (`20–49` carriers) emit **`RECURRENT_VARIANT_NOTICE`**.
3. **Stream C — Longitudinal Clonal Trajectories (`longitudinal.py`):** When a batch provides `patient_id` and `collection_date` (`Day 0 / Day 28` integers or ISO dates, ensuring consistent unit style per patient), `analyze_patient_timelines()` aligns serial visits into a wild-type + variant frequency matrix (`wt_series` floored at `0.0`) and checks four clinically meaningful events:
   - **`DE_NOVO_VARIANT_EMERGENCE`**: Variant absent at Visit 0 (`0.0`) crosses `FRS >= 0.10` later.
   - **`RISING_SUBCLONE_TRAJECTORY`**: Allele frequency climbs `>= +0.15` or crosses the `0.75` fixation line between consecutive visits.
   - **`POLYCLONAL_RV0678_COMPETITION`**: Two or more distinct `Rv0678` mutations coexist at `FRS >= 0.10` within the same patient (classic bedaquiline evolutionary exploration).
   - **`CLONAL_REPLACEMENT`**: One `Rv0678` subclone drops `>= 0.15` while a fitter rival rises `>= 0.15` at the same visit — rendered visually as a stacked Muller-style clonal ribbon SVG on `/patient/{patient_id}`!

### 5.7 Pipeline 7 — Audited Exploratory & Preserved Offline R&D Pipelines (`eval/e08`, `e14`, `e15`, `e22`, `e23`)

```mermaid
flowchart TD
    PDB["data/raw/Rv0678_WT.pdb (Chains A/B Protein + C/D DNA)"] --> STR["structure.py: parse_pdb -> min_dna_dist, min_dimer_dist, burial, Grantham, alpha4, breaker"]
    STR -->|"eval/e08_novel_variant.py (n=312 S4 novel missense)"| E08["AUC: base 0.5451 -> +struct 0.5932 -> +biophys 0.6876"]
    STR -->|"eval/e22_biophysics_full_cohort.py (all 11,868 S1)"| E22["Full-cohort S1 AUC 0.90578 < baseline 0.90854 -> Kept Out of Prod"]

    OOF["Nested OOF Scores"] --> CONF["conformal.py (Bentkus LTT, e14): S-error misses <=0.015 (best 0.0155, CS 0.671) -> Rejected"]
    MUT["Carrier Counts"] --> SHRK["shrinkage.py (Beta-Binomial MoM, e14): Flips 48 / 1042 variants at 0.5 -> Descriptive Only"]
    USET["661 U Samples"] --> VOI["voi.py (Beta Entropy EIG, e15): Ties simple carrier count -> Offline Only"]

    V34["CRyPTIC v3.4 GENOMES Lineage + MIC (e23_novel_pipeline.py)"] --> E23["Standalone R&D Prototype: Filtered rare mmpL5 + L2/L4 + log2(MIC) Ridge -> S1 0.91531 / KM AUC 0.89355 (Not In App)"]
```

#### How Pipeline 7 Works (Why Promising R&D Branches Stayed Safely Offline)

What separates trustworthy biomedical engineering from benchmark hacking is publishing — rather than deleting — ideas that worked cleanly in theory or narrow subsets yet failed strict cohort-wide gates:

1. **Structural & Biophysical PDB Modeling (`structure.py`, `E08`, `E22`):** `parse_pdb()` reads 3D atom coordinates from `Rv0678_WT.pdb` (chains A/B protein residues `15–163`, chains C/D DNA) to compute DNA minimum distance (`<= 5Å` binding pocket), `10Å` Cα burial depth, dimer interface proximity, Grantham amino-acid distance, net charge delta, `alpha4` recognition helix (`62–68`) hits, and Pro/Gly helix breakers. While those features boosted the `n=312` novel-missense cluster subset (`0.5932 -> 0.6876` in `E08`), testing them across all **`11,868`** patients in `E22` *reduced* S1 AUC (`0.90578` vs `0.90854` baseline, AUPRC `0.68166` vs `0.68364`) — proving noisy signal dilution when rare variants coexist with clear frameshifts.
2. **Finite-Sample Conformal Certificates (`conformal.py`, `E14`):** Tested Learn-Then-Test / inverted Bentkus bounds (`alpha = 0.015`, `beta = 0.20`, `delta = 0.05`). The `R`-zone satisfied its loose `0.20` bound (`0.1963`), but the safety-critical `S`-zone failed (`0.0155 > 0.015`), collapsing firm `S` calls to `0` (`U` exploded `630 -> 11,617`) and suffering severe cross-source violations (`0.671` on `CRyPTIC -> NICD`), proving distribution shift across TB clinics requires Bayes odds adjustment rather than static thresholds.
3. **Beta-Binomial Shrinkage & VOI Queue (`shrinkage.py`, `voi.py`, `E14`, `E15`):** `shrinkage.py` shrinks raw carrier proportions across `1,042` alleles toward `9` mechanism-class Beta priors (flipping `48` variants across `0.50` descriptively without altering production Tier A). `voi.py` computes expected Shannon entropy reduction for revealing `U` variants, yet tied raw carrier counts across `K = 1, 2, 5, 10, 20, 50` in `E15`, so Discern kept the simpler carrier-priority queue on `/priority`.
4. **Integrated `mmpL5` + Lineage + `log2(MIC)` Prototype (`eval/e23_novel_pipeline.py`):** Combines lineage-filtered rare `mmpL5` variants (dropping `5` benign family polymorphisms per fold), Beijing/Euro-American lineage indicators (`L2`/`L4`), and a Ridge model trained on continuous `log2(MIC)` dilutions (`S1` combined AUC `0.91531`, external KM AUC `0.89355` vs `0.86818` golden). Because KM lacks documented WHO critical concentrations and MIC assays vary widely, `E23` remains a reproducible R&D benchmark script cleanly separated from live triage.

---

## 6. Cross-File Function Call Maps

Want to trace **which Python function calls which across files** when reading or debugging code? Follow these two maps.

### 6.1 Startup & Offline Production Build Function Call Map

```mermaid
flowchart LR
    subgraph RUNTIME_BOOT["Runtime Startup: FastAPI lifespan (src/discern/api/app.py:73-80)"]
        LIFE["app.py:lifespan"] --> PRED["decision.py:Predictor.__init__"]
        LIFE --> ARCH["research.py:Archive.__init__"]
        LIFE --> REP["research.py:Reports.__init__"]
        PRED --> EV["evidence.py:EvidenceStore.__init__"]
        PRED --> RJO["joblib.load + piezo.ResistanceCatalogue + read_parquet(oof_predictions)"]
    end

    subgraph BUILD_BOOT["Offline Build: eval/build_production.py"]
        BP["build_production.py:main module"] --> BC["catalogue.py:build_catalogue -> catomatic.BinaryBuilder.build_piezo"]
        BP --> ST["features.py:sample_tables -> grammar.py:classify"]
        BP --> VF["features.py:vocab_from -> design"]
        BP --> FN["model.py:fit_nested -> GroupKFold + LogisticRegression"]
        BP --> TH["model.py:thresholds"]
        BP --> EV2["wilson() -> evidence_store.csv"]
        E16["eval/e16_mechanism.py"] --> VE["mechanism.py:variant_effects -> classify_truncating -> apply_indel + first_stop_aa"]
    end
```

#### Reading the Startup & Offline Build Call Map (Step-by-Step Developer Guide)

Think of Diagram `6.1` as **two completely separate life stages** of Discern's Python modules:

1. **Top Box — Live FastAPI Boot (`src/discern/api/app.py:lifespan`, executes *once* per server launch):**
   - Instead of reading heavy CSV/Parquet/joblib files on every HTTP request, FastAPI's async `lifespan()` context manager initializes three long-lived singletons onto `api.state`:
     - **`api.state.archive = Archive(root)`** (`research.py`): Instantiates `Reports(root)` (`results/index.json` + lazy cached JSON reader), loads `EvidenceStore` (`evidence_store.csv`), loads optional `lof_effects.csv`, validates strict row/index parity across `results/oof_predictions.parquet` (`11,868` rows, `866` R), and builds the `12`-isolate `held_out_samples.csv` replay roster.
     - **`api.state.predictor = Predictor(...)`** (`decision.py`): Calls `joblib.load("bdq_lr.joblib")`, constructs `piezo.ResistanceCatalogue("catalogue_bdq.csv")`, loads `EvidenceStore`, parses `config.yaml` to arm `self.veto_high_conf` (`119` verified non-homopolymer truncations), extracts the archived `661` S1 `U`-sample probabilities for instantaneous percentile ranking, and reads audited vetoed metrics (`e16_lof_ablation` + `s1_veto_metrics.csv`).
     - **`api.state.uploads = OrderedDict()`**: Starts with an empty RAM-only session store, guaranteed to be `.clear()`ed on server shutdown.

2. **Bottom Box — Offline Production Build (`eval/build_production.py` + `eval/e16_mechanism.py`, runs *only* when retraining artifacts):**
   - Reads the curated `samples.parquet` & `mutations.parquet` cohort (`11,868` isolates) and fans across four helper modules:
     - `catalogue.build_catalogue` compiles statistical `Binomial` rules + wildcards via `catomatic.BinaryBuilder.build_piezo`.
     - `features.sample_tables` calls `grammar.classify` per row, `vocab_from` locks training variants appearing `>= 3` times (`111` cols), and `design` yields the `120`-column `F2` matrix.
     - `model.fit_nested` computes inner `GroupKFold` (`SUBJID`) Platt scaling (`C = 1e6`) before fitting final `LogisticRegression(C = 0.3)` + computing `t_bin`/`lo`/`hi` via `model.thresholds()`.
     - Alongside precomputed Wilson CIs in `evidence_store.csv`, `e16_mechanism.py` calls `mechanism.variant_effects` (`apply_indel` + `first_stop_aa` on `RV0678_CDS`) to produce `lof_effects.csv`.

### 6.2 Live `/predict` & `/review` Request Function Call Map

```mermaid
flowchart TD
    HTTP["app.py:predict (JSON) OR app.py:review / queue (Upload)"] --> PARSE["importers.py:detect_and_parse_upload"]
    PARSE --> HG["importers.py:hgvs_to_garc"]
    HG --> IC["indel_canon.py:hgvs_indel_to_garc + IndelIndex.to_training_name"]
    PARSE --> QUAL["quality.py:check_csv_quality"]
    HTTP --> SU["app.py:score_upload"]
    SU --> PR["decision.py:Predictor.predict"]

    PR --> MR["decision.py:_mutation_rows -> grammar.py:classify"]
    PR --> ST["features.py:sample_tables + design"]
    PR --> CV["decision.py:_call_variant -> piezo.ResistanceCatalogue.predict"]
    PR --> VT["mechanism.py:veto_flags -> apply_veto"]
    VT --> AGG["catalogue.py:_aggregate"]
    PR --> SC["model.py:score -> logit + platt.predict_proba"]
    SC --> ADJ["prevalence.py:adjust + archived_predictive_values"]
    PR --> WRN["decision.py:_warnings"]
    PR --> PA["panels.py:audit_sample_panel"]
    PR --> EVC["evidence.py:EvidenceStore.card"]

    SU -->|"If cohort n>=30 patients"| MLLS["label_shift.py:deduplicate_patient_probabilities -> estimate_prevalence_mlls"]
    SU -->|"Multi-sample batch"| SUR["surveillance.py:batch_recurrence_audit"]
    SU -->|"Has date + patient_id"| LNG["longitudinal.py:analyze_patient_timelines -> parse_timepoint_date"]
    HTTP -->|"GET /result or replay"| DOM["domains.py:attach_domain_tracks -> build_domain_track"]
```

#### Reading the Live Request Call Map (Execution Trace for Debugging & Code Navigation)

Whenever you want to trace *exactly* which file and helper executes during a user submission (`POST /predict`, `POST /review`, `POST /queue`, or `GET /result`), follow this vertical chain from HTTP ingress down to biological scoring and visual rendering:

1. **Ingress & Multi-Format Translation (`app.py -> importers.py -> indel_canon.py -> quality.py`):**
   - Web form/CSV uploads hit `app.py:review_upload` -> `parse_upload`, which invokes `importers.detect_and_parse_upload` to sniff JSON (TB-Profiler), Deeplex CSV, AmPORE-TB TSV, or Discern CSV.
   - Non-GARC protein/cDNA strings pass through `importers.hgvs_to_garc`, then `indel_canon.hgvs_indel_to_garc` and `IndelIndex.to_training_name` so DNA-identical homopolymer frameshifts resolve cleanly. Meanwhile, standard CSVs run through `quality.check_csv_quality` for PHI blocking and formatting hygiene scores. (Typed JSON requests on `POST /predict` enter straight via Pydantic `PredictRequest` validation and skip batch file parsing.)

2. **Core Isolate Triage (`app.py:score_upload -> decision.py:Predictor.predict`):**
   - For every isolate in the batch (or the single `/predict` payload), `Predictor.predict` invokes **`8` specialized module calls in strict sequence**:
     1. `_mutation_rows()` calls `grammar.classify()` on each input variant to build the raw `mdf` DataFrame.
     2. `features.sample_tables()` + `design()` generate the `[1, 120]` `F2` feature vector cleanly.
     3. `_call_variant()` runs `piezo.ResistanceCatalogue.predict()` across retained `CORE` variants (`FRS >= 0.10`); exceptions trip `catalogue_failed = True` (`U`).
     4. If high-confidence `Rv0678` `R` hits exist and `!catalogue_failed`, `mechanism.veto_flags()` + `apply_veto()` enforce the linked `mmpL5`/`mmpS5` downgrade (`R -> U`), followed by `catalogue._aggregate()` to lock the immutable sample `call`.
     5. `model.score()` computes `score_raw` + nested Platt `p_train`.
     6. `prevalence.adjust()` shifts `p_train -> p_adj(pi)` and `archived_predictive_values()` computes `ppv_if_R` & `npv_if_S`.
     7. `_warnings()` emits the clinical/model flags and `panels.audit_sample_panel()` checks the selected sequencing panel (`wgs`, `ampore_tb`, `deeplex_myc_tb`, `deeplex_xl`, `icmr_nirt_minion`) for blind spots or Nanopore homopolymer risks.
     8. `EvidenceStore.card()` hydrates per-variant carrier counts, Wilson 95% CIs, CRyPTIC/NICD breakdown, and Snobre LoF metadata.

3. **Batch Analytics & Visual Rendering (`label_shift.py`, `surveillance.py`, `longitudinal.py`, `domains.py`):**
   - Back inside `app.py:score_upload`, multi-sample uploads trigger longitudinal grouping (`analyze_patient_timelines`), batch cluster auditing (`batch_recurrence_audit`), and — once patient-deduplicated cohorts reach `>= 30` patients — Saerens EM MLLS prevalence estimation (`estimate_prevalence_mlls`).
   - Finally, when rendering `GET /result` (for either Archive replays or live batches), `app.py` calls `domains.attach_domain_tracks()` (`build_domain_track()`), mapping every observed amino acid or `-50..-1` promoter coordinate onto normalized H37Rv protein coordinates so `result.html` draws pure server-generated SVG lollipop tracks without any client charting library!

---

## 7. Database, Parquet, Model Artifacts & In-Memory Schema (`erDiagram`)

Discern deliberately avoids running PostgreSQL, SQLite, or Redis. Instead, its data architecture partitions cleanly into three storage domains: **Cohort & Evaluation Parquet Tables** (`data/processed/` & `results/`), **Frozen Model & Knowledge Artifacts** (`models/`), and **Demo Replay + Transient In-Memory Upload Sessions** (`demo/` + `app.state.uploads`).

```mermaid
erDiagram
    SAMPLES ||--o{ MUTATIONS : "carries variants (optional empty WT)"
    SAMPLES ||--|| OOF_PREDICTIONS : "CV scored 1:1 without leakage"
    OOF_PREDICTIONS ||--o{ HELD_OUT_SAMPLES : "12 demo profiles replayed in"
    EVIDENCE_STORE ||--o| LOF_EFFECTS : "142 truncating RV0678 metrics"
    EVIDENCE_STORE o|--o| CATALOGUE_BDQ : "optional match (18 wildcards excluded)"

    SAMPLES {
        large_string UNIQUEID PK
        large_string DRUG
        large_string SOURCE
        large_string METHOD_3
        large_string METHOD_MIC
        large_string PHENOTYPE
        large_string QUALITY
        large_string SRC
        int64 SITEID
        large_string SUBJID
        int64 y
    }

    MUTATIONS {
        large_string UNIQUEID FK
        large_string GENE
        large_string MUTATION
        large_string REF
        large_string ALT
        double NUCLEOTIDE_NUMBER
        double NUCLEOTIDE_INDEX
        double GENE_POSITION
        bool CODES_PROTEIN
        double INDEL_LENGTH
        large_string INDEL_NUCLEOTIDES
        double AMINO_ACID_NUMBER
        large_string AMINO_ACID_SEQUENCE
        double NUMBER_NUCLEOTIDE_CHANGES
        bool IS_MINOR_ALLELE
        large_string MINOR_MUTATION
        double FRS
        large_string MUT
        double FRSf
        string suffix
        bool IS_SYN
        bool IS_NULL
        bool is_stop
        bool is_indel
        bool is_prom
        bool is_mis
        double pos
    }

    OOF_PREDICTIONS {
        large_string UNIQUEID PK,FK
        large_string SRC
        int64 SITEID
        int64 y
        int64 fold
        large_string cat_call
        double p
    }

    HELD_OUT_SAMPLES {
        str sample_id PK,FK
        str gene PK
        str mutation PK
        float64 frs
        str cat_call
        float64 p
        int64 y
    }

    UPLOADED_BATCH {
        str id PK
        str owner
        json quality
        json records
        json timelines
        json prevalence
        json rows
        json alerts
        bool illustrative
    }

    CATALOGUE_BDQ {
        str GENBANK_REFERENCE
        str CATALOGUE_NAME
        float64 CATALOGUE_VERSION
        str CATALOGUE_GRAMMAR
        str PREDICTION_VALUES
        str DRUG
        str MUTATION PK
        str PREDICTION
        str SOURCE
        str EVIDENCE
        str OTHER
    }

    EVIDENCE_STORE {
        str variant PK
        str gene
        str mutation
        int64 n_carriers
        int64 n_resistant
        float64 pct_resistant
        float64 ci95_low
        float64 ci95_high
        int64 CRyPTIC_n
        int64 CRyPTIC_r
        int64 NICD_n
        int64 NICD_r
    }

    LOF_EFFECTS {
        str MUT PK,FK
        str type
        int64 first_stop_aa
        str region
        bool high_conf
        bool late_preserved
        int64 n_carriers
        float64 n_resistant
        float64 frac_resistant
    }
```

#### Plain-English Guide to Every Entity & Relationship (`erDiagram`)

Because Discern runs completely offline without PostgreSQL, SQLite, or Redis, its `8` schema entities map cleanly onto **Columnar Parquet files**, **Immutable CSV artifacts**, and **Transient Python RAM**:

1. **`SAMPLES` (`data/processed/samples.parquet` — `11,868` rows):** The curated phenotype ledger (`1` row per unique isolate `UNIQUEID`). Stores `SRC` (`CRyPTIC` or `NICD`), collection geography `SITEID` (`23` distinct sites), patient identifier `SUBJID` (`11,611` unique patients), test method (`METHOD_3`), MIC string (`METHOD_MIC`), and binary ground truth `y` (`866` resistant = `1`).
2. **`MUTATIONS` (`data/processed/mutations.parquet` — `25,554` rows, 0..N per Sample):** Stores every raw and minor-allele variant attached to those `11,868` isolates (`SAMPLES ||--o{ MUTATIONS` is zero-or-many because wild-type strains have `0` mutations). Combines raw annotation metadata with derived GARC columns (`MUT`, `FRSf`, `suffix`, `IS_SYN`, `IS_NULL`, `is_stop`, `is_indel`, `is_prom`, `is_mis`, `pos`).
3. **`OOF_PREDICTIONS` (`results/oof_predictions.parquet` — `11,868` rows, strict 1:1 with `SAMPLES`):** Stores patient-grouped `S1` out-of-fold catalogue calls (`cat_call`) and Tier B calibrated probabilities (`p`) along with each sample's outer CV `fold`. Because every isolate was strictly held out from training both its fold's catalogue and fold's LR model, replay queries never leak in-sample optimism.
4. **`HELD_OUT_SAMPLES` (`demo/held_out_samples.csv` — `43` variant rows covering `12` demo profiles):** A lightweight long-format demo subset displayed in the homepage dropdown and matched by `Archive.replay()`.
5. **`UPLOADED_BATCH` (RAM-Only `OrderedDict` on `app.state.uploads`, max `16` entries):** Holds ephemeral results for live user uploads (`records`, `timelines`, `prevalence` from MLLS, prioritized `rows`, `alerts`, `quality`), locked to a single browser via the `owner` cookie token (`UPLOAD_COOKIE`).
6. **`EVIDENCE_STORE` (`models/lr_model/evidence_store.csv` — `698` variants):** Pre-aggregated reference lookup keyed by canonical `variant` (`GENE@MUT`), holding total carriers, resistant counts, Wilson 95% confidence bounds, and separate CRyPTIC (`n`, `r`) vs NICD (`n`, `r`) tallies.
7. **`LOF_EFFECTS` (`models/lr_mechanism/lof_effects.csv` — `142` `Rv0678` truncations):** Links `0..1` per `EVIDENCE_STORE` variant to CDS-translated stop positions (`first_stop_aa`), domain (`DBD`/`mid`/`late`/`full_del`), Snobre `late_preserved` status, and **`high_conf`** (excluding homopolymers; `119` variants eligible for live epistatic veto).
8. **`CATALOGUE_BDQ` (`models/lr_model/catalogue_bdq.csv` — `330` rules):** Compiled WHO/GARC `piezo` rule CSV evaluated by Tier A.

#### Critical Integrity Details Explained
1. **Strict Cohort Keys (`SAMPLES` ↔ `OOF_PREDICTIONS`):** Both tables have exactly **`11,868` unique `UNIQUEID` keys**, and `SAMPLES.SUBJID` (`11,611` unique patients) governs `GroupKFold` splitting so longitudinal serial isolates (`MUTATIONS` has `25,554` rows) never straddle train/validation folds.
2. **Why `EVIDENCE_STORE` ↔ `CATALOGUE_BDQ` Is Optional/Non-Identifying:** `catalogue_bdq.csv` contains **`330` rules** (`331` lines including header), of which **`18` are synthetic wildcard/default entries** (e.g., `Rv0678@*=`, `pepQ@*=`, `atpE@*=`) or compiled catalogue patterns with no matching physical carrier row in `evidence_store.csv` (`698` observed variant rows). Conversely, many rare variants in `evidence_store.csv` sit outside explicit Tier A rules.
3. **Zero-Disk Transient `UPLOADED_BATCH`:** Completely isolated from Parquet and SQL; capped at **`16` objects in RAM**, keyed by UUID and `owner` cookie token, and wiped on eviction or server shutdown.

---

## 8. Worked End-to-End Examples, Call Logic & Warning Matrix

### 8.1 Unified Live Scoring & Triage Resolution Map (`flowchart TD`)

Before tracing individual patient samples, look at the exact order in which live inference combines **Tier A rules**, **epistatic veto**, **Tier B risk scoring**, **panel coverage**, and **warning emission** inside `Predictor.predict()` ([decision.py:106-233](src/discern/decision.py#L106-L233)):

```mermaid
flowchart TD
    IN["Input Variants + Lab Prevalence pi + Assay Profile"] --> GRAM["Normalize suffix & flags via grammar.py; enforce FRS >= 0.10"]
    GRAM --> LOOP["Tier A per-variant piezo.predict on CORE genes (Rv0678, atpE, pepQ)"]
    LOOP --> ERR{"Catalogue threw exception?"}
    ERR -->|"Yes"| FAIL["Set fail-closed call = U + emit CATALOGUE_EVALUATION_FAILED"]
    ERR -->|"No"| VETOQ{"Rv0678 high-conf LoF called R + mmpL5/S5 LoF present + no atpE?"}
    VETOQ -->|"Yes"| VETO["Downgrade those Rv0678 variants R -> U (role: vetoed_R_to_U)"]
    VETOQ -->|"No"| KEEP["Keep Tier A per-variant calls intact"]
    VETO --> AGG["Aggregate R > U > S across retained variants"]
    KEEP --> AGG
    FAIL --> TIERB["Build 120-feature vector F2 -> LogisticRegression + Platt -> Bayes p_adj(pi)"]
    AGG --> TIERB
    TIERB --> PCT["Compute queue_rank_percentile vs archived S1 U-sample score distribution"]
    PCT --> WARN["Emit Model, Evidence, Epistasis & Panel Warnings (14 warning codes)"]
    WARN --> REFLEX["Attach clinical_reflex (efflux/CFZ, atpE target-site, late-stop Snobre, veto)"]
    REFLEX --> OUT["Return Final JSON Response + Mandatory Research-Use Banner"]
```

#### How to Read the Live Triage Flow (7 Checkpoints Explained)

Walk chronologically down the diagram above to see how every field in a `/predict` response gets built:

1. **Checkpoint 1 — Grammar & Frequency Gating (`grammar.py`):** `_mutation_rows()` strips extraneous gene prefixes, computes Boolean mechanism flags (`is_stop`, `is_indel`, `is_prom`, `is_mis`, `IS_SYN`, `IS_NULL`), and enforces **`FRS >= 0.10`** so background sequencing noise (`FRS = 0.02`) cannot trigger false calls, while remembering raw `IS_NULL` flags for `NULL_CALL` warnings.
2. **Checkpoint 2 — Per-Variant Catalogue Lookup (`piezo` on `CORE` only):** Loops strictly over `Rv0678`, `atpE`, and `pepQ` (`mmpL5`/`mmpS5` are ignored during rule lookup). Notice the explicit safety diamond right after `LOOP`: if `piezo` crashes or returns an unknown value, Discern catches `CatalogueEvaluationError`, skips the veto branch cleanly, and locks final **`call = "U"`** (`CATALOGUE_EVALUATION_FAILED`).
3. **Checkpoint 3 — High-Confidence Epistatic Veto (`mechanism.py`):** Only if `Rv0678` variants triggered `R` does Discern check `self.veto_high_conf` (`119` verified truncations), `veto_flags()` (`zero atpE`, `mmpL5/S5` LoF present, `FRS_pump >= FRS_Rv0678 - 0.20`), and downgrade those specific `Rv0678` mutations to **`role = "vetoed_R_to_U"`**.
4. **Checkpoint 4 — Final Rule Aggregation (`R > U > S`):** `_aggregate()` combines retained per-variant calls. Notice that even if an `Rv0678` variant is vetoed (`R -> U`), a co-occurring `pepQ` `R` variant still keeps the isolate **`Resistant (R)`**. This finalized `call` is locked forever before Tier B executes.
5. **Checkpoint 5 — Parallel Tier B Probability & Clinic Shift (`model.py` + `prevalence.py`):** Converts the `120`-column `F2` feature vector into `score_raw`, applies nested Platt calibration (`p_train`), shifts to the caller's prevalence (`p_adj`), and computes `queue_rank_percentile` against all `661` archived S1 `U`-sample probabilities (`oof_predictions.parquet`).
6. **Checkpoint 6 — Warning & Reflex Synthesis (`decision.py` + `panels.py`):** Collects all firing alerts from the `14`-code matrix (clinical, sub-clonal, statistical-power, discrepancy, and panel coverage alerts) plus up to 4 targeted `clinical_reflex` advisories (efflux/CFZ MIC confirmation, target-site `atpE`, Snobre late-stop preservation, and pump inactivation).
7. **Checkpoint 7 — Mandatory Banner & Provenance Stamp:** Attaches frozen `versions` (`package_versions`, catalogue version `1.0`, model commit, raw manifest SHA-256) and `BANNER` (`"Research use only..."`).

---

### 8.2 Five Real Worked Scenarios (Verified Directly Against Production `Predictor`)

Every number in these five scenarios was verified by running `Predictor().predict(...)` directly against the frozen production artifacts in [models/lr_model/](models/lr_model/) and [models/lr_mechanism/lof_effects.csv](models/lr_mechanism/lof_effects.csv) at `prevalence = 0.05` (`5%`):

#### Scenario 1 — Clear `Resistant` (`R`) With Nanopore Panel Warnings
- **Input:** `[{"gene": "Rv0678", "mutation": "141_ins_c", "frs": 0.92}]`, `assay = "ampore_tb"`, `pi = 0.05`
- **Tier A Decision:** `call = "R"` (`"Resistant"`), `role = "driving_R"`
- **Evidence Store:** `234` total carriers, `187` resistant (`79.9%` crude resistance)
- **Tier B Score & Calibration:** `score_raw = 0.8410` -> `p_train (at 7.30%) = 0.9006` -> **`p_adj (at 5.00%) = 0.8583` (`85.8%`)**, `queue_rank_percentile = 98.49%`
- **Cohort Predictive Values (at `5%` prevalence using audited vetoed metrics `sens = 0.7918`, `spec = 0.9872`):** `PPV_if_R = 72.07%`, `NPV_if_S = 99.12%`
- **Warnings & Reflex:** Fires `EPISTATIC_VETO_BLIND` (`ampore_tb` omits `mmpL5`/`mmpS5`), `UNSEQUENCED_CORE_LOCI` (omits `pepQ`), and `HOMOPOLYMER_ARTIFACT_RISK`, plus the efflux/CFZ MGIT960 reflex note.

#### Scenario 2 — Novel Early Truncation `Send for lab test` (`U`)
- **Input:** `[{"gene": "Rv0678", "mutation": "Q131!", "frs": 0.92}]`, `assay = "ampore_tb"`, `pi = 0.05`
- **Tier A Decision:** **`call = "U"`** (`"Send for lab test"`), `role = "driving_U"` (never seen in catalogue)
- **Evidence Store:** `0` carriers / `0` resistant (`NOVEL_VARIANT`)
- **Tier B Score & Ranking:** Even though exact vocabulary feature `Rv0678@Q131!` does not exist, aggregate `rv_stop = 0.92` pushes `score_raw = 0.3455` -> `p_train = 0.3931` -> **`p_adj = 0.3022` (`30.2%`)**, **`queue_rank_percentile = 60.67%`**.
- **Warnings:** `NOVEL_VARIANT`, `EPISTATIC_VETO_BLIND`, `UNSEQUENCED_CORE_LOCI`. This is why Discern abstains cleanly while elevating a novel premature stop above benign promoter changes in the wet-lab queue.

#### Scenario 3 — Low-Evidence `Resistant` (`R`) Flagged for Caution
- **Input:** `[{"gene": "Rv0678", "mutation": "R134!", "frs": 0.92}]`, `assay = "ampore_tb"`, `pi = 0.05`
- **Tier A Decision:** `call = "R"`, `role = "driving_R"`
- **Evidence Store:** Only **`9` carriers** (`7` resistant = `77.8%`). Enough to pass the Binomial rule in Tier A, yet below Discern's `n < 10` evidence stability floor.
- **Tier B Score:** `score_raw = 0.4994` -> `p_train = 0.5731` -> **`p_adj = 0.4730` (`47.3%`)**, `queue_rank_percentile = 77.91%`.
- **Warnings:** **`LOW_EVIDENCE`** (`n_carriers < 10`), `EPISTATIC_VETO_BLIND`, `UNSEQUENCED_CORE_LOCI`.

#### Scenario 4 — Epistatic Pump-Inactivation Downgrade (`R -> U`) on WGS
- **Input:** `[{"gene": "Rv0678", "mutation": "136_ins_g", "frs": 0.95}, {"gene": "mmpL5", "mutation": "Q100!", "frs": 0.95}]`, `assay = "wgs"`, `pi = 0.05`
- **Before Veto:** `Rv0678@136_ins_g` alone has `15` carriers (`14` R = `93.3%`) and is one of the `119` verified high-confidence non-homopolymer LoF variants (`DBD` premature stop at `aa 47`, Tier A raw call `R`).
- **Veto Execution:** Because WGS covers `mmpL5`, no `atpE` mutation is present, and `mmpL5@Q100!` is a LoF stop with `FRS >= 0.95 - 0.20 = 0.75`, `veto_flags()` fires. `apply_veto()` sets **`epistatic_veto_applied = true`**, marks `Rv0678@136_ins_g` as **`role = "vetoed_R_to_U"`**, and downgrades sample **`call = "U"`** (`"Send for lab test"`).
- **Tier B Score:** Interaction feature `rv_x_L5LoF = 0.9025` activates the negative coefficient inside Tier B, pulling probability down to `score_raw = 0.2163` -> `p_train = 0.2357` -> **`p_adj = 0.1710` (`17.1%`)**, `queue_rank_percentile = 55.82%`.
- **Warnings:** `PUMP_DAMAGE_MODIFIER`, **`EPISTATIC_PUMP_INACTIVATION`**, plus dual clinical reflex notes explaining efflux pump inactivation.

#### Scenario 5 — Common Promoter `U` vs Wild-Type `S` (Why Absence Is Not Proof)
- **Subcase 5A — `Rv0678@c-11a` (`FRS = 0.95`, `assay = "wgs"`, `pi = 0.05`):** Returns **`U`**, **`p_adj = 0.0394` (`3.9%`)**, **`queue_rank_percentile = 27.84%`** (`147` evidence carriers total, `38` R = `25.85%`; largest single S1 `U` variant set with `102` carriers and `8.82%` R in E12). Zero warnings fire, and Tier B correctly ranks this common promoter below rarer high-risk truncations in the lab queue.
- **Subcase 5B — Wild-Type (`variants = []`, `assay = "wgs"`, `pi = 0.05`):** Returns **`S`** (`"Susceptible"`), **`p_adj = 0.0125` (`1.25%`)**, `queue_rank_percentile = 1.66%`, `NPV_if_S = 99.12%`, and automatically fires **`NO_VARIANT_INVISIBLE_RESISTANCE_POSSIBLE`** because **`137 / 866` (`15.82%`)** of phenotypically BDQ-resistant strains in training carry no retained core variant at all.

---

### 8.3 Complete 14-Code Clinical, Model & Panel Warning Matrix

| # | Warning Code | Source Module | Exact Code Trigger | Why a Clinician or Bioinformatician Cares |
|---|---|---|---|---|
| 1 | `MINOR_ALLELE_ONLY` | [decision.py:249](src/discern/decision.py#L249) | At least one contributing variant exists and every contributing variant has `FRSf < 0.9` | Signal comes purely from sub-clonal populations; mixed colonies can mask or shift phenotypic MIC |
| 2 | `HETERORESISTANCE_SUBCLONAL` | [decision.py:251](src/discern/decision.py#L251) | Any contributing variant has `0.10 <= FRSf < 0.75` | Early sub-clonal selection in vivo (often day 14–28 of therapy); culture may outgrow or miss minority clones |
| 3 | `NOVEL_VARIANT` | [decision.py:253](src/discern/decision.py#L253) | Any contributing `MUT` string is missing from `EvidenceStore` | Zero prior isolates observed in CRyPTIC/NICD; abstain safely (`U`) and prioritize confirmatory culture |
| 4 | `LOW_EVIDENCE` | [decision.py:255](src/discern/decision.py#L255) | Any contributing `MUT` is in `EvidenceStore` with `n_carriers < 10` | Small-sample counts can swing violently (`7/9` vs `2/10`); check Wilson 95% CI on evidence cards |
| 5 | `NULL_CALL` | [decision.py:257](src/discern/decision.py#L257) | Any input mutation ends in `Z` (`IS_NULL == True`) | Uncallable base at a resistance codon; sequencing dropout could hide an actual causal variant |
| 6 | `PUMP_DAMAGE_MODIFIER` | [decision.py:259](src/discern/decision.py#L259) | `mmpL5_LoF > 0` AND any contributing variant is in `Rv0678` | Both repressor (`Rv0678`) and pump (`mmpL5`) are hit; efflux resistance may be biologically canceled |
| 7 | `EPISTATIC_PUMP_INACTIVATION` | [decision.py:261](src/discern/decision.py#L261) | `veto_fired == True` in `predict()` (`Rv0678` high-conf LoF + `mmpL5/S5` LoF + no `atpE`) | Explicitly documents that Tier A downgraded an `Rv0678` `R` variant to `U` due to broken pump epistasis |
| 8 | `NO_VARIANT_INVISIBLE_RESISTANCE_POSSIBLE` | [decision.py:263](src/discern/decision.py#L263) | Final `call == "S"` AND zero contributing variants (`FRSf >= 0.10`) | Reminds labs of the `15.82%` invisible-resistance ceiling; `S` is never a 100% genetic exclusion |
| 9 | `MODEL_DISAGREES` | [decision.py:265](src/discern/decision.py#L265) | `(call == "S" and p_train >= hi)` OR `(call == "R" and p_train <= lo)` | Rare audit flag when Tier A rule and Tier B calibrated probability point to opposite ends of the spectrum |
| 10 | `CATALOGUE_EVALUATION_FAILED` | [decision.py:199](src/discern/decision.py#L199) | `piezo` raises an exception or returns unknown label | Fail-closed safety: refuses to emit `R` or `S` and forces `call = "U"` |
| 11 | `EPISTATIC_VETO_BLIND` | [panels.py:111](src/discern/panels.py#L111) | Chosen sequencing assay does not cover `mmpL5` or `mmpS5` AND an `Rv0678` variant is present | Lab cannot tell whether `Rv0678` resistance is genetically neutralized by a broken efflux pump (`deeplex_myc_tb`, `ampore_tb`, `icmr_nirt_minion`) |
| 12 | `UNSEQUENCED_CORE_LOCI` | [panels.py:114](src/discern/panels.py#L114) | Assay omits `atpE` and/or `pepQ` (any core locus outside covered panel) | Negative calls cannot rule out resistance mutations in unsequenced loci (`atpE`, `pepQ`) |
| 13 | `HOMOPOLYMER_ARTIFACT_RISK` | [panels.py:119](src/discern/panels.py#L119) | Platform is `"nanopore"` AND an `Rv0678` indel sits inside or within 1 nt of a `>= 4`-bp homopolymer (`141`, `193`, etc.) | Oxford Nanopore basecalling frequently inserts/deletes false single bases at homopolymers — verify visually before acting on an indel |
| 14 | `PANEL_BELOW_LOD` | [panels.py:124](src/discern/panels.py#L124) | Reported variant `FRS < assay.vaf_floor` (e.g., `< 0.15` on Nanopore or `< 0.03` on Deeplex) | Allele frequency falls beneath validated limit of detection of the user's selected wet-lab panel |

---

## 9. Complete Verification & 49-Experiment Scientific Ledger

Every claim in [README.md](README.md), [docs/MODEL_CARD.md](docs/MODEL_CARD.md), [docs/RESULTS.md](docs/RESULTS.md), and the `/performance` web page is mechanically tied to immutable JSON artifacts under [results/](results/) validated by [eval/verify.py](eval/verify.py). Across `results/index.json`, **49 test entries** are registered (**14/14 pre-registered acceptance tests pass**, plus **35 descriptive / exploratory / blocked audits**), alongside standalone panel-audit output `e24_panel_coverage`.

### 9.1 The 14 Pre-Registered Acceptance Gates (`E01–E13`, All PASS)

| Experiment | Category & Script | Key Observed Metrics | Target (Tolerance) | Status | What It Proves in Plain English |
|---|---|---|---|---|---|
| **E01** | `data_prep/e01_prep` ([e01_prep.py](eval/e01_prep.py)) | `11,868` samples (`866 R`); CRyPTIC `10,704` (`83 R`); NICD `1,164` (`783 R`); `11,611` patients; `25,554` muts; `1,115` minor alleles (median `0.375`); `11` nulls (`4` samples) | Exact match (`tol = 0`) | **PASS** | Deduplication, HIGH-quality filtering, and GARC parsing match golden spec down to the exact isolate |
| **E02 (0.75)** | `who_baseline` ([e02_who.py](eval/e02_who.py)) | `firm = 0.9680`, `sens_firm = 0.5606`, `spec_firm = 0.9868`, `sens_U_as_S = 0.4965`, `sens_U_as_R = 0.6109` | `0.968/0.561/0.987/0.497` (`±0.005`) | **PASS** | Baseline WHO v2 at conservative `FRS >= 0.75` misses half of resistant strains when `U` is treated as `S` |
| **E02 (0.10)** | `who_baseline` ([e02_who.py](eval/e02_who.py)) | `firm = 0.9607`, `sens_firm = 0.8011`, `spec_firm = 0.9812`, `sens_U_as_S = 0.6790`, `sens_U_as_R = 0.8314` | `0.961/0.801/0.981/0.679` (`±0.005`) | **PASS** | Lowering `FRS` to `0.10` lifts WHO v2 sensitivity sharply (`+0.24` among firm calls) at small spec cost |
| **E03** | `catalogue` ([e03_catalogue_cv.py](eval/e03_catalogue_cv.py)) | `firm = 0.9443`, `sens_firm = 0.7924`, `spec_firm = 0.9835`, `sens_U_as_S = 0.6039`, `sens_U_as_R = 0.8418`, `661 U` (`206 R`) | `0.944/0.792/0.984/661/206` | **PASS** | Leak-free 5-fold patient-grouped Binomial catalogue delivers `98.4%` specificity and flags `661` ambiguous isolates |
| **E04** | `lr_model` ([e04_lr_f2.py](eval/e04_lr_f2.py)) | `AUC = 0.9085`, `AUPRC = 0.6836`, `bin_sens = 0.8349`, `bin_spec = 0.9481`, `tern_firm = 0.9469`, `tern_sens = 0.7347`, `tern_spec = 0.9889`, `sens@spec95/97/98/985 = 0.8303/0.7818/0.6524/0.6039` | `0.909/0.684/...` (`±0.01–0.03`) | **PASS** | Calibrated `F2` Tier B ranks resistance accurately and produces smooth probabilities without overfitting |
| **E05** | `lr_model` ([e05_ablation.py](eval/e05_ablation.py)) | `F0 = 0.7910 / 0.5026`; `F1 = 0.9045 / 0.6721`; `F2 = 0.9085 / 0.6836`; `F2@0.75 = 0.7986 / 0.5479` (AUC / AUPRC) | `0.791/0.905/0.909/0.799` (`±0.015`) | **PASS** | Region aggregates (`+0.114` AUC) and sub-clonal `FRS 0.10` (`+0.110` AUC) drive almost all the gain over raw allele counts |
| **E06** | `lr_model` ([e06_cross_source.py](eval/e06_cross_source.py)) | `CRyPTIC->NICD`: AUC `0.9105`, sens `0.8442`, spec `0.9633`; `NICD->CRyPTIC`: AUC `0.8277`, sens `0.6747`, spec `0.9532` | `0.91/0.844/0.963` & `0.83/0.675/0.953` (`±0.03`) | **PASS** | Model transfers across labs/assays, though NICD->CRyPTIC sensitivity drops because CRyPTIC carries unseen/rare strains |
| **E07** | `lr_model` ([e07_loso.py](eval/e07_loso.py)) | `pooled_sens = 0.7875`, `pooled_spec = 0.9537`, per-site spec (`n >= 300`) range `0.9441` to `0.9785` across 23 sites | `0.788/0.954` (`±0.02/0.01`) | **PASS** | Specificity holds consistently worldwide; pooled LOSO AUC omitted deliberately (`23` mixed calibrations) |
| **E08** | `structure_test` ([e08_novel_variant.py](eval/e08_novel_variant.py)) | `n = 312` (`143` variant-set clusters, `169 R`): `region+count` AUC `0.5451`; `+structure` `0.5932`; `+biophysics` `0.6876` | `+structure` ~ `0.57` (`±0.08`) | **PASS** | Confirms zero-shot structural prediction on unseen `Rv0678` missenses is weak (`~0.59`), proving abstention `U` is mandatory |
| **E09** | `hybrid` ([e09_hybrid.py](eval/e09_hybrid.py)) | Among `661 U` (`206 R`): `AUC = 0.7442`; fold `lo/hi` resolves `173` as `S` (`17 R`), `126` as `R` (`51 S`), leaves `362` (`114 R`) | `0.744 / 173 / 126 / 362` (`±0.03/15`) | **PASS** | Exploratory only: shows resolving `R` inside `U` via ML causes too many false positives (`51 S`), so ML never overrides Tier A |
| **E10** | `prevalence_correction` ([e10_prevalence_shift.py](eval/e10_prevalence_shift.py)) | `NICD->CRyPTIC`: ECE `0.2882 -> 0.0128`, Brier `0.1020 -> 0.0169`; `CRyPTIC->NICD`: ECE `0.5684 -> 0.1012`, Brier `0.5009 -> 0.1238` | `0.013/0.017` & `0.101/0.124` | **PASS** | Prior-odds Bayes shifting dramatically fixes calibration across massive prevalence gaps (`0.78%` CRyPTIC vs `67.3%` NICD) |
| **E11** | `lr_model` ([e11_imbalance.py](eval/e11_imbalance.py)) | Fraction R `0.10/0.25/0.50/0.75/1.00`: AUC `0.8963/0.9050/0.9050/0.9075/0.9085`; 1:1 balanced: AUC `0.9051`, AUPRC `0.6587`, `sens@98 0.6062` | `0.898..0.909 / 0.904` | **PASS** | Justifies Rule 4 (no resampling/class weights): balancing breaks calibration without raising AUC |
| **E12** | `priority_list` ([e12_priority.py](eval/e12_priority.py)) | `332` distinct variant sets in `661 U`: Top-5/10/20/50 cover `27.69% / 34.34% / 39.79% / 49.62%`; #1 is `Rv0678@c-11a` (`n = 102`, `8.82% R`) | `332 / 28% / 34% / 40% / 50%` (`±3%`) | **PASS** | Almost half of global `U` burden comes from just `50` variant combinations, enabling targeted WHO catalogue unlocks |
| **E13** | `predictive_values` ([e13_ppv_npv.py](eval/e13_ppv_npv.py)) | At `1%/2%/5%/10%`: Model (`0.83/0.95`) PPV `14.4%/25.3%/46.6%/64.8%`, NPV `99.8%/99.6%/99.1%/98.1%`; Catalogue (`0.79/0.984`) PPV `33.3%/50.2%/72.2%/84.6%`, NPV `99.8%/99.6%/98.9%/97.7%` | Within `±0.02` PPV / `±0.003` NPV | **PASS** | Proves why Tier A (`98.4%` spec) doubles PPV at `1%` prevalence (`33%` vs `14%`) and why high specificity dominates low-prevalence settings |

---

### 9.2 Exploratory Model Selection, Epistasis & R&D Ablations (Descriptive / Preserved)

| Experiment | Candidates Compared | Key Observed Metrics | Production Decision & Why |
|---|---|---|---|
| **E05b** ([e05b_model_comparison.py](eval/e05b_model_comparison.py)) | Untuned `LR-L2`, `LR-L1`, `RF`, `HGB`, `SVM` on S1 `F2` | `LR-L2`: `0.9085` (sens@98.5 `0.6039`); `RF`: `0.9094` (`0.6594`); `HGB`: `0.9052` (`0.6259`); `LR-L1`: `0.9053`; `SVM`: `0.8953` | **Keep `LR-L2`:** Max AUC delta (`+0.0008` for RF) falls well inside noise (`< 0.005`), and LR is 100% coefficient-inspectable |
| **E21** ([e21_tuned_comparison.py](eval/e21_tuned_comparison.py)) | Tuned `RF`, `HGB`, `LR-L1`, `LR-L2`, `SVM` on S1 + External KM | **S1 leader `RF_tuned`**: S1 `0.9103` (`+0.0018`), **KM drops to `0.8675` (`-0.0007`)**; **KM leader `HGB_tuned`**: KM `0.8892` (`+0.0210`), **S1 drops to `0.9058` (`-0.0028`)**; `LR-L1_tuned`: S1 `0.9086`, KM `0.8690` | **Keep `LR-L2` under D013:** Tuned models swap leaders between cohorts and fail the `> +0.005` S1 gain AND `>=` KM non-inferiority gate simultaneously |
| **E16** ([e16_mechanism.py](eval/e16_mechanism.py)) | Snobre truncation regions + `LR+mech` + Epistatic Veto | Replicates Snobre susceptible-frameshift rate: **`25.04%` (`162/647` vs `24.8%`)** across `142` truncating alleles (`65` DBD, `32` mid, `43` late, `2` full_del). `LR+mech` delta AUC `+0.0002` (`0.9085 -> 0.9088`). **Tier A veto (`e16_lof_ablation`)**: flips **`41` `R->U` (`39 S` saved, `2 R` lost)**, lifting S1 firm spec **`0.9835 -> 0.9872`**, NICD->CRyPTIC flips **`39 R->U` (`0 R` harmed!)** | **Adopt Tier A Veto (`M2` PASS)**; reject extra `LR+mech` columns (`M1`, negligible delta) |
| **E22 & E23** ([e22_biophysics_full_cohort.py](eval/e22_biophysics_full_cohort.py), [e23_novel_pipeline.py](eval/e23_novel_pipeline.py)) | Full-cohort biophysics (`Grantham`, `alpha4`, helix breaker, burial, charge) + Rare `mmpL5` damaging + Lineage (`L2`/`L4`) | Explores biophysical/epistatic/lineage additions across all `11,868` isolates and `792` KM isolates in reproducible scripts | Kept as **research-only evaluation scripts** outside the frozen production `Predictor` unless a future multi-cohort gate passes |

---

### 9.3 Statistical Certificates, Clinical Audits & External Validation Ledger

| Experiment | Script & Artifact | Key Observed Findings & Caveats |
|---|---|---|
| **E14 Conformal & Shrinkage** | [e14_conformal.py](eval/e14_conformal.py), `e14_certificate_audit`, `e14_shrinkage` | **Bentkus LTT (`alpha=0.015`, `beta=0.20`, `delta=0.05`):** R-zone certified (`bound = 0.1963 <= 0.20`, achieved `0.1434`, `n=251`); **S-zone fails strict `1.5%` risk bound** (best achievable bound `0.0155 > 0.015` at `t_S = 0.022`), collapsing certified S to `0` (`U` widens `630 -> 11,617`). **Out-of-site:** `0/11` S violations, `5/11` R violations. **Beta-binomial shrinkage (`e14_shrinkage`):** `1,042` variants smoothed toward `9` mechanism-class priors (`mean_abs_shrinkage = 0.1432`, `48` variants cross `0.50`) |
| **E15 Value-of-Information** | [e15_voi.py](eval/e15_voi.py), `e15_label_reveal_sim` | Top `K=1, 5, 10, 20, 50` VOI variant sets (`n_U = 661`, `332` sets) yield archive resolution proxies of **`24.1%, 31.5%, 38.1%, 43.7%, 53.7%`** vs random **`19.4%..30.0%`**; descriptive proxy (different sample counts per set size `K`) |
| **E17 Borderline MIC Audit** | [e17_mic_audit.py](eval/e17_mic_audit.py), `e17_borderline_mic` | **`454` samples (`191 R` = `22.1%` of positives)** fall within `±1` two-fold dilution of CC (`CRyPTIC 0.25`, `MGIT 1.0`). Excluding them barely moves AUC (`0.9085 -> 0.9045`, delta `-0.0041`) while lifting `sens@98.5` (`0.6039 -> 0.6578`) |
| **E18 / E18b Expanded Cohort** | [e18_expanded_training.py](eval/e18_expanded_training.py), [e18b_high_only.py](eval/e18b_high_only.py) | Expanded `HIGH+MEDIUM` CRyPTIC v3.4 (`23,441` isolates, `1,046 R`) **drops S1 AUC to `0.8381`** (`MEDIUM` phenotypic label noise) and `HIGH`-only (`16,923` isolates, `201 R`) **drops S1 AUC to `0.6668`** (omits NICD resistant enrichment), while external KM AUC stays ~`0.863–0.864` vs golden **`0.8682`**. Confirms keeping golden `11,868` training cohort! |
| **E19 Ship Decision** | [e19_ship_decision.py](eval/e19_ship_decision.py), `e19_ladder_summary`, `e19_km_veto` | Evaluates rungs `M0–M4` under pre-registered policy `D011`: **Retains `M0` (`LR-L2 F2`) + adopts `M2` (Epistatic Veto)** (`0` flips on KM cohort: `0` true `R` harmed) |
| **E24 Sequencing Panel Audit** | [panel_audit.py](eval/panel_audit.py), `e24_panel_coverage` | `729/866 R` carry a known core variant (`137 = 15.82%` invisible). Coverage ceilings: `WGS` / `Deeplex XL` **`84.18%`** (`100%` of known); `AmPORE-TB` **`79.56%`** (`94.51%` known, misses `pepQ` + `mmpL5/S5`); `Deeplex Myc-TB` & `ICMR-NIRT MinION` **`74.48%`** (`88.48%` known, misses `atpE`, `pepQ`, `mmpL5/S5` — **blind to `mmpL5` epistatic veto**) |
| **Ext-KM Validation** | [ext_validate.py](eval/ext_validate.py), [ext_km_validate.py](eval/ext_km_validate.py) | Independent `KMVALIDATION2025` (`n = 792`, `35 R`, **verified `0` overlap** with training; `L2=559`, `L4=198`, `mixed=20`, `L1=9`, `L3=6`; MEDIUM quality, undocumented CC): **Catalogue `firm = 0.7753`, `sens_firm = 0.7917` (`95% CI 0.595–0.908`), `spec_firm = 0.9881` (`95% CI 0.976–0.994`), `178 U` (`11 R`); Model `AUC = 0.8682`** |
| **Ext-Choi & Ext-Sobol** | [ext_validate.py](eval/ext_validate.py), `e_choi_inventory`, `e_sobol_inventory` | **Choi 2026 (Korea):** `49` accessions inventoried (uses non-WHO `>= 0.5` breakpoint; ENA `PRJNA1301050` genotypes blocked). **Sobol 2026 (South Africa):** `744` accessions inventoried (`MGIT 1.0`, matches NICD; ENA `PRJNA1257273` raw reads + supplement pDST counts blocked). **Zero accuracy numbers fabricated.** |
| **G7 & G8 Benchmarks** | [e18_head_to_head.py](eval/e18_head_to_head.py), [g8_context.py](eval/g8_context.py) | **Adlard-style shuffled CV vs patient-grouped CV (`g7_adlard`):** `0.7955` vs `0.7924` (`+0.0031` optimistic leakage). **WHO v2 matched (`g7_who_v2`):** WHO at `FRS 0.25` achieves `sens_firm = 0.7680` (`Discern LR ternary = 0.7347`). **500-rep patient bootstrap (`g8_evaluation_context`):** S1 catalogue sens `0.792 (0.760–0.824)`, spec `0.984 (0.981–0.986)`, Model AUC `0.909 (0.894–0.923)`, AUPRC `0.684 (0.647–0.719)` |

---

## 10. Complete File-by-File Repository Inventory

Every directory and active code/artifact file verified on disk in this workspace is cataloged below.

### 10.1 Root Files (`16` files)

| File | Purpose & Key Contents |
|---|---|
| [AGENTS.md](AGENTS.md) | Master engineering & scientific specification: mission, non-goals, split rules, GARC grammar, E01–E13 tolerances, API/UI/CLI specs |
| [DESIGN.md](DESIGN.md) | Frontend design tokens, palette (`#f7f9f8` surface, `#0f766e` accent, `#b91c1c` R, `#15803d` S, `#b45309` U), typography, and UI layout principles |
| [README.md](README.md) | Quick-start guide, installation, 5-command verification, capabilities, explicit non-claims |
| [CHANGELOG.md](CHANGELOG.md) | Chronological milestone & engineering changelog |
| [CODEBASE_GUIDE.md](CODEBASE_GUIDE.md) | This comprehensive zero-to-pro architecture, biology, ML, pipeline, and runbook guide |
| [config.yaml](config.yaml) | Global reproducible configuration (`seeds`, `cv`, `features`, `model.C=0.3`, `thresholds`, `catalogue`, `ui`, `paths`, `enhanced`) |
| [pyproject.toml](pyproject.toml) | PEP 517 build metadata (`discern` CLI console entry point, `pytest` `pythonpath = ["src"]`, package-data templates/static globs) |
| [requirements.txt](requirements.txt) | Exact pinned Python dependencies (`catomatic==0.2.3`, `piezo==0.9.2`, FastAPI, scikit-learn, pandas, pyarrow, uvicorn, pytest) |
| [Makefile](Makefile) | Four convenience targets: `make verify`, `make test`, `make docs`, `make app` |
| [Dockerfile](Dockerfile) | Multi-step slim Python 3.12 non-root (`discern`) offline container serving port `8000` with `--no-access-log` |
| [.dockerignore](.dockerignore) | Excludes raw datasets, caches, `.git`, and heavy scratch files from Docker context |
| [.gitignore](.gitignore) | Keeps raw data (`data/raw/`, `data/processed/`) and local artifacts untracked |
| [.gitattributes](.gitattributes) | Git line-ending / diff attributes |
| [serve.ps1](serve.ps1) | Windows PowerShell helper script to start the local FastAPI UI workbench |
| `build_discern_demo.py` | Standalone git-ignored `1,807`-line offline 4K60 animation/video renderer used for showcase media (non-runtime) |
| `discern.zip` | Git-ignored (`3.3 MB`) local archive snapshot |

### 10.2 Core Package Modules (`src/discern/` — `29` modules + `src/discern/api/` — `3` modules)

#### Core Genomics, Rules & ML Pipeline
| File | Lines | Key Symbols | Role |
|---|---|---|---|
| [src/discern/__init__.py](src/discern/__init__.py) | 3 | Package docstring & export init | Package namespace marker |
| [src/discern/grammar.py](src/discern/grammar.py) | 43 | `valid_mutation`, `suffix_of`, `classify` | GARC-style regex validator and parser (`IS_SYN`, `IS_NULL`, `is_stop`, `is_indel`, `is_prom`, `is_mis`, `pos`) |
| [src/discern/prep.py](src/discern/prep.py) | 80 | `load_samples`, `load_mutations`, `prepare`, `e01_counts` | Deduplicates CRyPTIC (`QUALITY==HIGH`) + NICD DST, inner-joins `GENOMES`, expands minor alleles, produces Parquet tables |
| [src/discern/splits.py](src/discern/splits.py) | 35 | `s1_folds`, `loso_folds`, `cross_source_folds`, `variant_set_keys` | Patient-grouped S1 (`SUBJID`), leave-one-site-out S2, cross-source S3, and variant-set S4 splits |
| [src/discern/catalogue.py](src/discern/catalogue.py) | 63 | `cat_muts`, `build_catalogue`, `_aggregate`, `apply_catalogue`, `who_as_is` | Tier A `catomatic` (`Binomial`, two-tailed, `background=0.1`, `strict_unlock=True`) + `piezo` builder & `R > U > S` aggregator |
| [src/discern/mechanism.py](src/discern/mechanism.py) | 224 | `load_cds`, `translate`, `first_stop_aa`, `region`, `_is_homopolymer`, `apply_indel`, `classify_truncating`, `variant_effects`, `veto_flags`, `apply_veto` | Translates `Rv0678` CDS frameshifts/stops, excludes `>=4`-bp homopolymers from `high_conf`, executes live `R -> U` epistatic pump veto |
| [src/discern/features.py](src/discern/features.py) | 51 | `sample_tables`, `vocab_from`, `design` | Extracts `F0` (`vocab >= 3` carriers), `F1` (`7` core region aggregates), and `F2` (`9` aggregates incl. `mmpL5_LoF` + `rv_x_L5LoF`) |
| [src/discern/model.py](src/discern/model.py) | 62 | `logit`, `fit_nested`, `score`, `thresholds`, `sens_at_spec` | Inner `GroupKFold` (`SUBJID`) + `LogisticRegression(C=0.3)` + Platt calibration (`C=1e6`) + Youden/NPV/PPV thresholds |
| [src/discern/runner.py](src/discern/runner.py) | 71 | `nested_oof`, `fit_nested_est`, `score_est`, `nested_oof_est` | Shared generic outer/inner nested cross-validation runner for arbitrary sklearn classifiers (`e05b`, `e21`) |
| [src/discern/prevalence.py](src/discern/prevalence.py) | 58 | `odds`, `adjust`, `brier`, `ece`, `prevalence_weights`, `ppv_npv`, `archived_predictive_values` | Odds-ratio Bayes probability rescaling, 10-bin quantile ECE/Brier metrics, weighted threshold selection, and PPV/NPV formula |
| [src/discern/decision.py](src/discern/decision.py) | 265 | `CatalogueEvaluationError`, `Predictor` | Live production inference coordinator: loads `models/lr_model/*` + `lof_effects.csv`, enforces fail-closed Tier A + veto + Tier B + 14 warnings |
| [src/discern/evidence.py](src/discern/evidence.py) | 32 | `EvidenceStore` | Loads `evidence_store.csv` and returns carrier counts, Wilson 95% CIs, and CRyPTIC vs NICD source breakdowns |
| [src/discern/metrics.py](src/discern/metrics.py) | 27 | `ternary_metrics` | Computes `firm` coverage, `sens_firm`, `spec_firm`, `U-as-S`, and `U-as-R` metrics across experiments |

#### Sequence Ingestion, Lab Diagnostics, Panel Audit & Longitudinal Analytics
| File | Lines | Key Symbols | Role |
|---|---|---|---|
| [src/discern/indel_canon.py](src/discern/indel_canon.py) | 106 | `apply_garc`, `del_matches_reference`, `hgvs_indel_to_garc`, `left_align`, `IndelIndex` | Verifies deletions against `498`-nt `RV0678_CDS`, translates HGVS `c.141_142insC` / `delG` to GARC, and canonicalizes DNA-equivalent indels |
| [src/discern/importers.py](src/discern/importers.py) | 185 | `hgvs_to_garc`, `_fraction`, `detect_and_parse_upload` | Auto-detects and parses Discern long CSV, TB-Profiler JSON, Deeplex Myc-TB CSV, and ONT AmPORE-TB TSV exports (`FRS`% -> fraction) |
| [src/discern/quality.py](src/discern/quality.py) | 382 | `check_csv_quality` | Privacy & upload hygiene gate: blocks clinical PHI headers, checks CSV structure, resolves duplicates, flags unknown/sub-LOD syntax |
| [src/discern/panels.py](src/discern/panels.py) | 205 | `PanelProfile`, `_parse_indel_pos`, `audit_sample_panel`, `compute_cohort_panel_coverage` | Defines all `5` sequencing assay profiles (`wgs`, `deeplex_myc_tb`, `deeplex_xl`, `ampore_tb`, `icmr_nirt_minion`) + E24 & live panel warnings |
| [src/discern/domains.py](src/discern/domains.py) | 405 | `DomainSegment`, `GeneArchitecture`, `build_domain_track`, `attach_domain_tracks` | H37Rv verified domain maps (`Rv0678` `165`aa, `atpE` `81`aa, `pepQ` `372`aa, `mmpL5` `964`aa, `mmpS5` `142`aa + `-50..-1` promoters) for UI track |
| [src/discern/label_shift.py](src/discern/label_shift.py) | 109 | `_mlls_em`, `estimate_prevalence_mlls`, `deduplicate_patient_probabilities` | Unsupervised Maximum Likelihood Label Shift (Saerens EM; `MIN_BATCH_N = 30`) estimating lab batch resistance prevalence (`pi_hat`) |
| [src/discern/longitudinal.py](src/discern/longitudinal.py) | 187 | `parse_timepoint_date`, `analyze_patient_timelines` | Tracks serial patient visits (`Day N` / ISO dates) and emits `DE_NOVO_VARIANT_EMERGENCE`, `RISING_SUBCLONE_TRAJECTORY`, `POLYCLONAL_RV0678_COMPETITION`, and `CLONAL_REPLACEMENT` |
| [src/discern/surveillance.py](src/discern/surveillance.py) | 113 | `_is_homopolymer_hotspot`, `batch_recurrence_audit` | Flags shared non-synonymous variants across `>= 2` distinct patients into `QC_CONTAMINATION_OR_ARTIFACT_RISK`, `RARE_VARIANT_WGS_ESCALATION`, or `RECURRENT_VARIANT_NOTICE` |

#### Research Archive, Documentation, CLI & Exploratory R&D Modules
| File | Lines | Key Symbols | Role |
|---|---|---|---|
| [src/discern/research.py](src/discern/research.py) | 286 | `UploadError`, `workspace`, `read_batch`, `Reports`, `Archive` | Thread-safe read-only loader for `results/*.json`, `results/*.csv`, `oof_predictions.parquet`, `demo/held_out_samples.csv`, and replay priority queue |
| [src/discern/results_io.py](src/discern/results_io.py) | 450 | `write_result`, `render_index`, `regenerate_all`, `migrate` | Structured JSON/CSV/Markdown report writer maintaining `results/index.json` and `results/INDEX.md` with versions & manifest hashes |
| [src/discern/documentation.py](src/discern/documentation.py) | 65 | `model_card` | Builds `/model-card` metadata & narrative strictly from registered evaluation JSON reports |
| [src/discern/cli.py](src/discern/cli.py) | 53 | `main` | `argparse` CLI entry point (`discern replay`, `batch`, `eval --all`, `verify`) |
| [src/discern/conformal.py](src/discern/conformal.py) | 104 | `bentkus_pvalue`, `certified_upper_bound`, `certified_thresholds`, `apply_policy` | Exploratory Bentkus / LTT finite-sample risk control audit (E14 — kept outside live calling) |
| [src/discern/shrinkage.py](src/discern/shrinkage.py) | 66 | `wilson`, `beta_prior_moments`, `variant_shrinkage` | Exploratory Empirical-Bayes beta-binomial variant smoothing (E14 — writes `models/lr_shrinkage/variant_shrinkage.csv`) |
| [src/discern/structure.py](src/discern/structure.py) | 194 | `grantham_distance`, `charge_delta`, `parse_pdb`, `sample_biophysical_features` | Parses `Rv0678_WT.pdb` for DNA proximity, 10Å Cα burial, Grantham, alpha4 helix & proline/glycine helix-breaker features (E08, E22) |
| [src/discern/voi.py](src/discern/voi.py) | 46 | `beta_entropy`, `expected_info_gain`, `variant_unlock`, `rank_sets` | Exploratory Value-of-Information expected Shannon entropy reduction for queue simulation (E15) |

#### HTTP Perimeter (`src/discern/api/` — `3` modules)
| File | Lines | Key Symbols | Role |
|---|---|---|---|
| [src/discern/api/__init__.py](src/discern/api/__init__.py) | 1 | Package docstring | Marks FastAPI subpackage |
| [src/discern/api/schemas.py](src/discern/api/schemas.py) | 54 | `Variant`, `PredictRequest` | Strict Pydantic input models (`gene` in 5 genes, `sample_id` regex `^[A-Za-z0-9_-]{1,40}$`, `prevalence` `[0.001, 0.5]`, `frs` `[0, 1]`, max `64` variants, rejects invalid GARC) |
| [src/discern/api/app.py](src/discern/api/app.py) | 634 | `UploadedBatch`, `lifespan`, `research_header`, 21 HTTP handlers | FastAPI gateway, CSP/no-store middleware, owner cookie ACL, 16-entry RAM batch LRU, JSON API + Jinja SSR workbench |

### 10.3 Offline Server-Rendered UI (`src/discern/ui/` — `14` templates + `3` static files)

| Category | Exact Files on Disk | Role |
|---|---|---|
| **Templates (`14`)** | [base.html](src/discern/ui/templates/base.html), [navigation.html](src/discern/ui/templates/navigation.html), [assay_options.html](src/discern/ui/templates/assay_options.html), [home.html](src/discern/ui/templates/home.html), [result.html](src/discern/ui/templates/result.html), [queue.html](src/discern/ui/templates/queue.html), [patient_timeline.html](src/discern/ui/templates/patient_timeline.html), [priority.html](src/discern/ui/templates/priority.html), [performance.html](src/discern/ui/templates/performance.html), [panels.html](src/discern/ui/templates/panels.html), [model_card.html](src/discern/ui/templates/model_card.html), [about.html](src/discern/ui/templates/about.html), [table.html](src/discern/ui/templates/table.html), [error.html](src/discern/ui/templates/error.html) | Self-contained Jinja2 templates (no inline scripts, no external fonts/CDNs; mandatory research-use banner in `base.html`) |
| **Static (`3`)** | [app.css](src/discern/ui/static/app.css), [app.js](src/discern/ui/static/app.js), [discern.svg](src/discern/ui/static/discern.svg) | Content-hashed (`asset_url` SHA-256 prefix cache buster), CSP-compliant local styling, interactive prevalence slider, SVG gene/domain lollipop tracks, and brand icon |

### 10.4 Evaluation, Build & Verification Suite (`eval/` — `35` scripts)

| Group | Scripts | Purpose |
|---|---|---|
| **Pipeline Runners & Builders** | [run_all.py](eval/run_all.py), [verify.py](eval/verify.py), [build_production.py](eval/build_production.py), [make_manifest.py](eval/make_manifest.py), [generate_docs.py](eval/generate_docs.py) | Orchestrates full reproduction, verifies all 14 acceptance tolerances without re-training, freezes `models/lr_model/*`, hashes raw inputs, and auto-generates Markdown docs from JSON |
| **Baseline & Acceptance (`E01–E13`)** | [e01_prep.py](eval/e01_prep.py), [e02_who.py](eval/e02_who.py), [e03_catalogue_cv.py](eval/e03_catalogue_cv.py), [e04_lr_f2.py](eval/e04_lr_f2.py), [e05_ablation.py](eval/e05_ablation.py), [e06_cross_source.py](eval/e06_cross_source.py), [e07_loso.py](eval/e07_loso.py), [e08_novel_variant.py](eval/e08_novel_variant.py), [e09_hybrid.py](eval/e09_hybrid.py), [e10_prevalence_shift.py](eval/e10_prevalence_shift.py), [e11_imbalance.py](eval/e11_imbalance.py), [e12_priority.py](eval/e12_priority.py), [e13_ppv_npv.py](eval/e13_ppv_npv.py) | Generates exact data prep counts, WHO baselines, Tier A CV, Tier B nested S1/S2/S3/S4 metrics, ECE shift checks, U-queue priorities, and PPV/NPV tables |
| **Extended Audits & Novelty (`E05b–E24`)** | [e05b_model_comparison.py](eval/e05b_model_comparison.py), [e14_conformal.py](eval/e14_conformal.py), [e15_voi.py](eval/e15_voi.py), [e16_mechanism.py](eval/e16_mechanism.py), [e17_mic_audit.py](eval/e17_mic_audit.py), [e18_expanded_training.py](eval/e18_expanded_training.py), [e18b_high_only.py](eval/e18b_high_only.py), [e18_head_to_head.py](eval/e18_head_to_head.py), [e19_ship_decision.py](eval/e19_ship_decision.py), [e21_tuned_comparison.py](eval/e21_tuned_comparison.py), [e22_biophysics_full_cohort.py](eval/e22_biophysics_full_cohort.py), [e23_novel_pipeline.py](eval/e23_novel_pipeline.py), [panel_audit.py](eval/panel_audit.py), [g8_context.py](eval/g8_context.py) | Runs candidate comparisons (`D013`), LTT conformal / shrinkage, Snobre LoF + epistatic veto (`M2`), MIC noise, CRyPTIC v3.4 expansion tests, panel blind-spot audit, and 500-rep bootstraps |
| **External Validation (`KM`, `Choi`, `Sobol`)** | [ext_validate.py](eval/ext_validate.py), [ext_km_validate.py](eval/ext_km_validate.py), [km_cohort.py](eval/km_cohort.py) | Builds & checks zero-overlap CRyPTIC v3.4 `KMVALIDATION2025` cohort (`792` isolates) and audits accession gaps for Korea (`49`) & SA (`744`) |

### 10.5 Models, Demo Data, Docs, Results, Data & Interactive `.archify` Suite

| Folder | Exact Contents | Role |
|---|---|---|
| **models/ (`7` files)** | [models/lr_model/bdq_lr.joblib](models/lr_model/bdq_lr.joblib), [catalogue_bdq.csv](models/lr_model/catalogue_bdq.csv), [catalogue_version.json](models/lr_model/catalogue_version.json), [evidence_store.csv](models/lr_model/evidence_store.csv), [metadata.json](models/lr_model/metadata.json); [models/lr_mechanism/lof_effects.csv](models/lr_mechanism/lof_effects.csv); [models/lr_shrinkage/variant_shrinkage.csv](models/lr_shrinkage/variant_shrinkage.csv) | Frozen `120`-feature L2 LR + Platt bundle, `330`-rule `piezo` CSV, `698`-variant evidence table, `142`-variant Snobre LoF lookup (`119` `high_conf` veto targets), and exploratory shrinkage table |
| **demo/ (`3` files)** | [held_out_samples.csv](demo/held_out_samples.csv), [example_batch.csv](demo/example_batch.csv), [longitudinal_example.csv](demo/longitudinal_example.csv) | `43` variant rows across `12` bundled replay isolates, `4`-isolate example batch CSV, and `6`-visit serial patient demo (`PATIENT_A` sweep, `PATIENT_B` stable) |
| **docs/ (`7` files)** | [DECISIONS.md](docs/DECISIONS.md), [DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md), [GLOSSARY.md](docs/GLOSSARY.md), [MODEL_CARD.md](docs/MODEL_CARD.md), [PROGRESS.md](docs/PROGRESS.md), [RESULTS.md](docs/RESULTS.md), [assets/discern-logo.svg](docs/assets/discern-logo.svg) | Decision log (`D001–D013+`), generated model card/results tables, plain-English glossary, 5-minute demo script |
| **results/** | [results/index.json](results/index.json), [results/INDEX.md](results/INDEX.md), [results/oof_predictions.parquet](results/oof_predictions.parquet), plus `approaches/` & `models/` subdirectories (`49` registered JSON entries + standalone `panel_audit/e24_panel_coverage`) | Immutable experiment ledger, S1 held-out replay predictions (`11,868` rows), and summary Markdown/CSV artifacts |
| **data/** | [data/choi_runs.tsv](data/choi_runs.tsv), [data/sobol_runs.tsv](data/sobol_runs.tsv), `data/raw/` (`MANIFEST.json`, `tb-bdq-cat-main/`, `tb-bdq-cat.tar.gz`, optional local cohorts), `data/processed/` (`samples.parquet`, `mutations.parquet`, `s1_folds.npy`, `rv0678_cds.fasta`, `expanded_*.parquet`), `data/external_cryptic_v34/` (`KM` parquet & metadata) | Raw MIT datasets, checksum manifest, git-ignored processed Parquet intermediates, external cohort tables |
| **`.archify/suite/` (`7` HTML files)** | [index.html](.archify/suite/index.html), [overview.html](.archify/suite/overview.html), [overview.story.html](.archify/suite/overview.story.html), [auth-and-core-flow.sequence.html](.archify/suite/auth-and-core-flow.sequence.html), [state-and-pipelines.dataflow.html](.archify/suite/state-and-pipelines.dataflow.html), [schema.erd.html](.archify/suite/schema.erd.html), [repo.analysis.html](.archify/suite/repo.analysis.html) | Connected offline interactive HTML learning suite (System Overview, Interactive Narrated Story, Sequence Diagram, Dataflow, ER Schema, and 3D Repo Dependency Analysis) |

### 10.6 Test Suite (`tests/` — `15` files, `98` tests collected)

| Test File | What It Guarantees |
|---|---|
| [test_archive_checks.py](tests/test_archive_checks.py) | Verifies E01 exact counts, zero train/test leakage, `SUBJID` patient grouping across folds, pooled OOF calibration error `< 0.03`, Bayes prevalence identity, E04 determinism |
| [test_backend_api_wiring.py](tests/test_backend_api_wiring.py) | Tests live `/predict` calls (`141_ins_c -> R`, invalid gene `HTTP 422`), `/evidence`, `/health`, CSP headers, mandatory banners, and `--no-access-log` privacy |
| [test_backend_hardening.py](tests/test_backend_hardening.py) | Audits CSV size bounds, cookie owner isolation on uploaded batches, malformed inputs, fail-closed errors |
| [test_batch_recurrence.py](tests/test_batch_recurrence.py) | Validates outbreak/cluster escalation & homopolymer contamination flags (`>= 2` distinct patients) across batch CSVs |
| [test_e21_tuned_comparison.py](tests/test_e21_tuned_comparison.py) | Verifies D013 head-to-head tuned comparison runner and ranking logic |
| [test_explorer.py](tests/test_explorer.py) | Smoke-tests all UI HTML routes (`/`, `/result`, `/queue`, `/priority`, `/performance`, `/panels`, `/model-card`, `/about`) and HTML research banners |
| [test_importers_and_reflex.py](tests/test_importers_and_reflex.py) | Verifies TB-Profiler JSON, Deeplex CSV, ONT AmPORE-TB TSV auto-detection, HGVS normalization, and clinical reflex strings |
| [test_indel_canon.py](tests/test_indel_canon.py) | Verifies reference deletion matching, left-alignment, and exact cross-nomenclature matching (`141_ins_c` vs `c.141_142insC`) |
| [test_label_shift.py](tests/test_label_shift.py) | Tests unsupervised MLLS EM prevalence convergence, patient deduplication, and non-degeneracy |
| [test_longitudinal.py](tests/test_longitudinal.py) | Verifies date parsing (`Day N`, ISO/US), `S->U->R` resistance emergence detection, and multi-patient sorting |
| [test_novelty_biophysics_and_epistasis.py](tests/test_novelty_biophysics_and_epistasis.py) | Tests `structure.py` Grantham/alpha4/helix/burial/DNA calculations, Snobre late stops, homopolymer exclusion, and `mmpL5` epistatic veto gating (`R -> U`) |
| [test_panels.py](tests/test_panels.py) | Audits panel coverage ceilings, missing loci, LoD checks, and nanopore homopolymer flags across `5` profiles |
| [test_upload_integration.py](tests/test_upload_integration.py) | End-to-end form POST integration across `/review`, `/queue`, and `/patient/{id}` with cookie session persistence |
| [test_upload_quality_and_live_scoring.py](tests/test_upload_quality_and_live_scoring.py) | Tests PHI header blocking, CSV hygiene grading (`A/B/C/Fail`), and live multi-assay batch scoring |
| [test_verify.py](tests/test_verify.py) | Unit tests for `eval/verify.py` tolerance checker, tamper detection, and failure Markdown output |

---

## 11. Developer & Lab Runbook, CLI/API Reference & Plain-English FAQ

### 11.1 Everyday Setup, Verification & Serving Commands

> **Environment Tip (Windows / Conda):** Run all commands with the `discern` Conda Python interpreter (`C:\Users\shaah\miniconda3\envs\discern\python.exe` on Windows, or your activated `.venv` / Conda `python` on Linux/macOS) rather than bare system `python` if dependencies like `fastapi`, `piezo`, or `pyarrow` are isolated inside that environment.

```powershell
# 1. Verify all 14 acceptance tolerances against saved results/ (fast, no retraining)
C:\Users\shaah\miniconda3\envs\discern\python.exe eval/verify.py

# 2. Run the full 98-test automated pytest suite
C:\Users\shaah\miniconda3\envs\discern\python.exe -m pytest tests/ -q

# 3. Regenerate docs/MODEL_CARD.md and docs/RESULTS.md from results/*.json (never edit numbers by hand)
C:\Users\shaah\miniconda3\envs\discern\python.exe eval/generate_docs.py

# 4. Launch the offline FastAPI + Jinja web UI on localhost:8000 (strictly no access logs!)
C:\Users\shaah\miniconda3\envs\discern\python.exe -m uvicorn discern.api.app:app --app-dir src --host 127.0.0.1 --port 8000 --no-access-log

# 5. Optional: rebuild production artifacts (models/lr_model/*) and re-run entire E01–E13 eval suite
C:\Users\shaah\miniconda3\envs\discern\python.exe eval/build_production.py
C:\Users\shaah\miniconda3\envs\discern\python.exe eval/run_all.py

# 6. Docker offline container build & run (matches Dockerfile)
docker build -t discern .
docker run --rm -p 8000:8000 discern
```

### 11.2 CLI Subcommands (`src/discern/cli.py`, `4` Subcommands)

Installed as the `discern` console script via [pyproject.toml](pyproject.toml):

| Command | Example | What It Does |
|---|---|---|
| `discern replay` | `discern replay --sample-id site.01.subj.DR0031.lab.DR0031.iso.1` | Prints JSON with saved out-of-fold (`S1`) catalogue call, Tier B probability, fold, and mutations from `Archive.replay` |
| `discern batch` | `discern batch demo/held_out_samples.csv out.csv` | Validates uploaded IDs (`<= 16 KB`), joins archived held-out `U`/replay queue rows, writes ranked CSV |
| `discern eval --all` | `discern eval --all` | Runs `eval/run_all.py` end-to-end across raw data prep, splits, baselines, Tier A, Tier B, and E13 |
| `discern verify` | `discern verify` | Runs `eval/verify.py` and exits non-zero if any registered `expected ± tolerance` check fails |

### 11.3 Complete FastAPI Route Inventory (`src/discern/api/app.py`, `21` HTTP Route Handlers + Middleware)

| Method & Path | Handler | Purpose & Key Contract Details |
|---|---|---|
| Middleware | `research_header` | Sets `X-Research-Use: Research use only...`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self'`, and `Cache-Control: no-store` on `POST`/sensitive routes |
| `GET /health` | `health` | Returns status `ok`, `mode`, versions, data manifest SHA-256, and `BANNER` |
| `GET /` | `home` | Offline homepage workbench: Replay dropdown (`held_out_samples.csv`), CSV/paste uploader (`TB-Profiler`/`Deeplex`/`AmPORE-TB`/`Discern`), assay & prevalence controls |
| `POST /review` | `review` | Scores a single isolate or multi-sample upload in RAM (no disk write), stores in owner-scoped `UploadedBatch` LRU cache (`max 16`), redirects/renders result |
| `POST /queue` | `queue_import` | Scores multi-sample upload, runs MLLS EM prevalence estimate + batch recurrence + longitudinal timelines, renders ranked `/queue?batch=<id>` |
| `POST /longitudinal-example` | `open_longitudinal_example` | Loads bundled `demo/longitudinal_example.csv` into an illustrative RAM `UploadedBatch` and opens the queue/timeline demo |
| `GET /result` | `result` | Renders detailed sample report (`call`, evidence cards with Wilson CIs, 5-gene SVG domain lollipop track, warnings, clinical reflex, prevalence PPV/NPV adjuster) for replay or batch sample |
| `GET /queue` | `queue` | Displays priority lab queue sorted descending by `probability_at_prevalence` (filterable by `scope`, supports `?download=true` CSV export) |
| `GET /patient/{patient_id}` | `patient_timeline_view` | Renders HTML serial-isolate timeline for a patient (`PATIENT_A`, etc.) inside an uploaded batch |
| `GET /api/patient/{patient_id}` | `api_patient_timeline` | JSON representation of a patient's chronological isolate visits, FRS sweeps, and `S -> U -> R` transitions |
| `GET /priority` | `priority` | Paginated (`?page=1`) variant-priority list from E12 showing top unresolved variant sets (`c-11a`, `G197R`, etc.) |
| `GET /performance` | `performance` | Renders all registered tables and metrics from `results/` with confidence intervals and caveats |
| `GET /panels` | `panels_page` | Renders `E24` sequencing-assay comparison (`WGS`, `Deeplex`, `Deeplex XL`, `AmPORE-TB`, `ICMR-NIRT MinION`) |
| `GET /model-card` | `card` | Renders `docs/MODEL_CARD.md` / JSON provenance metadata in HTML |
| `GET /about` | `about` | Plain-English explanation of two-tier rules, research-use boundary, and data privacy guarantees |
| `GET /replay/{sample_id}` | `replay` | JSON API returning held-out S1 cross-validated replay score & variants |
| `GET /evidence/{gene}/{mutation}` | `evidence` | JSON API returning Wilson CI carrier statistics + CRyPTIC/NICD split + Snobre LoF annotation (`404` if unseen) |
| `POST /predict` | `predict_api` | Strict Pydantic JSON endpoint (`PredictRequest`); runs full live `Predictor.predict()` (`Tier A + Veto + Tier B + Panel Audit + Reflex`); returns `422` on invalid gene/grammar |
| `POST /batch` | `batch` | Raw CSV upload (`<= 16 KB`) checked against `UploadError`; returns ranked held-out archive queue CSV (`Content-Disposition: attachment`) |
| `GET /replay-samples.csv`, `/example.csv`, `/longitudinal-example.csv` | Helper CSV downloads | Serves bundled CSV templates/examples (`demo/example_batch.csv`, `demo/longitudinal_example.csv`, replay roster) |

---

### 11.4 Plain-English Developer & Scientist FAQ

1. **Wait — why does the Epistatic Veto (`mmpL5`/`mmpS5` LoF) downgrade `Rv0678` `R` to `U` ("Send for lab test") instead of `S` ("Susceptible")?**
   Because short-read WGS without long-read phasing cannot prove `cis` linkage on the same bacterium (as opposed to two subpopulations inside one sputum sample), and in vivo compensatory mechanisms can vary. Downgrading `R -> U` prevented **`39` false-positive `R` calls in S1** (`+0.37%` specificity) and **`39` false-positive `R` calls in `NICD->CRyPTIC` with `0` true resistant strains harmed**, while safely routing ambiguous pump-knockout cases to confirmatory phenotypic DST instead of prematurely clearing a patient for BDQ.

2. **Why did Discern keep a simple `120`-feature L2 Logistic Regression (`F2`) instead of tuned Random Forest (`RF_tuned`) or Histogram Gradient Boosting (`HGB_tuned`)?**
   Under pre-registered model selection rule `D013` ([e21_comparison/results.json](results/approaches/head_to_head/e21_comparison/results.json)), a challenger must improve patient-grouped S1 AUC by `> +0.005` **and** remain non-inferior on external `KM` data. `RF_tuned` only gained `+0.0018` on S1 while losing `-0.0007` on KM; `HGB_tuned` gained `+0.0210` on KM while dropping `-0.0028` on S1. Calibrated `LR-L2` generalizes evenly (`0.9085` S1, `0.8682` KM), preserves additive variant/domain log-odds interpretability, and scores in sub-millisecond time.

3. **Why does `Rv0678@c-11a` (`147` total carriers!) stay `U` ("Send for lab test") instead of being called `S` or `R`?**
   `c-11a` sits `-11` nt upstream in the promoter and increases basal `Rv0678` transcription mildly — it pushes MIC right onto the borderline zone, yielding `25.85%` crude resistance overall (`8.82%` among S1 U isolates). Because its exact binary Binomial test against `10%` background does not firmly clear catalogue thresholds across heterogeneous assays, Tier A calls it `U`, and Tier B ranks its `102` unresolved S1 carriers (`~27.8th` percentile) below high-risk truncations in the lab queue (`E12`).

4. **Why does Discern refuse to make Indian lineage sensitivity claims?**
   While CRyPTIC includes an Indian collection site (`SITEID 5`), that site contains almost no bedaquiline-resistant isolates (`< 25` positives threshold per `E07`), and `KMVALIDATION2025` contains only `9` Lineage 1 and `6` Lineage 3 isolates (`4` R total in L1) under undocumented `MEDIUM`-quality assays. Therefore any accuracy percentage quoted specifically for Indian MTB lineages would be scientifically underpowered (`Rule 0` non-goal + `E07`/`E_KM` caveats).

5. **When I pick a sample from the Replay dropdown on `/`, does Discern run the production model on it?**
   **No!** Replay mode explicitly queries `Archive.replay()` (`results/oof_predictions.parquet`), which holds the **out-of-fold cross-validation (`S1`)** catalogue call and model score computed when that patient's `SUBJID` was completely held out from training. Live predictions (`/predict`, `/review`, `/queue`) run `Predictor.predict()` trained on all `11,868` public isolates — and every screen labels the provenance clearly (`"held-out in cross-validation"` vs `"model trained on all public data"`).

6. **Why does `--no-access-log` matter, and how does Discern protect patient privacy during batch CSV uploads?**
   Genomic sample IDs or accidentally included metadata headers (`patient_name`, `mrn`, `dob`, `hospital`) constitute Protected Health Information (PHI). FastAPI runs without HTTP request-body logging (`--no-access-log`), `quality.py` rejects uploads containing private PHI column headers before parsing completes, uploaded CSVs never touch disk (`UploadedBatch` stays in a max-16 RAM LRU dict protected by an `HttpOnly` owner cookie), and every error handler avoids echoing raw request bodies.

7. **Can Tier B or MLLS ever change `R`, `S`, or `U` in production?**
   **Never.** `Predictor.predict()` fixes `call` from Tier A (`piezo` + optional `apply_veto()`). `MLLS` only estimates a suggested batch prevalence slider value (`pi_hat`) on `/queue`, and Tier B only supplies calibrated probabilities, queue percentiles, and `MODEL_DISAGREES` warnings.

8. **What happens if a sample carries no mutations at all — is it guaranteed to be BDQ-susceptible?**
   No. In the `11,868`-isolate training cohort, **`137 / 866` resistant isolates (`15.82%`)** harbor zero retained variants in `Rv0678`, `atpE`, or `pepQ` (`E24`). That represents an upper bound (`84.18%` even with perfect 5-locus WGS) caused by non-canonical loci, phenotypic borderline noise, or coverage dropouts — which is why `NO_VARIANT_INVISIBLE_RESISTANCE_POSSIBLE` always fires on wild-type `S` calls.
