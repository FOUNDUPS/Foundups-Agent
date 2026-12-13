"""Typed data contracts for the OpenIP Monitoring DAE."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Tuple


class PatentStatus(str, Enum):
    """Explicitly distinguishes publication, application, and granted patent."""

    PUBLISHED_APPLICATION = "published_application"
    PENDING_APPLICATION = "pending_application"
    GRANTED_PATENT = "granted_patent"
    PCT_PUBLISHED = "pct_published"


class EvidenceClass(str, Enum):
    """Classification produced by the strict pre-priority and privacy gate."""

    RETROACTIVE_PRIOR_ART = "retroactive_prior_art"
    FORWARD_DEFENSIVE_PUBLICATION = "forward_defensive_publication"
    REJECTED_POST_PRIORITY = "rejected_post_priority"
    REJECTED_PRIVATE_LEAK = "rejected_private_leak"


@dataclass(frozen=True)
class PatentFiling:
    """Normalized patent publication/application record from an authorized feed."""

    publication_number: str
    jurisdiction: str
    status: PatentStatus
    title: str
    abstract: str
    assignee: str
    filing_date: date
    priority_date: date
    publication_date: date
    cpc_codes: Tuple[str, ...] = ()
    claims: Tuple[str, ...] = ()
    pct_application_number: str | None = None
    family_id: str | None = None
    source_url: str = ""

    @property
    def canonical_dedup_key(self) -> str:
        """Deterministic deduplication key by jurisdiction, publication, and family."""
        fam = (self.family_id or "NO_FAMILY").strip().upper()
        jur = self.jurisdiction.strip().upper()
        pub = self.publication_number.strip().upper()
        return f"{jur}:{pub}:{fam}"


@dataclass(frozen=True)
class FoundUpSchemaProfile:
    """Declarative technical schema for an active FoundUp monitored by OpenIP."""

    foundup_id: str
    name: str
    domain_keywords: Tuple[str, ...]
    cpc_prefixes: Tuple[str, ...] = ()
    technical_primitives: Tuple[str, ...] = ()
    jurisdiction_focus: Tuple[str, ...] = ("JP", "US", "WO")


@dataclass(frozen=True)
class PriorArtReference:
    """Candidate dated public prior-art reference."""

    ref_id: str
    jurisdiction: str
    title: str
    publication_date: date
    source_url: str
    excerpt: str
    language: str = "en"
    is_public: bool = True
    contains_private_markers: bool = False


@dataclass(frozen=True)
class ClaimElementMapping:
    """Element-by-element mapping between a target patent claim and verified prior art."""

    claim_number: int
    claim_element: str
    prior_art_ref_id: str
    mapping_rationale_en: str
    mapping_rationale_ja: str


@dataclass(frozen=True)
class WSP15Score:
    """WSP 15 Module Prioritization Score (MPS = C + I + D + Im)."""

    complexity: int
    importance: int
    deferability: int
    impact: int

    def __post_init__(self) -> None:
        for name, val in (
            ("complexity", self.complexity),
            ("importance", self.importance),
            ("deferability", self.deferability),
            ("impact", self.impact),
        ):
            if not (1 <= val <= 5):
                raise ValueError(f"WSP 15 {name} must be between 1 and 5, got {val}")

    @property
    def total(self) -> int:
        return self.complexity + self.importance + self.deferability + self.impact

    @property
    def priority_band(self) -> str:
        t = self.total
        if t >= 16:
            return "P0"
        if t >= 13:
            return "P1"
        if t >= 10:
            return "P2"
        if t >= 7:
            return "P3"
        return "P4"


@dataclass(frozen=True)
class TriageDecision:
    """Result of evaluating one normalized PatentFiling against FoundUp schemas."""

    deduplication_key: str
    publication_number: str
    matched_foundups: Tuple[str, ...]
    overlap_score: float
    matched_keywords: Tuple[str, ...]
    matched_cpc: Tuple[str, ...]
    wsp15: WSP15Score
    jp_pct_deadline: date
    days_until_jp_deadline: int
    requires_prior_art_sweep: bool


@dataclass(frozen=True)
class DefensivePublicationRecord:
    """Forward-looking timestamped technical disclosure (non-retroactive)."""

    disclosure_id: str
    title_en: str
    title_ja: str
    disclosure_date: date
    technical_summary_en: str
    technical_summary_ja: str
    target_cpc_codes: Tuple[str, ...]
    upstream_foundup_id: str
    content_sha256: str
    retroactive_prior_art_claim: bool = False
    human_review_required: bool = True
    autonomous_publication_allowed: bool = False


@dataclass(frozen=True)
class BilingualDossier:
    """Examiner-searchable EN/JP dossier queued for human/012/counsel review."""

    dossier_id: str
    ticket_id: str
    target_publication_number: str
    target_status: PatentStatus
    target_priority_date: date
    jp_pct_deadline: date
    retroactive_prior_art: Tuple[PriorArtReference, ...]
    rejected_post_priority_refs: Tuple[str, ...]
    rejected_private_refs: Tuple[str, ...]
    forward_disclosures: Tuple[DefensivePublicationRecord, ...]
    claim_mappings: Tuple[ClaimElementMapping, ...]
    markdown_en: str
    markdown_ja: str
    content_sha256: str
    human_review_required: bool = True
    autonomous_filing_allowed: bool = False
    satire_separated: bool = True
    review_state: str = field(default="PENDING_HUMAN_AND_COUNSEL_REVIEW")
