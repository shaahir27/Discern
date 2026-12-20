"""Local encrypted store (D034): users, samples, reviews, revoked tokens and a tamper-evident audit log in one SQLite file.

What is readable in the file: user names, roles, bcrypt hashes, timestamps and audit action names. Everything that
carries genomic or review content (sample results, review decisions and reasons, audit details) is sealed with
AES-256-GCM, and sample IDs are stored only as keyed hashes. Reviews are append-only. The audit table is
hash-chained, so an edited or deleted row is found by `verify_audit`."""
from __future__ import annotations

import sqlite3
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from .crypto import Vault, VaultError

GENESIS = "0" * 64

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY, role TEXT NOT NULL, password_hash TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS revoked_tokens (jti TEXT PRIMARY KEY, expires_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS samples (
    id INTEGER PRIMARY KEY AUTOINCREMENT, sample_key TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL, created_by TEXT NOT NULL, blob BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT, sample_row INTEGER NOT NULL REFERENCES samples(id),
    created_at TEXT NOT NULL, blob BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, username TEXT NOT NULL, role TEXT NOT NULL,
    action TEXT NOT NULL, outcome TEXT NOT NULL, detail BLOB, prev_hash TEXT NOT NULL, hash TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS audit_action ON audit(action);
"""


class SampleLocked(Exception):
    """The sample already has a review, so it cannot be silently re-scored."""


class UserExists(Exception):
    """That user name is taken."""


def utcnow() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _chain_text(prev: str, ts: str, username: str, role: str, action: str, outcome: str, detail: bytes | None) -> str:
    return "\x1f".join([prev, ts, username, role, action, outcome, detail.hex() if detail else ""])


class LabStore:
    def __init__(self, path: Path, vault: Vault, clock: Callable[[], str] = utcnow) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.vault = vault
        self.clock = clock
        self._lock = threading.Lock()
        with self._tx() as con:
            for statement in filter(None, (part.strip() for part in SCHEMA.split(";"))):
                con.execute(statement)

    # ------------------------------------------------------------------ connections
    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        return con

    @contextmanager
    def _read(self) -> Iterator[sqlite3.Connection]:
        con = self._connect()
        try:
            yield con
        finally:
            con.close()

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            yield con
            con.execute("COMMIT")
        except BaseException:
            if con.in_transaction:
                con.execute("ROLLBACK")
            raise
        finally:
            con.close()

    # ------------------------------------------------------------------ users
    def create_user(self, username: str, role: str, password_hash: str) -> None:
        now = self.clock()
        try:
            with self._tx() as con:
                con.execute("INSERT INTO users(username, role, password_hash, active, created_at, updated_at) "
                            "VALUES (?, ?, ?, 1, ?, ?)", (username, role, password_hash, now, now))
        except sqlite3.IntegrityError:
            raise UserExists(username) from None

    def get_user(self, username: str) -> dict | None:
        with self._read() as con:
            row = con.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        return dict(row) if row else None

    def list_users(self) -> list[dict]:
        with self._read() as con:
            rows = con.execute("SELECT username, role, active, created_at, updated_at FROM users ORDER BY username").fetchall()
        return [{**dict(r), "active": bool(r["active"])} for r in rows]

    def count_users(self) -> int:
        with self._read() as con:
            return int(con.execute("SELECT COUNT(*) FROM users").fetchone()[0])

    def update_user(self, username: str, *, role: str | None = None, active: bool | None = None,
                    password_hash: str | None = None) -> bool:
        sets, args = [], []
        for column, value in (("role", role), ("active", None if active is None else int(active)),
                              ("password_hash", password_hash)):
            if value is not None:
                sets.append(f"{column} = ?")
                args.append(value)
        if not sets:
            return self.get_user(username) is not None
        with self._tx() as con:
            cursor = con.execute(f"UPDATE users SET {', '.join(sets)}, updated_at = ? WHERE username = ?",
                                 (*args, self.clock(), username))
        return cursor.rowcount > 0

    # ------------------------------------------------------------------ revoked tokens
    def revoke_token(self, jti: str, expires_at: str) -> None:
        with self._tx() as con:
            con.execute("DELETE FROM revoked_tokens WHERE expires_at < ?", (self.clock(),))
            con.execute("INSERT OR IGNORE INTO revoked_tokens(jti, expires_at) VALUES (?, ?)", (jti, expires_at))

    def is_revoked(self, jti: str) -> bool:
        with self._read() as con:
            return con.execute("SELECT 1 FROM revoked_tokens WHERE jti = ?", (jti,)).fetchone() is not None

    # ------------------------------------------------------------------ samples and reviews
    def _sample_context(self, key: str) -> str:
        return f"sample:{key}"

    def save_sample(self, sample_id: str, created_by: str, snapshot: dict) -> str:
        """Insert a sample, or replace its result if nobody has reviewed it yet. Returns "created" or "rescored"."""
        key = self.vault.blind_index(sample_id)
        blob = self.vault.seal_json(snapshot, self._sample_context(key))
        now = self.clock()
        with self._tx() as con:
            row = con.execute("SELECT id FROM samples WHERE sample_key = ?", (key,)).fetchone()
            if row is None:
                con.execute("INSERT INTO samples(sample_key, created_at, updated_at, created_by, blob) VALUES (?, ?, ?, ?, ?)",
                            (key, now, now, created_by, blob))
                return "created"
            if con.execute("SELECT 1 FROM reviews WHERE sample_row = ?", (row["id"],)).fetchone():
                raise SampleLocked(sample_id)
            con.execute("UPDATE samples SET blob = ?, updated_at = ? WHERE id = ?", (blob, now, row["id"]))
            return "rescored"

    def _reviews_by_row(self, con: sqlite3.Connection, rows: list[int] | None = None) -> dict[int, list[dict]]:
        query = "SELECT id, sample_row, created_at, blob FROM reviews"
        args: tuple = ()
        if rows is not None:
            query += f" WHERE sample_row IN ({','.join('?' * len(rows))})"
            args = tuple(rows)
        grouped: dict[int, list[dict]] = {}
        for r in con.execute(query + " ORDER BY id", args).fetchall():
            review = self.vault.open_json(r["blob"], f"review:{r['sample_row']}")
            grouped.setdefault(r["sample_row"], []).append({**review, "review_id": r["id"]})
        return grouped

    def _assemble(self, row: sqlite3.Row, reviews: list[dict]) -> dict:
        snapshot = self.vault.open_json(row["blob"], self._sample_context(row["sample_key"]))
        return {"row_id": row["id"], "created_at": row["created_at"], "updated_at": row["updated_at"],
                "created_by": row["created_by"], "snapshot": snapshot, "reviews": reviews}

    def get_sample(self, sample_id: str) -> dict | None:
        key = self.vault.blind_index(sample_id)
        with self._read() as con:
            row = con.execute("SELECT * FROM samples WHERE sample_key = ?", (key,)).fetchone()
            if row is None:
                return None
            return self._assemble(row, self._reviews_by_row(con, [row["id"]]).get(row["id"], []))

    def list_samples(self) -> list[dict]:
        with self._read() as con:
            rows = con.execute("SELECT * FROM samples ORDER BY id").fetchall()
            reviews = self._reviews_by_row(con)
            return [self._assemble(r, reviews.get(r["id"], [])) for r in rows]

    def add_review(self, sample_id: str, review: dict, audit: tuple[str, str, str, str, dict | None] | None = None) -> dict | None:
        """Append a review. If `audit` = (username, role, action, outcome, detail) is given, it is written in the SAME
        transaction, so a decision can never exist without its audit row (or the reverse)."""
        key = self.vault.blind_index(sample_id)
        with self._lock, self._tx() as con:
            row = con.execute("SELECT id FROM samples WHERE sample_key = ?", (key,)).fetchone()
            if row is None:
                return None
            blob = self.vault.seal_json(review, f"review:{row['id']}")
            cursor = con.execute("INSERT INTO reviews(sample_row, created_at, blob) VALUES (?, ?, ?)",
                                 (row["id"], review["ts"], blob))
            if audit is not None:
                self._append_audit(con, *audit)
            return {**review, "review_id": cursor.lastrowid}

    # ------------------------------------------------------------------ audit log
    def _append_audit(self, con: sqlite3.Connection, username: str, role: str, action: str, outcome: str,
                      detail: dict | None) -> None:
        sealed = self.vault.seal_json(detail, "audit") if detail else None
        last = con.execute("SELECT hash FROM audit ORDER BY id DESC LIMIT 1").fetchone()
        prev = last["hash"] if last else GENESIS
        ts = self.clock()
        con.execute("INSERT INTO audit(ts, username, role, action, outcome, detail, prev_hash, hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (ts, username, role, action, outcome, sealed, prev,
                     self.vault.chain_mac(_chain_text(prev, ts, username, role, action, outcome, sealed))))

    def add_audit(self, username: str, role: str, action: str, outcome: str, detail: dict | None = None) -> None:
        with self._lock, self._tx() as con:
            self._append_audit(con, username, role, action, outcome, detail)

    def list_audit(self, limit: int = 100, offset: int = 0, action: str | None = None,
                   username: str | None = None, sample_id: str = "") -> tuple[list[dict], int]:
        needle = sample_id.casefold()
        where, args = [], []
        for column, value in (("action", action), ("username", username)):
            if value:
                where.append(f"{column} = ?")
                args.append(value)
        if needle:
            where.append("detail IS NOT NULL")
        clause = f" WHERE {' AND '.join(where)}" if where else ""
        query = f"SELECT * FROM audit{clause} ORDER BY id DESC"
        out = []
        with self._read() as con:
            if needle:
                # Sample IDs are encrypted in the audit detail. Filter before applying pagination.
                total = 0
                rows = con.execute(query, args)
            else:
                total = int(con.execute(f"SELECT COUNT(*) FROM audit{clause}", args).fetchone()[0])
                rows = con.execute(f"{query} LIMIT ? OFFSET ?", (*args, limit, offset))
            for r in rows:
                try:
                    detail = self.vault.open_json(r["detail"], "audit") if r["detail"] else {}
                except VaultError:
                    detail = {"error": "unreadable"}
                if needle:
                    batch_ids = detail.get("sample_ids", [])
                    ids = [detail.get("sample_id"), *(batch_ids if isinstance(batch_ids, list) else [])]
                    if not any(isinstance(sid, str) and needle in sid.casefold() for sid in ids):
                        continue
                    total += 1
                    if total <= offset or len(out) >= limit:
                        continue
                out.append({"id": r["id"], "ts": r["ts"], "username": r["username"], "role": r["role"],
                            "action": r["action"], "outcome": r["outcome"], "detail": detail})
        return out, total

    def audit_actions(self) -> list[str]:
        with self._read() as con:
            return [row[0] for row in con.execute("SELECT DISTINCT action FROM audit ORDER BY action")]

    def verify_audit(self) -> dict:
        """Recompute the whole chain. `latest_hash` can be written down elsewhere to also catch truncation."""
        with self._read() as con:
            rows = con.execute("SELECT * FROM audit ORDER BY id").fetchall()
        prev = GENESIS
        for r in rows:
            expected = self.vault.chain_mac(_chain_text(prev, r["ts"], r["username"], r["role"], r["action"], r["outcome"], r["detail"]))
            if r["prev_hash"] != prev or r["hash"] != expected:
                return {"ok": False, "checked": len(rows), "first_bad_id": r["id"], "latest_hash": prev}
            prev = r["hash"]
        return {"ok": True, "checked": len(rows), "first_bad_id": None, "latest_hash": prev}
