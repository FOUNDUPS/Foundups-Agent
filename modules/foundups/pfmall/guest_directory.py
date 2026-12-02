"""Build the signed-out Play FoundUps Mall directory from the canonical FoundUp registry."""

import argparse
import json
from pathlib import Path
import re

from modules.foundups.public_catalog_projector.src.projector import (
    find_repo_root,
    generate_projection,
    load_registry,
)


ROOT_TILE = "tile:mall:root"
ID = re.compile(r"[a-z0-9_]+")
STATUS = {
    "idea": "Planned",
    "poc": "Proof of concept",
    "soft-proto": "Early prototype",
    "proto": "Prototype",
    "mvp": "Minimum viable product",
    "launch": "Released",
}

# Keep the existing 6 Play cards first in the grid; add all other FoundUps alongside them.
FEATURED_SIX_ORDER = {
    "move2japan": 1,
    "undaodu": 2,
    "foundups_main": 3,
    "antifafm_001": 4,
    "esingularity_001": 5,
    "science_swarm_hub": 6,
    "classaction": 7,
}

PUBLIC_CATEGORIES = {
    "move2japan": "travel",
    "undaodu": "music",
    "foundups_main": "startup",
    "antifafm_001": "media",
    "esingularity_001": "community",
    "science_swarm_hub": "science",
    "classaction": "civic",
    "voteballots": "civic",
    "voice": "civic",
    "polyvoice": "civic",
    "hpc": "media",
    "eduit": "ai-education",
    "kids_episodes": "ai-education",
    "kosei": "media",
    "autopost": "media",
    "gotjunk_001": "marketplace",
    "getk": "marketplace",
    "shop": "marketplace",
    "shield": "community",
    "identity_shield": "community",
    "holoindex_prod_01": "infrastructure",
    "pfmall": "infrastructure",
    "agent_market": "infrastructure",
    "simulator": "infrastructure",
    "social_twin": "infrastructure",
    "trade": "trading",
    "magadoom_001": "games",
    "detect_ai": "games",
    "layer_command": "games",
    "hornet_hunter": "games",
    "memory_horizon": "ai-research",
    "pqn_portal": "science",
    "the_affair": "media",
    "labs": "startup",
    "foundups_house_project": "housing",
}

PUBLIC_DESCRIPTIONS = {
    "gotjunk_001": "Explore GotJunk's work on reuse and illegal dumping. Its proposed reporting workflow is distinct from offering an item in Shop.",
    "getk": "GetK community commerce and local exchange FoundUp.",
    "voteballots": "Read The Vote Dispatch, explore congressional research, and find public civic resources.",
    "trade": "Trading research and market intelligence FoundUp.",
    "magadoom_001": "Interactive live-chat moderation game with scores, ranks, and quizzes.",
    "detect_ai": "AmIBot social-agent classification and bot-detection game.",
    "layer_command": "Policy-driven strategy and commander tactics game.",
    "hornet_hunter": "Hornet Hunter defense and tracking game.",
    "antifafm_001": "Independent radio, resistance music, and live broadcast FoundUp.",
    "autopost": "Capture, review, and publish short videos using the shared FoundUps camera.",
    "science_swarm_hub": "Hub for community science and collaborative research.",
    "classaction": "Public legal research, Starlink & NVIDIA case cubes, traction metrics, and counsel portal.",
    "undaodu": "012 personal music, commentary, and conscious creative archive.",
    "foundups_main": "Official FoundUPS ecosystem updates, explainers, and milestones.",
    "foundups_house_project": "Distributed builder living and collaborative housing initiative.",
    "shield": "Consumer-defense service for understanding documents, deadlines, and next steps.",
    "identity_shield": "Privacy and identity protection primitives for FoundUps members.",
    "voice": "Civic-action FoundUp for contacting representatives and managing public endorsements.",
    "polyvoice": "Consented on-device meeting capture and structured review.",
    "shop": "Marketplace for reuse, giveaways, and community commerce.",
    "pfmall": "Play FoundUps Mall shell architecture and fractal discovery runtime.",
    "agent_market": "FAM - FoundUp Agent Market for compute allocation and agent tasks.",
    "simulator": "Mesa & agent-based FoundUps economics simulator.",
    "social_twin": "Privacy-preserving Social Twin orchestration module.",
    "memory_horizon": "Long-horizon context and structured memory research FoundUp.",
    "pqn_portal": "Quantum-neural physics and resonance research portal.",
    "the_affair": "The Huang Affair documentary storytelling FoundUp.",
    "labs": "FoundUps Labs incubation and experimental prototypes.",
}

