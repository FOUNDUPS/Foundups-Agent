"""OpenIP Monitoring DAE & Defensive Publication Prototype.

Target absorption path in FOUNDUPS/Foundups-Agent:
    modules/foundups/openip/monitoring_dae/

Governance:
    - WSP_00 / WSP_15 / WSP_58 / WSP_95 / WSP_97 / WSP_109
    - Strict separation of pre-priority-date retroactive prior art vs. forward
      defensive publications (caller-dated drafts stay DRAFT until verified).
    - Fail-closed privacy guard preventing private Drive IDs or internal ledgers
      from entering public projections.
    - Autonomous legal filing and autonomous public disclosure are permanently
      disabled; all outputs terminate in a human/012/counsel review queue.
"""

from .dossier_builder import (
    MonitoringDAEPipeline,
    build_bilingual_dossier,
    build_forward_defensive_publication,
    verify_defensive_publication_release,
)
from .prior_art_guard import (
    PrivateLeakageError,
    assert_public_projection_clean,
    classify_evidence,
    screen_prior_art_candidate,
)
from .schemas import (
    BilingualDossier,
    ClaimElementMapping,
    DefensivePublicationRecord,
    EvidenceClass,
    FoundUpSchemaProfile,
    JpPctAssessment,
    JpPctRouteStatus,
    PatentFiling,
    PatentStatus,
    PriorArtReference,
    PriorArtScreenResult,
    TriageDecision,
    WSP15Score,
)
from .triage_engine import (
    FoundUpSchemaMatcher,
    PatentFeedNormalizer,
    assess_jp_pct_route,
    compute_jp_pct_window,
    compute_wsp15_score,
)

__all__ = [
    "BilingualDossier",
    "ClaimElementMapping",
    "DefensivePublicationRecord",
    "EvidenceClass",
    "FoundUpSchemaMatcher",
    "FoundUpSchemaProfile",
    "JpPctAssessment",
    "JpPctRouteStatus",
    "MonitoringDAEPipeline",
    "PatentFeedNormalizer",
    "PatentFiling",
    "PatentStatus",
    "PriorArtReference",
    "PriorArtScreenResult",
    "PrivateLeakageError",
    "TriageDecision",
    "WSP15Score",
    "assess_jp_pct_route",
    "assert_public_projection_clean",
    "build_bilingual_dossier",
    "build_forward_defensive_publication",
    "classify_evidence",
    "compute_jp_pct_window",
    "compute_wsp15_score",
    "screen_prior_art_candidate",
    "verify_defensive_publication_release",
]
