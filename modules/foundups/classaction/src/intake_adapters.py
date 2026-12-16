"""Distinct Stage 1/2 intake and feedback adapters with technical synthetic boundary.

Stage 1 enforces synthetic-only submission:
  - Only registered synthetic fixture IDs may enter the isolated test adapter.
  - Arbitrary user-entered text is rejected from submission/transmission/persistence.
  - Attachments are rejected in Stage 1.
  - No fabricated Google Forms endpoints or guessed prefill entry IDs.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, List, Optional


class Stage1SyntheticError(ValueError):
    """Raised when arbitrary text, attachments, or invalid fixture IDs cross Stage 1."""


SYNTHETIC_CLAIMANT_FIXTURES: Dict[str, Dict[str, Any]] = {
    "FIXTURE-CA-001-SYNTHETIC": {
        "case_id": "CUBE-CA-001",
        "claimant_label": "Synthetic Research Participant A",
        "jurisdiction_state": "California",
        "impact_category": "service_disruption_sample",
        "consent_acknowledged": True,
    },
    "FIXTURE-CA-002-SYNTHETIC": {
        "case_id": "CUBE-CA-002",
        "claimant_label": "Synthetic Shareholder Sample B",
        "jurisdiction_state": "California",
        "impact_category": "pslra_window_sample",
        "consent_acknowledged": True,
    },
}

SYNTHETIC_PROPOSAL_FIXTURES: Dict[str, Dict[str, Any]] = {
    "FIXTURE-PROP-SYNTHETIC-01": {
        "title": "Synthetic Public Docket Proposal",
        "case_subject": "Public Regulatory Filing Research",
        "summary": "Labelled synthetic proposal fixture exercising validation, quarantine, and retry.",
        "source_url": "https://www.supremecourt.gov/opinions/25pdf/24-924_3d9g.pdf",
    },
}


@dataclass(frozen=True)
class AdapterContract:
    adapter_name: str
    schema_version: str
    minimum_fields: FrozenSet[str]
    destination_boundary: str
    access_restriction: str
    consent_notice: str
    retention_policy: str
    deletion_owner: str
    retry_policy: str
    accountable_owner: str
    stage_1_live_enabled: bool = False
    forms_endpoint_verified: bool = False


@dataclass
class SubmissionReceipt:
    status: str
    receipt_id: str
    idempotency_key: str
    simulated: bool
    sanitized_metadata: Dict[str, Any]


class _BaseStage1SyntheticAdapter:
    contract: AdapterContract

    def __init__(self) -> None:
        self._idempotency_cache: Dict[str, SubmissionReceipt] = {}
        self.sanitized_logs: List[Dict[str, Any]] = []

    def _record(
        self,
        *,
        fixture_id: str,
        idempotency_key: str,
        simulate_failure: bool,
    ) -> SubmissionReceipt:
        if not idempotency_key or not idempotency_key.strip():
            raise Stage1SyntheticError("idempotency_key_required")
        if simulate_failure:
            self.sanitized_logs.append({
                "adapter": self.contract.adapter_name,
                "fixture_id": fixture_id,
                "status": "FAILED_SIMULATED_PROVIDER",
            })
            raise RuntimeError("simulated_provider_unavailable_retryable")
        if idempotency_key in self._idempotency_cache:
            return self._idempotency_cache[idempotency_key]
        digest = hashlib.sha256(f"{self.contract.adapter_name}:{fixture_id}:{idempotency_key}".encode("utf-8")).hexdigest()[:12]
        receipt = SubmissionReceipt(
            status="SYNTHETIC_DEMO_ACCEPTED",
            receipt_id=f"SYN-{digest.upper()}",
            idempotency_key=idempotency_key,
            simulated=True,
            sanitized_metadata={
                "adapter": self.contract.adapter_name,
                "fixture_id": fixture_id,
                "live_transmitted": False,
            },
        )
        self._idempotency_cache[idempotency_key] = receipt
        self.sanitized_logs.append(receipt.sanitized_metadata)
        return receipt


class ClaimantIntakeAdapter(_BaseStage1SyntheticAdapter):
    contract = AdapterContract(
        adapter_name="claimant_intake",
        schema_version="claimant_intake.v1",
        minimum_fields=frozenset({"fixture_id", "case_id", "consent_acknowledged"}),
        destination_boundary="Stage 1 isolated memory fixture only; Stage 3 requires verified counsel-owned encrypted intake endpoint (Google Forms endpoint/entry IDs unverified and disabled).",
        access_restriction="RESTRICTED_COUNSEL_POST_STAGE_1",
        consent_notice="Not a law firm. No legal advice. Submission creates no attorney-client relationship. No fee-sharing or referral bounty.",
        retention_policy="Stage 1: ephemeral memory only (0s persistence). Stage 3: counsel-governed retention schedule.",
        deletion_owner="012 / designated counsel",
        retry_policy="Idempotent retry with explicit key; max 3 client attempts.",
        accountable_owner="designated_counsel_intake_owner",
    )

    def submit_stage1_synthetic(
        self,
        *,
        fixture_id: str,
        payload: Dict[str, Any],
        idempotency_key: str,
        simulate_failure: bool = False,
    ) -> SubmissionReceipt:
        if payload.get("attachments"):
            raise Stage1SyntheticError("stage_1_attachments_disabled")
        expected = SYNTHETIC_CLAIMANT_FIXTURES.get(fixture_id)
        if expected is None:
            raise Stage1SyntheticError("unknown_synthetic_fixture_rejected")
        if payload != expected:
            raise Stage1SyntheticError("arbitrary_text_rejected_in_stage_1")
        return self._record(
            fixture_id=fixture_id,
            idempotency_key=idempotency_key,
            simulate_failure=simulate_failure,
        )


class AttorneyEntryAdapter(_BaseStage1SyntheticAdapter):
    contract = AdapterContract(
        adapter_name="attorney_entry",
        schema_version="attorney_entry.v1",
        minimum_fields=frozenset({"bar_jurisdiction", "bar_number_token", "firm_domain", "consent_acknowledged"}),
        destination_boundary="Reuses foundups.com Clerk gate + designated counsel vetting queue; unconfigured in static Stage 1.",
        access_restriction="RESTRICTED_COUNSEL",
        consent_notice="Counsel verification and conflict wall required before workspace admission.",
        retention_policy="Stage 1: non-persistent walkthrough; Stage 3: counsel-retained audit log.",
        deletion_owner="012 / designated counsel",
        retry_policy="Fail closed on gate unavailability; safe retry via Member Portal.",
        accountable_owner="designated_counsel_vetting_owner",
    )


class ProposalIntakeAdapter(_BaseStage1SyntheticAdapter):
    contract = AdapterContract(
        adapter_name="proposal_intake",
        schema_version="proposal_intake.v1",
        minimum_fields=frozenset({"fixture_id", "title", "case_subject", "summary", "source_url"}),
        destination_boundary="Stage 1 synthetic fixture only; Stage 2/3 routes to private ProposalQuarantineStore.",
        access_restriction="QUARANTINED",
        consent_notice="Proposals enter private quarantine and require dual assessment plus counsel approval.",
        retention_policy="Stage 1: ephemeral memory; Stage 2/3: quarantined pending review.",
        deletion_owner="012 / designated counsel",
        retry_policy="Idempotent retry on simulated or transient failure.",
        accountable_owner="classaction_quarantine_owner",
    )

    def submit_stage1_synthetic(
        self,
        *,
        fixture_id: str,
        payload: Dict[str, Any],
        idempotency_key: str,
        simulate_failure: bool = False,
    ) -> SubmissionReceipt:
        expected = SYNTHETIC_PROPOSAL_FIXTURES.get(fixture_id)
        if expected is None:
            raise Stage1SyntheticError("unknown_proposal_fixture_rejected")
        if payload != expected:
            raise Stage1SyntheticError("arbitrary_proposal_text_rejected_in_stage_1")
        return self._record(
            fixture_id=fixture_id,
            idempotency_key=idempotency_key,
            simulate_failure=simulate_failure,
        )


class FeedbackIntakeAdapter(_BaseStage1SyntheticAdapter):
    contract = AdapterContract(
        adapter_name="technical_feedback",
        schema_version="technical_feedback.v1",
        minimum_fields=frozenset({"fixture_id", "component", "issue_code"}),
        destination_boundary="Sanitized technical accessibility/navigation feedback only; no PII or case facts.",
        access_restriction="PUBLIC_SANITIZED_TECHNICAL_ONLY",
        consent_notice="Do not submit classified, controlled, privileged, or sensitive personal information.",
        retention_policy="Stage 1: ephemeral memory; Stage 3: sanitized telemetry queue.",
        deletion_owner="012 / platform_ops",
        retry_policy="Idempotent retry with sanitized issue code.",
        accountable_owner="pfmall_shell_owner",
    )

    def submit_stage1_synthetic(
        self,
        *,
        fixture_id: str,
        issue_code: str,
        idempotency_key: str,
        simulate_failure: bool = False,
    ) -> SubmissionReceipt:
        allowed_codes = frozenset({
            "SYNTHETIC-A11Y-CONTRAST",
            "SYNTHETIC-MOBILE-REFLOW",
            "SYNTHETIC-ROUTE-BACK",
        })
        if fixture_id != "FIXTURE-FEEDBACK-SYNTHETIC" or issue_code not in allowed_codes:
            raise Stage1SyntheticError("arbitrary_feedback_rejected_in_stage_1")
        return self._record(
            fixture_id=f"{fixture_id}:{issue_code}",
            idempotency_key=idempotency_key,
            simulate_failure=simulate_failure,
        )

