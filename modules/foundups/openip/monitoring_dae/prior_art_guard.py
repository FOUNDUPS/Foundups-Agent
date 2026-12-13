"""Non-exhaustive pre-priority-date screening and fail-closed privacy guard for OpenIP."""

from __future__ import annotations

import re
from datetime import date
from typing import Tuple

from .schemas import EvidenceClass, PriorArtReference, PriorArtScreenResult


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
    """Screen a candidate reference under OpenIP pre-priority and privacy rules.

    This is a non-exhaustive screening filter and NEVER a novelty, validity, or
    legal exclusion decision.

    Rules enforced:
    1. Privacy guard (fail-closed): Any non-public item, item flagged with
       contains_private_markers=True, or item matching PRIVATE_LEAK_PATTERNS is
       classified as REJECTED_PRIVATE_LEAK.
    2. Ordinary public pre-priority gate: Public references strictly earlier than
       target_priority_date (``ref.publication_date < target_priority_date``) qualify
       as ``RETROACTIVE_PRIOR_ART``.
    3. Earlier-filed / later-published candidate routing: Public references with
       ``ref.publication_date >= target_priority_date`` whose ``ref.filing_date`` is
       strictly earlier than ``target_priority_date`` are explicitly routed to
       ``COUNSEL_REVIEW`` (not discarded as ordinary post-priority and not treated
       as an ordinary published retroactive bar).
    4. Same-day or post-priority references without an earlier filing date are
       classified as ``REJECTED_POST_PRIORITY``.
    """
    if not ref.is_public or ref.contains_private_markers:
        return EvidenceClass.REJECTED_PRIVATE_LEAK

    combined = " ".join([ref.ref_id, ref.title, ref.source_url, ref.excerpt])
    if contains_private_leak(combined):
        return EvidenceClass.REJECTED_PRIVATE_LEAK

    if ref.publication_date < target_priority_date:
        return EvidenceClass.RETROACTIVE_PRIOR_ART

    if ref.filing_date is not None and ref.filing_date < target_priority_date:
        return EvidenceClass.COUNSEL_REVIEW

    return EvidenceClass.REJECTED_POST_PRIORITY


def screen_prior_art_candidate(
    ref: PriorArtReference,
    target_priority_date: date,
) -> PriorArtScreenResult:
    """Return classification plus explicit non-exhaustive screening metadata."""
    evidence_class = classify_evidence(ref, target_priority_date)
    return PriorArtScreenResult(
        evidence_class=evidence_class,
        requires_counsel_review=(evidence_class == EvidenceClass.COUNSEL_REVIEW),
        is_exhaustive_search=False,
        is_legal_determination=False,
    )
