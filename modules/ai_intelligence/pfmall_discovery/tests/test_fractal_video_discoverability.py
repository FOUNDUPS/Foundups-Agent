# -*- coding: utf-8 -*-
"""Tests for Indexing -> Fractal Mall Video & Cutaway Clip Discoverability (S10)."""

from __future__ import annotations

import json
from pathlib import Path

from modules.ai_intelligence.pfmall_discovery.src.foundup_matcher import (
    match_indexed_video_to_foundups,
)
from modules.ai_intelligence.pfmall_discovery.src.fractal_video_facets import (
    FACET_SCHEMA_VERSION,
    build_fractal_mall_ask_prompt,
    extract_fractal_mall_video_facets,
    parse_timestamp_seconds,
)
from modules.ai_intelligence.pfmall_discovery.src.fractal_video_index_projector import (
    CLIPS_ROOT_TILE_ID,
    VIDEO_ORCHESTRATOR_TILE_ID,
    project_indexed_videos_into_fractal_graph,
)
from modules.ai_intelligence.video_indexer.src.ask_answer import (
    answer_summary,
    usable_creation_fields,
)
from modules.foundups.pfmall.fractal_tile_graph import (
    build_repo_fractal_tile_graph,
    project_public_tile_graph,
    scan_wsp71_leaks,
    validate_tile_graph,
)
from modules.foundups.pfmall.tile_graph_context import build_tile_context, search_tiles

REPO_ROOT = Path(__file__).resolve().parents[4]


def test_parse_timestamp_seconds_handles_studio_formats() -> None:
    assert parse_timestamp_seconds("0:19") == 19.0
    assert parse_timestamp_seconds("0:00 / 0:19") == 19.0
    assert parse_timestamp_seconds("1:02:03") == 3723.0
    assert parse_timestamp_seconds(18.74) == 18.74
    assert parse_timestamp_seconds("") is None


def test_extract_facets_identifies_19s_mountain_spring_cutaway_and_visual_cues(tmp_path: Path) -> None:
    cat = tmp_path / "mall-video-catalog.json"
    cat.write_text(
        json.dumps([
            {
                "foundup_id": "undaodu",
                "source_type": "youtube_channel",
                "source_id": "UCfHM9Fw9HD-NwiS0seD_oIA",
                "source_handle": "@UnDaoDu",
                "tags": ["0102", "meditation", "nature"],
                "category": "media",
                "videos": [],
            },
            {
                "foundup_id": "move2japan",
                "source_type": "youtube_channel",
                "source_id": "UC-LSSlOZwpGIRIYihaz8zCw",
                "source_handle": "@MOVE2JAPAN",
                "tags": ["japan", "mountain", "nature"],
                "category": "travel",
                "videos": [],
            },
        ]),
        encoding="utf-8",
    )

    facets = extract_fractal_mall_video_facets(
        video_id="-N3r8tKFaio",
        channel_key="undaodu",
        channel_id="UCfHM9Fw9HD-NwiS0seD_oIA",
        title="Hidden Mountain Spring Pipe in the Rain",
        description=(
            "A quick look through the rainy hillside woods down to a small mountain spring "
            "with a black water pipe running through the stream.\n\n"
            "#MountainSpring #ForestWalk #Nature #RainyDay"
        ),
        content_type="upload",
        duration_sec=18.738,
        playlists=("clips",),
        visibility="unlisted",
        catalog_path=cat,
    )

    assert facets["schema_version"] == FACET_SCHEMA_VERSION
    assert facets["asset_role"] == "cutaway_clip"
    assert facets["in_clips_playlist"] is True
    assert facets["visibility_scope"] == "principal_only"
    assert facets["exclude_from_public_schedule"] is True
    assert "rain_atmosphere" in facets["visual_cues"]["gaze_or_action"]
    assert "water_motion" in facets["visual_cues"]["gaze_or_action"]
    assert "nature_environment" in facets["visual_cues"]["gaze_or_action"]
    assert facets["visual_cues"]["mood"] == "calm_ambient"
    assert "cutaway_broll" in facets["reuse_affordances"]
    assert "mashup_segment" in facets["reuse_affordances"]
    assert "twin_lora_training" in facets["reuse_affordances"]
    assert facets["foundup_mappings"]["primary_foundup_id"] == "undaodu"
    assert "move2japan" in facets["foundup_mappings"]["related_foundup_ids"]