EXTRA_CODEBASE_FOUNDUPS = {
    "undaodu": ("UnDaoDu", "Music & Creative", "music"),
    "foundups_main": ("FoundUps", "Ecosystem", "startup"),
    "voice": ("Voice", "Planned", "civic"),
    "polyvoice": ("Poly Voice", "Planned", "civic"),
    "shop": ("Shop", "Planned", "marketplace"),
    "identity_shield": ("Identity Shield", "Prototype", "community"),
    "hornet_hunter": ("Hornet Hunter", "Prototype", "games"),
    "foundups_house_project": ("FoundUps House", "Active", "housing"),
}

ALIASES = {
    "gotjunk_001": ["GotJunk", "GotJUNK?"],
    "getk": ["GetK", "Get-K"],
    "voteballots": ["Vote", "Ballots", "The Vote Dispatch"],
    "hpc": ["HPC", "Hasan Piker Coalition"],
    "polyvoice": ["Poly Voice"],
    "magadoom_001": ["MAGADOOM", "Games"],
    "detect_ai": ["AmIBot", "Games", "Detect AI"],
    "layer_command": ["Layer Command", "Games"],
    "hornet_hunter": ["Hornet Hunter", "Games"],
    "classaction": ["ClassAction", "Starlink", "NVIDIA", "Legal"],
}

PUBLIC_RESOURCES = {
    "voteballots": "https://vote.foundups.com/",
    "hpc": "https://hpc.foundups.com/",
    "move2japan": "https://play.foundups.com/member/?foundup=move2japan",
    "classaction": "/member/?foundup=classaction&fractal=1",
}


def _tile(tile_id, name, kind, parent, metadata):
    return {
        "tile_id": tile_id,
        "display_name": name,
        "tile_kind": kind,
        "visibility_scope": "public",
        "parent_tile_id": parent,
        "children_tile_ids": [],
        "dag_edges": {"cross_links": []},
        "metadata": metadata,
    }


def _load_video_media_map(repo_root: Path):
    vc_path = repo_root / "public/member/mall-video-catalog.json"
    if not vc_path.is_file():
        return {}
    raw = json.loads(vc_path.read_text(encoding="utf-8"))
    by_id = {}
    if isinstance(raw, list):
        for entry in raw:
            if not isinstance(entry, dict):
                continue
            fid = entry.get("foundup_id")
            canon = entry.get("canonical_foundup_id")
            for key in (fid, canon):
                if isinstance(key, str) and key and key not in by_id:
                    by_id[key] = entry
    return by_id


