"""ClassAction FoundUp Stage 2 contract and verification modules."""

from .attorney_vetting import (
    BarRecord,
    ConflictScreenRecord,
    FirmDomainRecord,
    IdentityRecord,
    VettingDecision,
    VettingPacket,
    evaluate_vetting_packet,
)
from .crypto_watermark_opsec import (
    OpsecScreeningResult,
    WatermarkRecord,
    create_watermark_record,
    screen_sensitive_patterns,
    sha256_digest,
    sign_ed25519,
    verify_ed25519,
)
from .gate_adapter import (
    AccessDecision,
    ClassActionGateAdapter,
    GateEnvironment,
    GateMode,
    RevocationStore,
    validate_allowlisted_return_route,
)
from .graph_contract import (
    build_classaction_graph,
    project_public_graph,
    validate_classaction_graph,
)
from .intake_adapters import (
    AttorneyEntryAdapter,
    ClaimantIntakeAdapter,
    FeedbackIntakeAdapter,
    ProposalIntakeAdapter,
    Stage1SyntheticError,
)
from .proposal_quarantine import (
    CounselApproval,
    ProposalAssessment,
    ProposalQuarantineStore,
    QuarantinedProposal,
)

__all__ = [
    "AccessDecision",
    "AttorneyEntryAdapter",
    "BarRecord",
    "ClaimantIntakeAdapter",
    "ClassActionGateAdapter",
    "ConflictScreenRecord",
    "CounselApproval",
    "FeedbackIntakeAdapter",
    "FirmDomainRecord",
    "GateEnvironment",
    "GateMode",
    "IdentityRecord",
    "OpsecScreeningResult",
    "ProposalAssessment",
    "ProposalIntakeAdapter",
    "ProposalQuarantineStore",
    "QuarantinedProposal",
    "RevocationStore",
    "Stage1SyntheticError",
    "VettingDecision",
    "VettingPacket",
    "WatermarkRecord",
    "build_classaction_graph",
    "create_watermark_record",
    "evaluate_vetting_packet",
    "project_public_graph",
    "screen_sensitive_patterns",
    "sha256_digest",
    "sign_ed25519",
    "validate_allowlisted_return_route",
    "validate_classaction_graph",
    "verify_ed25519",
]
