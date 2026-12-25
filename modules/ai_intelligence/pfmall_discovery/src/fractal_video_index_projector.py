# -*- coding: utf-8 -*-
"""Project Indexed Videos & 0102 Cutaway Clips into the Fractal Mall Tile Graph.

Implements Fractal Mall Paper (Round 9.1 Canonical) §§4, 5.1, 5.3 (``TC-05``/``TC-06``),
and ``FOUNDUPS_MASTER_ARCHITECTURE.md`` (``FMA-01``..``FMA-05``):
  1. ``A_cont`` (acyclic containment):
     - ``tile:clips:root`` (``principal_only``) -> ``tile:clips:<channel_key>`` -> ``tile:clip:<channel_key>.<video_id>``
       so ``Unlisted`` `"clips"` building blocks are discoverable by 012/0102 in ``012_architect``
       without ever leaking into ``public_mall``.
     - ``tile:stream:lane.<foundup_id>`` (``public``) -> ``tile:video:<foundup_id>.<video_id>``
       for verified public catalog videos enriched with ``video_indexer`` topics & ``T_decompose`` intervals.
  2. ``A_rel`` (typed cross-branch edges):
     - ``reusable_candidates`` -> ``tile:mod:communication.headless_video_orchestrator``
     - ``collection_refs`` / ``cross_links`` -> matched FoundUp, Opus, and Market cubes.
"""

from __future__ import annotations

from collections import Counter
import copy
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Mapping, Optional, Set

from modules.ai_intelligence.pfmall_discovery.src.fractal_video_facets import (
    extract_fractal_mall_video_facets,
)
from modules.foundups.pfmall.fractal_tile_graph import (
    ALL_DAG_EDGE_FIELDS,
    compute_tiles_etag,
    compute_wsp15_canonical,
    make_tile,
    project_public_tile_graph,
    scan_wsp71_leaks,
    validate_tile_graph,
)

CLIPS_ROOT_TILE_ID = "tile:clips:root"
VIDEO_ORCHESTRATOR_TILE_ID = "tile:mod:communication.headless_video_orchestrator"
VIDEO_INDEXER_TILE_ID = "tile:mod:ai_intelligence.video_indexer"
_VID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def _rebuild_graph_indices_and_etags(graph: Dict[str, Any]) -> Dict[str, Any]:
    """Recompute containment/dag links, counts, search_index, and ETags deterministically."""
    tiles: Dict[str, Dict[str, Any]] = graph["tiles"]

    # Ensure parent -> children_tile_ids consistency with zero cycles
    for t in tiles.values():
        t["children_tile_ids"] = [c for c in t.get("children_tile_ids", []) if c in tiles]
    for tid, t in sorted(tiles.items()):
        pid = t.get("parent_tile_id")
        if pid and pid in tiles and tid not in tiles[pid]["children_tile_ids"]:
            tiles[pid]["children_tile_ids"].append(tid)

    containment_links: List[Dict[str, Any]] = []
    dag_links: List[Dict[str, str]] = []
    for tid in sorted(tiles):
        t = tiles[tid]
        for idx, cid in enumerate(t.get("children_tile_ids", [])):
            containment_links.append({"source": tid, "target": cid, "order_index": idx})
        edges = t.get("dag_edges") or {}
        for ef in ALL_DAG_EDGE_FIELDS:
            vals = edges.get(ef) or []
            cleaned = []
            for tgt in vals:
                if not isinstance(tgt, str):
                    continue
                if tgt.startswith("tile:") and tgt not in tiles:
                    continue
                if tgt != tid and tgt not in cleaned:
                    cleaned.append(tgt)
            if ef in edges:
                edges[ef] = cleaned
            for tgt in cleaned:
                if tgt in tiles:
                    dag_links.append({"source": tid, "target": tgt, "edge_type": ef})

    graph.setdefault("links", {})
    graph["links"]["containment"] = containment_links
    graph["links"]["dag"] = dag_links

    by_state = Counter(t["lifecycle"]["state"] for t in tiles.values())
    by_kind = Counter(t["tile_kind"] for t in tiles.values())
    by_vis = Counter(t["visibility_scope"] for t in tiles.values())
    graph["counts"] = {
        "total_tiles": len(tiles),
        "by_state": dict(sorted(by_state.items())),
        "by_kind": dict(sorted(by_kind.items())),
        "by_visibility": dict(sorted(by_vis.items())),
    }

    entries: List[Dict[str, Any]] = []
    for tid in sorted(tiles):
        t = tiles[tid]
        entries.append({
            "tile_id": tid,
            "display_name": t["display_name"],
            "tile_kind": t["tile_kind"],
            "parent_tile_id": t.get("parent_tile_id"),
            "state": t["lifecycle"]["state"],
            "keywords": list(t.get("search_keywords") or []),
            "author_aliases": list(t.get("author_aliases") or []),
        })
    aliases = dict(((graph.get("search_index") or {}).get("aliases")) or {})
    if CLIPS_ROOT_TILE_ID in tiles:
        for alias_k in ("clips", "cutaways", "b-roll"):
            aliases[alias_k] = [CLIPS_ROOT_TILE_ID]
    graph["search_index"] = {"aliases": aliases, "entries": entries}

    graph["graph_etag"] = compute_tiles_etag(tiles)
    pub_preview = project_public_tile_graph(graph)
    graph["public_graph_etag"] = pub_preview["public_graph_etag"]
    return graph


