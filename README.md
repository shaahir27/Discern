<p align="center">
  <img src="src/discern/ui/static/discern-mark.svg" alt="Discern logo" width="72" height="72" />
</p>

<h1 align="center">Discern</h1>

<p align="center">
  Reads bedaquiline resistance in <em>Mycobacterium tuberculosis</em> from DNA variants.<br />
  A catalogue makes the call. A calibrated model ranks the uncertain ones. Nothing is guessed.
</p>

<p align="center">
  <a href="#what-it-does">What it does</a> &middot;
  <a href="#verified-numbers">Verified numbers</a> &middot;
  <a href="#architecture">Architecture</a> &middot;
  <a href="#how-it-works-component-by-component">Component walkthrough</a> &middot;
  <a href="#run-it">Run it</a> &middot;
  <a href="#what-it-cannot-do">What it cannot do</a>
</p>

---

> [!NOTE]
> **Research use only.** Discern is not a diagnostic device and does not recommend treatment. Every
> call it shows is a catalogue interpretation of sequence data. Real decisions still need phenotypic
> drug-susceptibility testing and a clinician, in line with national TB guidelines.

---

## What it does

Bedaquiline is the backbone of the modern all-oral TB regimens. Growing the bacterium in culture and
testing it directly (MGIT) gives a trustworthy answer, but it takes six to eight weeks. Sequencing is
far faster — the hard part is turning a list of DNA variants into a call you can act on. The cost of
being wrong is lopsided: label a harmless variant "resistant" and a patient is pulled off their best
drug onto a longer, more toxic regimen; label a real resistance "susceptible" and the regimen fails.

So Discern returns one of three things for an isolate, and it is deliberate about which:

- **Resistant** — a catalogue-documented resistance variant is present.
- **Susceptible** — only documented-benign variants or wild-type sequence.
- **Send for lab test** — the variants are novel, rare, low-frequency, or contradictory. Discern does
  not guess; it routes the isolate to culture and ranks the queue by how much a lab would learn from
  testing it.

Two rules hold everywhere in the system:

1. **The catalogue makes the final call.** The machine-learning model never overrides it. The model
   only produces a calibrated probability and a rank for the "send for lab test" pile.
2. **No guessing on novel variants.** If a variant is not in the evidence base, it is not called
   resistant — it is referred.

Discern runs entirely offline. There are no network calls at runtime, no telemetry, and request
payloads are never logged. It is built for an air-gapped reference lab or a district server.

---

## Verified numbers

Every figure below is read from the frozen result files under `results/`; the source is cited per row.
None of these numbers are typed by hand into the app or this document.

| What | Result | Source |
| :-- | :-- | :-- |
| Training data | 11,868 isolates, 866 resistant (CRyPTIC high-quality + NICD South Africa) | `results/approaches/data_prep/e01_prep` |
| Catalogue call, patient-grouped cross-validation | sensitivity **0.792**, specificity **0.984**, firm accuracy 0.944; refers 661 to lab (206 of them resistant) | `results/approaches/catalogue/e03_s1_catalogue_cv` |
| Model discrimination, patient-grouped cross-validation | AUC **0.909**, AUPRC 0.684, from 120 features | `results/models/lr_model/e04_s1_patient_cv` |
| External cohort (KM: 792 isolates, 35 resistant, never trained on) | catalogue sensitivity 0.792, specificity 0.988; model AUC 0.868 | `results/approaches/external_km/e_km_validation` |
| WHO v2 catalogue, same data, applied as-is | sensitivity 0.801, specificity 0.981 (at FRS &ge; 0.1) | `results/approaches/who_baseline/e02_who_as_is_frs0.1` |
| Acceptance gate | 14 / 14 pre-registered checks pass | `eval/verify.py` |

The model's AUC matches the catalogue; it does not beat it, and Discern does not claim to beat the WHO
catalogue. That is by design — the model is not here to out-call the catalogue. It is here to rank the
unresolved isolates and to put a calibrated probability next to each call.

What a call is worth depends on how common resistance is where you are using it. These are Bayes
estimates at an assumed prevalence, using the cross-validated catalogue sensitivity and specificity —
not guarantees:

| Resistance prevalence | Catalogue PPV | Catalogue NPV | Model PPV | Model NPV |
| :-- | :-- | :-- | :-- | :-- |
| 1% | 0.333 | 0.998 | 0.144 | 0.998 |
| 2% | 0.502 | 0.996 | 0.253 | 0.996 |
| 5% | 0.722 | 0.989 | 0.466 | 0.991 |
| 10% | 0.846 | 0.977 | 0.648 | 0.981 |

Read the top-left cell honestly: at 2% prevalence, roughly half of "resistant" calls are false alarms.
That is a property of low prevalence, not a defect in the model — and it is exactly why uncertain
isolates are referred to culture instead of being called. Source: `results/approaches/predictive_values/e13_ppv_npv`.

---

## Architecture

### The whole system on one page

Everything in one picture: the three ways in, the security checks, intake, the offline scoring core,
the lab workspace, administration and local storage. Each box names the file that does the work.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"wrappingWidth": 330}}}%%
flowchart TD
    BROWSER["<b>Browser interface</b> (ui/templates, i18n/)<br/>English, Telugu and Hindi, with a switch<br/>Alerts shown as icon, colour and word, with a buzzer and spoken voice<br/>5-step first-run guide; works on a 360 px phone screen"]
    PROG["<b>Programs</b>: REST API<br/>/predict, /batch, /api/lab/...<br/>with a Bearer token"]
    CMD["<b>Command line</b><br/>discern replay, batch, eval, verify<br/>(local, no web server)"]

    subgraph GATE["Security layer (login on, the default): every web request passes these checks in order (lab/ratelimit.py, lab/auth.py, lab/schemas.py)"]
        direction LR
        RL["<b>1. Rate limit</b> per client<br/>sign-in, scoring and saving, and other<br/>requests each have a limit<br/>too many: 429 with Retry-After"]
        SI["<b>2. Signed in?</b> session cookie or token<br/>open without it: landing page, login,<br/>health check, language switch<br/>otherwise 401; a browser is sent to login"]
        RO["<b>3. Role and same-site check</b><br/>technician, reviewer or admin<br/>wrong role: 403; cross-site form post: 403<br/>both are written to the audit log"]
        VAL["<b>4. Strict input validation</b><br/>unknown fields refused<br/>rejected input is<br/>not echoed back"]
        RL --> SI --> RO --> VAL
    end

    subgraph INTAKE["Intake: paste or upload a variant table or a VCF"]
        direction LR
        IMP["<b>Detect and read</b><br/>CSV, TSV or VCF<br/>(importers.py, vcf.py)"]
        QC["<b>Quality checks and variant grammar</b><br/>unknown or invalid rows are flagged<br/>(quality.py, grammar.py)"]
        IMP --> QC
    end

    subgraph CORE["Offline scoring core: runs on a CPU, nothing leaves this computer"]
        direction TB
        FROZEN["<b>Read-only, loaded at start-up</b><br/>models/ (model, catalogue, evidence tables)<br/>results/ (saved cross-validation records); config.yaml"]
        subgraph ENGINE["Predictor (decision.py)"]
            direction LR
            TA["<b>Tier A: the catalogue decides the call</b><br/>Resistant, Susceptible or Send for lab test<br/>(catalogue.py, mechanism.py)"]
            EV["<b>Evidence card</b> for each variant<br/>(evidence.py)"]
            TB["<b>Tier B: probability, queue rank, warnings</b><br/>calibrated model; never changes the call<br/>(features.py, model.py, prevalence.py)"]
            TA ~~~ EV ~~~ TB
        end
        REPLAY["<b>Replay lane</b><br/>saved held-out records<br/>from cross-validation<br/>(research.py)"]
        FROZEN -.-> ENGINE
        FROZEN -.-> REPLAY
    end

    RESULT["<b>Result</b> (page or JSON): the call, the probability at the lab's prevalence, evidence and warnings<br/>The research-use banner is on every page, report and response"]

    subgraph LAB["Lab workspace: samples saved from signed-in uploads (lab/service.py, lab/routes.py)"]
        direction LR
        QUEUE["<b>Priority queue</b><br/>Send-for-lab-test samples<br/>ranked by probability"]
        REVIEW["<b>Review</b> (reviewer or admin)<br/>accept the call, or override it with a reason<br/>the system call is never rewritten"]
        PDF["<b>PDF lab report</b> (any signed-in role)<br/>one per sample, made offline with ReportLab<br/>includes the review history<br/>(lab/report_pdf.py)"]
        QUEUE --> REVIEW
        REVIEW ~~~ PDF
    end

    subgraph ADMIN["Administration: admin only"]
        direction LR
        USERS["<b>Users and roles</b><br/>create, change, disable<br/>passwords hashed with bcrypt<br/>(lab/passwords.py)"]
        AUDV["<b>Audit log page</b><br/>read the log and<br/>run the tamper check"]
        USERS ~~~ AUDV
    end

    subgraph STORE["Local storage: one SQLite file (lab/store.py, lab/crypto.py)"]
        direction LR
        KEYS["<b>.env key file</b>, kept out of git<br/>(lab/settings.py)<br/>secret key and data key<br/>the app will not start without them"]
        DATA["<b>Samples and reviews</b><br/>sealed with AES-256-GCM<br/>sample IDs kept only as keyed hashes<br/>also: user accounts (bcrypt hashes)<br/>and revoked session tokens"]
        AUDIT["<b>Audit log</b>: who, when, action, outcome<br/>logins, refusals, rate-limit hits, uploads,<br/>reviews, report downloads, user changes<br/>details sealed; each row chained to the<br/>one before with a keyed hash"]
        KEYS -.->|"unlock"| DATA
        DATA ~~~ AUDIT
    end

    BROWSER --> GATE
    PROG --> GATE
    GATE -->|"uploads"| INTAKE
    GATE -.->|"replay a held-out record"| CORE
    CMD -.->|"no login: local only"| CORE
    INTAKE --> CORE
    CORE --> RESULT
    RESULT -->|"signed-in uploads are saved"| LAB
    LAB <--> STORE
    ADMIN <--> STORE

    classDef client fill:#f1f5f9,stroke:#64748b,color:#0f172a;
    classDef secure fill:#fffbeb,stroke:#b45309,color:#451a03;
    classDef engine fill:#ecfdf5,stroke:#047857,color:#022c22;
    classDef lab fill:#eff6ff,stroke:#1d4ed8,color:#172554;
    classDef store fill:#f5f3ff,stroke:#6d28d9,color:#2e1065;
    class BROWSER,PROG,CMD client;
    class RL,SI,RO,VAL secure;
    class IMP,QC,TA,TB,EV,REPLAY,RESULT engine;
    class QUEUE,REVIEW,PDF,USERS,AUDV lab;
    class DATA,AUDIT,KEYS,FROZEN store;