def build_guest_directory(registry, video_media_map=None):
    video_media_map = video_media_map or {}
    portfolio = {e["foundup_id"]: e for e in generate_projection(registry)["entities"]}
    entries = {}

    for record in registry["entities"]:
        fid = record["foundup_id"]
        if not isinstance(fid, str) or not ID.fullmatch(fid):
            raise ValueError("The FoundUp directory requires unique canonical identifiers")
        # Child case cubes live inside the ClassAction FoundUp tile itself.
        if record.get("parent_foundup_id") == "classaction":
            continue
        name = record.get("display_name") or fid
        status = STATUS.get(record.get("poc_status"), "Active" if record.get("public_surface_status") in ("listed", "promoted", "discoverable") else "Cataloged")
        if fid == "voteballots":
            status = "Public research"
        summary = PUBLIC_DESCRIPTIONS.get(fid) or record.get("public_summary") or f"{name} in the Play FoundUps Mall."
        alias = portfolio.get(fid, {}).get("public_discovery_alias")
        cat = PUBLIC_CATEGORIES.get(fid) or record.get("category") or "community"
        entries[fid] = (name, status, summary, record.get("parent_foundup_id"), alias, cat)

    for fid, (name, default_status, default_cat) in EXTRA_CODEBASE_FOUNDUPS.items():
        if fid not in entries:
            entries[fid] = (
                name,
                default_status,
                PUBLIC_DESCRIPTIONS.get(fid, f"{name} in the Play FoundUps Mall."),
                None,
                None,
                PUBLIC_CATEGORIES.get(fid, default_cat),
            )

    root = _tile(ROOT_TILE, "PLAY FOUNDUPS", "system_cube", None, {"directory_kind": "mall"})
    tiles = {ROOT_TILE: root}

    def sort_key(item):
        fid, info = item
        order = FEATURED_SIX_ORDER.get(fid, 1000)
        return (order, info[0].casefold())

    for idx, (fid, (name, status, summary, parent, alias, cat)) in enumerate(sorted(entries.items(), key=sort_key), 1):
        vc_info = video_media_map.get(fid) or {}
        poster_url = vc_info.get("poster_url") or None
        avatar_url = vc_info.get("channel_avatar_url") or None
        video_count = int(vc_info.get("video_count") or vc_info.get("true_video_count") or 0)
        media_kind = "video" if video_count > 0 else ("image" if (poster_url or avatar_url) else "doc")

        tid = f"tile:foundup:{fid}"
        about_id = f"tile:directory:about:{fid}"
        branch = _tile(
            tid,
            name,
            "foundup_venture",
            ROOT_TILE,
            {
                "foundup_id": fid,
                "foundup_kind": "application",
                "directory_kind": "foundup",
                "directory_status": status,
                "category": cat,
                "public_summary": summary,
                "media_kind": media_kind,
                "poster_url": poster_url,
                "channel_avatar_url": avatar_url,
                "video_count": video_count,
                "display_order": FEATURED_SIX_ORDER.get(fid, idx),
            },
        )
        branch["search_keywords"] = list(
            dict.fromkeys([name, fid, cat, status, *ALIASES.get(fid, []), *([alias] if alias else [])])
        )
        branch["children_tile_ids"].append(about_id)
        about = _tile(
            about_id,
            f"About {name}",
            "opus_item",
            tid,
            {
                "foundup_id": fid,
                "foundup_kind": "card",
                "directory_kind": "about",
                "directory_status": status,
                "category": cat,
                "chapter_count": 1,
                "chapter_excerpt": f"{summary}\n\nCategory: {cat} · Status: {status}.",
            },
        )
        if fid in PUBLIC_RESOURCES:
            about["action_target"] = {"primary_url": PUBLIC_RESOURCES[fid]}
        root["children_tile_ids"].append(tid)
        tiles[tid] = branch
        tiles[about_id] = about
        if parent in entries:
            branch["dag_edges"]["cross_links"].append(f"tile:foundup:{parent}")

    for parent, related in {
        "voteballots": ["hpc", "voice", "polyvoice"],
        "eduit": ["kids_episodes"],
        "shop": ["gotjunk_001", "getk"],
        "gotjunk_001": ["shop", "getk"],
        "magadoom_001": ["detect_ai", "layer_command", "hornet_hunter"],
    }.items():
        if parent in entries:
            links = tiles["tile:foundup:" + parent]["dag_edges"]["cross_links"]
            for child in related:
                target = "tile:foundup:" + child
                if child in entries and target not in links:
                    links.append(target)

    return {
        "schema_version": "mall.guest_directory.v1",
        "scope": "public_mall",
        "root_tile_id": ROOT_TILE,
        "tiles": tiles,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the checked-in guest directory")
    args = parser.parse_args()
    root = find_repo_root(Path(__file__).parent)
    graph = build_guest_directory(load_registry(root), _load_video_media_map(root))
    content = json.dumps(graph, ensure_ascii=False, indent=2) + "\n"
    path = root / "public/member/foundup-directory.json"
    if args.check:
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            raise SystemExit("Guest FoundUp directory must be regenerated")
    else:
        path.write_text(content, encoding="utf-8", newline="\n")
    print(f"Public FoundUp directory: {len(graph['tiles'][ROOT_TILE]['children_tile_ids'])} entries")


if __name__ == "__main__":
    main()
