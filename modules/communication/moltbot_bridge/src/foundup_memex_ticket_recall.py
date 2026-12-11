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


def reconcile_ticket(
    view: FoundUpBrainView, history: tuple[dict[str, str], ...], *,
    ticket_id: str, work_order_id: str, expected_outcome_id: str | None = None,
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
    current_proofs = tuple(p for p in proofs if expected_outcome_id and p["outcome_id"] == expected_outcome_id)
    conflicts = []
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
