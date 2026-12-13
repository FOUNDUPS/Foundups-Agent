"""OpenIP Monitoring DAE & Defensive Publication Prototype.

Target absorption path in FOUNDUPS/Foundups-Agent:
    modules/foundups/openip/monitoring_dae/

Governance:
    - WSP_00 / WSP_15 / WSP_58 / WSP_95 / WSP_97 / WSP_109
    - Strict separation of pre-priority-date retroactive prior art vs. forward
      defensive publications.
    - Fail-closed privacy guard preventing private Drive IDs or internal ledgers
      from entering public projections.
    - Autonomous legal filing and autonomous public disclosure are permanently
      disabled; all outputs terminate in a human/012/counsel review queue.
"""

from .dossier_builder import (
    MonitoringDAEPipeline,
    build_bilingual_dossier,
    build_forward_defensive_publication,
)
from .prior_art_guard import (
    PrivateLeakageError,
    assert_public_projection_clean,
    classify_evidence,
)
from .schemas import (
    BilingualDossier,
    ClaimElementMapping,
    DefensivePublicationRecord,
    EvidenceClass,
    FoundUpSchemaProfile,
    PatentFiling,
    PatentStatus,
    PriorArtReference,
    TriageDecision,
    WSP15Score,
)
from .triage_engine import (
    FoundUpSchemaMatcher,
    PatentFeedNormalizer,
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
    "MonitoringDAEPipeline",
    "PatentFeedNormalizer",
    "PatentFiling",
    "PatentStatus",
    "PriorArtReference",
    "PrivateLeakageError",
    "TriageDecision",
    "WSP15Score",
    "assert_public_projection_clean",
    "build_bilingual_dossier",
    "build_forward_defensive_publication",
    "classify_evidence",
    "compute_jp_pct_window",
    "compute_wsp15_score",
]