```

Static copies for slides and print, drawn from the same source ([`architecture.mmd`](docs/assets/architecture.mmd)):
[SVG](docs/assets/architecture.svg) and [PNG](docs/assets/architecture.png).

How to read it:

- **Grey** boxes are the three ways in. The command line is local only, so it goes straight to the scoring core
  and never touches the web security layer. Browser and program requests both pass the amber layer first.
- **Amber** is the security layer, in order: rate limit, signed-in check, role and same-site check, strict input
  validation. Refusals from steps 1 and 3 are written to the audit log.
- **Green** is the offline scoring core. The catalogue (Tier A) decides the call; the model (Tier B) only adds a
  probability, a queue rank and warnings, and never changes the call. Nothing leaves the computer.
- **Blue** is the lab workspace (queue, review, PDF report) and the admin-only pages.
- **Purple** is storage: one local SQLite file whose samples and reviews are sealed with AES-256-GCM, the key
  file that unlocks it (kept out of git), and the audit log, whose rows are chained with a keyed hash so an edit
  or a deleted row can be detected.
- Solid arrows are the normal path. Dotted arrows are read-only loads, the replay of saved held-out records, and
  the local-only command line.

### Inside the scoring engine

The diagram below zooms into the green boxes. It is the runtime, drawn from the actual code. Solid arrows are
the live prediction path; dashed arrows are read-only loads at startup and the separate replay lane. The whole
thing runs in one process, offline.

```mermaid
flowchart TD
    subgraph ENTRY["Entrypoints"]
        UI["Web UI: home, result, queue, performance"]
        API["REST API: POST /predict, /batch, GET /evidence"]
        CLI["Command line: discern batch, discern replay"]
    end

    VALID["Validate request: allowed genes, grammar, FRS 0 to 1, prevalence 0.1 to 50%"]
    UI -->|"live isolate"| VALID
    API -->|"live isolate"| VALID

    PARSE["Predictor (decision.py): parse variant grammar (grammar.py)"]
    VALID --> PARSE

    CAT["Tier A Catalogue authority (catalogue.py with piezo)"]
    VETO{"Pump-damage veto? (mechanism.py)"}
    DOWN["Downgrade R to U"]
    KEEP["Keep catalogue call"]
    AGG["Combine R over U over S (catalogue.py)"]
    FLAGS["Attach warnings and evidence cards (decision.py, evidence.py)"]

    FEAT["Build 120-feature F2 vector (features.py)"]
    MODEL["Tier B LR + Platt: ranks, never decides (model.py)"]
    PREV["Rescale to clinic prevalence + PPV/NPV (prevalence.py)"]

    PARSE --> CAT --> VETO
    VETO -->|"Rv0678 LoF + mmpL5/S5 LoF, no atpE"| DOWN --> AGG
    VETO -->|"otherwise"| KEEP --> AGG
    AGG --> FLAGS

    PARSE --> FEAT --> MODEL --> PREV

    ANSWER["Result: final call, p_adj, queue rank, evidence, warnings, banner"]
    FLAGS --> ANSWER
    PREV --> ANSWER

    subgraph FROZEN["Loaded once at startup: read-only, never written at runtime"]
        ART["Frozen model, catalogue and evidence store (models/lr_model)"]
        OOF["Out-of-fold predictions (results/oof_predictions.parquet)"]
        CFG["Settings: epistatic_veto (config.yaml)"]
    end

    ART -.-> CAT
    ART -.-> MODEL
    ART -.-> FLAGS
    OOF -.-> MODEL
    CFG -.-> VETO

    ARCH["Replay lane (research.py): look up saved out-of-fold record"]
    ROUT["Replay result (labelled held-out in cross-validation)"]
    ARCH --> ROUT

    UI -.->|"replay held-out"| ARCH
    API -.->|"GET /replay"| ARCH
    CLI -.->|"discern replay or batch"| ARCH
    OOF -.-> ARCH

    OUT["Triage output: R / S / U call plus probability-ranked lab queue"]
    ANSWER --> OUT
    ROUT --> OUT
