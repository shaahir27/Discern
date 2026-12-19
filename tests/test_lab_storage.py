"""R3 check 4 (D034): data kept on the laptop is encrypted, and damage or a wrong key is detected."""
from __future__ import annotations

import sqlite3

import pytest
from lab_support import DATA_KEY, PROBE_SAMPLES, USERS

from discern.lab.crypto import Vault, VaultError
from discern.lab.passwords import check_policy, hash_password, verify_password
from discern.lab.store import GENESIS, LabStore, SampleLocked, UserExists

REASON = "MIC 0.25 mg/L on the repeat plate, below the breakpoint."


# --------------------------------------------------------------------------- the cipher
def test_seal_round_trip_with_a_fresh_nonce_each_time():
    vault = Vault(DATA_KEY)
    first, second = vault.seal(b"Rv0678@141_ins_c", "ctx"), vault.seal(b"Rv0678@141_ins_c", "ctx")
    assert first != second                                   # random nonce
    assert vault.open(first, "ctx") == vault.open(second, "ctx") == b"Rv0678@141_ins_c"
    assert b"141_ins_c" not in first


def test_wrong_key_wrong_context_and_tampering_are_all_refused():
    vault = Vault(DATA_KEY)
    blob = vault.seal(b"secret", "sample:abc")
    with pytest.raises(VaultError):
        Vault(bytes(32)).open(blob, "sample:abc")             # wrong key
    with pytest.raises(VaultError):
        vault.open(blob, "sample:other")                      # wrong context (blob moved to another row)
    flipped = bytearray(blob)
    flipped[-1] ^= 1
    with pytest.raises(VaultError):
        vault.open(bytes(flipped), "sample:abc")              # one bit changed
    for damaged in (b"", blob[:10], b"\x09" + blob[1:]):
        with pytest.raises(VaultError):
            vault.open(damaged, "sample:abc")


def test_key_length_is_checked_and_blind_index_depends_on_the_key():
    with pytest.raises(ValueError):
        Vault(b"too short")
    a, b = Vault(DATA_KEY), Vault(bytes(reversed(DATA_KEY)))
    assert a.blind_index("LAB-R1") == a.blind_index("LAB-R1")
    assert a.blind_index("LAB-R1") != a.blind_index("LAB-R2")
    assert a.blind_index("LAB-R1") != b.blind_index("LAB-R1")
    assert "LAB-R1" not in a.blind_index("LAB-R1")


# --------------------------------------------------------------------------- passwords
def test_passwords_are_bcrypt_hashed_and_long_passphrases_are_not_truncated():
    hashed = hash_password("a-correct-horse-battery-staple", 4)
    assert hashed.startswith("$2b$04$") and "correct-horse" not in hashed
    assert verify_password("a-correct-horse-battery-staple", hashed)
    assert not verify_password("a-correct-horse-battery-stapleX", hashed)
    long_one = "x" * 72 + "A"                                  # bcrypt alone would ignore everything after byte 72
    assert not verify_password("x" * 72 + "B", hash_password(long_one, 4))
    assert not verify_password("anything", "not-a-hash")


@pytest.mark.parametrize("password, username", [("short", ""), ("x" * 129, ""), ("aaaaaaaaaaaa", ""),
                                                ("my-tina_tech-pass", "tina_tech")])
def test_password_policy_refuses_weak_choices(password, username):
    with pytest.raises(ValueError):
        check_policy(password, username)


# --------------------------------------------------------------------------- the stored file
def ingest_and_review(lab):
    tech, reviewer = lab.login("technician"), lab.login("reviewer")
    assert tech.post("/api/lab/samples", json=PROBE_SAMPLES).status_code == 200
    review = reviewer.post("/api/lab/samples/LAB-U1/review",
                           json={"decision": "override", "final_call": "S", "reason": REASON})
    assert review.status_code == 200, review.text
    return tech, reviewer


def test_the_database_file_holds_no_readable_sample_variant_call_or_reason(lab):
    tech, _reviewer = ingest_and_review(lab)
    tech.get("/api/lab/samples/LAB-R1/report.pdf")
    raw = lab.db_bytes()
    assert len(raw) > 4096
    for secret in ("LAB-R1", "LAB-U1", "LAB-U2", "LAB-S1", "141_ins_c", "G197R", "c-11a", "Rv0678", "pepQ", "atpE",
                   "Send for lab test", "Resistant", "Susceptible", "MIC 0.25", "breakpoint", "probability", "sample_id"):
        assert secret.encode() not in raw, secret
    # what is deliberately left readable: account names, roles and action names (needed to log in and to audit)
    assert USERS["reviewer"][0].encode() in raw and b"review_override" in raw


