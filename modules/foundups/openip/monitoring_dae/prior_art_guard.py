"""Strict pre-priority-date and fail-closed privacy gate for OpenIP."""

from __future__ import annotations

import re
from datetime import date
from typing import Tuple

from .schemas import EvidenceClass, PriorArtReference


class PrivateLeakageError(ValueError):
    """Raised when private Drive IDs or internal ledgers enter a public projection."""


# Fail-closed patterns that must never appear in public dossiers or disclosures.
PRIVATE_LEAK_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"docs\.google\.com/(?:document|spreadsheets|presentation)/d/[A-Za-z0-9_-]+", re.I),
    re.compile(r"drive\.google\.com/drive/folders/[A-Za-z0-9_-]+", re.I),
    re.compile(r"\b0[01]_(?:OPENIP|HENTAI_TOYS)(?:_MOSH_PIT)?\b", re.I),
    re.compile(r"\bPRIVATE_LEDGER\b", re.I),
    re.compile(r"\bINTERNAL_COUNSEL_ONLY\b", re.I),
    re.compile(r"\bDO_NOT_PUBLISH_PRIVATE\b", re.I),
    re.compile(r"[A-Za-z0-9._%+-]+@gmail\.com\b", re.I),
)


def contains_private_leak(text: str) -> list[str]:
    """Return list of matched private pattern strings found in text."""
    hits: list[str] = []
    for pattern in PRIVATE_LEAK_PATTERNS:
        if pattern.search(text):
            hits.append(pattern.pattern)
    return hits


def assert_public_projection_clean(text: str) -> None:
    """Raise PrivateLeakageError if text contains any private/internal marker."""
    hits = contains_private_leak(text)
    if hits:
        raise PrivateLeakageError(
            f"Public projection blocked due to private marker(s): {', '.join(hits)}"
        )


def classify_evidence(
    ref: PriorArtReference,
    target_priority_date: date,
) -> EvidenceClass:
    """Classify a candidate reference under OpenIP priority-date and privacy rules.

    Rules enforced:
    1. Privacy gate (fail-closed): Any non-public item, item flagged with
       contains_private_markers=True, or item matching PRIVATE_LEAK_PATTERNS is
       classified as REJECTED_PRIVATE_LEAK.
    2. Priority-date gate: Only public references strictly earlier than
       target_priority_date (`ref.publication_date < target_priority_date`) qualify
       as RETROACTIVE_PRIOR_ART. Same-day or post-priority references cannot
       retroactively invalidate the target priority date and are classified as
       REJECTED_POST_PRIORITY (candidates for forward defensive publication only).
    """
    if not ref.is_public or ref.contains_private_markers:
        return EvidenceClass.REJECTED_PRIVATE_LEAK

    combined = " ".join([ref.ref_id, ref.title, ref.source_url, ref.excerpt])
    if contains_private_leak(combined):
        return EvidenceClass.REJECTED_PRIVATE_LEAK

    if ref.publication_date < target_priority_date:
        return EvidenceClass.RETROACTIVE_PRIOR_ART

    return EvidenceClass.REJECTED_POST_PRIORITY
