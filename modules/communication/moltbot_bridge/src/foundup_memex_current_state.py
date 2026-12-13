"""Canonical FoundUp Memex current-state adapter.

The existing FoundUp Brain assembler remains the implementation component for
backward compatibility. This module establishes the public Memex terminology:
Brain is one durable-consolidation component inside the complete FoundUp Memex.

WSP_00 / WSP_97 boundary:
- pure delegation to the verified read-only assembler;
- no Brain, Breadcrumb, roadmap, HoloIndex, queue, worker, or repository write;
- no CABR, stakeholder, delegate, or governance authority is inferred.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from modules.communication.moltbot_bridge.src.foundup_brain_current_state import (
    FOUNDUP_BRAIN_VIEW_ACCEPTED,
    FOUNDUP_BRAIN_VIEW_REJECTED,
    FOUNDUP_BRAIN_VIEW_SCHEMA_VERSION,
    FoundUpBrainAssemblyResult,
    FoundUpBrainView,
    assemble_foundup_brain_current_state,
)
from modules.communication.moltbot_bridge.src.foundup_memex_ticket_recall import (
    TicketRevision,
    reconcile_ticket,
    ticket_history,
)
from modules.communication.moltbot_bridge.src.reddog_operational_context_snapshot import (
    OperationalContextSnapshot,
)

FOUNDUP_MEMEX_VIEW_SCHEMA_VERSION = FOUNDUP_BRAIN_VIEW_SCHEMA_VERSION
FOUNDUP_MEMEX_VIEW_ACCEPTED = FOUNDUP_BRAIN_VIEW_ACCEPTED
FOUNDUP_MEMEX_VIEW_REJECTED = FOUNDUP_BRAIN_VIEW_REJECTED

FoundUpMemexView = FoundUpBrainView
FoundUpMemexAssemblyResult = FoundUpBrainAssemblyResult


def assemble_foundup_memex_current_state(
    *,
    foundup_id: str,
    snapshot: OperationalContextSnapshot,
    identity: Mapping[str, Any],
    roadmap_state: Mapping[str, Any] | None = None,
    verified_outcomes: Sequence[Any] = (),
    now_iso: str | None = None,
    resident_mode: bool = True,
    legacy_single_foundup_compatibility: bool = False,
    policy_foundup_scope: Sequence[str] | None = None,
) -> FoundUpMemexAssemblyResult:
    """Assemble the read-only current-state Memex view for one FoundUp.

    This compatibility-safe adapter intentionally delegates to the existing
    proven Brain assembler. It does not add a storage system or new authority.
    """

    return assemble_foundup_brain_current_state(
        foundup_id=foundup_id,
        snapshot=snapshot,
        identity=identity,
        roadmap_state=roadmap_state,
        verified_outcomes=verified_outcomes,
        now_iso=now_iso,
        resident_mode=resident_mode,
        legacy_single_foundup_compatibility=legacy_single_foundup_compatibility,
        policy_foundup_scope=policy_foundup_scope,
    )


def recall_foundup_memex_ticket(
    *, foundup_id: str, project: str, ticket_id: str, revisions: Sequence[TicketRevision],
    expected_revision: str, project_scope: Mapping[str, str],
    work_order_bindings: Mapping[tuple[str, str], str],
    snapshot: OperationalContextSnapshot, identity: Mapping[str, Any],
    roadmap_state: Mapping[str, Any], now: datetime, verified_outcomes: Sequence[Any] = (),
    revision_outcomes: Mapping[tuple[str, str, str], str] | None = None,
    consumed_receipt_ids: Sequence[str] = (),
    work_order_readback: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Read a bounded ticket timeline, never dispatch or modify the assembled view.

    The trusted caller supplies the live revision, scope and work-order mapping
    independently of the untrusted row. Only resident verified capabilities count.
    """
    if not foundup_id or project_scope.get(project) != foundup_id:
        raise ValueError("ticket_project_not_authorized")
    work_order_id = work_order_bindings.get((project, ticket_id))
    if not work_order_id:
        raise ValueError("ticket_work_order_not_bound")
    history = ticket_history(
        revisions, project=project, ticket_id=ticket_id, expected_revision=expected_revision, now=now,
    )
    result = assemble_foundup_memex_current_state(
        foundup_id=foundup_id, snapshot=snapshot, identity=identity, now_iso=now.isoformat(),
        policy_foundup_scope=(foundup_id,), verified_outcomes=verified_outcomes,
        roadmap_state=roadmap_state,
    )
    if not result.accepted or result.view is None:
        raise ValueError("ticket_snapshot_rejected:" + ",".join(result.rejection_reasons))
    return reconcile_ticket(
        result.view, history, ticket_id=ticket_id, work_order_id=work_order_id,
        expected_outcome_id=(revision_outcomes or {}).get((project, ticket_id, expected_revision)),
        consumed_receipt_ids=consumed_receipt_ids,
        work_order_readback=work_order_readback,
    )
