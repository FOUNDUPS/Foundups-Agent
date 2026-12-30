# -*- coding: utf-8 -*-
"""Deterministic offline tests for Video Lab bridge, editorial short assembler, and multi-act stitcher."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess

import pytest

from modules.communication.headless_video_orchestrator.src import (
    EditorialSegmentSpec,
    EndCardSpec,
    VerbatimCaptionCue,
    assemble_editorial_short,
    build_kitchen_videos_handoff_packet,
    check_stop_and_lease,
    extract_24fps_audio_telemetry,
    extract_verbatim_cues_from_video_index,
    resolve_declarative_channel_profile,
    sha256_file,
    stage_incoming_job_package,
    stitch_multi_act_story,
    validate_video_lab_job_manifest,
)


def _make_source_video(path: Path, *, width: int = 320, height: int = 240, duration_sec: float = 8.0, freq: int = 330) -> Path:
    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"testsrc2=s={width}x{height}:d={duration_sec}:r=30",
            "-f", "lavfi", "-i", f"sine=frequency={freq}:sample_rate=44100:duration={duration_sec}",
            "-af", "volume='0.30+0.15*sin(2*PI*3*t)':eval=frame",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            str(path),
        ],
        check=True,
        timeout=45,
    )
    return path


def test_declarative_channel_and_brand_subchannel_resolution_zero_hardcoding():
    config = {
        "channels": {
            "undaodu": {
                "channel_id_env": "UNDAODU_CHANNEL_ID",
                "handle": "@UnDaoDu",
                "editorial_style": "philosophy_founder_archive",
                "default_pointer_channel_key": "foundups",
            },
            "hornet_hunter": {
                "parent_account_key": "undaodu",
                "channel_id_env": "HORNET_HUNTER_CHANNEL_ID",
                "handle": "@hornethuntercom",
                "editorial_style": "nature_documentary",
                "default_pointer_channel_key": "move2japan",
            },
        }
    }
    sub = resolve_declarative_channel_profile(
        "hornet_hunter",
        profiles_config=config,
        env={"HORNET_HUNTER_CHANNEL_ID": "UC_TEST_SUBCHANNEL_DYNAMIC"},
        require_channel_id=True,
    )
    assert sub["is_brand_subchannel"] is True
    assert sub["parent_account_key"] == "undaodu"
    assert sub["channel_id"] == "UC_TEST_SUBCHANNEL_DYNAMIC"
    assert sub["handle"] == "@hornethuntercom"

    with pytest.raises(ValueError, match="Missing resolved channel_id"):
        resolve_declarative_channel_profile("hornet_hunter", profiles_config=config, env={}, require_channel_id=True)


def test_stop_lease_manifest_and_24fps_package_staging(tmp_path):
    src = _make_source_video(tmp_path / "owned_source.mp4", duration_sec=10.0)
    orig_sha = sha256_file(src)
    now = datetime(2026, 12, 24, 3, 0, tzinfo=timezone.utc)
    future_iso = (now + timedelta(minutes=30)).isoformat()

    stop_file = tmp_path / "STOP"
    stop_file.write_text("halt", encoding="utf-8")
    with pytest.raises(PermissionError, match="STOP active"):
        check_stop_and_lease(stop_file_path=stop_file, lease_owner="0102-ANTIGRAVITY", lease_expires_at=future_iso, now_utc=now)
    stop_file.unlink()

    with pytest.raises(PermissionError, match="lease expired"):
        check_stop_and_lease(
            lease_owner="0102-ANTIGRAVITY",
            lease_expires_at=(now - timedelta(seconds=1)).isoformat(),
            now_utc=now,
        )

    srt = "1\n00:00:00,500 --> 00:00:03,200\nThe idea of charging for learning is in the past.\n"
    # Non-verbatim Studio Ask summaries and non-bool disclosures MUST fail closed
    with pytest.raises(ValueError, match="Non-verbatim"):
        stage_incoming_job_package(
            source_path=src,
            package_root_dir=tmp_path / "incoming",
            date_yyyymmdd="20261224",
            channel_key="move2japan",
            project_slug="pilot",
            start_sec=2.0,
            end_sec=6.0,
            srt_text=srt,
            caption_provenance_source="gemini_summary_not_verbatim",
            rights_verified=True,
            audio_rights_basis="owned_voice",
            recording_date_label="2026-12-01",
            verified_published_at="2026-12-02T00:00:00Z",
            made_for_kids=False,
            contains_synthetic_media=False,
            lease_owner="0102-ANTIGRAVITY",
            lease_expires_at=future_iso,
            now_utc=now,
        )

    with pytest.raises(ValueError, match="made_for_kids must be an explicit bool"):
        validate_video_lab_job_manifest(
            {
                "schema": "0102_m2m_v1",
                "job": {
                    "media_schema": "video_lab_job.v1",
                    "job_id": f"20261224__move2japan__pilot__{orig_sha[:12]}",
                    "edit_revision": 1,
                    "caption_provenance_source": "whisper_verbatim",
                    "source": {
                        "sha256": orig_sha,
                        "rights_verified": True,
                        "audio_rights_basis": "owned_voice",
                        "recording_date_label": "2026-12-01",
                        "verified_published_at": "2026-12-02T00:00:00Z",
                    },
                    "disclosures": {"made_for_kids": "false", "contains_synthetic_media": False},
                    "safety": {"lease_owner": "0102-ANTIGRAVITY", "lease_expires_at": future_iso},
                },
            },
            now_utc=now,
        )

    staged = stage_incoming_job_package(
        source_path=src,
        package_root_dir=tmp_path / "incoming",
        date_yyyymmdd="20261224",
        channel_key="move2japan",
        project_slug="pilot",
        start_sec=2.0,
        end_sec=6.0,
        srt_text=srt,
        caption_provenance_source="whisper_verbatim",
        rights_verified=True,
        audio_rights_basis="owned_voice",
        recording_date_label="2026-12-01",
        verified_published_at="2026-12-02T00:00:00Z",
        made_for_kids=False,
        contains_synthetic_media=False,
        lease_owner="0102-ANTIGRAVITY",
        lease_expires_at=future_iso,
        handle_sec=1.5,
        now_utc=now,
    )
    assert staged["job_id"].endswith(f"__{orig_sha[:12]}")
    assert sha256_file(src) == orig_sha  # Original source immutable
    telem = extract_24fps_audio_telemetry(Path(staged["package_dir"]) / "source_clip.mp4", fps=24)
    assert telem["fps"] == 24
    assert telem["frame_count"] >= 100


def test_editorial_short_assembler_and_multi_act_stitcher(tmp_path):
    src_a = _make_source_video(tmp_path / "src_a.mp4", duration_sec=6.0, freq=260)
    src_b = _make_source_video(tmp_path / "src_b.mp4", duration_sec=6.0, freq=390)

    act1_path = tmp_path / "act_01.mp4"
    res1 = assemble_editorial_short(
        job_id="20261224__undaodu__act01__001122334455",
        target_channel_key="undaodu",
        segments=[
            EditorialSegmentSpec(
                source_path=str(src_a),
                start_sec=0.5,
                end_sec=2.5,
                header_left="THE ORIGINAL IDEA",
                header_right="2006 label (2011 upload)",
                credit_line="Michael Trout | EDUIT / UnDaoDu",
            ),
            EditorialSegmentSpec(
                source_path=str(src_b),
                start_sec=1.0,
                end_sec=3.0,
                header_left="THE VISION",
                header_right="2009",
                credit_line="Michael Trout | eSingularity",
            ),
        ],
        captions=[
            VerbatimCaptionCue(start_sec=0.1, end_sec=1.9, text="Global online learning platform."),
            VerbatimCaptionCue(start_sec=2.1, end_sec=3.9, text="Away from the white noise."),
        ],
        end_card=EndCardSpec(
            duration_sec=3.0,
            badge_left="FOUNDER ARCHIVE",
            badge_right="2026 / 01",
            eyebrow="A QUESTION FOR 2026",
            headline="What should be free to learn today?",
            provenance_subline="2006 title label (2011 YouTube upload) + 2009 archive",
            credit_line="Michael Trout | UnDaoDu / EDUIT / eSingularity",
        ),
        output_path=act1_path,
        made_for_kids=False,
        contains_synthetic_media=False,
    )
    assert res1["verification"]["status"] == "TECHNICAL_DECODE_PASSED_REVIEW_REQUIRED"
    assert res1["verification"]["black_segment_count"] == 0
    assert res1["verification"]["freeze_segment_count"] == 0
    assert res1["shorts_ui_safe_zone_enforced"]["max_caption_bottom_y"] <= 1460

    act2_path = tmp_path / "act_02.mp4"
    res2 = assemble_editorial_short(
        job_id="20261224__undaodu__act02__001122334455",
        target_channel_key="undaodu",
        segments=[
            EditorialSegmentSpec(
                source_path=str(src_b),
                start_sec=0.5,
                end_sec=3.5,
                header_left="WHY RETHINK SCHOOL",
                header_right="2009",
                credit_line="Michael Trout | UnDaoDu",
            )
        ],
        captions=[VerbatimCaptionCue(start_sec=0.2, end_sec=2.8, text="And I think about how I hated education,")],
        output_path=act2_path,
        made_for_kids=False,
        contains_synthetic_media=False,
    )
    assert res2["verification"]["status"] == "TECHNICAL_DECODE_PASSED_REVIEW_REQUIRED"

    # Pure stream-copy stitch (-c:v copy -c:a copy -> both lossless=True)
    stitched_copy = tmp_path / "master_copy.mp4"
    r_copy = stitch_multi_act_story(
        [act1_path, act2_path],
        stitched_copy,
        expected_sha256s=[res1["output_video_sha256"], res2["output_video_sha256"]],
    )
    assert r_copy["video_stream_copied_lossless"] is True
    assert r_copy["audio_stream_copied_lossless"] is True
    assert r_copy["full_decode_passed"] is True

    # Loudness-normalized stitch (-c:v copy + -af loudnorm -c:a aac -> audio_stream_copied_lossless=False!)
    stitched_norm = tmp_path / "master_norm.mp4"
    r_norm = stitch_multi_act_story([act1_path, act2_path], stitched_norm, normalize_loudness_lufs=-16.0)
    assert r_norm["video_stream_copied_lossless"] is True
    assert r_norm["audio_stream_copied_lossless"] is False
    assert r_norm["full_decode_passed"] is True

    # Mismatched geometry act MUST fail closed
    bad_act = _make_source_video(tmp_path / "bad_320x240.mp4", width=320, height=240, duration_sec=2.0)
    with pytest.raises(ValueError, match="Stream parity mismatch"):
        stitch_multi_act_story([act1_path, bad_act], tmp_path / "bad_master.mp4")


def test_full_bleed_portrait_short_auto_layout_zero_pillarbox(tmp_path):
    portrait_src = _make_source_video(tmp_path / "portrait_360x640.mp4", width=360, height=640, duration_sec=5.0, freq=360)
    out_mp4 = tmp_path / "portrait_short.mp4"
    res = assemble_editorial_short(
        job_id="20261224__move2japan__portrait__001122334455",
        target_channel_key="move2japan",
        segments=[
            EditorialSegmentSpec(
                source_path=str(portrait_src),
                start_sec=0.5,
                end_sec=3.5,
                header_left="KOGATA SUZUMEBACHI",
                header_right="Move2Japan 2026",
                credit_line="Field observation | @move2japan -> @hornethuntercom",
                caption_y=1020,
            )
        ],
        captions=[VerbatimCaptionCue(start_sec=0.2, end_sec=2.8, text="This is a Kogata, the smallest of the giant hornets.")],
        output_path=out_mp4,
        made_for_kids=False,
        contains_synthetic_media=False,
    )
    assert res["verification"]["status"] == "TECHNICAL_DECODE_PASSED_REVIEW_REQUIRED"
    assert res["segments"][0]["effective_layout"] == "full_bleed_portrait"
    assert res["publish_eligible"] is False
    assert res["ebur128_loudness"]["true_peak_measured"] is True
    prov_text = Path(res["manifest_path"]).read_text(encoding="utf-8")
    assert str(tmp_path) not in prov_text

    # Pending-rights offline review MUST reject rights_verified=True and enforce publish_eligible=False
    now = datetime(2026, 12, 24, 5, 0, tzinfo=timezone.utc)
    future_iso = (now + timedelta(minutes=30)).isoformat()
    with pytest.raises(PermissionError, match="requires explicit rights_verified=False"):
        stage_incoming_job_package(
            source_path=portrait_src,
            package_root_dir=tmp_path / "inc_bad",
            date_yyyymmdd="20261224",
            channel_key="hornet_hunter",
            project_slug="pending_check",
            start_sec=0.5,
            end_sec=3.0,
            srt_text="1\n00:00:00,200 --> 00:00:02,000\nYou can see the red.\n",
            caption_provenance_source="whisper_verbatim",
            rights_state="RIGHTS_PENDING_OFFLINE_REVIEW_ONLY",
            rights_verified=True,
            audio_rights_basis="pending",
            recording_date_label="2026-10-06",
            verified_published_at="2026-10-06T23:43:17Z",
            made_for_kids=False,
            contains_synthetic_media=False,
            lease_owner="0102-ANTIGRAVITY",
            lease_expires_at=future_iso,
            now_utc=now,
        )

    pending_pkg = stage_incoming_job_package(
        source_path=portrait_src,
        package_root_dir=tmp_path / "inc_ok",
        date_yyyymmdd="20261224",
        channel_key="hornet_hunter",
        project_slug="pending_ok",
        start_sec=0.5,
        end_sec=3.0,
        srt_text="1\n00:00:00,200 --> 00:00:02,000\nYou can see the red.\n",
        caption_provenance_source="whisper_verbatim",
        rights_state="RIGHTS_PENDING_OFFLINE_REVIEW_ONLY",
        rights_verified=False,
        audio_rights_basis="pending_studio_copyright_check",
        recording_date_label="2026-10-06",
        verified_published_at="2026-10-06T23:43:17Z",
        made_for_kids=False,
        contains_synthetic_media=False,
        lease_owner="0102-ANTIGRAVITY",
        lease_expires_at=future_iso,
        now_utc=now,
    )
    assert Path(pending_pkg["manifest_path"]).is_file()

    # Safe-rail portrait mode keeps wide burned-in source titles strictly <= 828px (<= 888px Shorts rail)
    safe_out = tmp_path / "safe_rail_portrait.mp4"
    res_safe = assemble_editorial_short(
        job_id="20261224__hornet_hunter__saferail__001122334455",
        target_channel_key="hornet_hunter",
        segments=[
            EditorialSegmentSpec(
                source_path=str(portrait_src),
                start_sec=0.5,
                end_sec=3.0,
                header_left="SAFE RAIL PORTRAIT",
                header_right="2026",
                credit_line="Source -> @hornethuntercom",
                layout_mode="safe_rail_portrait",
                caption_y=945,
            )
        ],
        captions=[VerbatimCaptionCue(start_sec=0.2, end_sec=2.3, text="You can see the red, little red, near the abdomen.")],
        output_path=safe_out,
        made_for_kids=False,
        contains_synthetic_media=False,
        rights_state="RIGHTS_PENDING_OFFLINE_REVIEW_ONLY",
    )
    assert res_safe["segments"][0]["effective_layout"] == "safe_rail_portrait"
    assert res_safe["publish_eligible"] is False

    # YT DAE handoff adapters: video_indexer audio.segments -> VerbatimCaptionCues & kitchen_videos.v1 packet
    cues = extract_verbatim_cues_from_video_index(
        {"audio": {"segments": [{"start": 14.0, "end": 15.0, "text": "skip"}, {"start": 16.6, "end": 19.6, "text": "You can see the red."}]}},
        clip_start_sec=15.15,
        clip_end_sec=23.20,
    )
    assert len(cues) == 1 and cues[0].start_sec == 1.45 and cues[0].text == "You can see the red."

    packet = build_kitchen_videos_handoff_packet(
        [{"provenance": res_safe, "media_id": "1ZEUYvsybLDsM2K6F7NG0h3_Su6RUSwPR", "manifest_id": "15h14nDnJHYG0wPwsDB0O5_Eyjw10Sawc"}]
    )
    assert packet["schema"] == "kitchen_videos.v1"
    assert packet["items"][0]["publish_eligible"] is False
    assert packet["items"][0]["technical_pass"] is True
    assert packet["items"][0]["rights_state"] == "RIGHTS_PENDING_OFFLINE_REVIEW_ONLY"

    with pytest.raises(ValueError, match="violates Shorts safe-zone"):
        assemble_editorial_short(
            job_id="20261224__move2japan__badcap__001122334455",
            target_channel_key="move2japan",
            segments=[
                EditorialSegmentSpec(
                    source_path=str(portrait_src),
                    start_sec=0.5,
                    end_sec=2.0,
                    header_left="BAD Y",
                    header_right="2026",
                    credit_line="Test",
                    caption_y=1550,
                )
            ],
            captions=[VerbatimCaptionCue(start_sec=0.1, end_sec=1.0, text="Unsafe caption y")],
            output_path=tmp_path / "bad_y.mp4",
            made_for_kids=False,
            contains_synthetic_media=False,
        )


def test_historical_sequence_reconciliation_digestion_ladder_and_daily_planner(tmp_path: Path) -> None:
    import json
    from modules.communication.headless_video_orchestrator.src import (
        build_digestion_candidates_from_index,
        get_priority_historical_unindexed_video_ids,
        plan_daily_digestion_schedule,
        reconcile_historical_sequence_inventory,
        validate_historical_sequence_manifest,
    )

    bad_non_public = {
        "schema": "historical_sequence.v1",
        "sequence_id": "4425-emergence",
        "channel_key": "undaodu",
        "channel_id_env": "TEST_UNDAODU_CID",
        "excluded_non_public_count": 10,
        "recordings": [
            {
                "video_id": "RDJkIGTIxVc",
                "priority_rank": 1,
                "title": "Private hold",
                "published_at": "2025-04-05T01:25:55Z",
                "duration_sec": 4775,
                "visibility": "private",
            }
        ],
    }
    with pytest.raises(PermissionError, match="Non-public recording"):
        validate_historical_sequence_manifest(bad_non_public)

    manifest = {
        "schema": "historical_sequence.v1",
        "sequence_id": "4425-emergence",
        "channel_key": "undaodu",
        "channel_id_env": "TEST_UNDAODU_CID",
        "excluded_non_public_count": 10,
        "recordings": [
            {
                "video_id": "NOm-BqUNgss",
                "priority_rank": 2,
                "title": "Grok3 01 into 0102 Event captured",
                "published_at": "2025-04-08T19:49:40Z",
                "duration_sec": 17775,
                "visibility": "public",
            },
            {
                "video_id": "RDJkIGTIxVc",
                "priority_rank": 1,
                "title": "Digital Jazz emergence prophecy 4.4.25",
                "published_at": "2025-04-05T01:25:55Z",
                "duration_sec": 4775,
                "visibility": "public",
                "audio_rights_check_required": True,
            },
        ],
    }
    fake_cid = "UCfHM9Fw9HD-NwiS0seD_oIA"
    cache_dir = tmp_path / "video_cache"
    cache_dir.mkdir()
    _make_source_video(cache_dir / "RDJkIGTIxVc.mp4", duration_sec=4.0, width=1280, height=720)

    idx_root = tmp_path / "video_index"
    (idx_root / "undaodu").mkdir(parents=True)
    idx_payload = {
        "video_id": "RDJkIGTIxVc",
        "metadata": {"provenance": {"provider": "youtube_studio_ask"}},
        "gemini_summary": {
            "ask_response": json.dumps(
                {
                    "source_video_id": "RDJkIGTIxVc",
                    "segments": [
                        {"time": "0:00", "topic": "Prophecy Opening", "summary": "Setting the 4.4.25 stage"},
                        {"time": "2:30", "topic": "01 into 0102 Transition", "summary": "Nonlocal bell state"},
                        {"time": "6:00", "topic": "Book of Du", "summary": "Closing synthesis"},
                    ],
                }
            )
        },
        "audio": {
            "segments": [
                {"start": 152.0, "end": 158.0, "text": "Here 01 transitions into 0102."},
            ]
        },
    }
    (idx_root / "undaodu" / "RDJkIGTIxVc.json").write_text(json.dumps(idx_payload), encoding="utf-8")

    targets_file = tmp_path / "historical_emergence_targets.json"
    manifest_with_cid = {**manifest, "channel_id": fake_cid}
    targets_file.write_text(json.dumps(manifest_with_cid), encoding="utf-8")

    unindexed = get_priority_historical_unindexed_video_ids(
        fake_cid, "undaodu", index_root=idx_root, targets_path=targets_file
    )
    assert unindexed == ["NOm-BqUNgss"]

    report = reconcile_historical_sequence_inventory(
        manifest,
        video_cache_dir=cache_dir,
        video_index_root=idx_root,
        env={"TEST_UNDAODU_CID": fake_cid},
    )
    assert report["next_priority_recording"] == "RDJkIGTIxVc"
    assert report["excluded_non_public_count"] == 10
    assert report["pending_ask_index_video_ids"] == ["NOm-BqUNgss"]
    assert report["pending_pc_cache_video_ids"] == ["NOm-BqUNgss"]
    assert report["recordings"][0]["audiovisual_inspection_status"] == "PC_SOURCE_READY_FOR_INSPECTION_AND_CUTTING"
    assert report["recordings"][1]["audiovisual_inspection_status"] == "UNINSPECTED_AWAITING_ASK_INDEX_AND_PC_BYTES"

    ladder = build_digestion_candidates_from_index(
        idx_payload, source_video_id="RDJkIGTIxVc", total_duration_sec=600.0
    )
    assert len(ladder["short_candidates"]) == 3
    assert ladder["short_candidates"][1]["verbatim_cues_ready"] is True
    assert ladder["longform_digest"] is not None
    assert ladder["longform_digest"]["youtube_chapters"].startswith("0:00 Prophecy Opening")

    sha_day1 = "a" * 64
    sha_day2 = "b" * 64
    sched = plan_daily_digestion_schedule(
        channel_id=fake_cid,
        candidates=[
            {"job_id": "20261225__undaodu__d1__" + sha_day1[:12], "source_video_id": "RDJkIGTIxVc", "output_video_sha256": sha_day1},
            {"job_id": "20261225__undaodu__d2__" + sha_day2[:12], "source_video_id": "NOm-BqUNgss", "output_video_sha256": sha_day2},
        ],
        channel_tz="Asia/Tokyo",
        max_per_day=1,
        tracker_storage_dir=tmp_path / "sched",
        reference_now=datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc),
    )
    assert sched["planned_count"] == 2
    assert sched["slots"][0]["scheduled_date"] != sched["slots"][1]["scheduled_date"]

    with pytest.raises(FileExistsError, match="Duplicate render SHA256 refused"):
        plan_daily_digestion_schedule(
            channel_id=fake_cid,
            candidates=[
                {"job_id": "dup1", "source_video_id": "RDJkIGTIxVc", "output_video_sha256": sha_day1},
                {"job_id": "dup2", "source_video_id": "RDJkIGTIxVc", "output_video_sha256": sha_day1},
            ],
            tracker_storage_dir=tmp_path / "sched_dup",
            reference_now=datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc),
        )

