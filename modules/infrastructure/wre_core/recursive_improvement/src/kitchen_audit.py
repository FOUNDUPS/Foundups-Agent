"""Read-only exception detector and work-order integrity guard for Kitchen snapshots."""

from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime
import json
import re
import sys
from typing import Any, Mapping, Sequence

from .actionable_audit_handoff import audit_actionable_audits, verify_actionable_audit_handoff
from .core import ErrorPattern, Improvement, PatternType


_ACTIVE_WORK_STATUSES = frozenset({"OPEN", "CLAIMED", "BLOCKED", "REOPENED", "PENDING_REVIEW"})
_TERMINAL_WORK_STATUSES = frozenset({"DONE", "CANCELLED"})
_ACTIVE_WORK_ORDER_STATUSES = frozenset({"OPEN", "CLAIMED", "ACTIVE", "DRAFT", "PENDING_REVIEW"})
_ACTIVE_QUEUE_SECTIONS = frozenset({"active_queue", "ACTIVE_QUEUE"})
STALE_PR_FAILURE_TAGS = frozenset({
    "CI_FAILED_SCOPE_GATE",
    "HOLD_DO_NOT_MERGE",
    "SECURITY_GATE_BLOCKED_UNVERIFIED",
    "BLOCKED_UNVERIFIED",
    "CI_FAILED",
    "MERGE_CONFLICT",
})
KNOWN_HELD_SCOPES = frozenset({
    "physical_iphone_acceptance",
    "runtime_activation",
    "platform_wsp62_monoliths",
    "apex_footer_scope",
})


def _number(value):
    number = str(value)
    if not re.fullmatch("[1-9][0-9]*", number):
        raise ValueError
    return number


