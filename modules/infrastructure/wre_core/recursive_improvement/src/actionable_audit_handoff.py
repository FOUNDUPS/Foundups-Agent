"""Read-only detector for ACTIONABLE_AUDIT_WITHOUT_EXECUTABLE_HANDOFF (PHASE_6_RSI_CORRECTION).

All checks are strictly read-only projections (work_authority=False) and never
echo raw audit, receipt, commit SHA, or ticket identifiers into serialized
ErrorPattern messages or context.
"""

from __future__ import annotations

from collections import Counter
import re
from typing import Any, Callable, Mapping, Sequence


_ACTIONABLE_DISPOSITIONS = frozenset({"ACTIONABLE", "CANDIDATE_CHANGE", "HEALTH_DEBT"})
_TRACKED_WORK_STATUSES = frozenset({"OPEN", "CLAIMED", "BLOCKED", "VERIFY", "PENDING_REVIEW", "DONE"})
_ACCEPTED_VERDICTS = frozenset({"PASS", "ACCEPTED", "APPROVED"})
_GIT_SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
_PLACEHOLDER_IDENTITIES = frozenset({
    "", "unknown", "pending", "none", "null", "nil", "self", "n/a", "na", "tbd", "todo",
    "-", "--", "unassigned", "not_assigned", "not assigned", "unclaimed", "nobody",
    "no_one", "no one", "missing", "empty", "unset", "placeholder",
})

_RECEIPT_ID_KEYS = ("audit_id", "receipt_id", "id")
_ROW_TICKET_KEYS = ("id", "ticket_id", "Ticket", "key", "work_id")
_RECEIPT_SCALAR_TICKET_KEYS = ("ticket_id", "Ticket", "work_id")
_ROW_STATUS_KEYS = ("Status", "status")
_AUTHOR_KEYS = ("Owner", "owner", "author", "claimant", "implementer")
_REVIEW_MAP_AUTHOR_KEYS = ("Owner", "owner", "author", "claimant", "implementer")
_REVIEWER_KEYS = ("independent_reviewer", "reviewer")
_ROW_VERDICT_KEYS = ("review_state", "verdict", "review_verdict", "review_status")
_REVIEW_MAP_VERDICT_KEYS = ("review_state", "verdict", "review_verdict", "review_status", "status", "result")
_RECEIPT_VERDICT_KEYS = ("review_state", "verdict", "review_verdict", "review_status")
_ROW_REVIEWED_TICKET_KEYS = ("reviewed_ticket", "reviewed_work_id")
_REVIEW_MAP_TICKET_KEYS = ("reviewed_ticket", "reviewed_work_id", "ticket_id", "Ticket", "id", "key", "work_id")
_RECEIPT_REVIEWED_TICKET_KEYS = ("reviewed_ticket", "reviewed_work_id")
_TARGET_REV_KEYS = ("candidate_sha", "head_sha", "head", "expected_revision", "revision", "commit_sha", "sha")
_ROW_REVIEWED_REV_KEYS = ("reviewed_sha", "reviewed_head", "reviewed_revision", "reviewed_commit")
_REVIEW_MAP_REV_KEYS = (*_ROW_REVIEWED_REV_KEYS, *_TARGET_REV_KEYS)
_RECEIPT_REVIEWED_REV_KEYS = ("reviewed_sha", "reviewed_head", "reviewed_revision", "reviewed_commit")
_SOURCE_REV_KEYS = (
    "source_sha", "base_sha", "source_revision",
    "base_revision", "reviewed_source_sha", "reviewed_base_sha",
)
_NESTED_REVIEW_KEYS = ("independent_review", "review")
_UNSUPPORTED_REVIEW_KEYS = ("independent_reviews", "reviews")
_ALLOWED_REVIEW_MAP_KEYS = frozenset({
    "independent_acceptance",
    *_REVIEW_MAP_TICKET_KEYS,
    *_REVIEW_MAP_VERDICT_KEYS,
    *_REVIEW_MAP_AUTHOR_KEYS,
    *_REVIEWER_KEYS,
    *_REVIEW_MAP_REV_KEYS,
    *_SOURCE_REV_KEYS,
})


