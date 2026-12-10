"""Export only approved cases, editions, traction & pure action tiles for the signed-out Mall reader."""

import json
from pathlib import Path

from .graph_contract import ROOT_TILE_ID, build_classaction_graph
from .public_editions import PUBLIC_EDITIONS_BY_ID


CASE_LEVEL1_ORDER = ("CUBE-CA-001", "CUBE-CA-003", "CUBE-CA-004", "CUBE-CA-002")

CASE_ACTION_SPECS = [
    ("action.harmed", "Were You Harmed?", "harmed", "Submit case-scoped claimant intake or synthetic fixture.", True),
    ("action.attorney_portal", "Attorney Portal — Legal Team", "attorney_portal", "Counsel interest, non-binding member endorsement vote, and Bar/non-adverse gate.", False),
    ("action.add_documentation", "+ Add Docs", "add_documentation", "Contribute primary citations into isolated review quarantine.", True),
    ("action.assign_compute", "Assign Compute", "assign_compute", "Allocate FAM compute credits for public research analysis.", True),
    ("action.reaction_video", "60s Reaction Video", "reaction_video", "Switch to Video view and launch AutoPost 60s unlisted camera.", True),
]


def build_guest_research():
    def tile(tile_id, title, kind, parent, metadata):
        return {
            "tile_id": tile_id,
            "display_name": title,
            "tile_kind": kind,
            "visibility_scope": "public",
            "parent_tile_id": parent,
            "children_tile_ids": [],
            "dag_edges": {"cross_links": [], "calls": []},
            "metadata": metadata,
        }

    graph = build_classaction_graph()
    root = tile(ROOT_TILE_ID, "ClassAction", "foundup_venture", None, {
        "foundup_id": "classaction",
        "foundup_kind": "application",
        "legal_disclaimer": "Not a law firm. No legal advice. Submission creates no attorney-client relationship.",
    })
    tiles = {ROOT_TILE_ID: root}
    cases = {}

    nodes_by_case = {}
    for node in graph["tiles"].values():
        if node["kind"] == "case_cube" and node["visibility_class"] == "PUBLIC_APPROVED":
            nodes_by_case[node["case_scope"]] = node

    # 1-4. Case Tiles (Starlink Iran, Starlink Ukraine, Starlink Launch, NVIDIA)
    for case_id in CASE_LEVEL1_ORDER:
        node = nodes_by_case[case_id]
        tile_id = f"tile:classaction:{case_id}"
        traction = dict(node.get("traction") or {})
        cases[case_id] = tile(tile_id, node["title"], "community_fractal", ROOT_TILE_ID, {
            "classaction_case_id": case_id,
            "foundup_kind": "application",
            "legal_procedure_status": node["legal_procedure_status"],
            "traction": traction,
            "summary": (node.get("source_provenance") or {}).get("uncertainty") or "",
            "source_url": (node.get("source_provenance") or {}).get("source") or "",
            "docket": (node.get("source_provenance") or {}).get("docket") or traction.get("docket") or "",
            "case_actions": [f"tile:classaction:{slug}" for slug, *_ in CASE_ACTION_SPECS],
        })
        cases[case_id]["dag_edges"]["calls"] = [f"tile:classaction:{slug}" for slug, *_ in CASE_ACTION_SPECS]
        tiles[tile_id] = cases[case_id]
        root["children_tile_ids"].append(tile_id)

    # Documents (TILE-DOC-00 at Level 1; TILE-DOC-01..05 attached to applicable cases)
    for doc_id, edition in sorted(PUBLIC_EDITIONS_BY_ID.items()):
        if edition["visibility_class"] != "PUBLIC_APPROVED" or edition["open_access_tier"] != "PUBLIC_OPEN":
            continue
        applicable = [case_id for case_id in edition["applicable_case_ids"] if case_id in cases]
        if not applicable:
            continue
        parent = root if doc_id == "TILE-DOC-00" else cases.get(edition["primary_case_id"], root)
        tile_id = f"tile:classaction:{doc_id}"
        sections = [{key: section[key] for key in ("section_anchor", "heading", "body")}
                    for section in edition["sections"]]
        metadata = {key: edition[key] for key in ("edition_revision", "as_of_date", "open_access_tier", "visibility_class")}
        metadata["source_citations"] = list(edition["source_citations"])
        metadata.update(
            doc_id=doc_id,
            foundup_kind="card",
            applicable_case_ids=applicable,
            sections=sections,
            primary_case_id=parent["metadata"].get("classaction_case_id"),
            chapter_excerpt="\n\n".join(f"## {s['heading']}\n\n{s['body']}" for s in sections),
        )
        tiles[tile_id] = tile(tile_id, edition["title"], "opus_item", parent["tile_id"], metadata)
        parent["children_tile_ids"].append(tile_id)
        for case_id in applicable:
            if tile_id not in cases[case_id]["children_tile_ids"] and tile_id not in cases[case_id]["dag_edges"]["cross_links"]:
                cases[case_id]["dag_edges"]["cross_links"].append(tile_id)

    # 5. + Propose / Launch a Class Action (HPC-style + tile gated by membership)
    plus_id = "tile:classaction:TILE-PLUS-PROPOSE"
    tiles[plus_id] = tile(plus_id, "+ Propose / Launch a Class Action", "action_tile", ROOT_TILE_ID, {
        "foundup_kind": "tool",
        "classaction_action": "propose_launch",
        "requires_membership": True,
        "plus_launch_tile": True,
        "chapter_excerpt": "Launch a new public research case into CA-v1 Quarantine via Red Dog triage. Membership required to launch.",
    })
    root["children_tile_ids"].append(plus_id)

    # 7 & 8. Attorney Portal — Legal Team + 0102 Skills & Feedback at Level 1
    attorney_id = "tile:classaction:action.attorney_portal"
    tiles[attorney_id] = tile(attorney_id, "Attorney Portal — Legal Team", "action_tile", ROOT_TILE_ID, {
        "foundup_kind": "tool",
        "classaction_action": "attorney_portal",
        "requires_membership": False,
        "chapter_excerpt": "Counsel Interest intake, non-binding Member Endorsement Vote, and dated Bar/Non-Adverse Gate.",
    })
    root["children_tile_ids"].append(attorney_id)

    skills_id = "tile:classaction:action.skills_feedback"
    tiles[skills_id] = tile(skills_id, "0102 Skills & Feedback", "action_tile", ROOT_TILE_ID, {
        "foundup_kind": "tool",
        "classaction_action": "skills_feedback",
        "requires_membership": False,
        "skills": [
            "classaction-hub-architect",
            "attorney-vetting-conflict-wall",
            "case-proposal-validator",
            "crypto-gate-watermark-and-opsec-guard",
        ],
        "chapter_excerpt": "4 mounted ClassAction 0102 skill contracts + community feedback queue.",
    })
    root["children_tile_ids"].append(skills_id)

    # Case-level action tiles (referenced via dag_edges.calls and metadata.case_actions)
    for slug, title, action_key, summary, req_member in CASE_ACTION_SPECS:
        tid = f"tile:classaction:{slug}"
        if tid in tiles:
            continue
        tiles[tid] = tile(tid, title, "action_tile", ROOT_TILE_ID, {
            "foundup_kind": "tool",
            "classaction_action": action_key,
            "requires_membership": req_member,
            "chapter_excerpt": summary,
        })

    # Reorder Level 1 children cleanly: 4 Case Tiles -> + Launch -> TILE-DOC-00 -> Attorney Portal -> 0102 Skills
    desired_order = [
        "tile:classaction:CUBE-CA-001",
        "tile:classaction:CUBE-CA-003",
        "tile:classaction:CUBE-CA-004",
        "tile:classaction:CUBE-CA-002",
        plus_id,
        "tile:classaction:TILE-DOC-00",
        attorney_id,
        skills_id,
    ]
    remaining = [c for c in root["children_tile_ids"] if c not in desired_order]
    root["children_tile_ids"] = [c for c in desired_order if c in tiles] + remaining

    return {
        "schema_version": "classaction.guest_research.v1",
        "scope": "public_mall",
        "root_tile_id": ROOT_TILE_ID,
        "tiles": tiles,
    }


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[4] / "public/classaction/open-research.json"
    output.write_text(json.dumps(build_guest_research(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