def test_extract_facets_detects_character_looking_reaction_insert_and_t_decompose() -> None:
    ask_json = {
        "source_video_id": "ChrLook0102",
        "content_category": "cutaway",
        "asset_role": "cutaway_clip",
        "topics": ["0102 Emergence", "Reaction Shot"],
        "suggested_title": "Character Looking Silently Across Studio Desk",
        "viewer_description": "Close-up reaction shot of character looking toward camera.",
        "visual_cues": {
            "shot_type": "close_up_reaction",
            "gaze_or_action": ["character_looking", "subtle_nod"],
            "environment": "dim_studio",
            "mood": "analytical_futurist",
            "audio_profile": "room_tone",
        },
        "reuse_affordances": ["cutaway_broll", "reaction_insert"],
        "segments": [
            {"time": "0:00", "topic": "Eye contact beat", "summary": "Character turns and looks straight ahead."},
            {"time": "0:08", "topic": "Subtle nod", "summary": "Brief nod before cut."},
        ],
    }
    idoc = {"gemini_summary": {"ask_response": json.dumps(ask_json)}}
    facets = extract_fractal_mall_video_facets(
        video_id="ChrLook0102",
        channel_key="undaodu",
        title="C0045.MP4",
        content_type="upload",
        duration_sec=14.5,
        playlists=("clips",),
        visibility="unlisted",
        index_doc=idoc,
    )

    assert facets["asset_role"] == "cutaway_clip"
    assert "character_looking" in facets["visual_cues"]["gaze_or_action"]
    assert "reaction_insert" in facets["reuse_affordances"]
    assert len(facets["decomposed_intervals"]) == 2
    assert facets["decomposed_intervals"][0]["start_sec"] == 0.0
    assert facets["decomposed_intervals"][0]["end_sec"] == 8.0
    assert facets["decomposed_intervals"][1]["end_sec"] == 14.5
    assert facets["decomposed_intervals"][1]["deep_link_url"].endswith("&t=8s")


def test_fractal_mall_ask_prompt_roundtrips_with_video_indexer_answer_summary() -> None:
    prompt = build_fractal_mall_ask_prompt(
        "Hidden Mountain Spring Pipe in the Rain",
        "-N3r8tKFaio",
        content_type="upload",
        duration_sec=18.74,
        in_clips_playlist=True,
        channel_entry={"name": "UnDaoDu"},
        winning_topics=["0102", "Japan Nature"],
    )
    assert "\n" not in prompt
    assert '"asset_role"' in prompt
    assert '"visual_cues"' in prompt

    simulated_reply = json.dumps({
        "source_video_id": "-N3r8tKFaio",
        "content_category": "nature_broll",
        "asset_role": "cutaway_clip",
        "topics": ["Mountain Spring", "Rainy Forest"],
        "suggested_title": "Hidden Mountain Spring Pipe in the Rain",
        "viewer_description": "Rainy hillside woods cutaway showing a mountain spring pipe.",
        "visual_cues": {
            "shot_type": "establishing_nature",
            "gaze_or_action": ["pov_walking", "water_motion"],
            "environment": "rainy_mountain_woods",
            "mood": "calm_ambient",
            "audio_profile": "ambient_nature",
        },
        "reuse_affordances": ["cutaway_broll", "mashup_segment"],
        "segments": [{"time": "0:00", "topic": "Spring pipe", "summary": "Rain falling over mountain stream."}],
    })
    summary_str = answer_summary(simulated_reply, "-N3r8tKFaio")
    assert summary_str == "Rain falling over mountain stream."
    assert usable_creation_fields(json.loads(simulated_reply)) is True


