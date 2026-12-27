"""Transaction boundaries for claiming, starting and retiring post-merge tasks."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from .holoindex_postmerge_claim_contract import (
    MAX_POSTMERGE_CLAIM_LEASE_SECONDS,
    begin_holoindex_postmerge_write_fence,
    build_holoindex_postmerge_claim_context,
    holoindex_postmerge_claim_binding_valid,
)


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
