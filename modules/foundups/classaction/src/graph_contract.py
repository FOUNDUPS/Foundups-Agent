"""ClassAction graph contract reconciling sector.classaction.foundups and CUBE-CA-001/002.

Maintains:
  - Acyclic primary containment (parent_tile_id / children_tile_ids)
  - Lateral relationships in A_rel (dag_edges) so shared entities keep one ID
  - Explicit separation of engineering, evidence, visibility, and legal procedure
  - Visual Case Cubes carry wsp80_orchestration_authority = False
"""

from __future__ import annotations

import copy
from collections import deque
from typing import Any, Dict, List, Set

from modules.foundups.classaction.src.public_editions import PUBLIC_EDITIONS_BY_ID

FOUNDUP_NAMESPACE = "sector.classaction.foundups"
ROOT_TILE_ID = "tile:foundup:classaction"

ENGINEERING_STATES = frozenset({
    "PROPOSED_SPEC",
    "IMPLEMENTED_LOCAL",
    "TESTED_LOCAL",
    "OBSERVED_PREVIEW",
    "OBSERVED_DEPLOYED",
})
EVIDENCE_TYPES = frozenset({
    "court_record",
    "attributed_allegation",
    "party_response",
    "legal_analysis",
    "inference",
    "unverified",
})
VISIBILITY_CLASSES = frozenset({
    "PUBLIC_APPROVED",
    "RESTRICTED_COUNSEL",
    "QUARANTINED",
    "SYNTHETIC_DEMO",
})
LEGAL_PROCEDURE_STATES = frozenset({
    "researched",
    "complaint_filed",
    "certification_pending",
    "certified",
    "disposition_entered",
    "no_filing_verified_in_scope",
})

_PUBLIC_SAFE_VISIBILITY = frozenset({"PUBLIC_APPROVED", "SYNTHETIC_DEMO"})

_RESTRICTED_FIELDS = frozenset({
    "restricted_body",
    "counsel_notes",
    "private_source_url",
    "submitter_identity",
    "raw_quarantine_payload",
})


