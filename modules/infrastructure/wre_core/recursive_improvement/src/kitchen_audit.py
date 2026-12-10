"""Read-only exception detector for authorized, projected Kitchen snapshots."""

from __future__ import annotations

from collections import Counter, defaultdict
import json
import re
import sys

from .core import ErrorPattern, PatternType


def _number(value):
    number = str(value)
    if not re.fullmatch("[1-9][0-9]*", number):
        raise ValueError
    return number


def _index(rows, key):
    """Keep duplicates visible. Never choose an arbitrary winner."""
    if not isinstance(rows, list):
        raise ValueError
    index = defaultdict(list)
    for row in rows:
        value = row[key]
        if key in ("number", "PR"):
            value = _number(value)
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            raise ValueError
        index[value].append(row)
    return index


def _same_head(left, right):
    return bool(isinstance(left, str) and re.fullmatch("[0-9a-f]{40}", left) and left == right)


def audit(snapshot: dict) -> list[ErrorPattern]:
    """Return aggregate exception patterns only. Never authorize a release."""
    menu = _index(snapshot["menu"], "Key")
    work = _index(snapshot["work"], "Ticket")
    claim_source = snapshot.get("claims")
    claims = {} if claim_source is None else _index(claim_source, "Ticket")
    monitor = snapshot.get("pr_review")
    review = {} if monitor is None else _index(monitor, "PR")
    prs = _index(snapshot["prs"], "number")
    counts = Counter()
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