def _load_json_if_exists(path: Optional[Path], default: Any) -> Any:
    if path is None or not Path(path).is_file():
        return default
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _sanitize_public_keywords(keywords: List[str]) -> List[str]:
    out: List[str] = []
    for kw in keywords:
        clean = str(kw or "").strip()
        if not clean or scan_wsp71_leaks(clean):
            continue
        if clean.casefold() not in {x.casefold() for x in out}:
            out.append(clean)
    return out[:24]


def project_indexed_videos_into_fractal_graph(
    base_graph: Mapping[str, Any],
    *,
    index_root: Optional[str | Path] = None,
    cutaway_inventory_path: Optional[str | Path] = None,
    mall_video_catalog_path: Optional[str | Path] = None,
    max_public_videos_per_lane: int = 25,
) -> Dict[str, Any]:
    """Return an enriched ``012_architect`` Fractal Tile Graph with indexed video & clip discovery.

    Guarantees:
      - Never mutates *base_graph*.
      - Every ``Unlisted`` cutaway / `"clips"` item is projected strictly under ``visibility_scope="principal_only"``
        so ``project_public_tile_graph`` omits 100% of private/unlisted clips from ``public_mall``.
      - Public ``mall-video-catalog.json`` videos with ``video_indexer`` JSONs gain searchable
        topics, ``T_decompose`` timestamp intervals, and ``A_rel`` cross-branch FoundUp links.
      - Validates clean against ``validate_tile_graph`` and ``scan_wsp71_leaks``.
    """
    if base_graph.get("scope") != "012_architect":
        raise ValueError("project_indexed_videos_into_fractal_graph requires an 012_architect base_graph")

    graph: Dict[str, Any] = copy.deepcopy(dict(base_graph))
    tiles: Dict[str, Dict[str, Any]] = graph["tiles"]
    idx_dir = Path(index_root) if index_root is not None else None
    cat_path = Path(mall_video_catalog_path) if mall_video_catalog_path is not None else None
    inv_doc = _load_json_if_exists(Path(cutaway_inventory_path) if cutaway_inventory_path else None, {})
    mvc = _load_json_if_exists(cat_path, [])

    # 1. Collect cutaway clips from CutawayClipsInventory + any indexed cutaway_clip JSONs
    cutaway_records: Dict[str, Dict[str, Any]] = {}
    raw_clips = (inv_doc.get("clips") or {}) if isinstance(inv_doc, Mapping) else {}
    if isinstance(raw_clips, Mapping):
        for vid, rec in sorted(raw_clips.items()):
            if isinstance(rec, Mapping) and _VID_RE.fullmatch(str(vid)):
                cutaway_records[str(vid)] = dict(rec)

    index_by_channel: Dict[str, Dict[str, Dict[str, Any]]] = {}
    if idx_dir is not None and idx_dir.is_dir():
        for ch_sub in sorted(p for p in idx_dir.iterdir() if p.is_dir() and not p.name.startswith(".")):
            ch_key = ch_sub.name.strip().lower()
            ch_map: Dict[str, Dict[str, Any]] = {}
            for jf in sorted(ch_sub.glob("*.json")):
                if jf.name.startswith("_") or not _VID_RE.fullmatch(jf.stem):
                    continue
                doc = _load_json_if_exists(jf, None)
                if not isinstance(doc, dict):
                    continue
                ch_map[jf.stem] = doc
                if jf.stem not in cutaway_records:
                    facets = extract_fractal_mall_video_facets(
                        video_id=jf.stem,
                        channel_key=ch_key,
                        title=str(doc.get("title") or ""),
                        content_type=str(doc.get("content_type") or "upload"),
                        visibility=str(doc.get("visibility") or "unlisted"),
                        index_doc=doc,
                        catalog_path=cat_path,
                    )
                    if facets["asset_role"] == "cutaway_clip":
                        cutaway_records[jf.stem] = {
                            "video_id": jf.stem,
                            "channel_key": ch_key,
                            "channel_id": facets["channel_id"],
                            "title": facets["title"] or jf.stem,
                            "duration_sec": facets["duration_sec"],
                            "playlists": ["clips"] if facets["in_clips_playlist"] else [],
                            "visibility": "unlisted",
                            "facets": facets,
                        }
            if ch_map:
                index_by_channel[ch_key] = ch_map

    # 2. Project 012_architect principal_only Cutaway & B-Roll Clip Repository Cube
    stream_parent = "tile:stream:root" if "tile:stream:root" in tiles else graph.get("root_tile_id", "tile:mall:root")
    if cutaway_records:
        root_cross = [t for t in (VIDEO_ORCHESTRATOR_TILE_ID, VIDEO_INDEXER_TILE_ID) if t in tiles]
        tiles[CLIPS_ROOT_TILE_ID] = make_tile(
            tile_id=CLIPS_ROOT_TILE_ID,
            display_name="0102 Cutaway & B-Roll Clip Repository",
            tile_kind="wikitube_stream",
            visibility_scope="principal_only",
            owner_namespace="foundups_core",
            parent_tile_id=stream_parent,
            state="GREEN",
            dag_edges={"reusable_candidates": root_cross, "cross_links": root_cross},
            wsp15_canonical=compute_wsp15_canonical(3, 5, 4, 5),
            action_target={"primary_url": f"https://play.foundups.com/#{CLIPS_ROOT_TILE_ID}"},
            search_keywords=["clips", "cutaway", "cutaways", "b-roll", "mashup", "0102", "training", "video_lab"],
            author_aliases=["012", "0102", "UnDaoDu"],
            metadata={
                "clip_count": len(cutaway_records),
                "repository_role": "0102_cutaway_and_training_pool",
                "playlist_binding": "clips",
            },
        )

        by_channel: Dict[str, List[Dict[str, Any]]] = {}
        for vid, rec in sorted(cutaway_records.items()):
            ck = re.sub(r"[^a-z0-9_-]", "", str(rec.get("channel_key") or "undaodu").lower()) or "undaodu"
            by_channel.setdefault(ck, []).append({**rec, "video_id": vid, "channel_key": ck})

        for ck, items in sorted(by_channel.items()):
            ch_tile_id = f"tile:clips:{ck}"
            lane_ref = f"tile:stream:lane.{ck}"
            ch_refs = [lane_ref] if lane_ref in tiles else []
            tiles[ch_tile_id] = make_tile(
                tile_id=ch_tile_id,
                display_name=f"{ck} — Cutaway Clips ({len(items)})",
                tile_kind="wikitube_stream",
                visibility_scope="principal_only",
                owner_namespace="foundups_core",
                parent_tile_id=CLIPS_ROOT_TILE_ID,
                state="GREEN",
                dag_edges={"collection_refs": ch_refs},
                action_target={"primary_url": f"https://play.foundups.com/#{ch_tile_id}"},
                search_keywords=["clips", "cutaway", "b-roll", ck],
                metadata={"channel_key": ck, "clip_count": len(items), "playlist_name": "clips"},
            )

            for rec in items:
                vid = rec["video_id"]
                idoc = (index_by_channel.get(ck) or {}).get(vid)
                facets = dict(rec.get("facets") or {}) if isinstance(rec.get("facets"), Mapping) else extract_fractal_mall_video_facets(
                    video_id=vid,
                    channel_key=ck,
                    channel_id=str(rec.get("channel_id") or ""),
                    title=str(rec.get("title") or vid),
                    description=str(rec.get("description") or ""),
                    content_type="upload",
                    duration_sec=rec.get("duration_sec"),
                    playlists=rec.get("playlists") or ("clips",),
                    visibility="unlisted",
                    index_doc=idoc,
                    catalog_path=cat_path,
                )
                clip_tid = f"tile:clip:{ck}.{vid}"
                a_rel_targets = [
                    t for t in ((facets.get("foundup_mappings") or {}).get("a_rel_tile_targets") or ())
                    if t in tiles
                ]
                reusable_edges = [
                    t for t in [VIDEO_ORCHESTRATOR_TILE_ID, *a_rel_targets]
                    if t in tiles
                ]
                dur_val = facets.get("duration_sec")
                dur_label = f" [{int(round(dur_val))}s]" if isinstance(dur_val, (int, float)) else ""
                disp = (str(rec.get("title") or facets.get("title") or vid).strip() or vid)[:88] + dur_label
                tiles[clip_tid] = make_tile(
                    tile_id=clip_tid,
                    display_name=disp,
                    tile_kind="wikitube_stream",
                    visibility_scope="principal_only",
                    owner_namespace="foundups_core",
                    parent_tile_id=ch_tile_id,
                    state="GREEN",
                    dag_edges={
                        "reusable_candidates": list(dict.fromkeys(reusable_edges)),
                        "collection_refs": list(dict.fromkeys(a_rel_targets)),
                        "reads_from": [VIDEO_INDEXER_TILE_ID] if VIDEO_INDEXER_TILE_ID in tiles else [],
                    },
                    action_target={
                        "primary_url": f"https://www.youtube.com/watch?v={vid}",
                    },
                    search_keywords=_sanitize_public_keywords(list(facets.get("search_keywords") or [])),
                    author_aliases=["012", "0102"],
                    metadata={
                        "video_id": vid,
                        "channel_key": ck,
                        "duration_seconds": facets.get("duration_sec"),
                        "asset_role": "cutaway_clip",
                        "playlist_assigned": "clips",
                        "visibility": "unlisted",
                        "visual_cues": facets.get("visual_cues"),
                        "reuse_affordances": facets.get("reuse_affordances"),
                        "decomposed_intervals": facets.get("decomposed_intervals"),
                        "embed_url": f"https://www.youtube.com/embed/{vid}",
                    },
                )

    # 3. Enrich public mall-video-catalog lanes & project indexed public video tiles
    cutaway_id_set: Set[str] = set(cutaway_records.keys())
    for lane in mvc if isinstance(mvc, list) else ():
        if not isinstance(lane, Mapping):
            continue
        fid = str(lane.get("foundup_id") or "").strip()
        if not fid:
            continue
        lane_tid = f"tile:stream:lane.{fid}"
        if lane_tid not in tiles:
            continue
        ch_lookup = "foundups" if fid == "foundups_main" else fid
        ch_idx_map = index_by_channel.get(ch_lookup) or {}
        if not ch_idx_map:
            continue

        lane_keywords = list(tiles[lane_tid].get("search_keywords") or [])
        projected_count = 0
        for v in (lane.get("videos") or ()):
            if projected_count >= max(0, int(max_public_videos_per_lane)):
                break
            if not isinstance(v, Mapping):
                continue
            vid = str(v.get("video_id") or "").strip()
            if not _VID_RE.fullmatch(vid) or vid in cutaway_id_set or vid not in ch_idx_map:
                continue
            idoc = ch_idx_map[vid]
            facets = extract_fractal_mall_video_facets(
                video_id=vid,
                channel_key=ch_lookup,
                channel_id=str(lane.get("source_id") or ""),
                title=str(v.get("title") or idoc.get("title") or vid),
                content_type="short" if "/shorts/" in str(v.get("source_url") or "") else "upload",
                duration_sec=v.get("duration_seconds"),
                visibility="public",
                index_doc=idoc,
                catalog_path=cat_path,
            )
            if facets["asset_role"] == "cutaway_clip":
                continue
            for t_kw in facets.get("topics") or ():
                if t_kw and not scan_wsp71_leaks(t_kw) and t_kw.casefold() not in {k.casefold() for k in lane_keywords}:
                    lane_keywords.append(t_kw)

            v_tid = f"tile:video:{fid}.{vid}"
            if v_tid in tiles:
                continue
            cross_targets = [
                t for t in ((facets.get("foundup_mappings") or {}).get("a_rel_tile_targets") or ())
                if t in tiles and t != lane_tid and tiles[t].get("visibility_scope") == "public"
            ]
            tiles[v_tid] = make_tile(
                tile_id=v_tid,
                display_name=str(v.get("title") or facets.get("title") or vid)[:96],
                tile_kind="wikitube_stream",
                visibility_scope="public",
                owner_namespace="foundups_core",
                parent_tile_id=lane_tid,
                state="GREEN",
                dag_edges={
                    "collection_refs": [lane_tid],
                    "cross_links": list(dict.fromkeys(cross_targets)),
                },
                action_target={"primary_url": str(v.get("source_url") or f"https://www.youtube.com/watch?v={vid}")},
                search_keywords=_sanitize_public_keywords(list(facets.get("search_keywords") or [])),
                author_aliases=["012", "UnDaoDu"],
                metadata={
                    "video_id": vid,
                    "foundup_id": fid,
                    "duration_seconds": v.get("duration_seconds") or facets.get("duration_sec"),
                    "asset_role": facets["asset_role"],
                    "topics": facets.get("topics") or [],
                    "visual_cues": facets.get("visual_cues"),
                    "decomposed_intervals": facets.get("decomposed_intervals"),
                    "embed_url": str(v.get("embed_url") or f"https://www.youtube.com/embed/{vid}"),
                },
            )
            projected_count += 1

        tiles[lane_tid]["search_keywords"] = _sanitize_public_keywords(lane_keywords)

    _rebuild_graph_indices_and_etags(graph)
    leaks = scan_wsp71_leaks(graph)
    if leaks:
        raise ValueError(f"WSP 71 leak detected in projected video graph: {leaks[:5]}")
    errors = validate_tile_graph(graph)
    if errors:
        raise ValueError(f"Projected video fractal tile graph failed validation: {errors[:5]}")
    return graph