def _valid_identity(value: Any) -> str:
    tok = value.strip() if isinstance(value, str) else ""
    return tok if tok and tok.casefold() not in _PLACEHOLDER_IDENTITIES else ""


def _valid_ticket(value: Any) -> str:
    tok = value.strip() if isinstance(value, str) else ""
    return tok if tok and tok == value and tok.casefold() not in _PLACEHOLDER_IDENTITIES else ""


def _valid_status(value: Any) -> str:
    tok = value.strip().upper() if isinstance(value, str) else ""
    return tok if tok else ""


def _valid_accepted_verdict(value: Any) -> str:
    tok = value.strip().upper() if isinstance(value, str) else ""
    return "ACCEPTED" if tok in _ACCEPTED_VERDICTS else ""


def _valid_sha40(value: Any) -> str:
    return value if isinstance(value, str) and bool(_GIT_SHA40_RE.fullmatch(value)) else ""


def _has_any_key(mapping: Mapping[str, Any], keys: Sequence[str]) -> bool:
    return any(key in mapping for key in keys)


def _canonical_value(value: Any) -> Any:
    """Build a deterministic hashable representation for pre-dedupe receipt equivalence."""
    if isinstance(value, Mapping):
        return ("map", tuple(sorted(((str(k), _canonical_value(v)) for k, v in value.items()), key=lambda item: item[0])))
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        return ("seq", tuple(_canonical_value(item) for item in value))
    if isinstance(value, (set, frozenset)):
        return ("set", tuple(sorted((_canonical_value(item) for item in value), key=repr)))
    if isinstance(value, (str, bytes, int, float, bool)) or value is None:
        return (type(value).__name__, value)
    return (type(value).__name__, repr(value))


def _collect_consistent(
    sources: Sequence[tuple[Mapping[str, Any], Sequence[str]]],
    validator: Callable[[Any], str],
    *,
    casefold: bool = False,
    allow_released_null_claimant: bool = False,
) -> tuple[str, bool]:
    """Validate that every present alias across ``sources`` is valid and mutually consistent."""
    canonical = ""
    compare = ""
    for mapping, keys in sources:
        released = (
            allow_released_null_claimant
            and isinstance(mapping.get("claim_state"), str)
            and mapping["claim_state"].strip().upper() == "RELEASED"
        )
        for key in keys:
            if key not in mapping:
                continue
            raw_val = mapping[key]
            if released and key == "claimant" and raw_val is None:
                continue
            norm = validator(raw_val)
            if not norm:
                return ("", False)
            cmp_val = norm.casefold() if casefold else norm
            if not canonical:
                canonical = norm
                compare = cmp_val
            elif cmp_val != compare:
                return ("", False)
    return (canonical, True)


def _extract_receipt_dedupe_id(receipt: Mapping[str, Any]) -> tuple[str, bool]:
    return _collect_consistent(
        [(receipt, _RECEIPT_ID_KEYS)],
        lambda v: v.strip() if isinstance(v, str) and v.strip() else "",
    )


def _extract_receipt_ticket(receipt: Mapping[str, Any]) -> tuple[str, bool]:
    """Extract a single unambiguous, non-conflicting ticket binding from ``receipt``."""
    scalar, ok = _collect_consistent([(receipt, _RECEIPT_SCALAR_TICKET_KEYS)], _valid_ticket)
    if not ok:
        return ("", False)

    found: set[str] = {scalar} if scalar else set()
    if "tickets" in receipt:
        multiple = receipt["tickets"]
        if not isinstance(multiple, Sequence) or isinstance(multiple, (str, bytes)) or not multiple:
            return ("", False)
        for item in multiple:
            tok = _valid_ticket(item)
            if not tok:
                return ("", False)
            found.add(tok)

    if len(found) != 1:
        return ("", False)
    return (next(iter(found)), True)