def _make_node(
    *,
    tile_id: str,
    title: str,
    kind: str,
    parent_tile_id: str | None,
    children_tile_ids: List[str],
    visibility_class: str,
    engineering_state: str,
    evidence_type: str,
    legal_procedure_status: str,
    case_scope: str | None = None,
    source_provenance: Dict[str, Any] | None = None,
    a_rel: Dict[str, List[str]] | None = None,
    extra: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    node: Dict[str, Any] = {
        "tile_id": tile_id,
        "title": title,
        "kind": kind,
        "owner_namespace": FOUNDUP_NAMESPACE,
        "parent_tile_id": parent_tile_id,
        "children_tile_ids": list(children_tile_ids),
        "visibility_class": visibility_class,
        "engineering_state": engineering_state,
        "evidence_type": evidence_type,
        "legal_procedure_status": legal_procedure_status,
        "case_scope": case_scope,
        "wsp80_orchestration_authority": False,
        "source_provenance": dict(source_provenance or {}),
        "A_rel": {
            "reads_from": list((a_rel or {}).get("reads_from", [])),
            "cross_links": list((a_rel or {}).get("cross_links", [])),
            "reuses": list((a_rel or {}).get("reuses", [])),
        },
    }
    if extra:
        node.update(extra)
    return node


def build_classaction_graph() -> Dict[str, Any]:
    """Build the canonical Stage 1 / Stage 2 reconciled ClassAction tile graph."""
    tiles: Dict[str, Dict[str, Any]] = {
        ROOT_TILE_ID: _make_node(
            tile_id=ROOT_TILE_ID,
            title="ClassAction",
            kind="foundup_root",
            parent_tile_id=None,
            children_tile_ids=[
                "tile:doc:TILE-DOC-00",
                "tile:doc:TILE-DOC-03",
                "tile:doc:TILE-DOC-04",
                "tile:doc:TILE-DOC-05",
                "tile:counsel:LEGAL-ETHICS-WORKPRODUCT",
                "tile:counsel:OUTREACH-STRATEGY-MATRIX",
                "tile:counsel:FORMS-PROVISIONING",
                "tile:case:CUBE-CA-001",
                "tile:case:CUBE-CA-003",
                "tile:case:CUBE-CA-004",
                "tile:case:CUBE-CA-002",
                "tile:action:TILE-PLUS-PROPOSE",
                "tile:skill:classaction-hub-architect",
                "tile:skill:attorney-vetting-conflict-wall",
                "tile:skill:case-proposal-validator",
                "tile:skill:crypto-gate-watermark-and-opsec-guard",
            ],
            visibility_class="PUBLIC_APPROVED",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="legal_analysis",
            legal_procedure_status="researched",
            source_provenance={
                "observed_at": "2026-12-02T08:50:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Hosted deployment and physical-phone gate remain pending.",
            },
            a_rel={"reuses": ["pfmall_shell", "foundups_com_clerk_gate"]},
        ),
        "tile:doc:TILE-DOC-00": _make_node(
            tile_id="tile:doc:TILE-DOC-00",
            title="TILE-DOC-00: Start Here & Roadmap",
            kind="document_tile",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=[],
            visibility_class="PUBLIC_APPROVED",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="legal_analysis",
            legal_procedure_status="researched",
            case_scope="shared",
            source_provenance={
                "source": "modules/foundups/classaction/ROADMAP.md",
                "observed_at": "2026-12-02T08:50:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Original Drive doc unavailable without signed-in Drive plugin; public summary grounded in approved POC contract.",
            },
        ),
        "tile:case:CUBE-CA-001": _make_node(
            tile_id="tile:case:CUBE-CA-001",
            title="Starlink — Iran Conflict",
            kind="case_cube",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=["tile:doc:TILE-DOC-01", "tile:doc:TILE-DOC-02"],
            visibility_class="PUBLIC_APPROVED",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="attributed_allegation",
            legal_procedure_status="no_filing_verified_in_scope",
            case_scope="CUBE-CA-001",
            source_provenance={
                "source": "https://www.washingtonpost.com/national-security/2026/11/28/iran-used-elon-musks-starlink-internet-satellite-system-attack-us/",
                "publication_date": "2026-11-28",
                "observed_at": "2026-12-02T08:52:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Journalism is attributed reporting only. SpaceX and Pentagon officials disputed or denied claims; Iran Foreign Ministry called smuggled hardware 'lawful spoils'. No court filing verified within public web search scope as of 2026-12-02.",
            },
            a_rel={"cross_links": ["tile:doc:TILE-DOC-03", "tile:doc:TILE-DOC-04", "tile:doc:TILE-DOC-05"]},
            extra={
                "traction": {
                    "status_label": "PRE-SUIT / DISPUTED",
                    "supporters_count": 0,
                    "verified_claimants_count": 0,
                    "compute_assigned_cu": 0,
                    "traction_disclosure": "PRE-SUIT / DISPUTED — notes SpaceX & Pentagon denials; traction metrics reflect verified non-synthetic activity (0 live).",
                }
            },
        ),
        "tile:case:CUBE-CA-003": _make_node(
            tile_id="tile:case:CUBE-CA-003",
            title="Starlink — Ukraine Disruptions",
            kind="case_cube",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=[],
            visibility_class="PUBLIC_APPROVED",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="attributed_allegation",
            legal_procedure_status="researched",
            case_scope="CUBE-CA-003",
            source_provenance={
                "source": "Nov 2026 Rep. Himes & Sens. Shaheen/Coons record-preservation & congressional oversight inquiries",
                "observed_at": "2026-12-03T02:00:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Grounded in Nov 2026 congressional oversight record-preservation requests; no judicial liability finding or certified class.",
            },
            a_rel={"cross_links": ["tile:doc:TILE-DOC-01", "tile:doc:TILE-DOC-02", "tile:doc:TILE-DOC-03", "tile:doc:TILE-DOC-04", "tile:doc:TILE-DOC-05"]},
            extra={
                "traction": {
                    "status_label": "CONGRESSIONAL OVERSIGHT",
                    "supporters_count": 0,
                    "verified_claimants_count": 0,
                    "compute_assigned_cu": 0,
                    "traction_disclosure": "CONGRESSIONAL OVERSIGHT — Rep. Himes & Sens. Shaheen/Coons record-preservation inquiries.",
                }
            },
        ),
        "tile:case:CUBE-CA-004": _make_node(
            tile_id="tile:case:CUBE-CA-004",
            title="Starlink — Launch / FCC & Environmental",
            kind="case_cube",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=[],
            visibility_class="PUBLIC_APPROVED",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="attributed_allegation",
            legal_procedure_status="no_filing_verified_in_scope",
            case_scope="CUBE-CA-004",
            source_provenance={
                "source": "Commercial & regulatory FCC/environmental orbital and launch accountability track",
                "observed_at": "2026-12-03T02:00:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Regulatory/environmental tracking only; no certified class action verified in scope.",
            },
            a_rel={"cross_links": ["tile:doc:TILE-DOC-01", "tile:doc:TILE-DOC-02", "tile:doc:TILE-DOC-03", "tile:doc:TILE-DOC-04", "tile:doc:TILE-DOC-05"]},
            extra={
                "traction": {
                    "status_label": "TRACKING / PRE-SUIT",
                    "supporters_count": 0,
                    "verified_claimants_count": 0,
                    "compute_assigned_cu": 0,
                    "traction_disclosure": "TRACKING / PRE-SUIT — commercial and regulatory accountability track.",
                }
            },
        ),
        "tile:case:CUBE-CA-002": _make_node(
            tile_id="tile:case:CUBE-CA-002",
            title="NVIDIA — Kistenmacher Securities Class Action",
            kind="case_cube",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=[],
            visibility_class="PUBLIC_APPROVED",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="court_record",
            legal_procedure_status="complaint_filed",
            case_scope="CUBE-CA-002",
            source_provenance={
                "source": "https://www.govinfo.gov/app/details/USCOURTS-cand-3_26-cv-13448",
                "docket": "N.D. Cal. 5:26-cv-13448 (reassigned from 3:26-cv-13448)",
                "filing_date": "2026-11-09",
                "observed_at": "2026-12-02T08:52:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Filed proposed PSLRA securities class action before Hon. Charles R. Breyer; lead plaintiff deadline Jan 8, 2027; initial CMC Feb 12, 2027. Establishes neither class certification, liability, nor court-appointed lead counsel.",
            },
            a_rel={"cross_links": ["tile:doc:TILE-DOC-02", "tile:doc:TILE-DOC-03", "tile:doc:TILE-DOC-04", "tile:doc:TILE-DOC-05"]},
            extra={
                "traction": {
                    "status_label": "ACTIVE FILING",
                    "supporters_count": 0,
                    "verified_claimants_count": 0,
                    "compute_assigned_cu": 0,
                    "docket": "5:26-cv-13448 N.D. Cal. (filed Nov 9, 2026)",
                    "traction_disclosure": "ACTIVE FILING — complaint filed N.D. Cal. Nov 9, 2026.",
                }
            },
        ),
        "tile:doc:TILE-DOC-01": _make_node(
            tile_id="tile:doc:TILE-DOC-01",
            title="TILE-DOC-01: Legal Feasibility & Precedent (Hencely v. Fluor)",
            kind="document_tile",
            parent_tile_id="tile:case:CUBE-CA-001",
            children_tile_ids=[],
            visibility_class="PUBLIC_APPROVED",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="court_record",
            legal_procedure_status="researched",
            case_scope="CUBE-CA-001",
            source_provenance={
                "source": "https://www.supremecourt.gov/opinions/25pdf/24-924_3d9g.pdf",
                "decision_date": "2026-04-22",
                "observed_at": "2026-12-02T08:52:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Hencely holding (6-3, Thomas, J.: state-law tort claims against military contractors not preempted when federal government neither ordered nor authorized challenged conduct) does not establish liability in any other case. Verified via secondary legal summaries; direct PDF text review pending.",
            },
            a_rel={"reads_from": ["tile:case:CUBE-CA-002"]},
        ),
        "tile:doc:TILE-DOC-02": _make_node(
            tile_id="tile:doc:TILE-DOC-02",
            title="TILE-DOC-02: Rule 23, PSLRA & MDL Research",
            kind="document_tile",
            parent_tile_id="tile:case:CUBE-CA-001",
            children_tile_ids=[],
            visibility_class="PUBLIC_APPROVED",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="legal_analysis",
            legal_procedure_status="researched",
            case_scope="shared",
            source_provenance={
                "source": "Federal Rules of Civil Procedure Rule 23; PSLRA",
                "observed_at": "2026-12-02T08:52:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Educational procedural overview only; not legal advice.",
            },
            a_rel={"cross_links": ["tile:case:CUBE-CA-002"]},
        ),
        "tile:doc:TILE-DOC-03": _make_node(
            tile_id="tile:doc:TILE-DOC-03",
            title=PUBLIC_EDITIONS_BY_ID["TILE-DOC-03"]["title"],
            kind="document_tile",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=[],
            visibility_class="PUBLIC_APPROVED",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="legal_analysis",
            legal_procedure_status="researched",
            case_scope="shared",
            source_provenance={
                "source": "ABA Model Rules 5.4, 5.5, 7.3",
                "observed_at": "2026-12-02T08:52:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": PUBLIC_EDITIONS_BY_ID["TILE-DOC-03"]["uncertainty_note"],
            },
            a_rel={"cross_links": ["tile:counsel:LEGAL-ETHICS-WORKPRODUCT"]},
            extra={
                "open_access_tier": "PUBLIC_OPEN",
                "edition_revision": PUBLIC_EDITIONS_BY_ID["TILE-DOC-03"]["edition_revision"],
                "applicable_case_ids": PUBLIC_EDITIONS_BY_ID["TILE-DOC-03"]["applicable_case_ids"],
                "as_of_date": PUBLIC_EDITIONS_BY_ID["TILE-DOC-03"]["as_of_date"],
            },
        ),
        "tile:doc:TILE-DOC-04": _make_node(
            tile_id="tile:doc:TILE-DOC-04",
            title=PUBLIC_EDITIONS_BY_ID["TILE-DOC-04"]["title"],
            kind="document_tile",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=[],
            visibility_class="PUBLIC_APPROVED",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="attributed_allegation",
            legal_procedure_status="researched",
            case_scope="shared",
            source_provenance={
                "source": "Public venue anchors; counsel outreach matrix remains separated in Legal Team",
                "observed_at": "2026-12-02T08:52:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": PUBLIC_EDITIONS_BY_ID["TILE-DOC-04"]["uncertainty_note"],
            },
            a_rel={"cross_links": ["tile:counsel:OUTREACH-STRATEGY-MATRIX"]},
            extra={
                "open_access_tier": "PUBLIC_OPEN",
                "edition_revision": PUBLIC_EDITIONS_BY_ID["TILE-DOC-04"]["edition_revision"],
                "applicable_case_ids": PUBLIC_EDITIONS_BY_ID["TILE-DOC-04"]["applicable_case_ids"],
                "as_of_date": PUBLIC_EDITIONS_BY_ID["TILE-DOC-04"]["as_of_date"],
                "research_holds": PUBLIC_EDITIONS_BY_ID["TILE-DOC-04"]["research_holds"],
            },
        ),
        "tile:doc:TILE-DOC-05": _make_node(
            tile_id="tile:doc:TILE-DOC-05",
            title=PUBLIC_EDITIONS_BY_ID["TILE-DOC-05"]["title"],
            kind="document_tile",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=[],
            visibility_class="PUBLIC_APPROVED",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="legal_analysis",
            legal_procedure_status="researched",
            case_scope="shared",
            source_provenance={
                "source": "modules/foundups/classaction/src/intake_adapters.py",
                "observed_at": "2026-12-02T08:52:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": PUBLIC_EDITIONS_BY_ID["TILE-DOC-05"]["uncertainty_note"],
            },
            a_rel={"cross_links": ["tile:counsel:FORMS-PROVISIONING"]},
            extra={
                "open_access_tier": "PUBLIC_OPEN",
                "edition_revision": PUBLIC_EDITIONS_BY_ID["TILE-DOC-05"]["edition_revision"],
                "applicable_case_ids": PUBLIC_EDITIONS_BY_ID["TILE-DOC-05"]["applicable_case_ids"],
                "as_of_date": PUBLIC_EDITIONS_BY_ID["TILE-DOC-05"]["as_of_date"],
            },
        ),
        "tile:counsel:LEGAL-ETHICS-WORKPRODUCT": _make_node(
            tile_id="tile:counsel:LEGAL-ETHICS-WORKPRODUCT",
            title="Counsel Work Product: Ethics & Engagement Dossier",
            kind="document_tile",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=[],
            visibility_class="RESTRICTED_COUNSEL",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="legal_analysis",
            legal_procedure_status="researched",
            case_scope="shared",
            source_provenance={
                "source": "ABA Model Rules 5.4, 5.5, 7.3",
                "observed_at": "2026-12-02T08:52:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Internal counsel ethics memo remains RESTRICTED_COUNSEL.",
            },
            extra={"restricted_body": "RESTRICTED_COUNSEL_INTERNAL_ETHICS_WORKFLOW_ONLY"},
        ),
        "tile:counsel:OUTREACH-STRATEGY-MATRIX": _make_node(
            tile_id="tile:counsel:OUTREACH-STRATEGY-MATRIX",
            title="Counsel Work Product: Firm Outreach Matrix",
            kind="document_tile",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=[],
            visibility_class="RESTRICTED_COUNSEL",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="attributed_allegation",
            legal_procedure_status="researched",
            case_scope="shared",
            source_provenance={
                "source": "Counsel outreach matrix gated",
                "observed_at": "2026-12-02T08:52:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Outreach strategy & counsel target lists remain RESTRICTED_COUNSEL.",
            },
            extra={"restricted_body": "RESTRICTED_COUNSEL_OUTREACH_MATRIX"},
        ),
        "tile:counsel:FORMS-PROVISIONING": _make_node(
            tile_id="tile:counsel:FORMS-PROVISIONING",
            title="Counsel Work Product: Forms & Webhook Provisioning",
            kind="document_tile",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=[],
            visibility_class="RESTRICTED_COUNSEL",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="legal_analysis",
            legal_procedure_status="researched",
            case_scope="shared",
            source_provenance={
                "source": "modules/foundups/classaction/src/intake_adapters.py",
                "observed_at": "2026-12-02T08:52:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Live Google Forms URLs and field IDs remain restricted to Legal Team.",
            },
            extra={"restricted_body": "RESTRICTED_COUNSEL_FORMS_PROVISIONING"},
        ),
        "tile:action:TILE-PLUS-PROPOSE": _make_node(
            tile_id="tile:action:TILE-PLUS-PROPOSE",
            title="TILE-PLUS-PROPOSE: Propose a Case (Synthetic Demo)",
            kind="action_tile",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=[],
            visibility_class="SYNTHETIC_DEMO",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="unverified",
            legal_procedure_status="researched",
            case_scope="shared",
            source_provenance={
                "source": "modules/foundups/classaction/src/proposal_quarantine.py",
                "observed_at": "2026-12-02T08:52:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Stage 1 synthetic demo only; arbitrary text never transmitted or persisted.",
            },
        ),
    }

    skill_specs = [
        ("classaction-hub-architect", "Graph validation, module boundaries, stage sequencing, and visibility contracts."),
        ("attorney-vetting-conflict-wall", "Dated Bar, firm/domain, identity, and docket/conflict checks owned by designated counsel."),
        ("case-proposal-validator", "CA-v1 bounded intake, private quarantine, dual assessment, and counsel promotion bound to content SHA-256."),
        ("crypto-gate-watermark-and-opsec-guard", "Separated identity, authorization, SHA-256, Ed25519, deterrence watermark, and supplemental OPSEC screening."),
    ]
    for slug, summary in skill_specs:
        tiles[f"tile:skill:{slug}"] = _make_node(
            tile_id=f"tile:skill:{slug}",
            title=slug,
            kind="skill_summary",
            parent_tile_id=ROOT_TILE_ID,
            children_tile_ids=[],
            visibility_class="PUBLIC_APPROVED",
            engineering_state="IMPLEMENTED_LOCAL",
            evidence_type="legal_analysis",
            legal_procedure_status="researched",
            source_provenance={
                "source": f".claude/skills/{slug}/SKILL.md",
                "observed_at": "2026-12-02T08:52:00+09:00",
                "reviewer": "0102-ORCH",
                "uncertainty": "Public view exposes approved contract summary only.",
            },
            extra={"public_summary": summary},
        )

    return {
        "schema_version": "classaction_graph.v1",
        "namespace": FOUNDUP_NAMESPACE,
        "root_tile_id": ROOT_TILE_ID,
        "tiles": tiles,
    }


def project_public_graph(graph: Dict[str, Any]) -> Dict[str, Any]:
    """Project only PUBLIC_APPROVED and SYNTHETIC_DEMO fields, stripping restricted bodies."""
    projected_tiles: Dict[str, Dict[str, Any]] = {}
    for tile_id, raw in graph.get("tiles", {}).items():
        node = copy.deepcopy(raw)
        for forbidden in _RESTRICTED_FIELDS:
            node.pop(forbidden, None)
        if node.get("visibility_class") not in _PUBLIC_SAFE_VISIBILITY:
            node["public_preview_only"] = True
            node["preview_notice"] = (
                "Restricted counsel document. Public view shows approved metadata "
                "and synthetic preview only; access requires counsel authorization."
            )
        projected_tiles[tile_id] = node

    return {
        "schema_version": graph.get("schema_version", "classaction_graph.v1"),
        "scope": "public_mall",
        "namespace": graph.get("namespace", FOUNDUP_NAMESPACE),
        "root_tile_id": graph.get("root_tile_id", ROOT_TILE_ID),
        "tiles": projected_tiles,
    }


def validate_classaction_graph(graph: Dict[str, Any]) -> List[str]:
    """Validate unique IDs, acyclic primary containment, valid A_rel targets, and enum bounds."""
    errors: List[str] = []
    tiles = graph.get("tiles", {})
    root_id = graph.get("root_tile_id")
    if root_id not in tiles:
        errors.append(f"Missing root_tile_id: {root_id}")
        return errors

    seen_ids: Set[str] = set()
    for key, node in tiles.items():
        tid = node.get("tile_id")
        if tid != key:
            errors.append(f"Mismatched tile_id key={key} vs tile_id={tid}")
        if tid in seen_ids:
            errors.append(f"Duplicate tile_id: {tid}")
        seen_ids.add(str(tid))
        if node.get("wsp80_orchestration_authority") is not False:
            errors.append(f"{tid}: visual/data cube must not carry wsp80_orchestration_authority")
        if node.get("visibility_class") not in VISIBILITY_CLASSES:
            errors.append(f"{tid}: invalid visibility_class={node.get('visibility_class')}")
        if node.get("engineering_state") not in ENGINEERING_STATES:
            errors.append(f"{tid}: invalid engineering_state={node.get('engineering_state')}")
        if node.get("evidence_type") not in EVIDENCE_TYPES:
            errors.append(f"{tid}: invalid evidence_type={node.get('evidence_type')}")
        if node.get("legal_procedure_status") not in LEGAL_PROCEDURE_STATES:
            errors.append(f"{tid}: invalid legal_procedure_status={node.get('legal_procedure_status')}")

        parent_id = node.get("parent_tile_id")
        if tid == root_id and parent_id is not None:
            errors.append(f"Root {tid} must have parent_tile_id=None")
        if parent_id is not None and parent_id not in tiles:
            errors.append(f"{tid}: missing parent_tile_id {parent_id}")
        for child_id in node.get("children_tile_ids", []):
            if child_id not in tiles:
                errors.append(f"{tid}: unresolved child_id {child_id}")
            elif tiles[child_id].get("parent_tile_id") != tid:
                errors.append(f"{tid}: child {child_id} parent_tile_id mismatch")

        for rel_kind, targets in node.get("A_rel", {}).items():
            for target in targets:
                if target.startswith("tile:") and target not in tiles:
                    errors.append(f"{tid}: unresolved A_rel.{rel_kind} target {target}")

    # Acyclic primary containment check via BFS from root.
    visited: Set[str] = set()
    queue: deque[str] = deque([root_id])
    while queue:
        current = queue.popleft()
        if current in visited:
            errors.append(f"Containment cycle detected at {current}")
            break
        visited.add(current)
        for child in tiles[current].get("children_tile_ids", []):
            queue.append(child)

    if len(visited) != len(tiles):
        orphans = sorted(set(tiles) - visited)
        errors.append(f"Orphan/disconnected tiles from root containment: {orphans}")

    if graph.get("scope") == "public_mall":
        for tid, node in tiles.items():
            for forbidden in _RESTRICTED_FIELDS:
                if forbidden in node:
                    errors.append(f"Public projection leak in {tid}: {forbidden}")

    return errors
