"""Read-only, single-ticket recall over admitted Kitchen revisions and Brain.

The caller owns Drive access and maps one authorized project to one FoundUp.
Never supply the full order book, a mailbox, or model-generated summaries.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import re
from typing import Any, Mapping, Sequence

from modules.communication.moltbot_bridge.src.foundup_brain_current_state import FoundUpBrainView


@dataclass(frozen=True)
class TicketRevision:
    """Source metadata supplied by the reader, never taken from ticket prose."""

    revision: str
    observed_at: datetime
    row: Mapping[str, Any]


def _identifier(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value):
        raise ValueError("invalid_ticket_identifier")
    return value


def ticket_history(
    revisions: Sequence[TicketRevision], *, project: str, ticket_id: str,
    expected_revision: str, now: datetime,
) -> tuple[dict[str, str], ...]:
    """One row per observed revision. Drive order, task text and embedded dates are untrusted."""
    _identifier(ticket_id)
    _identifier(project)
    if not 1 <= len(revisions) <= 64 or now.utcoffset() is None:
        raise ValueError("invalid_ticket_history")
    events = {}
    for source in revisions:
        row = source.row
        if (row.get("schema") != "0102_moshpit_ticket_v1"
                or row.get("project") != project or row.get("id") != ticket_id):
            raise ValueError("ticket_scope_mismatch")
        if (not source.revision.strip() or source.observed_at.utcoffset() is None
                or source.observed_at > now):
            raise ValueError("invalid_ticket_source")
        status = row.get("status")
        if status not in ("OPEN", "CLAIMED", "BLOCKED", "DONE", "REOPENED", "CANCELLED", "PENDING_REVIEW"):
            raise ValueError("unknown_ticket_status")
        event = {
            "revision": source.revision, "observed_at": source.observed_at.isoformat(),
            "status": status, "owner": _identifier(row["owner"]) if row.get("owner") else "",
        }
        prior = events.get(source.revision)
        if prior is not None:
            if (prior["status"], prior["owner"]) != (status, event["owner"]):
                raise ValueError("contradictory_ticket_revision")
            if datetime.fromisoformat(prior["observed_at"]) <= source.observed_at:
                continue
        events[source.revision] = event
    history = sorted(events.values(), key=lambda e: datetime.fromisoformat(e["observed_at"]))
    if len({datetime.fromisoformat(e["observed_at"]) for e in history}) != len(history):
        raise ValueError("ambiguous_ticket_order")
    if history[-1]["revision"] != expected_revision:
        raise ValueError("stale_ticket_revision")
    return tuple(history)


def _readback_empty_recipients(readback: Mapping[str, Any]) -> bool:
    for field in ("recipients", "to", "cc", "bcc", "To", "Cc", "Bcc"):
        val = readback.get(field)
        if val is None:
            continue
        if isinstance(val, str):
            if val.strip():
                return False
        elif isinstance(val, (list, tuple, set)):
            if any(str(item).strip() for item in val):
                return False
        else:
            return False
    return True


def reconcile_ticket(
    view: FoundUpBrainView, history: tuple[dict[str, str], ...], *,
    ticket_id: str, work_order_id: str, expected_outcome_id: str | None = None,
    consumed_receipt_ids: Sequence[str] = (),
    work_order_readback: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Join by explicit work-order binding, never by task similarity or owner name."""
    _identifier(work_order_id)
    state = view.current_state
    active = tuple(r for r in state["active_work"] if r.get("work_order_id") == work_order_id)
    queued = tuple(r for r in state["queued_work"] if r.get("work_order_id") == work_order_id)
    proofs = tuple({
        key: outcome[key] for key in (
            "outcome_id", "verification_receipt_id", "held_out_receipt_id", "head_sha", "verified_at",
        )
    } for outcome in view.verified_outcomes
        if outcome.get("work_order_id") == work_order_id
        and outcome.get("foundup_id") == view.foundup_id
        and outcome.get("scope_origin") == "verified_capability"
        and outcome.get("accepted") is True and outcome.get("held_out_passed") is True)
    status = history[-1]["status"]
    # A work-order id can outlive an attempt. The trusted caller binds the
    # current revision to its independently verified outcome, never the row.
    consumed = {cid for cid in consumed_receipt_ids if isinstance(cid, str) and cid}
    reopen_times = [
        datetime.fromisoformat(entry["observed_at"])
        for entry in history
        if entry.get("status") == "REOPENED"
    ]
    latest_reopen = max(reopen_times) if reopen_times else None
    raw_current_proofs = tuple(
        p for p in proofs if expected_outcome_id and p["outcome_id"] == expected_outcome_id
    )
    current_proofs_list = []
    replayed_detected = False
    stale_detected = False
    for proof in raw_current_proofs:
        if proof["verification_receipt_id"] in consumed or proof["held_out_receipt_id"] in consumed:
            replayed_detected = True
            continue
        if latest_reopen is not None:
            try:
                verified_dt = datetime.fromisoformat(str(proof["verified_at"]))
                if verified_dt.utcoffset() is None or verified_dt < latest_reopen:
                    stale_detected = True
                    continue
            except ValueError:
                stale_detected = True
                continue
        current_proofs_list.append(proof)
    current_proofs = tuple(current_proofs_list)

    conflicts = []
    if replayed_detected:
        conflicts.append("replayed_outcome_receipt")
    if stale_detected:
        conflicts.append("stale_outcome_receipt")
    if status in ("DONE", "CANCELLED") and (active or queued):
        conflicts.append("terminal_ticket_with_outstanding_work")
    if status == "DONE" and not current_proofs:
        conflicts.append("completion_without_verified_outcome")
    if status == "CLAIMED" and not history[-1]["owner"]:
        conflicts.append("claim_owner_missing")
    if len(active) > 1:
        conflicts.append("multiple_claims")
    if len({p["head_sha"] for p in proofs}) > 1:
        conflicts.append("multiple_verified_heads")
    if work_order_readback is not None:
        rb_ok = (
            isinstance(work_order_readback, Mapping)
            and work_order_readback.get("is_draft") is True
            and _readback_empty_recipients(work_order_readback)
            and work_order_readback.get("ticket_id") == ticket_id
            and work_order_readback.get("work_order_id") == work_order_id
            and (
                "revision" not in work_order_readback
                or work_order_readback.get("revision") == history[-1]["revision"]
            )
        )
        if not rb_ok:
            conflicts.append("admission_readback_mismatch")
    return {
        "foundup_id": view.foundup_id, "ticket_id": ticket_id, "work_order_id": work_order_id,
        "holoindex_query": "ticket:" + work_order_id,
        "snapshot_id": view.snapshot_id, "brain_view_id": view.foundup_brain_view_id,
        "work_state_revision": state["work_state_revision"], "history": history,
        "reported_status": status, "reported_owner": history[-1]["owner"],
        "active_claim_count": len(active), "queued_count": len(queued),
        "verified_work_outcomes": proofs, "current_revision_outcomes": current_proofs, "review_reasons": tuple(conflicts),
        "work_authority": False, "memory_write": False,
    }