```

The point of the picture: the **call** travels down the left of the engine (catalogue &rarr; veto &rarr;
aggregate), while the **probability** travels down the right (fingerprint &rarr; model &rarr; prevalence).
They meet only in the final result. The model can disagree with the catalogue — when it does, that is
surfaced as a `MODEL_DISAGREES` warning, never as a changed call.

---

## How it works, component by component

**`grammar.py` — read the variants.** Input is standard notation, `GENE@change` (for example
`Rv0678@141_ins_c`). Each change is classified as a missense substitution, an insertion or deletion, a
premature stop, a promoter change, synonymous, or uncallable. Synonymous and uncallable variants are
dropped before they reach the catalogue.

**`indel_canon.py` — make indels comparable.** Different aligners write the same insertion or deletion
at slightly different positions. This normalizes them to one convention so a variant matches the
catalogue entry instead of slipping through as "novel."

**`catalogue.py` — the final authority.** A frozen resistance catalogue (built with `catomatic`, queried
through `piezo`) returns Resistant, Susceptible, or Unresolved for each eligible variant in the core
loci *Rv0678*, *atpE*, and *pepQ*. `_aggregate` then collapses the per-variant calls into one call per
isolate: any Resistant makes the isolate Resistant, otherwise any Unresolved makes it Send-for-lab,
otherwise Susceptible.

**`mechanism.py` — catalogue referral safeguard.** The live rule requires eligible, supported
modifier evidence. A downgrade sends the affected catalogue finding for laboratory confirmation.
Independent resistant findings retain their catalogue call. Unverified modifier indels appear
as observations and remain ineligible for a downgrade. The historical E16 study and live
policy have separate audit reports. [Live policy audit](results/approaches/verify_v3_fixes/veto_policy/REPORT.md)

**`features.py` and `model.py` — the ranking model.** Each isolate becomes a 120-number fingerprint: a
vocabulary of variants seen in at least three training isolates, plus gene-level flags (missense,
DNA-binding-region missense, indel, stop, promoter, *atpE*, *pepQ*, *mmpL5* loss-of-function) and one
interaction term for *Rv0678* together with *mmpL5* loss-of-function. An L2 logistic regression
(C = 0.3) is fitted without resampling or class weighting, so its probabilities stay honest, and a
Platt calibrator is fitted on out-of-fold scores. The output is a calibrated probability and a rank —
nothing more.

**`prevalence.py` — match the probability to the clinic.** The training cohort is resistance-rich
(7.3% resistant, and far higher in the South African referral data). A real clinic may sit at 2–5%.
Discern rescales the probability by Bayes odds from the training prevalence to the prevalence you enter,
and derives PPV and NPV from the cross-validated catalogue sensitivity and specificity. This is the
whole reason the prevalence slider exists.

**`evidence.py` — show the working.** For each variant, an evidence card reports how many isolates carry
it, how many of those were resistant, a Wilson 95% interval, and a per-source split (CRyPTIC vs NICD),
with a note that NICD is enriched for resistance. A variant with no card is flagged novel.

**`decision.py` — the orchestrator.** `Predictor` loads the frozen artefacts once at startup and, per
isolate, runs the flow in the diagram and assembles the response: the call, the probability, the
evidence, the warnings, the versions, and the research-use banner.

**`voi.py` — audit research queue strategies.** The live queue orders unresolved cases by model
probability. The retrospective comparison evaluates research alternatives at equal lab-test budgets
and records which cases the proxy already resolves before testing. [Queue audit](results/approaches/verify_v3_fixes/queue/REPORT.md)

**`conformal.py` — honest certificates.** Risk-controlled thresholds certify the resistant zone (the
achieved error stays under the target bound). The susceptible zone does **not** certify at the
pre-registered target, so Discern does not offer a distribution-free "safe to call susceptible"
guarantee, and the certificates are known to break under a shift in lab assay. This is reported, not
hidden. Source: `results/approaches/conformal`.

**`research.py` — the replay lane.** A read-only archive of held-out cross-validation records. The
replay pages and the `discern replay` command show the **out-of-fold** call and probability for an
isolate the production model has already seen, clearly labelled "held-out in cross-validation" so it is
never mistaken for a live prediction.

**`api/app.py`, `api/schemas.py`, `cli.py`, `ui/templates/` — the surfaces.** A FastAPI app serves the
JSON API and the server-rendered pages; Pydantic validates every request (gene whitelist, grammar-checked
variant notation, bounded FRS and prevalence, free text rejected). The CLI replays and batches recorded
isolates and runs the evaluation and verification pipelines. The web UI is plain Jinja with local CSS —
no external CDN, no external fonts.

**`structure.py` — Rv0678 positions.** Supplies codon positions and DNA-binding-region flags for the
variant table in the UI. Residue numbers in `Rv0678_WT.pdb` are converted to gene numbering (the file runs two higher). A separate biophysical extension (Grantham distance, recognition-helix,
helix-breaker features) exists but is **exploratory only** — it is evaluated on a small subset in
`eval/e08_novel_variant.py` and is **not** part of the production model. It is not presented as an
improvement.

---

## Run it

**One command.** The first run installs the dependencies, makes the keys and the three accounts, then starts the app at
`http://127.0.0.1:8000`; later runs just start it:

```bash
.\serve.ps1       # Windows PowerShell
sh serve.sh       # macOS, Linux, Git Bash   (or: make start)
```

It needs Python 3.12 or newer. The first run needs the internet once, to install the pinned dependencies; the app itself
runs offline. The three account passwords are shown once, so write them down. `DISCERN_PORT` changes the port.

**By hand.** Discern needs Python 3.12 (the `discern` conda environment) and the pinned dependencies in
`requirements.txt`. Install them, then install the package itself so the `discern` command and the `discern.*` imports
resolve:

```bash
pip install -r requirements.txt
pip install -e .
```

**First run: login and encrypted storage** (once; see [docs/SECURITY.md](docs/SECURITY.md)):

```bash
python scripts/init_security.py    # writes a git-ignored .env with random keys, creates 3 accounts, prints passwords ONCE
```

**Web app** (dashboard at `http://127.0.0.1:8000`):

```bash
make app
# or directly:
python -m uvicorn discern.api.app:app --app-dir src --port 8000 --no-access-log
# Windows: .\serve.ps1  (runs the one-time setup if there is no .env)
```

With login on (the default) the app refuses to start if `DISCERN_SECRET_KEY` or `DISCERN_DATA_KEY` is missing. Set
`DISCERN_REQUIRE_LOGIN=0` only for development.

**Command line:**

```bash
discern replay --sample-id <held-out-id>     # show a saved out-of-fold result
discern batch in.csv out.csv                 # rank a CSV of recorded isolates
discern eval --all                           # run the evaluation pipeline
discern verify                               # run the acceptance checks
```

