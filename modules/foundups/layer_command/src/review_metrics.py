"""Data-only advisory review checks over already verified public game metrics.

No inference, replay authentication, selection or promotion authority lives here.
Narrative is deliberately outside this accepted numeric contract.
"""
from __future__ import annotations

import math

from . import experiment as lab


def _number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("finite numeric metric required")
    return value


def expected_review(audit):
    """Derive comparisons from an existing verifier's accepted public metrics."""
    if type(audit) is not dict or audit.get("accepted") is not True:
        raise ValueError("accepted game audit required")
    contexts = audit.get("contexts_per_profile")
    changed = audit.get("parent_candidate_changed_contexts")
    if (type(contexts) is not int or not 1 <= contexts <= 128
            or type(changed) is not int or not 0 <= changed <= contexts):
        raise ValueError("bounded context counts required")
    try:
        rows = [audit["metrics"][name] for name in
                ("legacy-initial", "unchanged-parent", "local-priority-candidate")]
        fitness = [_number(row["fitness"]) for row in rows]
        if any(row["contexts"] != contexts or type(row["contexts"]) is not int for row in rows):
            raise ValueError("metric context counts differ")
    except (KeyError, TypeError) as exc:
        raise ValueError("required profile metrics missing") from exc
    if any(not 0 <= value <= 1 for value in fitness):
        raise ValueError("fitness outside normalized range")
    gain = fitness[2] - fitness[1]
    return dict(contexts=contexts, changed_contexts=changed,
                gain_vs_parent=gain, gain_vs_fixed_control=fitness[2]-fitness[0],
                outcome="IMPROVED" if gain > 0 else "WORSE" if gain < 0 else "UNCHANGED")


def validate_review(text, audit):
    """Reject missing, extra, malformed or contradictory model review fields."""
    if type(text) is not str or not 1 <= len(text.encode("utf-8")) <= 2048:
        raise ValueError("bounded review JSON required")
    value = lab.parse_json(text)
    expected = expected_review(audit)
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError("exact numeric review fields required; narrative is unaccepted")
    for key in ("contexts", "changed_contexts"):
        if type(value[key]) is not int or value[key] != expected[key]:
            raise ValueError("review context claim contradicts measured evidence")
    for key in ("gain_vs_parent", "gain_vs_fixed_control"):
        if abs(_number(value[key])-expected[key]) > 1e-12:
            raise ValueError("review gain contradicts measured evidence")
    if type(value["outcome"]) is not str or value["outcome"] != expected["outcome"]:
        raise ValueError("review outcome contradicts measured evidence")
    return expected