def _is_actionable(receipt: Mapping[str, Any]) -> bool:
    disposition = str(receipt.get("disposition") or "").strip().upper()
    if disposition == "DEFERRED_WITH_OWNER":
        if _valid_identity(receipt.get("owner")):
            return False
    if receipt.get("actionable") is True:
        return True
    return disposition in _ACTIONABLE_DISPOSITIONS


def _extract_nested_review_maps(
    row: Mapping[str, Any],
    receipt: Mapping[str, Any],
) -> tuple[list[Mapping[str, Any]], list[Mapping[str, Any]], bool]:
    """Extract validated nested review mappings across ``row`` and ``receipt``."""
    row_maps: list[Mapping[str, Any]] = []
    all_maps: list[Mapping[str, Any]] = []
    for src in (row, receipt):
        if _has_any_key(src, _UNSUPPORTED_REVIEW_KEYS):
            return ([], [], False)
        for key in _NESTED_REVIEW_KEYS:
            if key not in src:
                continue
            sub = src[key]
            if not isinstance(sub, Mapping) or not sub:
                return ([], [], False)
            if any(not isinstance(uk, str) or uk not in _ALLOWED_REVIEW_MAP_KEYS for uk in sub):
                return ([], [], False)
            all_maps.append(sub)
            if src is row:
                row_maps.append(sub)
    return (row_maps, all_maps, True)


def _build_verified_work_index(
    work: Mapping[str, Sequence[Mapping[str, Any]]] | Sequence[Mapping[str, Any]],
) -> tuple[dict[str, list[Mapping[str, Any]]], set[str]]:
    """Build ticket -> rows map while tainting keys with conflicting or mismatched row identities."""
    index: dict[str, list[Mapping[str, Any]]] = {}
    tainted: set[str] = set()

    def _raw_row_ticket_tokens(row: Mapping[str, Any]) -> set[str]:
        tokens: set[str] = set()
        for key in _ROW_TICKET_KEYS:
            tok = _valid_ticket(row.get(key))
            if tok:
                tokens.add(tok)
        return tokens

    if isinstance(work, Mapping):
        for raw_key, bucket in work.items():
            key = _valid_ticket(raw_key)
            if not key:
                if isinstance(raw_key, str):
                    tainted.add(raw_key.strip())
                continue
            if not isinstance(bucket, Sequence) or isinstance(bucket, (str, bytes)):
                tainted.add(key)
                continue
            rows_for_key: list[Mapping[str, Any]] = []
            for row in bucket:
                if not isinstance(row, Mapping):
                    tainted.add(key)
                    continue
                row_tid, row_ok = _collect_consistent([(row, _ROW_TICKET_KEYS)], _valid_ticket)
                if not row_ok or not row_tid or row_tid != key:
                    tainted.add(key)
                    tainted.update(_raw_row_ticket_tokens(row))
                    continue
                rows_for_key.append(row)
            index.setdefault(key, []).extend(rows_for_key)
        return (index, tainted)

    for row in work:
        if not isinstance(row, Mapping):
            continue
        row_tid, row_ok = _collect_consistent([(row, _ROW_TICKET_KEYS)], _valid_ticket)
        if not row_ok or not row_tid:
            tainted.update(_raw_row_ticket_tokens(row))
            continue
        index.setdefault(row_tid, []).append(row)
    return (index, tainted)


def _row_status(row: Mapping[str, Any]) -> str:
    status, ok = _collect_consistent([(row, _ROW_STATUS_KEYS)], _valid_status)
    return status if ok else ""


def _row_reviewer_collides_with_author(row: Mapping[str, Any] | None, receipt: Mapping[str, Any]) -> bool:
    sources: list[Mapping[str, Any]] = [receipt]
    if row is not None:
        sources.insert(0, row)
    for top in tuple(sources):
        for key in _NESTED_REVIEW_KEYS:
            sub = top.get(key)
            if isinstance(sub, Mapping):
                sources.append(sub)

    authors: set[str] = set()
    for src in sources:
        for key in _AUTHOR_KEYS:
            ident = _valid_identity(src.get(key))
            if ident:
                authors.add(ident.casefold())
    if not authors:
        return False

    reviewers: set[str] = set()
    for src in sources:
        for key in _REVIEWER_KEYS:
            ident = _valid_identity(src.get(key))
            if ident:
                reviewers.add(ident.casefold())
    return bool(authors & reviewers)