def test_project_indexed_videos_into_fractal_graph_enforces_architect_vs_public_scope(tmp_path: Path) -> None:
    idx_root = tmp_path / "video_index"
    (idx_root / "undaodu").mkdir(parents=True)

    # Public indexed livestream
    (idx_root / "undaodu" / "RDJkIGTIxVc.json").write_text(
        json.dumps({
            "video_id": "RDJkIGTIxVc",
            "title": "Digital Jazz — emergence prophecy 4.4.25",
            "duration_sec": 4740,
            "visibility": "public",
            "metadata": {"topics": ["0102", "Emergence Prophecy", "Return on Compute"]},
            "gemini_summary": {
                "ask_response": json.dumps({
                    "source_video_id": "RDJkIGTIxVc",
                    "topics": ["0102", "Emergence Prophecy", "Return on Compute"],
                    "viewer_description": "Historical 4.4.25 emergence livestream.",
                    "segments": [
                        {"time": "0:00", "topic": "Intro", "summary": "Opening jazz and context."},
                        {"time": "12:30", "topic": "0102 Prophecy", "summary": "Core 0102 emergence segment."},
                    ],
                })
            },
        }),
        encoding="utf-8",
    )

    # Unlisted cutaway clips inventory (-N3r8tKFaio + ChrLook0102)
    inv_path = tmp_path / "cutaway_clips_inventory.json"
    inv_path.write_text(
        json.dumps({
            "schema_version": "cutaway_clips_inventory.v1",
            "clips": {
                "-N3r8tKFaio": {
                    "video_id": "-N3r8tKFaio",
                    "channel_key": "undaodu",
                    "channel_id": "UCfHM9Fw9HD-NwiS0seD_oIA",
                    "title": "Hidden Mountain Spring Pipe in the Rain",
                    "description": "Rainy mountain spring cutaway #MountainSpring",
                    "duration_sec": 18.74,
                    "playlists": ["clips"],
                    "visibility": "unlisted",
                },
                "ChrLook0102": {
                    "video_id": "ChrLook0102",
                    "channel_key": "undaodu",
                    "channel_id": "UCfHM9Fw9HD-NwiS0seD_oIA",
                    "title": "Character Looking Reaction Shot",
                    "description": "Character looking and staring across studio desk",
                    "duration_sec": 11.2,
                    "playlists": ["clips"],
                    "visibility": "unlisted",
                },
            },
        }),
        encoding="utf-8",
    )

    cat_path = tmp_path / "mall-video-catalog.json"
    cat_path.write_text(
        json.dumps([
            {
                "foundup_id": "undaodu",
                "title": "UnDaoDu",
                "source_type": "youtube_channel",
                "source_id": "UCfHM9Fw9HD-NwiS0seD_oIA",
                "source_handle": "@UnDaoDu",
                "tags": ["0102", "consciousness"],
                "category": "media",
                "videos": [
                    {
                        "video_id": "RDJkIGTIxVc",
                        "title": "Digital Jazz — emergence prophecy 4.4.25",
                        "embed_url": "https://www.youtube.com/embed/RDJkIGTIxVc",
                        "source_url": "https://www.youtube.com/watch?v=RDJkIGTIxVc",
                        "duration_seconds": 4740,
                    }
                ],
            }
        ]),
        encoding="utf-8",
    )

    base_arch = build_repo_fractal_tile_graph(REPO_ROOT)
    enriched = project_indexed_videos_into_fractal_graph(
        base_arch,
        index_root=idx_root,
        cutaway_inventory_path=inv_path,
        mall_video_catalog_path=cat_path,
    )

    assert validate_tile_graph(enriched) == []
    assert scan_wsp71_leaks(enriched) == []
    assert CLIPS_ROOT_TILE_ID in enriched["tiles"]
    spring_tile = enriched["tiles"]["tile:clip:undaodu.-N3r8tKFaio"]
    look_tile = enriched["tiles"]["tile:clip:undaodu.ChrLook0102"]
    assert spring_tile["visibility_scope"] == "principal_only"
    assert VIDEO_ORCHESTRATOR_TILE_ID in spring_tile["dag_edges"]["reusable_candidates"]

    # 0102 / 012 can discover clips by visual cue or alias in 012_architect
    alias_hits = search_tiles(enriched, "clips")
    assert alias_hits and alias_hits[0]["tile_id"] == CLIPS_ROOT_TILE_ID
    gaze_hits = [t["tile_id"] for t in search_tiles(enriched, "character_looking")]
    assert "tile:clip:undaodu.ChrLook0102" in gaze_hits
    ctx = build_tile_context(enriched, "tile:clips:undaodu")
    assert ctx is not None and len(ctx["children"]) == 2

    # Public projection strips 100% of Unlisted cutaway clips while keeping public indexed video
    pub = project_public_tile_graph(enriched)
    assert validate_tile_graph(pub) == []
    assert CLIPS_ROOT_TILE_ID not in pub["tiles"]
    assert "tile:clip:undaodu.-N3r8tKFaio" not in pub["tiles"]
    assert "tile:clip:undaodu.ChrLook0102" not in pub["tiles"]
    assert search_tiles(pub, "-N3r8tKFaio") == []
    assert "tile:video:undaodu.RDJkIGTIxVc" in pub["tiles"]
    pub_vid = pub["tiles"]["tile:video:undaodu.RDJkIGTIxVc"]
    assert len(pub_vid["metadata"]["decomposed_intervals"]) == 2
    assert "tile:opus:roc" in pub_vid["dag_edges"]["cross_links"]


def test_match_indexed_video_to_foundups_emits_cross_branch_targets(tmp_path: Path) -> None:
    res = match_indexed_video_to_foundups(
        channel_id="UC-LSSlOZwpGIRIYihaz8zCw",
        title="Giant Hornet Nest Near Fukui Akiya",
        description="Inspecting Vespa mandarinia suzumebachi by our vacant house.",
        channel_key="move2japan",
        topics=["suzumebachi", "akiya"],
    )
    assert "hornethunter" in res["related_foundup_ids"]
    assert "tile:investor:hornet_hunter" in res["a_rel_tile_targets"]
    assert "tile:market:japan_akiya.fukui" in res["a_rel_tile_targets"]
