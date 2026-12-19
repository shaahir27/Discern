"""Lab workflow on top of the encrypted store (D034): ingest scored samples, build the priority queue, record reviews."""
from __future__ import annotations

from ..decision import LABEL
from ..prevalence import adjust
from .auth import User
from .context import SecurityContext
from .store import SampleLocked

EVIDENCE_KEYS = ("variant", "n_carriers", "n_resistant", "pct_resistant", "ci95_low", "ci95_high", "by_source", "note", "frs")


class ReviewError(ValueError):
    """The review is not acceptable (for example, an override that does not change the call)."""


def versions_of(predictor) -> dict:
    manifest = predictor.meta.get("data_manifest_sha256") or ""
    return {"catalogue": predictor.catver.get("version"), "model_git_commit": predictor.meta.get("git_commit"),
            "data_manifest_sha256": manifest[:16],
            "model_variant": "source-adjusted (opt-in)" if predictor.m1 is not None else "standard"}


def snapshot_from_record(record: dict, predictor, assay: str, scored_at: str) -> dict:
    """The part of a scored record that is stored. Keeps what a reviewer and the report need, nothing else."""
    roles = {r["variant"]: r["role"] for r in record["tier_a"].get("reason_codes", [])}
    variants = [{"variant": vc["variant"], "gene": vc["gene"], "mutation": vc["variant"].split("@", 1)[1],
                 "frs": vc["frs"], "call": vc["call"], "role": roles.get(vc["variant"], "")}
                for vc in record["tier_a"]["variant_calls"]]
    return {
        "sample_id": record["sample_id"], "patient_id": record.get("patient_id"), "assay": assay,
        "call": record["call"], "call_label": record["call_label"],
        "probability_train": float(record["probability_train"]), "score_raw": float(record["score_raw"]),
        "variants": variants, "evidence": [{k: card.get(k) for k in EVIDENCE_KEYS} for card in record["evidence"]],
        "warnings": list(record["warnings"]), "clinical_reflex": list(record.get("clinical_reflex", [])),
        "rule_variants": list(record["tier_a"].get("lof_expert_rule_variants", [])),
        "versions": versions_of(predictor), "scored_at": scored_at,
    }


def decision_of(item: dict) -> dict:
    """Current decision: the latest review wins; with none, the system call stands and the sample is pending."""
    snap = item["snapshot"]
    if not item["reviews"]:
        return {"status": "pending", "final_call": snap["call"], "final_label": LABEL[snap["call"]],
                "decided_by": None, "decided_at": None, "reason": None}
    last = item["reviews"][-1]
    status = "accepted" if last["decision"] == "accept" else "overridden"
    return {"status": status, "final_call": last["final_call"], "final_label": LABEL[last["final_call"]],
            "decided_by": last["reviewer"], "decided_at": last["ts"], "reason": last["reason"]}


def ingest(ctx: SecurityContext, user: User | None, records: dict[str, dict], assays: dict[str, str], predictor) -> list[dict]:
    """Store scored samples. A reviewed sample is never replaced. Writes one audit row for the whole batch."""
    if ctx.store is None or not records:
        return []
    actor = user.username if user else "system"
    results = []
    for sample_id, record in records.items():
        snap = snapshot_from_record(record, predictor, assays.get(sample_id, "wgs"), ctx.store.clock())
        try:
            outcome = ctx.store.save_sample(sample_id, actor, snap)
        except SampleLocked:
            outcome = "locked_reviewed"
        results.append({"sample_id": sample_id, "outcome": outcome, "call": snap["call"]})
    counts = {k: sum(r["outcome"] == k for r in results) for k in ("created", "rescored", "locked_reviewed")}
    ctx.audit(actor, user.role if user else "-", "sample_ingest", "ok", {**counts, "sample_ids": [r["sample_id"] for r in results][:200]})
    return results


def sample_view(item: dict, predictor, prevalence: float) -> dict:
    snap, decision = item["snapshot"], decision_of(item)
    return {**snap, "probability": float(adjust(snap["probability_train"], predictor.pi_tr, prevalence)),
            "prevalence": prevalence, "decision": decision, "reviews": item["reviews"],
            "created_by": item["created_by"], "created_at": item["created_at"], "updated_at": item["updated_at"]}


def queue(ctx: SecurityContext, predictor, prevalence: float) -> list[dict]:
    """Priority queue for phenotypic testing. Samples whose final call is still "send for lab test" are ranked by the
    model's probability, highest first; everything else follows unranked (pending before reviewed)."""
    rows = []
    for item in ctx.store.list_samples() if ctx.store else []:
        snap, decision = item["snapshot"], decision_of(item)
        rows.append({
            "sample_id": snap["sample_id"], "patient_id": snap.get("patient_id"), "system_call": snap["call"],
            "system_label": snap["call_label"], "final_call": decision["final_call"], "final_label": decision["final_label"],
            "status": decision["status"], "decided_by": decision["decided_by"], "warnings": snap["warnings"],
            "n_variants": len(snap["variants"]), "created_by": item["created_by"], "stored_at": item["updated_at"],
            "probability_train": snap["probability_train"],
            "probability": float(adjust(snap["probability_train"], predictor.pi_tr, prevalence)),
        })
    rows.sort(key=lambda r: (0 if r["final_call"] == "U" else 1 if r["status"] == "pending" else 2,
                             -r["probability_train"], r["sample_id"]))
    rank = 0
    for row in rows:
        if row["final_call"] == "U":
            rank += 1
            row["rank"] = rank
        else:
            row["rank"] = None
    return rows


def review(ctx: SecurityContext, user: User | None, sample_id: str, decision: str, final_call: str | None,
           reason: str) -> dict | None:
    """Append an accept or override. Returns the stored review, or None if the sample does not exist."""
    item = ctx.store.get_sample(sample_id) if ctx.store else None
    if item is None:
        return None
    system_call = item["snapshot"]["call"]
    if decision == "accept":
        final = system_call
    else:
        final = final_call
        if final is None or final == system_call:
            raise ReviewError("An override must give a final call that differs from the system call.")
    actor, role = (user.username, user.role) if user else ("system", "-")
    entry = {"reviewer": actor, "role": role, "decision": decision, "system_call": system_call,
             "final_call": final, "reason": reason, "ts": ctx.store.clock()}
    action = "review_accept" if decision == "accept" else "review_override"
    return ctx.store.add_review(sample_id, entry, audit=(
        actor, role, action, "ok", {"sample_id": sample_id, "system_call": system_call, "final_call": final}))
