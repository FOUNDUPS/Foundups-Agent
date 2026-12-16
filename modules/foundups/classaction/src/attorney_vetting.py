"""Attorney vetting and conflict-wall decision model (Stage 2 contract).

Invariants:
  - Requires dated Bar, firm/domain, identity, and docket/conflict evidence
  - No-match in conflict screening NEVER auto-proves NO_CONFLICT
  - Domain or email-provider heuristics NEVER prove attorney identity
  - Screening outage or unavailable check returns REVIEW_REQUIRED (never APPROVED)
  - Unresolved findings require review; designated counsel owns admission and revalidation
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class BarRecord:
    jurisdiction: str
    bar_number: str
    status: str  # "ACTIVE" | "INACTIVE" | "UNVERIFIED"
    source: str
    observed_at: str
    coverage_limits: str


@dataclass(frozen=True)
class FirmDomainRecord:
    firm_name: str
    domain: str
    is_free_email_provider: bool
    source: str
    observed_at: str


@dataclass(frozen=True)
class IdentityRecord:
    clerk_requester_handle: str
    verified_method: str  # "idp_plus_bar_attestation" | "domain_heuristic_only" | "unverified"
    observed_at: str


@dataclass(frozen=True)
class ConflictScreenRecord:
    status: str  # "NO_MATCH_FOUND" | "POTENTIAL_CONFLICT" | "SCREENING_OUTAGE" | "UNAVAILABLE"
    docket_scope: str
    observed_at: str
    coverage_limits: str


@dataclass(frozen=True)
class VettingPacket:
    attorney_id: str
    case_scope: str
    bar_record: BarRecord
    firm_record: FirmDomainRecord
    identity_record: IdentityRecord
    conflict_record: ConflictScreenRecord
    designated_counsel_decision: Optional[str] = None  # "ADMIT" | "DENY" | None
    revalidate_after_utc: Optional[str] = None


@dataclass(frozen=True)
class VettingDecision:
    status: str  # "ADMITTED" | "REVIEW_REQUIRED" | "DENIED"
    reasons: List[str]
    admitted: bool


def evaluate_vetting_packet(packet: VettingPacket) -> VettingDecision:
    """Evaluate attorney admission strictly fail-closed under counsel ownership."""
    reasons: List[str] = []

    if packet.bar_record.status != "ACTIVE":
        reasons.append(f"bar_status_not_active:{packet.bar_record.status}")

    if packet.firm_record.is_free_email_provider:
        reasons.append("free_email_domain_not_proof_of_counsel_identity")

    if packet.identity_record.verified_method in ("domain_heuristic_only", "unverified"):
        reasons.append(f"identity_verification_insufficient:{packet.identity_record.verified_method}")

    c_status = packet.conflict_record.status
    if c_status in ("SCREENING_OUTAGE", "UNAVAILABLE"):
        reasons.append(f"conflict_screening_outage_review_required:{c_status}")
    elif c_status == "POTENTIAL_CONFLICT":
        reasons.append("unresolved_potential_conflict_requires_counsel_review")
    elif c_status == "NO_MATCH_FOUND":
        # Explicit invariant: no-match is a search coverage report, not proof of no conflict.
        reasons.append("conflict_no_match_requires_counsel_attestation")

    if packet.designated_counsel_decision == "DENY":
        return VettingDecision(status="DENIED", reasons=reasons + ["designated_counsel_denied"], admitted=False)

    blocking_conditions = [
        r for r in reasons
        if r != "conflict_no_match_requires_counsel_attestation"
    ]
    if blocking_conditions:
        return VettingDecision(status="REVIEW_REQUIRED", reasons=reasons, admitted=False)

    if packet.designated_counsel_decision != "ADMIT" or not packet.revalidate_after_utc:
        return VettingDecision(
            status="REVIEW_REQUIRED",
            reasons=reasons + ["awaiting_designated_counsel_admission_and_revalidation_date"],
            admitted=False,
        )

    return VettingDecision(
        status="ADMITTED",
        reasons=["counsel_admitted_with_coverage_limits_and_revalidation_bound"],
        admitted=True,
    )

