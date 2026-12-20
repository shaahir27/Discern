# Security and the lab workspace (R3 and R4)

Design record: `docs/DECISIONS.md`, entry D034. This page is the short operating version: what is protected, how, what is not, and how to check it.

Discern is a research tool. This is a careful local security layer for a laptop, not a certified clinical data system (see "Not claimed" at the end).

## What the lab workspace does

| Step | Who | What happens |
|---|---|---|
| Upload and score | technician and above | A signed-in upload is scored and the result is saved in an encrypted local database. |
| Priority queue | technician and above | Saved samples whose final call is still "Send for lab test" are ranked 1, 2, 3... by the model's probability, highest first. Other samples follow, unranked. |
| Review | reviewer and above | The reviewer accepts the system call or overrides it with a different call. A reason of 5 to 500 characters is required. Reviews are never edited; the latest one decides and the whole history stays. |
| Lab report | technician and above | One PDF per sample: banner, sample ID, system call, final decision and reason, contributing variants with evidence, probability and predictive values at the stated prevalence, warnings, review history, versions, who made it and when. |
| Users and audit log | admin | Create users, change roles, disable accounts, reset passwords, read the audit log, run the tamper check. |

The final call is still made by the catalogue. The model supplies the probability and the queue rank. A reviewer's override is recorded as a human decision next to the system call; it never rewrites the system call.

## Roles

Roles are nested: each role can do everything the one before it can.

| Action | Not logged in | technician | reviewer | admin |
|---|---|---|---|---|
| Landing page, login form, health check, language switch | yes | yes | yes | yes |
| Check a sample, review queue, result pages, example and replay files | 401 (a browser is sent to the login form) | yes | yes | yes |
| Study pages (performance, validation, model card, about, priority list, panels) | 401 | 403 | yes | yes |
| Upload, score (`/predict`, `/batch`, upload forms) | 401 | yes | yes | yes |
| Queue, sample pages, report download | 401 | yes | yes | yes |
| Accept or override a call | 401 | 403 | yes | yes |
| Users, audit log, tamper check | 401 | 403 | 403 | yes |

401 means "log in". 403 means "you are logged in, but your role may not do this". Every 403 is written to the audit log. The role is read from the database on each request, not from the token, so disabling an account or changing a role takes effect immediately.

An admin can also review. The two duties are not separated; with a larger team a stricter split would be better.

## Setup

```bash
pip install -r requirements.txt
python scripts/init_security.py        # once
python -m uvicorn discern.api.app:app --app-dir src --host 127.0.0.1 --port 8000 --no-access-log
```

`init_security.py` writes a git-ignored `.env` with two random keys, creates the database and three accounts (`technician`, `reviewer`, `admin`), and prints their passwords **once**. If `.env` already exists it is never replaced, because its data key encrypts the database. To start over, delete `.env` and `data/lab/` yourself.

**Keep `.env` out of synced folders.** If the project sits in OneDrive, Dropbox or similar, the keys and the encrypted database are copied together to the cloud. Use `--env-file D:\private\discern.env` and start the app with `DISCERN_ENV_FILE` set to that path, or set the two keys as real environment variables.

### Settings

| Name | Where | Meaning |
|---|---|---|
| `DISCERN_SECRET_KEY` | environment or `.env` only | Signs session tokens. At least 32 characters. |
| `DISCERN_DATA_KEY` | environment or `.env` only | Encrypts stored data. URL-safe base64 of 32 random bytes. Losing it makes stored data unreadable. |
| `DISCERN_ENV_FILE` | environment | Path of the key file if it is not `.env` next to the code. |
| `DISCERN_ADMIN_USER`, `DISCERN_ADMIN_PASSWORD` | environment | Optional: create the first admin on first start (Docker). |
| `DISCERN_REQUIRE_LOGIN` | environment | `0` switches login off for development. The lab workspace then answers 503. |
| `DISCERN_RATE_LIMIT` | environment | `0` switches rate limits off. |
| `DISCERN_BCRYPT_ROUNDS` | environment | 4 to 16 (default 12). |
| `DISCERN_DB_PATH` | environment | Database file (default `data/lab/discern_lab.db`). |
| `security:` | `config.yaml` | Defaults for the above plus `session_hours` and `rate_limits`. No secrets live here. |

With login on and a key missing, too short or malformed, the app **refuses to start** and the message names the problem without printing any key.

Docker: `docker run --env-file .env -v discern-lab:/app/data/lab -p 8000:8000 <image>`. The image does not contain `.env`.

## What is protected, and how