def _row_has_independent_acceptance(
    row: Mapping[str, Any],
    receipt: Mapping[str, Any],
    *,
    ticket_id: str,
) -> bool:
    """Require consistent non-author reviewer, positive verdict, exact ticket, and 40-hex SHA bindings."""
    if not _valid_ticket(ticket_id) or _row_status(row) != "DONE":
        return False

    row_review_maps, all_review_maps, nested_ok = _extract_nested_review_maps(row, receipt)
    if not nested_ok:
        return False

    for src in (row, receipt, *all_review_maps):
        if "independent_acceptance" in src and src["independent_acceptance"] is not True:
            return False

    # 1. Exact ticket identity consistency across receipt, index, row, and explicit review binding.
    row_ticket, row_ticket_ok = _collect_consistent([(row, _ROW_TICKET_KEYS)], _valid_ticket)
    if not row_ticket_ok or row_ticket != ticket_id:
        return False

    has_explicit_rev_ticket = _has_any_key(row, _ROW_REVIEWED_TICKET_KEYS) or any(
        _has_any_key(rm, _REVIEW_MAP_TICKET_KEYS) for rm in row_review_maps
    )
    if not has_explicit_rev_ticket:
        return False
    reviewed_ticket, reviewed_ticket_ok = _collect_consistent(
        [
            (row, _ROW_REVIEWED_TICKET_KEYS),
            (receipt, _RECEIPT_REVIEWED_TICKET_KEYS),
            *((rm, _REVIEW_MAP_TICKET_KEYS) for rm in all_review_maps),
        ],
        _valid_ticket,
    )
    if not reviewed_ticket_ok or reviewed_ticket != ticket_id:
        return False

    # 2. Consistent positive verdict across all present top-level and nested verdict fields.
    has_explicit_verdict = _has_any_key(row, _ROW_VERDICT_KEYS) or any(
        _has_any_key(rm, _REVIEW_MAP_VERDICT_KEYS) for rm in row_review_maps
    )
    if not has_explicit_verdict:
        return False
    verdict, verdict_ok = _collect_consistent(
        [
            (row, _ROW_VERDICT_KEYS),
            (receipt, _RECEIPT_VERDICT_KEYS),
            *((rm, _REVIEW_MAP_VERDICT_KEYS) for rm in all_review_maps),
        ],
        _valid_accepted_verdict,
    )
    if not verdict_ok or not verdict:
        return False

    # 3. Unique consistent author/owner identity and distinct unique reviewer identity.
    if not _has_any_key(row, _AUTHOR_KEYS):
        return False
    author, author_ok = _collect_consistent(
        [
            (row, _AUTHOR_KEYS),
            (receipt, _AUTHOR_KEYS),
            *((rm, _REVIEW_MAP_AUTHOR_KEYS) for rm in all_review_maps),
        ],
        _valid_identity,
        casefold=True,
        allow_released_null_claimant=True,
    )
    if not author_ok or not author:
        return False

    has_explicit_reviewer = _has_any_key(row, _REVIEWER_KEYS) or any(
        _has_any_key(rm, _REVIEWER_KEYS) for rm in row_review_maps
    )
    if not has_explicit_reviewer:
        return False
    reviewer, reviewer_ok = _collect_consistent(
        [
            (row, _REVIEWER_KEYS),
            (receipt, _REVIEWER_KEYS),
            *((rm, _REVIEWER_KEYS) for rm in all_review_maps),
        ],
        _valid_identity,
        casefold=True,
    )
    if not reviewer_ok or not reviewer or reviewer.casefold() == author.casefold():
        return False

    # 4. Qualified immutable 40-char lowercase hex Git SHA consistency across target and reviewed fields.
    if not _has_any_key(row, _TARGET_REV_KEYS):
        return False
    has_explicit_rev_sha = _has_any_key(row, _ROW_REVIEWED_REV_KEYS) or any(
        _has_any_key(rm, _REVIEW_MAP_REV_KEYS) for rm in row_review_maps
    )
    if not has_explicit_rev_sha:
        return False
    rev_sha, rev_ok = _collect_consistent(
        [
            (row, _TARGET_REV_KEYS),
            (receipt, _TARGET_REV_KEYS),
            (row, _ROW_REVIEWED_REV_KEYS),
            (receipt, _RECEIPT_REVIEWED_REV_KEYS),
            *((rm, _REVIEW_MAP_REV_KEYS) for rm in all_review_maps),
        ],
        _valid_sha40,
    )
    if not rev_ok or not rev_sha:
        return False

    # 5. Qualified immutable 40-char hex source/base SHA consistency whenever present.
    _, source_ok = _collect_consistent(
        [
            (row, _SOURCE_REV_KEYS),
            (receipt, _SOURCE_REV_KEYS),
            *((rm, _SOURCE_REV_KEYS) for rm in all_review_maps),
        ],
        _valid_sha40,
    )
    if not source_ok:
        return False
    if _has_any_key(receipt, _SOURCE_REV_KEYS) and not (
        _has_any_key(row, _SOURCE_REV_KEYS) or any(_has_any_key(rm, _SOURCE_REV_KEYS) for rm in row_review_maps)
    ):
        return False

    return True


