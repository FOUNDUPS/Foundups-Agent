"""Commit the HoloIndex completion event and both terminal transitions together."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from .holoindex_postmerge_claim_contract import (
    begin_holoindex_postmerge_write_fence,
    holoindex_postmerge_claim_binding_valid,
    holoindex_postmerge_completed_replay_valid,
)


def _read_completion_rows(db, conn, task_id, request_event_id, completion_event_id):
    task = conn.execute(
        """
        SELECT status, assigned_to, assigned_at, completed_at, context
        FROM agents_autonomous_tasks
        WHERE task_id = ?
        """ + begin_holoindex_postmerge_write_fence(db, conn),
        (task_id,),
    ).fetchone()
    request = conn.execute(
        "SELECT resolution_status, payload FROM agents_coordination_events WHERE event_id = ?",
        (request_event_id,),
    ).fetchone()
    existing = conn.execute(
        "SELECT payload FROM agents_coordination_events WHERE event_id = ?",
        (completion_event_id,),
    ).fetchone()
    return task, request, existing


def _execution_claim_is_current(task, context, *, task_id, agent_id, claim_id, digest, now):
    return (
        task is not None
        and str(task.get("status") or "") == "executing"
        and str(task.get("assigned_to") or "") == agent_id
        and holoindex_postmerge_claim_binding_valid(
            task_id=task_id, agent_id=agent_id, assigned_at=task.get("assigned_at"),
            context=context, expected_claim_id=claim_id, expected_digest=digest,
            now=now, require_active=True,
        )
    )


def _pending_request_matches(request, expected_digest: str) -> bool:
    if request is None or str(request.get("resolution_status") or "") != "pending":
        return False
    try:
        payload = json.loads(str(request.get("payload") or ""))
    except (TypeError, ValueError):
        return False
    return isinstance(payload, dict) and payload.get("payload_digest") == expected_digest


def _record_completion(
    conn, *, completion_event_id, agent_id, payload_json, request_event_id,
    request_payload_raw, completion_now, task_id, task_context_raw,
):
    conn.execute(
        """
        INSERT INTO agents_coordination_events
        (event_id, event_type, initiator_agent, target_agents, payload)
        VALUES (?, ?, ?, ?, ?)
        """,
        (completion_event_id, "holoindex_postmerge_maintenance_completed",
         agent_id, json.dumps(["wre"]), payload_json),
    )
    request_count = conn.execute(
        """
        UPDATE agents_coordination_events SET resolution_status = 'completed'
        WHERE event_id = ? AND resolution_status = 'pending' AND payload = ?
        """,
        (request_event_id, request_payload_raw),
    ).rowcount
    task_count = conn.execute(
        """
        UPDATE agents_autonomous_tasks SET completed_at = ?, status = 'completed'
        WHERE task_id = ? AND status = 'executing' AND assigned_to = ? AND context = ?
        """,
        (completion_now.isoformat(), task_id, agent_id, task_context_raw),
    ).rowcount
    if request_count != 1 or task_count != 1:
        # Raising out of get_connection rolls back both the event and the other update.
        raise RuntimeError("holoindex_postmerge_completion_conflict")


def commit_holoindex_postmerge_completion(
    store, *, task_id: str, agent_id: str, request_event_id: str,
    request_payload_digest: str, completion_event_id: str, completion_payload: dict[str, Any],
    claim_id: str, claim_binding_digest: str,
) -> bool:
    """Write the completion proof and terminal transitions, or validate a replay."""
    try:
        with store.db.get_connection() as conn:
            task, request, existing = _read_completion_rows(
                store.db, conn, task_id, request_event_id, completion_event_id,
            )
            payload_json = json.dumps(completion_payload)
            task_context_raw = str(task.get("context") or "") if task is not None else ""
            request_payload_raw = str(request.get("payload") or "") if request is not None else ""
            context = store._parse_task_context(dict(task)) if task is not None else {}
            if existing is not None:
                return task is not None and holoindex_postmerge_completed_replay_valid(
                    task_id=task_id, agent_id=agent_id, task=task, context=context,
                    request=request, existing_payload_raw=existing.get("payload"),
                    completion_payload=completion_payload, claim_id=claim_id,
                    claim_binding_digest=claim_binding_digest,
                )

            completion_now = datetime.now(timezone.utc)
            if not _execution_claim_is_current(
                task, context, task_id=task_id, agent_id=agent_id, claim_id=claim_id,
                digest=claim_binding_digest, now=completion_now,
            ) or not _pending_request_matches(request, request_payload_digest):
                return False
            _record_completion(
                conn, completion_event_id=completion_event_id, agent_id=agent_id,
                payload_json=payload_json, request_event_id=request_event_id,
                request_payload_raw=request_payload_raw, completion_now=completion_now,
                task_id=task_id, task_context_raw=task_context_raw,
            )
            return True
    except Exception:
        return False