def test_hashes_not_passwords_are_stored(lab):
    raw = lab.db_bytes()
    for _name, password in USERS.values():
        assert password.encode() not in raw
    with sqlite3.connect(lab.path) as con:
        hashes = [row[0] for row in con.execute("SELECT password_hash FROM users")]
    assert len(hashes) == 3 and all(h.startswith("$2b$") for h in hashes)


def test_a_different_key_cannot_read_the_samples(lab):
    ingest_and_review(lab)
    other = LabStore(lab.path, Vault(bytes(reversed(DATA_KEY))))
    assert other.get_sample("LAB-R1") is None                # the blind index differs, so nothing is found
    with pytest.raises(VaultError):
        other.list_samples()                                  # and the rows cannot be opened


def test_edited_or_swapped_ciphertext_is_detected(lab):
    ingest_and_review(lab)
    store = lab.ctx.store
    with sqlite3.connect(lab.path) as con:
        (row_a, blob_a), (row_b, _blob_b) = con.execute("SELECT id, blob FROM samples ORDER BY id LIMIT 2").fetchall()
        con.execute("UPDATE samples SET blob = ? WHERE id = ?", (blob_a, row_b))      # copy one row's data into another
    with pytest.raises(VaultError):
        store.list_samples()
    assert row_a != row_b


def test_a_flipped_byte_in_a_review_is_detected(lab):
    ingest_and_review(lab)
    with sqlite3.connect(lab.path) as con:
        blob = bytearray(con.execute("SELECT blob FROM reviews").fetchone()[0])
        blob[20] ^= 0xFF
        con.execute("UPDATE reviews SET blob = ?", (bytes(blob),))
    with pytest.raises(VaultError):
        lab.ctx.store.get_sample("LAB-U1")


# --------------------------------------------------------------------------- the store's own rules
def test_store_rules_for_users_samples_and_reviews(lab):
    store = lab.ctx.store
    with pytest.raises(UserExists):
        store.create_user(USERS["admin"][0], "admin", "x")
    snapshot = {"sample_id": "ZZ-1", "call": "U"}
    assert store.save_sample("ZZ-1", "tina_tech", snapshot) == "created"
    assert store.save_sample("ZZ-1", "tina_tech", {**snapshot, "call": "S"}) == "rescored"
    assert store.get_sample("ZZ-1")["snapshot"]["call"] == "S"
    entry = {"reviewer": "rhea_reviewer", "role": "reviewer", "decision": "accept", "system_call": "S",
             "final_call": "S", "reason": "fine", "ts": store.clock()}
    assert store.add_review("ZZ-1", entry)["review_id"] > 0
    with pytest.raises(SampleLocked):
        store.save_sample("ZZ-1", "tina_tech", snapshot)      # reviewed samples are never replaced
    assert store.add_review("missing", entry) is None
    assert store.get_sample("missing") is None


def test_a_review_and_its_audit_row_are_one_transaction(lab):
    store = lab.ctx.store
    store.save_sample("ZZ-2", "tina_tech", {"sample_id": "ZZ-2", "call": "U"})
    audit_before = store.list_audit(500)[1]
    entry = {"reviewer": "rhea_reviewer", "role": "reviewer", "decision": "accept", "system_call": "U",
             "final_call": "U", "reason": "ok ok", "ts": store.clock()}
    with pytest.raises(TypeError):                    # the audit detail cannot be written, so nothing may be kept
        store.add_review("ZZ-2", entry, audit=("a", "b", "c", "d", {"bad": object()}))
    assert store.get_sample("ZZ-2")["reviews"] == []
    assert store.list_audit(500)[1] == audit_before
    assert store.verify_audit()["ok"]


def test_the_audit_chain_starts_from_a_fixed_value(lab):
    store = lab.ctx.store
    store.add_audit("x", "-", "probe", "ok")
    with sqlite3.connect(lab.path) as con:
        first = con.execute("SELECT prev_hash FROM audit ORDER BY id LIMIT 1").fetchone()[0]
    assert first == GENESIS
