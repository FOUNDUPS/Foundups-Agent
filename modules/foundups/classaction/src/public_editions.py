"""Open public research editions for ClassAction (TILE-DOC-00 through TILE-DOC-05).

All six research editions are explicitly exposed as PUBLIC_APPROVED / PUBLIC_OPEN
editions with deterministic SHA-256 ``edition_revision`` hashes, dated anchors,
source provenance, and strict CUBE-CA-001 vs CUBE-CA-002 applicability.
Protected counsel work product (internal strategy, outreach matrices, private
form credentials) is excluded from public editions and withheld to Legal Team.
"""

from __future__ import annotations

import copy
import hashlib
import json
from typing import Any, Dict, List, Mapping, Optional

VALID_CASE_IDS = frozenset({"CUBE-CA-001", "CUBE-CA-002", "CUBE-CA-003", "CUBE-CA-004"})
AS_OF_DATE = "2026-12-02"


def _compute_revision(seed_payload: Mapping[str, Any]) -> str:
    encoded = json.dumps(seed_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def _build_edition(
    *,
    doc_id: str,
    title: str,
    subtitle: str,
    applicable_case_ids: List[str],
    primary_case_id: Optional[str],
    summary: str,
    evidence_type: str,
    legal_procedure_status: str,
    source_citations: List[str],
    uncertainty_note: str,
    restricted_counsel_notice: str,
    sections: List[Dict[str, str]],
    research_holds: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    core = {
        "doc_id": doc_id,
        "tile_id": f"tile:classaction:{doc_id}",
        "legacy_tile_id": f"tile:doc:{doc_id}",
        "title": title,
        "subtitle": subtitle,
        "visibility_class": "PUBLIC_APPROVED",
        "open_access_tier": "PUBLIC_OPEN",
        "as_of_date": AS_OF_DATE,
        "applicable_case_ids": list(applicable_case_ids),
        "primary_case_id": primary_case_id,
        "evidence_type": evidence_type,
        "legal_procedure_status": legal_procedure_status,
        "summary": summary,
        "source_citations": list(source_citations),
        "uncertainty_note": uncertainty_note,
        "restricted_counsel_notice": restricted_counsel_notice,
        "sections": [dict(s) for s in sections],
        "research_holds": [dict(h) for h in (research_holds or [])],
    }
    core["edition_revision"] = _compute_revision(core)
    return core


_EDITIONS_LIST: List[Dict[str, Any]] = [
    _build_edition(
        doc_id="TILE-DOC-00",
        title="TILE-DOC-00: Start Here & Research Roadmap",
        subtitle="Open public orientation, evidence rules, and multi-case navigation",
        applicable_case_ids=["CUBE-CA-001", "CUBE-CA-002", "CUBE-CA-003", "CUBE-CA-004"],
        primary_case_id=None,
        evidence_type="legal_analysis",
        legal_procedure_status="researched",
        summary=(
            "Public orientation for ClassAction inside p.fMALL. Explains case separation "
            "(CUBE-CA-001 SpaceX/Starlink vs CUBE-CA-002 NVIDIA/Kistenmacher), the non-law-firm boundary, "
            "and how members review open editions, switch to scoped Video reactions, post 60s AutoPost commentary, "
            "and return to the exact section anchor."
        ),
        source_citations=[
            "modules/foundups/classaction/ROADMAP.md",
            "modules/foundups/docs/FOUNDUPS_MASTER_ARCHITECTURE.md",
        ],
        uncertainty_note=(
            "Public orientation edition as of 2026-12-02. Does not constitute legal advice or form an "
            "attorney-client relationship. Original Drive notes remain internal; public edition contains verified summaries."
        ),
        restricted_counsel_notice="Internal counsel intake keys and Bar vetting dossiers stay in Legal Team.",
        sections=[
            {
                "section_anchor": "sec-0-orientation",
                "heading": "1. Public Open Research Charter",
                "body": (
                    "ClassAction organizes public-approved primary records, court dockets, procedural rules, "
                    "and ethical guardrails under distinct case cubes so topics and defendants never blur together."
                ),
            },
            {
                "section_anchor": "sec-0-workflow",
                "heading": "2. Document <-> Video Reaction Workflow",
                "body": (
                    "Any visitor may read all six public research editions openly. Admitted members can switch "
                    "into the scoped Video view for a passage, publish a reviewed 60-second unlisted AutoPost reaction "
                    "after explicit unlisted reshare consent, and return to this exact anchor."
                ),
            },
            {
                "section_anchor": "sec-0-holds",
                "heading": "3. Active Research Holds (PROPOSED_RESEARCH)",
                "body": (
                    "Ukraine battlefield connectivity and Launch-site environmental incidents remain tagged "
                    "PROPOSED_RESEARCH without claim verification until primary records are audited."
                ),
            },
        ],
        research_holds=[
            {"topic": "Ukraine terminal service events", "status": "PROPOSED_RESEARCH", "reason": "Held pending verified primary-record dossier."},
            {"topic": "Launch-site environmental claims", "status": "PROPOSED_RESEARCH", "reason": "Held pending verified regulatory/docket citations."},
        ],
    ),
    _build_edition(
        doc_id="TILE-DOC-01",
        title="TILE-DOC-01: Legal Feasibility & Precedent (Hencely v. Fluor)",
        subtitle="Military-contractor preemption limits & Starlink tracks (CUBE-CA-001 / 003 / 004)",
        applicable_case_ids=["CUBE-CA-001", "CUBE-CA-003", "CUBE-CA-004"],
        primary_case_id="CUBE-CA-001",
        evidence_type="court_record",
        legal_procedure_status="no_filing_verified_in_scope",
        summary=(
            "Public legal feasibility analysis of Supreme Court opinion Hencely v. Fluor Corp. (decided 2026-04-22, "
            "6-3 per Thomas, J.) examining when state-law tort claims against private contractors are not preempted "
            "absent federal direction. Scoped strictly to CUBE-CA-001 (SpaceX/Starlink); not applicable to CUBE-CA-002."
        ),
        source_citations=[
            "https://www.supremecourt.gov/opinions/25pdf/24-924_3d9g.pdf",
            "https://www.washingtonpost.com/national-security/2026/11/28/iran-used-elon-musks-starlink-internet-satellite-system-attack-us/",
        ],
        uncertainty_note=(
            "Hencely holding establishes preemption doctrine only; it establishes neither facts nor liability for SpaceX/Starlink. "
            "No court filing in CUBE-CA-001 scope verified as of 2026-12-02."
        ),
        restricted_counsel_notice="Counsel litigation strategy memos remain withheld in Legal Team.",
        sections=[
            {
                "section_anchor": "sec-1-hencely-rule",
                "heading": "1. Hencely v. Fluor Holding (2026-04-22)",
                "body": (
                    "The Supreme Court held 6-3 that combatant-activities preemption under the FTCA does not bar "
                    "state tort claims against defense/infrastructure contractors when federal authorities neither "
                    "ordered nor authorized the specific challenged conduct."
                ),
            },
            {
                "section_anchor": "sec-1-ca001-fit",
                "heading": "2. Bounded Applicability to CUBE-CA-001 Only",
                "body": (
                    "Feasibility depends on establishing unapproved commercial-network conduct, proximate causation, "
                    "and cognizable civilian injuries in a proper forum. Reported allegations are denied by SpaceX on X "
                    "and unconfirmed as a filed lawsuit as of 2026-12-02."
                ),
            },
        ],
    ),
    _build_edition(
        doc_id="TILE-DOC-02",
        title="TILE-DOC-02: Rule 23, PSLRA & MDL Procedural Primer",
        subtitle="Comparative civil-procedure framework across active and exploratory case tracks",
        applicable_case_ids=["CUBE-CA-001", "CUBE-CA-002", "CUBE-CA-003", "CUBE-CA-004"],
        primary_case_id="CUBE-CA-002",
        evidence_type="legal_analysis",
        legal_procedure_status="complaint_filed",
        summary=(
            "Educational comparison of FRCP Rule 23 class certification requirements (numerosity, commonality, "
            "typicality, adequacy, predominance), PSLRA lead-plaintiff procedures (active in CUBE-CA-002 N.D. Cal. "
            "5:26-cv-13448 with Jan 8, 2027 deadline), and JPML MDL centralization versus CUBE-CA-001 pre-filing posture."
        ),
        source_citations=[
            "Federal Rules of Civil Procedure Rule 23",
            "15 U.S.C. 78u-4 (PSLRA)",
            "https://www.govinfo.gov/app/details/USCOURTS-cand-3_26-cv-13448",
        ],
        uncertainty_note=(
            "Educational procedural summary only; not legal advice. Filing in CUBE-CA-002 establishes neither "
            "class certification, liability, nor lead-counsel appointment."
        ),
        restricted_counsel_notice="Internal PSLRA lead-movant economic modeling remains withheld in Legal Team.",
        sections=[
            {
                "section_anchor": "sec-2-rule23",
                "heading": "1. FRCP Rule 23 Prerequisites",
                "body": (
                    "Any putative class must satisfy Rule 23(a) numerosity, commonality, typicality, and adequacy, "
                    "plus at least one Rule 23(b) pathway before certification."
                ),
            },
            {
                "section_anchor": "sec-2-pslra-docket",
                "heading": "2. PSLRA Framework in CUBE-CA-002 (N.D. Cal. 5:26-cv-13448)",
                "body": (
                    "Kistenmacher v. NVIDIA Corp. (filed 2026-11-09, reassigned to Hon. Charles R. Breyer) sets a "
                    "statutory PSLRA lead-plaintiff motion deadline of Jan 8, 2027 and initial CMC on Feb 12, 2027."
                ),
            },
        ],
    ),
    _build_edition(
        doc_id="TILE-DOC-03",
        title="TILE-DOC-03: Public Participation & ABA Ethics Safeguards",
        subtitle="Open summary of ABA 5.4, 5.5, and 7.3 compliance walls (public edition)",
        applicable_case_ids=["CUBE-CA-001", "CUBE-CA-002", "CUBE-CA-003", "CUBE-CA-004"],
        primary_case_id=None,
        evidence_type="legal_analysis",
        legal_procedure_status="researched",
        summary=(
            "Openly readable public edition explaining how ClassAction avoids unauthorized practice of law (ABA 5.5), "
            "fee-splitting with non-lawyers (ABA 5.4), and improper solicitation (ABA 7.3). Detailed internal counsel "
            "outreach scripts and fee-engagement templates remain restricted inside Legal Team."
        ),
        source_citations=[
            "ABA Model Rules of Professional Conduct 5.4, 5.5, 7.3",
            "modules/foundups/classaction/src/attorney_vetting.py",
        ],
        uncertainty_note=(
            "FoundUps and ClassAction are not law firms and do not represent claimants or select lead counsel. "
            "Jurisdiction-specific ethics rules may impose additional constraints."
        ),
        restricted_counsel_notice="Counsel-only engagement agreements and bar-check worknotes remain restricted.",
        sections=[
            {
                "section_anchor": "sec-3-non-law-firm",
                "heading": "1. Non-Law-Firm & No Fee-Splitting Boundary (ABA 5.4 / 5.5)",
                "body": (
                    "Platform compute credits and documentation tools support public research only. They confer zero "
                    "contingency-fee interest and never substitute for licensed legal representation."
                ),
            },
            {
                "section_anchor": "sec-3-solicitation-wall",
                "heading": "2. No Solicitation & Endorsement Non-Binding Notice (ABA 7.3)",
                "body": (
                    "Coalition preferences and attorney interest registrations are informational and non-binding. "
                    "Only court orders or direct engagement with vetted counsel establish representation."
                ),
            },
        ],
    ),
    _build_edition(
        doc_id="TILE-DOC-04",
        title="TILE-DOC-04: Venue, Parties & Public Response Matrix",
        subtitle="Source-attributed forum, named parties, and party denials as of 2026-12-02",
        applicable_case_ids=["CUBE-CA-001", "CUBE-CA-002", "CUBE-CA-003", "CUBE-CA-004"],
        primary_case_id="CUBE-CA-001",
        evidence_type="party_response",
        legal_procedure_status="researched",
        summary=(
            "Open public matrix separating CUBE-CA-001 (SpaceX / Starlink reporting and SpaceX public denial; "
            "Ukraine/Launch-site on PROPOSED_RESEARCH hold) from CUBE-CA-002 (NVIDIA Corp. N.D. Cal. docket). "
            "Internal counsel target outreach lists remain withheld to Legal Team."
        ),
        source_citations=[
            "https://www.washingtonpost.com/national-security/2026/11/28/iran-used-elon-musks-starlink-internet-satellite-system-attack-us/",
            "https://www.govinfo.gov/app/details/USCOURTS-cand-3_26-cv-13448",
        ],
        uncertainty_note=(
            "News reporting represents attributed allegations only; SpaceX publicly denied military authorization/use on X. "
            "Ukraine and Launch-site sub-topics remain PROPOSED_RESEARCH."
        ),
        restricted_counsel_notice="Private counsel target list and firm outreach matrix remain restricted to Legal Team.",
        sections=[
            {
                "section_anchor": "sec-4-ca001-parties",
                "heading": "1. CUBE-CA-001 Parties & Party Response (SpaceX / Starlink)",
                "body": (
                    "Subject: SpaceX / Starlink reporting (2026-11-28). SpaceX issued a public denial on X; Iran Foreign "
                    "Ministry statements did not confirm military operation. Venue exploratory pending any verified filing."
                ),
            },
            {
                "section_anchor": "sec-4-ca002-venue",
                "heading": "2. CUBE-CA-002 Venue & Docket (NVIDIA / N.D. Cal.)",
                "body": (
                    "Forum: U.S. District Court, Northern District of California, Case No. 5:26-cv-13448 (Kistenmacher v. "
                    "NVIDIA Corp., filed 2026-11-09). Tracked separately from CUBE-CA-001."
                ),
            },
        ],
        research_holds=[
            {"topic": "Ukraine Starlink service interruption disputes", "status": "PROPOSED_RESEARCH", "reason": "Held from verified claim matrix."},
            {"topic": "Starship Launch-site regulatory claims", "status": "PROPOSED_RESEARCH", "reason": "Held from verified claim matrix."},
        ],
    ),
    _build_edition(
        doc_id="TILE-DOC-05",
        title="TILE-DOC-05: FME Participation & Privacy Disclosure Spec",
        subtitle="Public disclosure rules for claimant/counsel separation, reactions, and synthetic demos",
        applicable_case_ids=["CUBE-CA-001", "CUBE-CA-002", "CUBE-CA-003", "CUBE-CA-004"],
        primary_case_id=None,
        evidence_type="legal_analysis",
        legal_procedure_status="researched",
        summary=(
            "Public specification explaining how member documentation submissions, unlisted 60s YouTube video reactions, "
            "and quarantine intake adapters enforce PII minimization, guest viewing consent, and YouTube unlisted "
            "reshare disclosures without exposing internal form keys or counsel work product."
        ),
        source_citations=[
            "https://support.google.com/youtube/answer/157177?hl=en",
            "modules/foundups/classaction/src/intake_adapters.py",
        ],
        uncertainty_note=(
            "Live claimant intake forms remain disabled in release candidate; external YouTube unlisted videos "
            "carry an inherent link-reshare property disclosed explicitly prior to upload and guest viewing."
        ),
        restricted_counsel_notice="Provisioned Google Forms URLs, field IDs, and counsel webhook credentials remain restricted.",
        sections=[
            {
                "section_anchor": "sec-5-unlisted-disclosure",
                "heading": "1. YouTube Unlisted Link-Reshare Notice",
                "body": (
                    "Per YouTube unlisted-video rules, anyone who receives or forwards an unlisted video link can view "
                    "and reshare that link. Members must accept this disclosure before posting a 60s reaction, and "
                    "open-case guest viewing requires explicit consent and moderator approval."
                ),
            },
            {
                "section_anchor": "sec-5-quarantine",
                "heading": "2. Quarantine & Synthetic Boundary (CA-v1)",
                "body": (
                    "Member submissions and case proposals are validated against CA-v1 quotas and stored in isolated "
                    "quarantine pending Red Dog analysis and reviewer promotion; nothing overwrites verified public editions automatically."
                ),
            },
        ],
    ),
]

PUBLIC_EDITIONS_BY_ID: Dict[str, Dict[str, Any]] = {ed["doc_id"]: ed for ed in _EDITIONS_LIST}


def list_public_editions(case_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return open PUBLIC_APPROVED research editions, optionally filtered by exact case_id."""
    if case_id is not None and case_id not in VALID_CASE_IDS:
        raise ValueError(f"Unknown or out-of-scope case_id: {case_id!r}")
    out: List[Dict[str, Any]] = []
    for ed in _EDITIONS_LIST:
        if case_id is not None and case_id not in ed["applicable_case_ids"]:
            continue
        out.append(copy.deepcopy(ed))
    return out


def get_public_edition(
    doc_id: str,
    *,
    case_id: Optional[str] = None,
    edition_revision: Optional[str] = None,
    section_anchor: Optional[str] = None,
) -> Dict[str, Any]:
    """Resolve one open edition by doc_id without silent fallback across cases.

    If *case_id* is provided, verifies *case_id* applies to *doc_id*.
    Annotates ``supersession`` when *edition_revision* differs from current ``edition_revision``.
    """
    ed = PUBLIC_EDITIONS_BY_ID.get(doc_id)
    if ed is None:
        raise KeyError(f"Public edition not found: {doc_id!r}")
    if case_id is not None:
        if case_id not in VALID_CASE_IDS:
            raise ValueError(f"Unknown case_id: {case_id!r}")
        if case_id not in ed["applicable_case_ids"]:
            raise ValueError(f"Edition {doc_id!r} does not apply to case {case_id!r}")

    result = copy.deepcopy(ed)
    if section_anchor is not None:
        anchors = [s["section_anchor"] for s in result["sections"]]
        if section_anchor not in anchors:
            raise KeyError(f"Section anchor {section_anchor!r} not found in {doc_id!r}")
        result["selected_section_anchor"] = section_anchor

    if edition_revision is not None:
        result["supersession"] = check_edition_supersession(doc_id, edition_revision)
    else:
        result["supersession"] = {
            "requested_revision": result["edition_revision"],
            "current_revision": result["edition_revision"],
            "superseded": False,
            "notice": None,
        }
    return result


def check_edition_supersession(doc_id: str, requested_revision: Optional[str]) -> Dict[str, Any]:
    """Compare *requested_revision* against current canonical edition revision."""
    ed = PUBLIC_EDITIONS_BY_ID.get(doc_id)
    if ed is None:
        raise KeyError(f"Public edition not found: {doc_id!r}")
    current = ed["edition_revision"]
    superseded = bool(requested_revision) and requested_revision != current
    notice = (
        f"Superseded edition warning: viewing current edition {current} (originally anchored at {requested_revision})."
        if superseded
        else None
    )
    return {
        "requested_revision": requested_revision,
        "current_revision": current,
        "superseded": superseded,
        "notice": notice,
    }


__all__ = [
    "AS_OF_DATE",
    "PUBLIC_EDITIONS_BY_ID",
    "VALID_CASE_IDS",
    "check_edition_supersession",
    "get_public_edition",
    "list_public_editions",
]
