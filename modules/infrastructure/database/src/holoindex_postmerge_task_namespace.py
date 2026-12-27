"""Exact-SHA AgentDB lifecycle for protected HoloIndex maintenance tasks."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Mapping

from .holoindex_postmerge_claim_contract import (
    MAX_POSTMERGE_CLAIM_LEASE_SECONDS,
    begin_holoindex_postmerge_write_fence,
    build_holoindex_postmerge_claim_context,
    holoindex_postmerge_claim_binding_valid,
    holoindex_postmerge_completed_replay_valid,
)

from .protected_autonomous_task_namespace import (
    HOLOINDEX_POSTMERGE_TASK_PREFIX,
    ProtectedAutonomousTaskNamespaceMixin,
    has_holoindex_postmerge_task_binding,
    has_protected_task_binding,
    is_canonical_holoindex_postmerge_task_id,
    is_holoindex_postmerge_task_id,
    is_protected_autonomous_task_id,
)


def _valid_task_binding(task_id: str, context: Mapping[str, Any]) -> bool:
    target_sha = str(context.get("target_repo_head_sha") or "")
    authority_digest = str(context.get("authority_root_digest") or "")
    return bool(
        task_id == HOLOINDEX_POSTMERGE_TASK_PREFIX + target_sha
        and is_canonical_holoindex_postmerge_task_id(task_id)
        and context.get("schema_version")
        == "holoindex_postmerge_coordination_v1"
        and context.get("source") == "holoindex_postmerge_coordinator"
        and context.get("request_event_id")
        == "holoindex_postmerge_requested:" + target_sha
        and authority_digest.startswith("sha256:")
        and len(authority_digest) == 71
        and all(char in "0123456789abcdef" for char in authority_digest[7:])
    )


def _stored_binding(
    owner: Any, task_id: str, expected_status: str
) -> tuple[str, dict[str, Any]] | None:
    rows = owner.db.execute_query(
        "SELECT status, context FROM agents_autonomous_tasks WHERE task_id = ?",
        (task_id,),
    )
    if not rows or str(rows[0].get("status") or "") != expected_status:
        return None
    raw_context = str(rows[0].get("context") or "")
    try:
        context = json.loads(raw_context)
    except (TypeError, ValueError):
        return None
    if not isinstance(context, dict) or not _valid_task_binding(task_id, context):
        return None
    return raw_context, context


def create_holoindex_postmerge_task_if_absent(
    owner: Any,
    *,
    task_id: str,
    description: str,
    required_skills: list[str],
    estimated_complexity: float,
    priority_score: float,
    context: dict[str, Any],
) -> bool:
    if not _valid_task_binding(task_id, context):
        return False
    return owner.db.execute_write(
        "INSERT OR IGNORE INTO agents_autonomous_tasks "
        "(task_id, description, required_skills, estimated_complexity, "
        "priority_score, context) VALUES (?, ?, ?, ?, ?, ?)",
        (
            task_id, description, json.dumps(required_skills),
            estimated_complexity, priority_score, json.dumps(context),
        ),
    ) > 0


def _retry_context_valid(
    stored: Mapping[str, Any], supplied: Mapping[str, Any], retry_at: str
) -> bool:
    mutable = {"retry_count", "retry_not_before"}
    old = {key: value for key, value in stored.items() if key not in mutable}
    new = {key: value for key, value in supplied.items() if key not in mutable}
    stored_count = stored.get("retry_count")
    supplied_count = supplied.get("retry_count")
    sequence_valid = (
        type(stored_count) is int
        and type(supplied_count) is int
        and supplied_count == stored_count + 1
    )
    return old == new and sequence_valid and supplied.get("retry_not_before") == retry_at


def schedule_holoindex_postmerge_task_retry(
    owner: Any, task_id: str, *, context: dict[str, Any], retry_not_before: str
) -> bool:
    stored = _stored_binding(owner, task_id, "failed")
    if stored is None or not _valid_task_binding(task_id, context):
        return False
    raw_context, stored_context = stored
    if not _retry_context_valid(stored_context, context, retry_not_before):
        return False
    return owner.db.execute_write(
        "UPDATE agents_autonomous_tasks SET status = 'retry_wait', context = ?, "
        "retry_not_before = ?, assigned_to = NULL, assigned_at = NULL "
        "WHERE task_id = ? AND status = 'failed' AND context = ?",
        (json.dumps(context), retry_not_before, task_id, raw_context),
    ) > 0


def requeue_holoindex_postmerge_task(
    owner: Any, task_id: str, *, expected_status: str = "retry_wait"
) -> bool:
    stored = _stored_binding(owner, task_id, expected_status)
    if stored is None:
        return False
    raw_context, _ = stored
    return owner.db.execute_write(
        "UPDATE agents_autonomous_tasks SET status = 'pending', "
        "retry_not_before = NULL, assigned_to = NULL, assigned_at = NULL, "
        "completed_at = NULL WHERE task_id = ? AND status = ? AND context = ?",
        (task_id, expected_status, raw_context),
    ) > 0


def reclaim_expired_holoindex_postmerge_task(
    owner: Any, task_id: str, agent_id: str, *, expected_assigned_at: str
) -> bool:
    rows = owner.db.execute_query(
        "SELECT status, assigned_to, assigned_at, context "
        "FROM agents_autonomous_tasks WHERE task_id = ?",
        (task_id,),
    )
    if not rows:
        return False
    row = dict(rows[0])
    raw_context = str(row.get("context") or "")
    try:
        context = json.loads(raw_context)
    except (TypeError, ValueError):
        return False
    if (
        row.get("status") not in {"assigned", "executing"}
        or row.get("assigned_to") != agent_id
        or row.get("assigned_at") != expected_assigned_at
        or not isinstance(context, Mapping)
        or not _valid_task_binding(task_id, context)
        or not holoindex_postmerge_claim_binding_valid(
            task_id=task_id,
            agent_id=agent_id,
            assigned_at=row.get("assigned_at"),
            context=context,
            require_expired=True,
        )
    ):
        return False
    return owner.db.execute_write(
        "UPDATE agents_autonomous_tasks SET status = 'failed', completed_at = ? "
        "WHERE task_id = ? AND status IN ('assigned', 'executing') "
        "AND assigned_to = ? AND assigned_at = ? AND context = ?",
        (
            datetime.now(timezone.utc).isoformat(), task_id, agent_id,
            expected_assigned_at, raw_context,
        ),
    ) == 1


def _pending_task_matches(
    row, context, task_id, *, source, schema, head, authority, lease_seconds,
):
    target_sha = str(context.get("target_repo_head_sha") or "")
    digest = str(context.get("authority_root_digest") or "")
    return (
        str(row.get("status") or "") == "pending"
        and not str(row.get("assigned_to") or "").strip()
        and context.get("source") == source
        and context.get("schema_version") == schema
        and target_sha == head
        and task_id == f"holoindex_postmerge_refresh:{target_sha}"
        and len(target_sha) == 40
        and all(char in "0123456789abcdef" for char in target_sha)
        and digest == authority
        and digest.startswith("sha256:")
        and len(digest) == 71
        and all(char in "0123456789abcdef" for char in digest[7:])
        and type(lease_seconds) is int
        and 1 <= lease_seconds <= MAX_POSTMERGE_CLAIM_LEASE_SECONDS
    )


def _assign_pending_task(conn, task_id, agent_id, raw_context, context, lease_seconds):
    claim_id = "hpmc_" + uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    claimed_context = build_holoindex_postmerge_claim_context(
        task_id=task_id,
        agent_id=agent_id,
        base_context=context,
        claim_id=claim_id,
        issued_at=now,
        lease_seconds=lease_seconds,
    )
    if claimed_context is None:
        return ""
    claimed = conn.execute(
        """
        UPDATE agents_autonomous_tasks
        SET assigned_to = ?, assigned_at = ?, status = 'assigned', context = ?
        WHERE task_id = ? AND status = 'pending'
          AND (assigned_to IS NULL OR assigned_to = '') AND context = ?
        """,
        (agent_id, now.isoformat(), json.dumps(claimed_context), task_id, raw_context),
    ).rowcount
    return claim_id if claimed == 1 else ""


def claim_holoindex_postmerge_task(
    store, task_id: str, agent_id: str, *, expected_source: str,
    expected_schema_version: str, expected_target_repo_head_sha: str,
    expected_authority_root_digest: str,
    lease_seconds: int = MAX_POSTMERGE_CLAIM_LEASE_SECONDS,
) -> str:
    try:
        with store.db.get_connection() as conn:
            row = conn.execute(
                """
                SELECT status, assigned_to, context FROM agents_autonomous_tasks
                WHERE task_id = ?
                """ + begin_holoindex_postmerge_write_fence(store.db, conn),
                (task_id,),
            ).fetchone()
            if row is None:
                return ""
            raw_context = str(row.get("context") or "")
            context = store._parse_task_context(dict(row))
            if not _pending_task_matches(
                row, context, task_id, source=expected_source, schema=expected_schema_version,
                head=expected_target_repo_head_sha, authority=expected_authority_root_digest,
                lease_seconds=lease_seconds,
            ):
                return ""
            return _assign_pending_task(conn, task_id, agent_id, raw_context, context, lease_seconds)
    except Exception:
        return ""


def _bound_task_context(store, conn, task_id, agent_id, claim_id, digest, *, starting):
    # Starting execution must take the writer fence before checking the lease clock.
    fence = begin_holoindex_postmerge_write_fence(store.db, conn) if starting else ""
    row = conn.execute(
        """
        SELECT status, assigned_to, assigned_at, context FROM agents_autonomous_tasks
        WHERE task_id = ?
        """ + fence,
        (task_id,),
    ).fetchone()
    if row is None:
        return None
    raw_context = str(row.get("context") or "")
    context = store._parse_task_context(dict(row))
    statuses = ("assigned",) if starting else ("assigned", "executing")
    if str(row.get("status") or "") not in statuses or str(row.get("assigned_to") or "") != agent_id:
        return None
    if not holoindex_postmerge_claim_binding_valid(
        task_id=task_id,
        agent_id=agent_id,
        assigned_at=row.get("assigned_at"),
        context=context,
        expected_claim_id=claim_id,
        expected_digest=digest,
        require_active=starting,
    ):
        return None
    return raw_context


def start_holoindex_postmerge_execution(
    store, task_id: str, agent_id: str, *, claim_id: str, claim_binding_digest: str,
) -> bool:
    try:
        with store.db.get_connection() as conn:
            raw_context = _bound_task_context(
                store, conn, task_id, agent_id, claim_id, claim_binding_digest, starting=True,
            )
            if raw_context is None:
                return False
            return conn.execute(
                """
                UPDATE agents_autonomous_tasks SET status = 'executing'
                WHERE task_id = ? AND status = 'assigned' AND assigned_to = ? AND context = ?
                """,
                (task_id, agent_id, raw_context),
            ).rowcount == 1
    except Exception:
        return False


def fail_holoindex_postmerge_task(
    store, task_id: str, agent_id: str, *, claim_id: str, claim_binding_digest: str,
    status: str = "failed",
) -> bool:
    if status not in {"failed", "superseded"}:
        return False
    try:
        with store.db.get_connection() as conn:
            raw_context = _bound_task_context(
                store, conn, task_id, agent_id, claim_id, claim_binding_digest, starting=False,
            )
            if raw_context is None:
                return False
            return conn.execute(
                """
                UPDATE agents_autonomous_tasks SET status = ?, completed_at = ?
                WHERE task_id = ? AND status IN ('assigned', 'executing')
                  AND assigned_to = ? AND context = ?
                """,
                (status, datetime.now(timezone.utc).isoformat(), task_id, agent_id, raw_context),
            ).rowcount == 1
    except Exception:
        return False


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


class HoloIndexPostmergeTaskNamespaceMixin(ProtectedAutonomousTaskNamespaceMixin):
    create_holoindex_postmerge_task_if_absent = create_holoindex_postmerge_task_if_absent
    reclaim_expired_holoindex_postmerge_task = reclaim_expired_holoindex_postmerge_task
    requeue_holoindex_postmerge_task = requeue_holoindex_postmerge_task
    schedule_holoindex_postmerge_task_retry = schedule_holoindex_postmerge_task_retry


__all__ = [
    "HOLOINDEX_POSTMERGE_TASK_PREFIX",
    "HoloIndexPostmergeTaskNamespaceMixin",
    "has_holoindex_postmerge_task_binding",
    "has_protected_task_binding",
    "is_canonical_holoindex_postmerge_task_id",
    "is_holoindex_postmerge_task_id",
    "is_protected_autonomous_task_id",
]