def _evaluate_receipt_codes(
    receipt: Mapping[str, Any],
    work_index: dict[str, list[Mapping[str, Any]]],
    tainted_tickets: set[str],
    *,
    force_unaccepted: bool = False,
) -> set[str]:
    """Return violation codes for a single receipt evaluation without mutating state."""
    emitted: set[str] = set()
    if not _is_actionable(receipt):
        return emitted

    ticket_id, ticket_ok = _extract_receipt_ticket(receipt)
    matched_rows = (
        work_index.get(ticket_id, [])
        if ticket_ok and ticket_id and ticket_id not in tainted_tickets
        else []
    )
    unique_row = matched_rows[0] if len(matched_rows) == 1 else None
    status = _row_status(unique_row) if unique_row is not None else ""
    _, _, nested_ok = _extract_nested_review_maps(unique_row or {}, receipt)
    if not nested_ok:
        emitted.add("actionable_audit_invalid_input")

    accepted = (
        False
        if force_unaccepted or not nested_ok or unique_row is None
        else _row_has_independent_acceptance(unique_row, receipt, ticket_id=ticket_id)
    )
    self_reviewed = _row_reviewer_collides_with_author(unique_row, receipt)

    claims_done = (
        receipt.get("self_certified") is True
        or receipt.get("resolved") is True
        or str(receipt.get("status") or "").strip().upper() == "DONE"
        or self_reviewed
    )
    if claims_done and not accepted:
        emitted.add("actionable_audit_self_certified")

    if unique_row is None or status not in _TRACKED_WORK_STATUSES:
        emitted.add("actionable_audit_without_executable_handoff")
        return emitted

    if status == "DONE" and not accepted:
        emitted.add("actionable_audit_independent_acceptance_missing")
    return emitted


