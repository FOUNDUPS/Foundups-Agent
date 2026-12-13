"""Typed data contracts for the OpenIP Monitoring DAE."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Tuple


class PatentStatus(str, Enum):
    """Explicitly distinguishes publication, application, granted patent, and unconfirmed."""

    PUBLISHED_APPLICATION = "published_application"
    PENDING_APPLICATION = "pending_application"
    GRANTED_PATENT = "granted_patent"
    PCT_PUBLISHED = "pct_published"
    UNCONFIRMED = "unconfirmed"


class JpPctRouteStatus(str, Enum):
    """Explicit classification for JP PCT national-phase route and window estimates."""

    NOT_APPLICABLE = "NOT_APPLICABLE"
    NEEDS_VERIFICATION = "NEEDS_VERIFICATION"
    UPCOMING_ESTIMATE = "UPCOMING_ESTIMATE"
    ELAPSED_ESTIMATE = "ELAPSED_ESTIMATE"


class EvidenceClass(str, Enum):
    """Classification produced by the non-exhaustive pre-priority and privacy screen."""

    RETROACTIVE_PRIOR_ART = "retroactive_prior_art"
    COUNSEL_REVIEW = "counsel_review"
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
    is_domestic_only: bool | None = None
    pct_route_confirmed: bool | None = None
    priority_date_verified: bool = True
    verified_jp_status: str = "UNVERIFIED"

    @property
    def canonical_dedup_key(self) -> str:
        """Deterministic deduplication key by jurisdiction, publication, and family."""
        fam = (self.family_id or "NO_FAMILY").strip().upper()
        jur = self.jurisdiction.strip().upper()
        pub = self.publication_number.strip().upper()
        return f"{jur}:{pub}:{fam}"


@dataclass(frozen=True)
class JpPctAssessment:
    """Non-authoritative JP PCT route classification and 30-month window estimate."""

    route_status: JpPctRouteStatus
    estimated_deadline: date | None
    days_until_estimated_deadline: int | None
    is_estimate: bool = True
    is_authoritative_deadline: bool = False
    verified_national_phase_status: str = "UNVERIFIED"
    non_authoritative_notice: str = (
        "NON-AUTHORITATIVE CALENDAR ESTIMATE ONLY: Not a statutory deadline action "
        "or rights determination; verify independently via J-PlatPat/WIPO and counsel."
    )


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
    filing_date: date | None = None


@dataclass(frozen=True)
class PriorArtScreenResult:
    """Result of non-exhaustive pre-priority and privacy screening."""

    evidence_class: EvidenceClass
    requires_counsel_review: bool
    is_exhaustive_search: bool = False
    is_legal_determination: bool = False
    screen_disclaimer: str = (
        "NON-EXHAUSTIVE SCREEN ONLY: Never a novelty, validity, or exclusion decision."
    )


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
    jp_pct_deadline: date | None
    days_until_jp_deadline: int | None
    requires_prior_art_sweep: bool
    jp_pct_assessment: JpPctAssessment | None = None


@dataclass(frozen=True)
class DefensivePublicationRecord:
    """Forward-looking technical disclosure draft or verified release (non-retroactive)."""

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
    publication_status: str = "DRAFT"
    digest_purpose: str = "CONTENT_INTEGRITY_ONLY"
    bars_future_claims: bool = False
    is_publicly_accessible: bool = False
    public_artifact_url: str | None = None
    matched_artifact_sha256: str | None = None
    independent_availability_date: date | None = None
    counsel_publication_approved: bool = False


@dataclass(frozen=True)
class BilingualDossier:
    """Examiner-searchable EN/JP dossier queued for human/012/counsel review."""

    dossier_id: str
    ticket_id: str
    target_publication_number: str
    target_status: PatentStatus
    target_priority_date: date
    jp_pct_deadline: date | None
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
    jp_pct_assessment: JpPctAssessment | None = None
    counsel_review_refs: Tuple[PriorArtReference, ...] = ()
