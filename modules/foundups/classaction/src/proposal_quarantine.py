"""CA-v1 bounded proposal intake, private quarantine, and dual-review promotion gate.

Invariants:
  - Bounded size & per-submitter rate limit
  - Deduplication by canonical content SHA-256
  - Private quarantine isolated from public Mall, search, and exports
  - Promotion requires TWO distinct independently evidenced assessments AND
    designated counsel approval bound to the exact same content SHA-256
  - Any content revision invalidates prior assessments and approvals
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional


MAX_PROPOSAL_BYTES = 16 * 1024
MAX_SUBMISSIONS_PER_SUBMITTER = 5


def compute_content_sha256(title: str, summary: str, source_urls: List[str]) -> str:
    canonical = json.dumps(
        {
            "title": title.strip(),
            "summary": summary.strip(),
            "source_urls": sorted(u.strip() for u in source_urls),
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ProposalAssessment:
    assessor_id: str
    content_sha256: str
    evidence_refs: List[str]
    verdict: str  # "EVIDENCED_PASS" | "REJECTED"
    notes: str = ""


@dataclass(frozen=True)
class CounselApproval:
    counsel_id: str
    content_sha256: str
    approved: bool
    notes: str = ""


@dataclass
class QuarantinedProposal:
    proposal_id: str
    submitter_id: str
    title: str
    summary: str
    source_urls: List[str]
    content_sha256: str
    revision: int = 1
    status: str = "QUARANTINED"
    assessments: List[ProposalAssessment] = field(default_factory=list)
    counsel_approval: Optional[CounselApproval] = None


def require_promotion_reviews(record: QuarantinedProposal) -> None:
    """Apply the same exact-revision review gate to private and durable proposals."""
    digest = record.content_sha256
    passing = {
        a.assessor_id for a in record.assessments
        if a.content_sha256 == digest and a.verdict == "EVIDENCED_PASS"
        and a.assessor_id and a.assessor_id != record.submitter_id
        and any(isinstance(ref, str) and ref.strip() for ref in a.evidence_refs)
    }
    if len(passing) < 2:
        raise ValueError("requires_two_independent_evidenced_assessments")
    counsel = record.counsel_approval
    if counsel is None or not counsel.counsel_id or counsel.counsel_id == record.submitter_id:
        raise ValueError("requires_designated_counsel_approval")
    if counsel.content_sha256 != digest:
        raise ValueError("counsel_approval_stale_for_current_revision")
    if counsel.approved is not True:
        raise ValueError("counsel_declined_promotion")


class ProposalQuarantineStore:
    """Private quarantine store; never exposes unapproved proposals to public exports."""

    def __init__(
        self,
        *,
        max_bytes: int = MAX_PROPOSAL_BYTES,
        max_per_submitter: int = MAX_SUBMISSIONS_PER_SUBMITTER,
    ) -> None:
        self.max_bytes = max_bytes
        self.max_per_submitter = max_per_submitter
        self._by_id: Dict[str, QuarantinedProposal] = {}
        self._hash_to_id: Dict[str, str] = {}
        self._submitter_counts: Dict[str, int] = {}

    def submit_proposal(
        self,
        *,
        submitter_id: str,
        title: str,
        summary: str,
        source_urls: List[str],
    ) -> QuarantinedProposal:
        raw_bytes = len(title.encode("utf-8")) + len(summary.encode("utf-8")) + sum(
            len(u.encode("utf-8")) for u in source_urls
        )
        if raw_bytes == 0 or raw_bytes > self.max_bytes:
            raise ValueError("proposal_size_out_of_bounds")
        if self._submitter_counts.get(submitter_id, 0) >= self.max_per_submitter:
            raise ValueError("submitter_rate_limit_exceeded")

        digest = compute_content_sha256(title, summary, source_urls)
        if digest in self._hash_to_id:
            return self._by_id[self._hash_to_id[digest]]

        proposal_id = f"PROP-{digest[:10].upper()}"
        record = QuarantinedProposal(
            proposal_id=proposal_id,
            submitter_id=submitter_id,
            title=title.strip(),
            summary=summary.strip(),
            source_urls=list(source_urls),
            content_sha256=digest,
        )
        self._by_id[proposal_id] = record
        self._hash_to_id[digest] = proposal_id
        self._submitter_counts[submitter_id] = self._submitter_counts.get(submitter_id, 0) + 1
        return record

    def revise_proposal(
        self,
        proposal_id: str,
        *,
        title: str,
        summary: str,
        source_urls: List[str],
    ) -> QuarantinedProposal:
        """Revision recomputes hash and immediately invalidates prior assessments/approvals."""
        record = self._by_id[proposal_id]
        old_digest = record.content_sha256
        new_digest = compute_content_sha256(title, summary, source_urls)
        record.title = title.strip()
        record.summary = summary.strip()
        record.source_urls = list(source_urls)
        if new_digest != old_digest:
            self._hash_to_id.pop(old_digest, None)
            self._hash_to_id[new_digest] = proposal_id
            record.content_sha256 = new_digest
            record.revision += 1
            record.status = "QUARANTINED"
            record.assessments = []
            record.counsel_approval = None
        return record

    def add_assessment(self, proposal_id: str, assessment: ProposalAssessment) -> None:
        record = self._by_id[proposal_id]
        if assessment.content_sha256 != record.content_sha256:
            raise ValueError("assessment_hash_mismatch_stale_revision")
        if not assessment.evidence_refs:
            raise ValueError("assessment_requires_independent_evidence")
        if assessment.assessor_id == record.submitter_id:
            raise ValueError("submitter_cannot_self_assess")
        record.assessments = [a for a in record.assessments if a.assessor_id != assessment.assessor_id]
        record.assessments.append(assessment)

    def set_counsel_approval(self, proposal_id: str, approval: CounselApproval) -> None:
        record = self._by_id[proposal_id]
        if approval.content_sha256 != record.content_sha256:
            raise ValueError("counsel_approval_hash_mismatch_stale_revision")
        record.counsel_approval = approval

    def promote(self, proposal_id: str) -> str:
        """Promote only when 2 distinct evidenced assessments + counsel approval match current hash."""
        record = self._by_id[proposal_id]
        require_promotion_reviews(record)
        record.status = "PUBLIC_APPROVED"
        return record.status

    def list_public_approved(self) -> List[Dict[str, object]]:
        """Public export contains only promoted items without submitter identity."""
        return [
            {
                "proposal_id": p.proposal_id,
                "title": p.title,
                "summary": p.summary,
                "source_urls": list(p.source_urls),
                "content_sha256": p.content_sha256,
                "status": p.status,
            }
            for p in self._by_id.values()
            if p.status == "PUBLIC_APPROVED"
        ]