| Concern | Measure |
|---|---|
| Passwords | bcrypt, after reducing the password with SHA-256 so long passphrases are not cut at 72 bytes. 10 to 128 characters, at least 4 distinct characters, must not contain the user name. Never returned, never logged. |
| Sessions | Signed token (HS256, 8 hours, unique id), sent as an HttpOnly, SameSite=Strict cookie and accepted as a Bearer header. Logout revokes the token id. Expired, damaged, unsigned (`alg: none`), foreign-key and unknown-user tokens are refused. |
| Cross-site requests | A cookie-authenticated POST whose `Origin` does not match the host is refused with 403 and audited. |
| Failed logins | One generic message for a wrong password and an unknown user. A dummy hash is checked for unknown names so timing does not tell them apart. |
| Open redirects | After login only a local path is followed. |
| Input | Strict models on every endpoint, unknown fields refused, sample IDs and notations checked against their grammar, size limits, and rejected input is never echoed back. |
| Errors | Unexpected faults return a generic 500 with the research banner and no detail. The app keeps running. |
| Rate limits | Per client address, per minute: login 5, scoring and storing 30, everything else 120. Over the limit: 429 with `Retry-After`. Static files and `/health` are exempt. |
| Data at rest | Every column that holds genomic or review content is AES-256-GCM encrypted with a fresh random nonce, and the table and row are part of what is authenticated, so a ciphertext copied into another row fails to open. Sample IDs are looked up through a keyed hash, so the file holds none. A test reads the raw database file and fails if a sample ID, a variant, a call or a reason is readable. |
| Audit log | See below. |
| Logs | The server's access log is switched off at start (sample IDs travel in URLs). Application logs never carry request bodies, passwords, tokens or sample data (a test checks this). |

### Audit log

Each row holds time, user, role, action and outcome, plus an encrypted detail (the sample ID or the target account; never variants, reasons or passwords). Rows are chained: each carries a keyed hash (HMAC-SHA256, key derived from the data key) of its content and the previous row. Editing, deleting or inserting a row breaks the chain, and the admin's tamper check names the first bad row. Because the hash is keyed, someone who can edit the database file but does not hold the data key cannot recompute a valid chain.

Recorded: login success and failure, logout, 403 refusals, cross-site refusals, rate-limit hits (once per client per minute), sample ingest, accept, override, report download, user create and update, audit view and tamper check. A review and its audit row are written in one transaction, so a decision cannot exist without its audit row. A critical action (review, report download, user change) fails if its audit row cannot be written; a routine event such as a login does not block the user.

The admin page shows each row's outcome as a plain sentence for that operation (for example "Blocked: this role may not open that page" or "Call overridden, reason recorded") and colours it: green done, amber a person changed something, red refused or failed, grey routine. The icon shape and the words carry the meaning as well, so colour is never the only cue. This is display only: the stored outcome word (`ok`, `forbidden`, `broken`, ...) is what the chain seals, and the JSON of `/api/admin/audit` returns it unchanged.

401s (anonymous requests) are not audited, so unauthenticated traffic cannot fill the log. To also catch deletion of the newest rows, write down the "latest chain value" the admin page shows.

## Evidence

| Requirement check | Tests |
|---|---|
| R3.1 accept or override with a reason, every change audited | `tests/test_lab_workflow.py`: accept, override, append-only history, bad reviews refused, audit rows |
| R3.2 priority queue for phenotypic testing | `test_lab_workflow.py`: ranking by probability, prevalence changes values not order, override leaves the list |
| R3.3 PDF report per sample | `test_lab_workflow.py`: PDF content, pending and reviewed, awkward text, audit on download |
| R3.4 encrypted on the laptop | `tests/test_lab_storage.py`: raw file holds nothing readable, wrong key, tampering, swapped ciphertext |
| R4.1 roles, 401 and 403 | `tests/test_lab_security.py`: every endpoint for every role |
| R4.2 validation, 429, errors never crash | `test_lab_security.py`: bad bodies, oversize, forms, rate limit with recovery, generic 500 |
| R4.3 hashed passwords, secrets only in the environment, nothing sensitive exposed | `test_lab_security.py`, `test_lab_storage.py`: hashes, fail-closed start-up, response and log checks |
| R4.4 audit log viewable by the admin | `test_lab_workflow.py`: contents, admin only, filters, tamper detection |
| End to end | `test_lab_workflow.py::test_whole_workflow_through_the_pages_with_two_roles` |

Run them with `python -m pytest tests/test_lab_security.py tests/test_lab_storage.py tests/test_lab_workflow.py -q`. The test run sets login and rate limits off for the older tests (`tests/conftest.py`) and switches them on for these with a temporary database.

## Not claimed

- Not a certified clinical data system, and not validated for patient records. The hackathon rules ask for no real personal data; none is used.
- No TLS. Use a local reverse proxy if the app is reachable beyond one machine.
- No multi-factor login and no account lockout beyond the login rate limit (counted per address, so a shared address shares the budget).
- No key rotation. A running machine holds the key in memory, so disk encryption protects a copied file, not a compromised running system. SQLCipher was not used because it needs a compiled library that is awkward to ship offline.
- Rate limits live in one process. Several workers would each keep their own count.
- A client sending a body without a `Content-Length` header is not stopped by the size check on the JSON endpoints.
- The admin is not separated from review duty.
- The audit chain cannot prove that the newest rows were not removed, unless the latest chain value was recorded elsewhere.