def audit_actionable_audits(
    snapshot: Mapping[str, Any],
    work: Mapping[str, Sequence[Mapping[str, Any]]] | Sequence[Mapping[str, Any]] | None,
    counts: Counter[str],
) -> None:
    """Populate aggregate violation counts for snapshot['actionable_audits'] without mutation."""
    receipts = snapshot.get("actionable_audits")
    if receipts is None:
        return
    if not isinstance(receipts, Sequence) or isinstance(receipts, (str, bytes)):
        counts["actionable_audit_invalid_input"] += 1
        return
    if snapshot.get("work_authority_available") is False or work is None or snapshot.get("work") is None:
        if any(isinstance(r, Mapping) and _is_actionable(r) for r in receipts):
            counts["actionable_audit_authority_unknown"] += 1
        return
    if not isinstance(work, (Mapping, Sequence)) or isinstance(work, (str, bytes)):
        counts["actionable_audit_invalid_input"] += 1
        return

    work_index, tainted_tickets = _build_verified_work_index(work)

    # Group keyed receipts first so conflicting duplicates are detected in BOTH arrival orders before dedupe.
    keyed_groups: dict[str, list[Mapping[str, Any]]] = {}
    ordered_units: list[tuple[str | None, list[Mapping[str, Any]]]] = []
    for receipt in receipts:
        if not isinstance(receipt, Mapping):
            counts["actionable_audit_invalid_input"] += 1
            continue
        dedupe_key, key_ok = _extract_receipt_dedupe_id(receipt)
        if not key_ok:
            counts["actionable_audit_invalid_input"] += 1
            ordered_units.append(("", [receipt]))
            continue
        if dedupe_key:
            if dedupe_key not in keyed_groups:
                keyed_groups[dedupe_key] = []
                ordered_units.append((dedupe_key, keyed_groups[dedupe_key]))
            keyed_groups[dedupe_key].append(receipt)
        else:
            ordered_units.append((None, [receipt]))

    for unit_key, group in ordered_units:
        if unit_key == "":
            for code in _evaluate_receipt_codes(group[0], work_index, tainted_tickets, force_unaccepted=True):
                counts[code] += 1
            continue
        if unit_key is None:
            for code in _evaluate_receipt_codes(group[0], work_index, tainted_tickets):
                counts[code] += 1
            continue

        distinct_forms = {_canonical_value(item) for item in group}
        if len(distinct_forms) == 1:
            for code in _evaluate_receipt_codes(group[0], work_index, tainted_tickets):
                counts[code] += 1
            continue

        # Conflicting duplicates sharing unit_key: order-invariant fail-closed union of violation codes.
        conflict_codes: set[str] = set()
        any_actionable = False
        for item in group:
            if _is_actionable(item):
                any_actionable = True
            conflict_codes.update(
                _evaluate_receipt_codes(item, work_index, tainted_tickets, force_unaccepted=True)
            )
        if not conflict_codes:
            conflict_codes.add(
                "actionable_audit_without_executable_handoff"
                if any_actionable
                else "actionable_audit_invalid_input"
            )
        for code in conflict_codes:
            counts[code] += 1


def verify_actionable_audit_handoff(
    audit_receipts: Sequence[Mapping[str, Any]] | None,
    work_rows: Sequence[Mapping[str, Any]] | Mapping[str, Sequence[Mapping[str, Any]]] | None,
    *,
    work_orders: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Standalone read-only check verifying actionable audits map to tracked Kitchen tickets."""
    del work_orders  # Reserved for future read-only correlation without mutating claims.
    counts: Counter[str] = Counter()
    if audit_receipts is None or work_rows is None:
        return {
            "status": "UNKNOWN",
            "ok": False,
            "missing_handoff_count": 0,
            "self_certified_count": 0,
            "independent_acceptance_missing_count": 0,
            "codes": ("actionable_audit_authority_unknown",),
            "work_authority": False,
        }

    snapshot = {
        "actionable_audits": audit_receipts,
        "work": work_rows,
        "work_authority_available": True,
    }
    audit_actionable_audits(snapshot, work_rows, counts)
    codes = tuple(sorted(counts.keys()))
    ok = not codes
    status = "PASS" if ok else ("UNKNOWN" if "actionable_audit_authority_unknown" in counts else "FAIL")
    return {
        "status": status,
        "ok": ok,
        "missing_handoff_count": counts.get("actionable_audit_without_executable_handoff", 0),
        "self_certified_count": counts.get("actionable_audit_self_certified", 0),
        "independent_acceptance_missing_count": counts.get(
            "actionable_audit_independent_acceptance_missing", 0
        ),
        "codes": codes,
        "work_authority": False,
    }