**REST API** (offline, no request logging). With login on (the default), only the landing page, the login form,
`/health` and the language switch are open to a visitor who is not signed in. Every other page and endpoint needs a
login (cookie from `/login`, or `Authorization: Bearer <token>` from `POST /api/auth/login`); a browser is sent to the
login form and a program gets 401:

- `POST /predict` — one isolate; JSON body with `sample_id`, `prevalence`, and `variants[]`. *(technician and above)*
- `POST /batch` — a long-format CSV; returns per-isolate calls and a ranked queue for the unresolved ones. *(technician and above)*
- `GET /evidence/{gene}/{mutation}` — the evidence card for one variant.
- `GET /replay/{sample_id}` — a held-out out-of-fold record.
- `GET /health` — status plus the frozen model and data-manifest hashes.
- `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
- `POST /api/lab/samples`, `GET /api/lab/queue`, `GET /api/lab/samples/{id}`, `GET /api/lab/samples/{id}/report.pdf` *(technician)*;
  `POST /api/lab/samples/{id}/review` *(reviewer)*
- `GET`/`POST /api/admin/users`, `PATCH /api/admin/users/{name}`, `GET /api/admin/audit`, `GET /api/admin/audit/verify` *(admin)*

A wrong role gets 403, no login gets 401, and too many requests get 429 with `Retry-After`.

**What a visitor sees first:** the landing page (what Discern is, the three calls, what each role can do, and a
Log in button). After login the sidebar appears and shows only the tabs that role may use. Setting
`DISCERN_REQUIRE_LOGIN=0` (development only) turns this off and opens the check-a-sample page directly.

**Lab workspace** (`/lab`, after login): uploads made while signed in are kept in an encrypted local database.
The page ranks samples still marked "Send for lab test" by model probability, a reviewer accepts or overrides a call
with a reason (every change is kept and audited), and each sample has a PDF lab report. Admins manage users at
`/admin/users` and read the tamper-checked audit log at `/admin/audit`.

| Role | Can do |
|---|---|
| technician | upload and score, view the queue and samples, download reports (the sidebar offers only these) |
| reviewer | everything above, plus the study pages (performance, validation, model card, about, priority list, panels) and accept or override a call |
| admin | everything above, plus users and the audit log |

Each role is shown only the links it may use, and the server refuses the rest with 403 (written to the audit log), so a page
cannot be reached by typing its address.

| Environment variable | Meaning |
|---|---|
| `DISCERN_SECRET_KEY` | signs sessions (32 or more characters); `.env` or environment only |
| `DISCERN_DATA_KEY` | encrypts stored data (base64 of 32 random bytes); `.env` or environment only |
| `DISCERN_ENV_FILE` | path of the key file, to keep it out of a synced folder |
| `DISCERN_REQUIRE_LOGIN`, `DISCERN_RATE_LIMIT` | `0` switches login or rate limits off (development) |
| `DISCERN_DB_PATH` | where the encrypted lab database is kept (default `data/lab/discern_lab.db`) |
| `DISCERN_PORT` | port used by `serve.ps1` and `serve.sh` (default 8000) |
| `DISCERN_ADMIN_USER`, `DISCERN_ADMIN_PASSWORD` | optional first admin on first start (Docker) |

Docker: `docker run --env-file .env -v discern-lab:/app/data/lab -p 8000:8000 <image>`.

The web UI adds `/result`, `/queue`, `/priority`, `/performance`, `/model-card`, and `/about`, plus
batch views for patient timelines and surveillance.

---

## What it cannot do

Stated plainly, because a triage tool that hides its limits is not trustworthy:

- **It cannot see resistance that is not in these genes.** About 16% of resistant isolates carry no
  variant in *Rv0678*, *atpE*, *pepQ*, *mmpL5*, or *mmpS5*. No method reading only these genes catches
  them, so the realistic sensitivity ceiling is around 84%. Discern refers these isolates; it does not
  claim to find them.
- **The external evidence is thin.** The KM cohort (792 isolates, 35 resistant) is a sensitivity analysis,
  not headline proof — its assay and critical concentration are undocumented, and it is the only external
  cohort tested so far.
- **Lineage 2 (Beijing) is the weak spot.** External sensitivity there was 0.643, against 1.000 for
  lineages 1 and 4.
- **No "safe susceptible" guarantee.** The conformal certificate covers the resistant zone but not the
  susceptible zone at the pre-registered target.
- **It does not beat the standard.** The model matches the catalogue and does not beat the WHO v2
  catalogue on ternary sensitivity. No "more accurate than WHO" claim is made or supported.
- **It is not a diagnostic**, has not been validated prospectively, and has not been validated in any
  specific country's patients.
- **The Telugu and Hindi text has not been reviewed** by a native speaker or a medical translator; the
  call labels and warnings need that review before a lab relies on them (list in
  `docs/translations_for_review.csv`). The study pages (performance, validation, model card and similar)
  stay in English. Spoken alerts need a voice for the language installed on the computer; this project's
  test laptop had English and Hindi voices and no Telugu voice, so Telugu relies on the icon, the colour,
  the word and the buzzer. See [docs/I18N.md](docs/I18N.md).

---

## Reproduce and verify

```bash
make verify    # 14 pre-registered acceptance checks (recomputed from results/*.json)
make test      # run the pytest suite
python -m pytest tests/test_lab_security.py tests/test_lab_storage.py tests/test_lab_workflow.py -q   # login, roles, storage, workflow
```

Or directly: `python eval/verify.py` and `pytest tests/ -q`. The verifier recomputes every tolerance
check from the saved observations and writes a failure report if anything drifts; if a check misses
tolerance, the rule is to stop and report it, not to tune the model until it passes.

**Performance, tests and coverage** (the Phase-2 non-functional checks). The evidence files are written by these commands, not typed:

```bash
python scripts/perf_batch.py      # 100 samples through the VCF upload and the CSV batch; writes docs/evidence/nfr/batch100_timing.json   (make perf)
make coverage                     # the whole suite with coverage over src/discern; fails under 60%; writes docs/evidence/nfr/coverage_summary.json
python -m pytest tests/ -q        # the suite on its own, no make needed
```

Latest figures on the development laptop (Windows 11, Python 3.14.2, 12 logical CPUs, no GPU), read from those files. 100 samples as a VCF upload to the review queue: median 1.71 s, slowest 2.02 s. The first 100 samples of the cohort CSV through `/batch`: median 3.26 s, slowest 3.31 s. The whole 300-sample cohort: median 9.58 s, slowest 9.75 s. The mark is under 60 s. Total coverage of `src/discern`: 84.9% (4,474 of 5,271 statements, 56 files); the Phase-2 code: 96.0% (1,858 of 1,935), made of lab 98.5%, api 93.9%, i18n 98.0% and vcf 90.2%. The mark is 60%.
The least covered files are `cli.py` 0%, `conformal.py` 0%, `metrics.py` 0%, `prep.py` 0%, `splits.py` 0%. They count in the total. The end-to-end tests are `tests/test_lab_workflow.py`
(upload, review, PDF report, audit log), `tests/test_upload_integration.py` and `tests/test_vcf.py` (the 100-sample VCF).

---

## Documentation

- [Model card](docs/MODEL_CARD.md) — intended use, safety boundaries, evaluation, and limitations.
- [Results compendium](docs/RESULTS.md) — the tables behind every number above.
- [Glossary](docs/GLOSSARY.md) — the clinical-genomics terms used here.
- [Architecture on one page](docs/assets/architecture.svg) — the whole system in one picture (source: [architecture.mmd](docs/assets/architecture.mmd); also [PNG](docs/assets/architecture.png)).
- [Security and the lab workspace](docs/SECURITY.md) — roles, encryption, rate limits, the audit log and what is not claimed.
- [Languages, alerts and phone screens](docs/I18N.md) — English, Telugu and Hindi, the sound alerts, the 360 px and
  Lighthouse checks, the first-run guide, and what is not claimed.
- [Decisions and pre-registration](docs/DECISIONS.md) — what was locked before each experiment, and the
  no-tuning commitment.

---

## License and attribution

MIT License. Built for the Aditya Hackathon (Andhra Pradesh, India).

Discern builds on open data and cataloguing methods from the CRyPTIC consortium and the Fowler Lab, and
on the `catomatic` and `piezo` libraries. The external KM cohort comes from CRyPTIC v3.4.0
(Zenodo 15680920, CC-BY 4.0).

*Research use only. Not for clinical diagnostic use without independent laboratory confirmation.*