def _valid_key(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _index(rows, key):
    """Keep duplicates visible. Never choose an arbitrary winner."""
    if not isinstance(rows, list):
        raise ValueError
    index = defaultdict(list)
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError
        value = row[key]
        if key in ("number", "PR"):
            value = _number(value)
        if not _valid_key(value):
            raise ValueError
        index[value].append(row)
    return index


def _index_with_unkeyed(rows, key, counts: Counter):
    """Index keyed rows while counting unkeyed/blank-keyed rows safely."""
    if not isinstance(rows, list):
        raise ValueError
    index = defaultdict(list)
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError
        value = row.get(key)
        if not _valid_key(value):
            counts["unkeyed_row"] += 1
            continue
        index[value].append(row)
    return index


def _same_head(left, right):
    return bool(isinstance(left, str) and re.fullmatch("[0-9a-f]{40}", left) and left == right)


def _extract_work_order_id(row: Mapping[str, Any]) -> str | None:
    for field in ("work_order_id", "draft_id"):
        val = row.get(field)
        if _valid_key(val):
            return val
    return None


def _extract_ticket_id(row: Mapping[str, Any]) -> str | None:
    for field in ("Ticket", "ticket_id"):
        val = row.get(field)
        if _valid_key(val):
            return val
    return None


def _recipients_empty(readback: Mapping[str, Any]) -> bool:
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


def _check_work_row_placement(row: Mapping[str, Any], status: str, counts: Counter) -> None:
    section = row.get("section", row.get("queue_section"))
    archived = row.get("archived")
    placement_valid = row.get("placement_valid")
    if status in _ACTIVE_WORK_STATUSES:
        if archived is True or placement_valid is False:
            counts["misplaced_open_row"] += 1
        elif section is not None and str(section).strip() not in _ACTIVE_QUEUE_SECTIONS:
            counts["misplaced_open_row"] += 1
    elif status in _TERMINAL_WORK_STATUSES:
        if section is not None and str(section).strip() in _ACTIVE_QUEUE_SECTIONS:
            counts["misplaced_terminal_row"] += 1


def _audit_work_orders(
    snapshot: Mapping[str, Any],
    work: Mapping[str, list[Mapping[str, Any]]],
    counts: Counter,
) -> None:
    work_orders_raw = snapshot.get("work_orders")
    if work_orders_raw is None:
        return
    if not isinstance(work_orders_raw, list):
        raise ValueError

    by_wo_id: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    by_draft_id: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    by_ticket_rev: dict[tuple[str, str], list[Mapping[str, Any]]] = defaultdict(list)
    linked_tickets: set[str] = set()
    require_readback = snapshot.get("require_reciprocal_readback") is True

    for wo in work_orders_raw:
        if not isinstance(wo, Mapping):
            raise ValueError
        wo_id = _extract_work_order_id(wo)
        ticket = _extract_ticket_id(wo)
        if not wo_id or not ticket:
            counts["unkeyed_row"] += 1
            continue
        if wo.get("work_order_id") is not None and not _valid_key(wo.get("work_order_id")):
            counts["unkeyed_row"] += 1
            continue
        if wo.get("draft_id") is not None and not _valid_key(wo.get("draft_id")):
            counts["unkeyed_row"] += 1
            continue

        by_wo_id[wo_id].append(wo)
        draft_id = wo.get("draft_id")
        if _valid_key(draft_id):
            by_draft_id[draft_id].append(wo)
        revision = wo.get("revision") or wo.get("message_id")
        if _valid_key(revision):
            by_ticket_rev[(ticket, revision)].append(wo)

        work_rows = work.get(ticket, [])
        if not work_rows:
            counts["orphan_work_order"] += 1
        else:
            linked_tickets.add(ticket)
            if len(work_rows) == 1:
                work_row = work_rows[0]
                work_status = work_row.get("Status", "")
                if re.fullmatch(r"CLAIMED:\S+ \d{4}-\d{2}-\d{2} \d{2}:\d{2} JST", str(work_status)):
                    work_status = "CLAIMED"
                wo_status = str(wo.get("status", "OPEN")).strip()
                if wo.get("stale") is True:
                    counts["stale_active_work_order"] += 1
                elif wo_status in _ACTIVE_WORK_ORDER_STATUSES and work_status in _TERMINAL_WORK_STATUSES:
                    counts["stale_active_work_order"] += 1
                elif wo_status in _TERMINAL_WORK_STATUSES and work_status in _ACTIVE_WORK_STATUSES:
                    counts["stale_active_work_order"] += 1
                expected_rev = work_row.get("expected_revision") or work_row.get("revision")
                if _valid_key(expected_rev) and _valid_key(revision) and revision != expected_rev:
                    counts["stale_active_work_order"] += 1
                work_owner = work_row.get("Owner")
                wo_owner = wo.get("owner")
                if _valid_key(work_owner) and _valid_key(wo_owner) and work_owner != wo_owner:
                    counts["work_order_owner_mismatch"] += 1

        readback = wo.get("readback")
        if wo.get("readback_verified") is False or (require_readback and readback is None):
            counts["missing_reciprocal_readback"] += 1
        elif readback is not None:
            if not isinstance(readback, Mapping):
                counts["admission_readback_mismatch"] += 1
            else:
                rb_ok = (
                    readback.get("is_draft") is True
                    and _recipients_empty(readback)
                    and readback.get("ticket_id", ticket) == ticket
                    and (
                        wo.get("work_order_id") is None
                        or readback.get("work_order_id", wo.get("work_order_id")) == wo.get("work_order_id")
                    )
                    and (
                        wo.get("draft_id") is None
                        or readback.get("draft_id", wo.get("draft_id")) == wo.get("draft_id")
                    )
                    and (
                        revision is None
                        or readback.get("revision", revision) == revision
                    )
                    and (
                        wo.get("owner") is None
                        or readback.get("owner", wo.get("owner")) == wo.get("owner")
                    )
                )
                if not rb_ok:
                    counts["admission_readback_mismatch"] += 1

    for entries in by_wo_id.values():
        if len(entries) > 1:
            counts["duplicate_work_order"] += 1
    for entries in by_draft_id.values():
        if len(entries) > 1:
            counts["duplicate_work_order"] += 1
    for entries in by_ticket_rev.values():
        if len(entries) > 1:
            counts["duplicate_work_order"] += 1

    # Check work rows claiming a work_order_id/draft_id that is absent from work_orders.
    known_ids = set(by_wo_id.keys()) | set(by_draft_id.keys())
    for ticket, rows in work.items():
        if len(rows) != 1:
            continue
        row = rows[0]
        declared = _extract_work_order_id(row)
        if declared and declared not in known_ids:
            counts["orphan_work_order"] += 1


def audit(snapshot: dict) -> list[ErrorPattern]:
    """Return aggregate exception patterns only. Never authorize a release."""
    counts = Counter()
    menu = _index_with_unkeyed(snapshot["menu"], "Key", counts)
    work = _index_with_unkeyed(snapshot["work"], "Ticket", counts)
    claim_source = snapshot.get("claims")
    claims = {} if claim_source is None else _index_with_unkeyed(claim_source, "Ticket", counts)
    monitor = snapshot.get("pr_review")
    review = {} if monitor is None else _index(monitor, "PR")
    prs = _index(snapshot["prs"], "number")
    if claim_source is None:
        counts["claims_unavailable"] += 1
    if monitor is None:
        counts["pr_review_unavailable"] += 1
    if not menu:
        counts["empty_menu"] += 1

    for ticket in work.keys() | claims.keys():
        rows = work.get(ticket, [])
        owners = claims.get(ticket, [])
        if len(rows) != 1:
            counts["duplicate_work" if rows else "orphan_claim"] += 1
            continue
        row = rows[0]
        status = row["Status"]
        if re.fullmatch(r"CLAIMED:\S+ \d{4}-\d{2}-\d{2} \d{2}:\d{2} JST", status):
            status = "CLAIMED"
        if status == "CLAIMED" and claim_source is not None:
            if (len(owners) != 1 or not isinstance(row.get("Owner"), str)
                    or not row["Owner"].strip() or row["Owner"] != owners[0].get("Owner")):
                counts["claim_disagreement"] += 1
        elif owners:
            counts["unexpected_claim"] += 1
        if status not in {"OPEN", "CLAIMED", "BLOCKED", "DONE"}:
            counts["unknown_work_state"] += 1
        _check_work_row_placement(row, status, counts)

    _audit_work_orders(snapshot, work, counts)
    reconcile_merged_pr_vs_kitchen_tickets(work, prs, counts=counts)
    if "actionable_audits" in snapshot:
        audit_actionable_audits(snapshot, work, counts)

    for rows in menu.values():
        if len(rows) != 1:
            counts["duplicate_menu_id"] += 1
            continue
        item = rows[0]
        if item.get("scope") == "hold":
            if item.get("Ready?") not in ("No", "N/A"):
                counts["hold_conflict"] += 1
            continue
        if item.get("scope") != "public":
            counts["scope_unknown"] += 1
            continue
        ticket = item["Kitchen order"]
        orders = work.get(ticket, [])
        if len(orders) != 1:
            counts["work_missing_or_ambiguous"] += 1
        done = len(orders) == 1 and orders[0]["Status"] == "DONE"
        verified = claim_source is not None
        for gate in ("tls", "identity", "tenant", "guest", "member"):
            if item.get(gate) is not True:
                counts["verify_" + gate] += 1
                verified = False
        for column, gate in (
            ("Subdomain?", "dns"), ("Landing page?", "landing"), ("Pop-up?", "popup"),
            ("Theme skill?", "theme"), ("Mall opens?", "mall"),
        ):
            if item.get(column) != "Yes":
                counts["verify_" + gate] += 1
                verified = False
        dependencies = item.get("pr_dependencies", [])
        if not isinstance(dependencies, list):
            raise ValueError
        if item.get("pr") is not None:
            dependencies = [item, *dependencies]
        if not dependencies and item.get("no_pr_required") is not True:
            counts["pr_policy_unknown"] += 1
            verified = False
        for dependency in dependencies:
            number = _number(dependency["pr"])
            matches = prs.get(number, [])
            if len(matches) != 1:
                counts["pr_missing_or_ambiguous"] += 1
                verified = False
            else:
                pr = matches[0]
                if not _same_head(dependency.get("reviewed_head"), pr.get("headRefOid")):
                    counts["head_review_needed"] += 1
                    verified = False
                if pr.get("state") != "MERGED" or pr.get("main_verified") is not True:
                    counts["merge_unverified"] += 1
                    verified = False
        if (done or item.get("Ready?") == "Yes") and (
            not verified or not done or ticket in claims or item.get("Ready?") != "Yes"
        ):
            counts["completion_conflict"] += 1

    for number, entries in review.items():
        if len(entries) > 1:
            counts["duplicate_monitor"] += 1
        if number not in prs:
            counts["monitor_missing_source"] += 1
    for number, rows in prs.items():
        if len(rows) > 1:
            counts["duplicate_pr"] += 1
        for pr in rows:
            if pr.get("state") == "OPEN":
                counts["open_pr"] += 1
                entries = review.get(number, [])
                if monitor is not None and not entries:
                    counts["untracked_pr"] += 1
                elif len(entries) == 1 and not _same_head(
                    entries[0].get("Head"), pr.get("headRefOid")
                ):
                    counts["monitor_head_stale"] += 1
                if pr.get("mergeStateStatus") in {"BLOCKED", "DIRTY", "UNSTABLE"}:
                    counts["blocked_pr"] += 1
                if pr.get("reviewDecision") != "APPROVED":
                    counts["review_pending"] += 1

    return [
        ErrorPattern(
            pattern_id="kitchen." + code, pattern_type=PatternType.VIOLATION,
            error_type="KitchenException", error_message=code, stack_trace=[],
            context={}, frequency=count,
        )
        for code, count in sorted(counts.items())
    ]


def verify_work_order_admission(
    ticket_row: Mapping[str, Any],
    work_order_readback: Mapping[str, Any] | None,
    *,
    existing_work_orders: Sequence[Mapping[str, Any]] = (),
    consumed_receipt_ids: Sequence[str] = (),
    current_revision: str | None = None,
    latest_observed_at: datetime | None = None,
) -> dict[str, Any]:
    """Enforce reciprocal readback, duplicate prevention, and stale/replay rejection."""
    reasons: list[str] = []
    project = ticket_row.get("project") if isinstance(ticket_row, Mapping) else None
    ticket_id = _extract_ticket_id(ticket_row) if isinstance(ticket_row, Mapping) else None
    work_order_id = ticket_row.get("work_order_id") if isinstance(ticket_row, Mapping) else None
    draft_id = ticket_row.get("draft_id") if isinstance(ticket_row, Mapping) else None
    revision = ticket_row.get("revision") if isinstance(ticket_row, Mapping) else None
    receipt_id = ticket_row.get("receipt_id") if isinstance(ticket_row, Mapping) else None
    owner = ticket_row.get("owner") if isinstance(ticket_row, Mapping) else None

    if not all(_valid_key(v) for v in (project, ticket_id, work_order_id, draft_id, revision, receipt_id)):
        reasons.append("unkeyed_row")

    if _valid_key(receipt_id) and receipt_id in set(consumed_receipt_ids):
        reasons.append("replayed_receipt")

    if current_revision is not None and _valid_key(revision) and revision != current_revision:
        reasons.append("stale_receipt")

    if latest_observed_at is not None and isinstance(ticket_row, Mapping):
        obs_raw = ticket_row.get("observed_at")
        if obs_raw is not None:
            try:
                obs_dt = obs_raw if isinstance(obs_raw, datetime) else datetime.fromisoformat(str(obs_raw))
                if obs_dt.utcoffset() is None or latest_observed_at.utcoffset() is None or obs_dt < latest_observed_at:
                    reasons.append("stale_receipt")
            except ValueError:
                reasons.append("stale_receipt")

    for existing in existing_work_orders:
        if not isinstance(existing, Mapping):
            continue
        if _valid_key(work_order_id) and existing.get("work_order_id") == work_order_id:
            reasons.append("duplicate_work_order")
        if _valid_key(draft_id) and existing.get("draft_id") == draft_id:
            reasons.append("duplicate_work_order")
        if (
            _valid_key(project) and _valid_key(ticket_id) and _valid_key(revision)
            and existing.get("project") == project
            and _extract_ticket_id(existing) == ticket_id
            and existing.get("revision") == revision
        ):
            reasons.append("duplicate_revision_key")

    if work_order_readback is None or not isinstance(work_order_readback, Mapping):
        reasons.append("missing_reciprocal_readback")
    else:
        if work_order_readback.get("stale") is True:
            reasons.append("stale_receipt")
        if work_order_readback.get("is_draft") is not True:
            reasons.append("non_draft_work_order")
        if not _recipients_empty(work_order_readback):
            reasons.append("external_recipients_present")
        readback_match = (
            work_order_readback.get("ticket_id") == ticket_id
            and work_order_readback.get("work_order_id") == work_order_id
            and work_order_readback.get("draft_id") == draft_id
            and work_order_readback.get("revision") == revision
            and (owner is None or work_order_readback.get("owner") == owner)
        )
        if not readback_match:
            reasons.append("admission_readback_mismatch")

    unique_reasons = tuple(sorted(set(reasons)))
    return {
        "admitted": not unique_reasons,
        "reasons": unique_reasons,
        "project": project if _valid_key(project) else "",
        "ticket_id": ticket_id or "",
        "work_order_id": work_order_id if _valid_key(work_order_id) else "",
        "draft_id": draft_id if _valid_key(draft_id) else "",
        "revision": revision if _valid_key(revision) else "",
        "receipt_id": receipt_id if _valid_key(receipt_id) else "",
        "work_authority": False,
    }


def enforce_claim_integrity(
    active_claim: Mapping[str, Any] | None,
    *,
    actor: str,
    action: str,
    claim_revision: str,
    expected_revision: str,
    requested_owner: str | None = None,
) -> dict[str, Any]:
    """Preserve existing active claims and reject forged or stale owner releases."""
    preserved = deepcopy(dict(active_claim)) if isinstance(active_claim, Mapping) else None
    reasons: list[str] = []

    if not _valid_key(actor):
        reasons.append("invalid_claim_actor")
    if action not in {"claim", "release"}:
        reasons.append("invalid_claim_action")
    if not _valid_key(claim_revision) or not _valid_key(expected_revision):
        reasons.append("unkeyed_row")

    is_active = bool(
        isinstance(active_claim, Mapping)
        and (active_claim.get("status") == "CLAIMED" or active_claim.get("active") is True)
    )
    active_owner = active_claim.get("owner") if isinstance(active_claim, Mapping) else None
    active_rev = active_claim.get("claim_revision") if isinstance(active_claim, Mapping) else None

    if action == "claim":
        if requested_owner is not None and requested_owner != actor:
            reasons.append("forged_claim_owner")
        if is_active:
            reasons.append("duplicate_claim" if actor == active_owner else "claim_already_active")
        elif _valid_key(claim_revision) and _valid_key(expected_revision) and claim_revision != expected_revision:
            reasons.append("stale_claim_revision")
    elif action == "release":
        if not is_active:
            reasons.append("no_active_claim")
        else:
            if actor != active_owner:
                reasons.append("forged_owner_release")
            if claim_revision != active_rev or claim_revision != expected_revision:
                reasons.append("stale_owner_release")

    unique_reasons = tuple(sorted(set(reasons)))
    if unique_reasons:
        resulting = preserved
    elif action == "claim":
        resulting = {"owner": actor, "status": "CLAIMED", "claim_revision": claim_revision, "active": True}
    else:
        resulting = {"owner": active_owner, "status": "RELEASED", "claim_revision": claim_revision, "active": False}

    return {
        "accepted": not unique_reasons,
        "reasons": unique_reasons,
        "preserved_claim": preserved,
        "resulting_claim": resulting,
    }


def build_trash_can_learning_records(
    patterns: Sequence[ErrorPattern],
    *,
    can_id: str = "CAN-20261213-001",
    root_cause: str,
    repair_ticket: str,
    regression_ref: str,
    evidence_refs: Sequence[str] = (),
) -> list[dict[str, Any]]:
    """Emit structured Trash Can failure-to-regression learning records (never a dispatch or delete)."""
    if not all(_valid_key(v) for v in (can_id, root_cause, repair_ticket, regression_ref)):
        raise ValueError("invalid_trash_can_metadata")
    refs = tuple(ref for ref in evidence_refs if _valid_key(ref))
    records: list[dict[str, Any]] = []
    for pattern in patterns:
        records.append({
            "schema": "trash_can_learning_v1",
            "can_id": can_id,
            "pattern_id": pattern.pattern_id,
            "error_type": pattern.error_type,
            "error_message": pattern.error_message,
            "frequency": int(pattern.frequency),
            "root_cause": root_cause,
            "repair_ticket": repair_ticket,
            "regression_ref": regression_ref,
            "evidence_refs": refs,
            "dispatch_authority": False,
            "deletion_action": False,
            "learning_only": True,
        })
    return records


async def emit_trash_can_learning_to_engine(
    engine: Any,
    patterns: Sequence[ErrorPattern],
    *,
    can_id: str = "CAN-20261213-001",
    root_cause: str,
    repair_ticket: str,
    regression_ref: str,
    evidence_refs: Sequence[str] = (),
) -> list[Improvement]:
    """Bridge structured Trash Can records into existing RecursiveLearningEngine proposals."""
    records = build_trash_can_learning_records(
        patterns,
        can_id=can_id,
        root_cause=root_cause,
        repair_ticket=repair_ticket,
        regression_ref=regression_ref,
        evidence_refs=evidence_refs,
    )
    improvements: list[Improvement] = []
    for record in records:
        err = RuntimeError(f"{record['error_type']}:{record['error_message']}")
        improvement = await engine.process_error(err, record)
        improvements.append(improvement)
    return improvements


def _extract_stale_tags(row: Mapping[str, Any]) -> tuple[str, ...]:
    collected: list[str] = []
    for field in ("failure_tags", "stale_tags", "tags", "status_tags"):
        raw = row.get(field)
        if raw is None:
            continue
        items = [raw] if isinstance(raw, str) else (list(raw) if isinstance(raw, (list, tuple, set)) else [])
        for item in items:
            tag = str(item).strip().upper()
            if tag in STALE_PR_FAILURE_TAGS or tag.startswith(("CI_FAILED", "HOLD_DO_NOT_MERGE", "SECURITY_GATE_BLOCKED")):
                collected.append(tag)
    return tuple(sorted(set(collected)))


def _extract_held_scopes(row: Mapping[str, Any]) -> tuple[str, ...]:
    raw = row.get("held_scopes", ())
    if isinstance(raw, str):
        items = [raw]
    elif isinstance(raw, (list, tuple, set)):
        items = list(raw)
    else:
        return ()
    return tuple(sorted({str(item).strip() for item in items if isinstance(item, str) and item.strip()}))


def _row_pr_numbers(row: Mapping[str, Any]) -> tuple[str, ...]:
    numbers: list[str] = []
    if row.get("pr") is not None:
        numbers.append(_number(row["pr"]))
    raw_prs = row.get("prs", ())
    if isinstance(raw_prs, (list, tuple)):
        for entry in raw_prs:
            if isinstance(entry, Mapping) and entry.get("pr") is not None:
                numbers.append(_number(entry["pr"]))
            elif entry is not None:
                numbers.append(_number(entry))
    return tuple(dict.fromkeys(numbers))


def reconcile_merged_pr_vs_kitchen_tickets(
    work_rows: Sequence[Mapping[str, Any]] | Mapping[str, Sequence[Mapping[str, Any]]],
    prs: Sequence[Mapping[str, Any]] | Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    counts: Counter | None = None,
) -> list[dict[str, Any]]:
    """Reconcile merged GitHub PR receipts against Kitchen work rows without auto-closing holds."""
    rows: list[Mapping[str, Any]] = []
    if isinstance(work_rows, Mapping):
        for group in work_rows.values():
            rows.extend(group)
    else:
        rows.extend(work_rows)

    pr_index: Mapping[str, Sequence[Mapping[str, Any]]]
    if isinstance(prs, Mapping):
        pr_index = prs
    else:
        pr_index = _index(list(prs), "number")

    findings: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        pr_numbers = _row_pr_numbers(row)
        if not pr_numbers:
            continue
        ticket_id = _extract_ticket_id(row) or ""
        status = str(row.get("Status", "")).strip()
        if re.fullmatch(r"CLAIMED:\S+ \d{4}-\d{2}-\d{2} \d{2}:\d{2} JST", status):
            status = "CLAIMED"
        stale_tags = _extract_stale_tags(row)
        held_scopes = _extract_held_scopes(row)

        for number in pr_numbers:
            matches = pr_index.get(number, ())
            if len(matches) != 1:
                continue
            pr = matches[0]
            if pr.get("state") != "MERGED":
                continue

            main_verified = pr.get("main_verified") is True
            review_verified = pr.get("independent_review_verified") is True
            if not main_verified:
                if counts is not None:
                    counts["post_merge_main_ci_unverified"] += 1
                findings.append({
                    "ticket_id": ticket_id,
                    "pr": int(number),
                    "codes": ("post_merge_main_ci_unverified",),
                    "stale_tags": stale_tags,
                    "held_scopes": held_scopes,
                    "closure_allowed": False,
                    "auto_close_allowed": False,
                    "reconciliation_action": "hold_pending_main_ci_verification",
                    "work_authority": False,
                })
                continue

            if not review_verified:
                if counts is not None:
                    counts["independent_review_unverified"] += 1
                findings.append({
                    "ticket_id": ticket_id,
                    "pr": int(number),
                    "codes": ("independent_review_unverified",),
                    "stale_tags": stale_tags,
                    "held_scopes": held_scopes,
                    "closure_allowed": False,
                    "auto_close_allowed": False,
                    "reconciliation_action": "hold_pending_independent_review",
                    "work_authority": False,
                })
                continue

            is_stale = status in {"OPEN", "CLAIMED", "REOPENED", "PENDING_REVIEW"} or bool(stale_tags)
            if is_stale:
                if counts is not None:
                    counts["stale_kitchen_after_verified_merge"] += 1
                action = (
                    "record_merge_receipt_preserve_holds"
                    if held_scopes
                    else "record_merge_receipt_eligible_for_closure_review"
                )
                findings.append({
                    "ticket_id": ticket_id,
                    "pr": int(number),
                    "codes": ("stale_kitchen_after_verified_merge",),
                    "stale_tags": stale_tags,
                    "held_scopes": held_scopes,
                    "closure_allowed": not held_scopes,
                    "auto_close_allowed": False,
                    "reconciliation_action": action,
                    "work_authority": False,
                })
            elif held_scopes:
                findings.append({
                    "ticket_id": ticket_id,
                    "pr": int(number),
                    "codes": (),
                    "stale_tags": (),
                    "held_scopes": held_scopes,
                    "closure_allowed": False,
                    "auto_close_allowed": False,
                    "reconciliation_action": "record_merge_receipt_preserve_holds",
                    "work_authority": False,
                })

    return findings


def verify_recipe_draft_binding(
    drafts: Sequence[Mapping[str, Any]],
    *,
    expected_draft_id: str,
    expected_ticket_id: str,
    expected_owner: str,
    expected_message_id: str | None = None,
    expected_stage: str | None = None,
    previous_message_id: str | None = None,
) -> dict[str, Any]:
    """Validate KITCHEN-SCHEMA-RSI-20261212 recipe binding by stable draft_id."""
    if not all(_valid_key(v) for v in (expected_draft_id, expected_ticket_id, expected_owner)):
        return {
            "valid": False,
            "decision": "REJECTED",
            "reasons": ("unkeyed_row",),
            "draft_id": "",
            "message_id": "",
            "message_id_rotated": False,
            "recipe_count": 0,
            "duplicate_dispatches": 0,
            "work_authority": False,
        }

    competing_draft_ids = {
        str(d.get("draft_id", ""))
        for d in drafts
        if isinstance(d, Mapping)
        and (_extract_ticket_id(d) or d.get("order_id")) == expected_ticket_id
        and (expected_stage is None or d.get("stage") == expected_stage)
        and d.get("status", "DRAFT") == "DRAFT"
        and _valid_key(d.get("draft_id"))
        and d.get("draft_id") != expected_draft_id
    }

    matching = [
        d for d in drafts
        if isinstance(d, Mapping) and d.get("draft_id") == expected_draft_id
    ]
    if not matching:
        return {
            "valid": False,
            "decision": "REJECTED",
            "reasons": ("missing_recipe_draft",),
            "draft_id": expected_draft_id,
            "message_id": "",
            "message_id_rotated": False,
            "recipe_count": 0,
            "duplicate_dispatches": 0,
            "work_authority": False,
        }

    # Edit-in-place preserves one stable draft_id across rotating message_ids.
    latest = matching[-1]
    observed_msg_ids = tuple(
        dict.fromkeys(str(m.get("message_id")) for m in matching if _valid_key(m.get("message_id")))
    )
    current_msg_id = str(latest.get("message_id", "")).strip()
    message_id_rotated = bool(
        (previous_message_id is not None and current_msg_id and current_msg_id != previous_message_id)
        or len(observed_msg_ids) > 1
    )

    hold_reasons: list[str] = []
    reject_reasons: list[str] = []

    if competing_draft_ids:
        reject_reasons.append("duplicate_recipe_draft")
    if latest.get("status", "DRAFT") != "DRAFT" or latest.get("is_draft", True) is not True:
        reject_reasons.append("non_draft_work_order")
    if not _recipients_empty(latest):
        reject_reasons.append("multi_recipient_or_external_draft")
    if expected_message_id is not None and current_msg_id != expected_message_id:
        reject_reasons.append("message_id_mismatch")

    if latest.get("predecessor_only") is True:
        hold_reasons.append("predecessor_only_draft")
    draft_ticket = _extract_ticket_id(latest) or latest.get("order_id")
    if draft_ticket != expected_ticket_id:
        hold_reasons.append("order_mismatch")
    if latest.get("owner") != expected_owner:
        hold_reasons.append("owner_mismatch")
    if expected_stage is not None and latest.get("stage") != expected_stage:
        hold_reasons.append("stage_mismatch")

    all_reasons = tuple(sorted(set([*hold_reasons, *reject_reasons])))
    if hold_reasons:
        decision = "HOLD_FOR_CORRECTION"
    elif reject_reasons:
        decision = "REJECTED"
    else:
        decision = "ADMITTED"

    return {
        "valid": decision == "ADMITTED",
        "decision": decision,
        "reasons": all_reasons,
        "draft_id": expected_draft_id,
        "message_id": current_msg_id,
        "message_id_rotated": message_id_rotated,
        "recipe_count": 1,
        "duplicate_dispatches": 0,
        "work_authority": False,
    }


def verify_claim_mirror_recovery(
    claim_attempts: Sequence[Mapping[str, Any]] = (),
    *,
    root_drive_row: Mapping[str, Any],
    required_revision: str,
    legacy_gmail_claim: Mapping[str, Any] | None = None,
    readback_row: Mapping[str, Any] | None = None,
    action: str = "claim",
    actor: str | None = None,
) -> dict[str, Any]:
    """Enforce KITCHEN-SCHEMA-RSI-20261212 single-winner claim CAS and legacy mirror recovery."""
    if not isinstance(root_drive_row, Mapping) or not _valid_key(required_revision):
        return {
            "accepted": False,
            "reasons": ("invalid_claim_recovery_input",),
            "winners": (),
            "rejected": (),
            "mirror_count": 0,
            "preserved_owner": None,
            "work_authority": False,
        }

    ticket_id = _extract_ticket_id(root_drive_row) or ""
    row_status = str(root_drive_row.get("status", "")).strip()
    row_owner = root_drive_row.get("owner")
    row_rev = root_drive_row.get("revision")

    if action == "release":
        if row_status != "CLAIMED" or not _valid_key(row_owner):
            return {
                "accepted": False,
                "reasons": ("no_active_claim",),
                "winners": (),
                "rejected": (),
                "mirror_count": 0,
                "preserved_owner": row_owner,
                "work_authority": False,
            }
        reasons: list[str] = []
        if not _valid_key(actor) or actor != row_owner:
            reasons.append("forged_owner_release")
        if row_rev != required_revision:
            reasons.append("stale_owner_release")
        return {
            "accepted": not reasons,
            "reasons": tuple(sorted(set(reasons))),
            "winners": (),
            "rejected": (),
            "mirror_count": 0,
            "preserved_owner": row_owner,
            "work_authority": False,
        }

    if action == "mirror":
        reasons = []
        if not isinstance(legacy_gmail_claim, Mapping):
            reasons.append("missing_legacy_claim")
        else:
            legacy_owner = legacy_gmail_claim.get("owner")
            legacy_ticket = _extract_ticket_id(legacy_gmail_claim)
            if legacy_gmail_claim.get("unique") is not True or legacy_gmail_claim.get("released") is not False:
                reasons.append("ambiguous_or_released_legacy_claim")
            if not _valid_key(legacy_ticket) or legacy_ticket != ticket_id:
                reasons.append("ambiguous_claim_ticket_mismatch")
            if not _valid_key(legacy_owner):
                reasons.append("invalid_claim_actor")
            assigned_owner = root_drive_row.get("assigned_owner")
            if _valid_key(assigned_owner) and assigned_owner != legacy_owner:
                reasons.append("conflicting_claim_owner")
            if row_status == "CLAIMED":
                if row_owner != legacy_owner:
                    reasons.append("claim_already_active")
                else:
                    reasons.append("already_mirrored")
            if row_rev != required_revision:
                reasons.append("required_revision_mismatch")
            rb_ok = (
                isinstance(readback_row, Mapping)
                and _extract_ticket_id(readback_row) == ticket_id
                and readback_row.get("owner") == legacy_owner
                and readback_row.get("status") == "CLAIMED"
                and _valid_key(readback_row.get("revision"))
            )
            if not rb_ok:
                reasons.append("missing_or_mismatched_readback")

        unique_reasons = tuple(sorted(set(reasons)))
        return {
            "accepted": not unique_reasons,
            "reasons": unique_reasons,
            "winners": (legacy_gmail_claim["owner"],) if not unique_reasons and isinstance(legacy_gmail_claim, Mapping) else (),
            "rejected": (),
            "mirror_count": 1 if not unique_reasons else 0,
            "preserved_owner": row_owner if row_status == "CLAIMED" else (
                legacy_gmail_claim.get("owner") if not unique_reasons and isinstance(legacy_gmail_claim, Mapping) else None
            ),
            "work_authority": False,
        }

    # Default action == "claim": simultaneous new claim single-winner CAS enforcement.
    winners: list[str] = []
    rejected: list[dict[str, str]] = []
    global_reasons: list[str] = []
    if row_status == "CLAIMED":
        global_reasons.append("claim_already_active")
    elif row_rev != required_revision:
        global_reasons.append("required_revision_mismatch")

    for attempt in claim_attempts:
        att_actor = str(attempt.get("actor", "")).strip() if isinstance(attempt, Mapping) else ""
        att_rev = attempt.get("claim_revision") if isinstance(attempt, Mapping) else None
        att_obs = attempt.get("observed_revision", att_rev) if isinstance(attempt, Mapping) else None
        if not _valid_key(att_actor):
            rejected.append({"actor": att_actor, "reason": "invalid_claim_actor"})
            continue
        if row_status == "CLAIMED" or winners:
            rejected.append({"actor": att_actor, "reason": "claim_already_active"})
            continue
        if row_rev != required_revision or att_rev != required_revision or att_obs != required_revision:
            rejected.append({"actor": att_actor, "reason": "stale_claim_revision"})
            continue
        if readback_row is not None:
            rb_ok = (
                isinstance(readback_row, Mapping)
                and _extract_ticket_id(readback_row) == ticket_id
                and readback_row.get("owner") == att_actor
                and readback_row.get("status") == "CLAIMED"
                and _valid_key(readback_row.get("revision"))
            )
            if not rb_ok:
                rejected.append({"actor": att_actor, "reason": "missing_or_mismatched_readback"})
                global_reasons.append("missing_or_mismatched_readback")
                continue
        winners.append(att_actor)

    unique_reasons = tuple(sorted(set(global_reasons)))
    return {
        "accepted": bool(winners) and not unique_reasons,
        "reasons": unique_reasons,
        "winners": tuple(winners),
        "rejected": tuple(rejected),
        "mirror_count": 0,
        "preserved_owner": winners[0] if winners else row_owner,
        "work_authority": False,
    }


def main():
    try:
        patterns = audit(json.load(sys.stdin))
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
        print('{"error":"invalid_snapshot"}')
        return 2
    print(json.dumps([p.to_dict() for p in patterns]))
    return int(bool(patterns))


if __name__ == "__main__":
    sys.exit(main())
