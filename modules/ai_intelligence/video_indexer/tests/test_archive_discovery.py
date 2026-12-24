"""Public view evidence is channel scoped and grants no publication authority."""
import copy
import pytest

from modules.ai_intelligence.video_indexer.src.archive_discovery import archive_review, record_public_views

CHANNEL = 'UC' + 'a' * 22
VIDEO = 'x' * 11
SECOND = 'y' * 11
T0, T1 = '2026-12-01T10:00:00+09:00', '2026-12-01T02:00:00Z'


def item(v=VIDEO, count='100', channel=CHANNEL):
    return dict(id=v, snippet=dict(channelId=channel, publishedAt='2020-02-01T01:01:01Z',
                                   liveBroadcastContent='none'),
                statistics=dict(viewCount=count), status=dict(privacyStatus='public', uploadStatus='processed'))


def save(db, items, stamp=T0):
    return record_public_views(db_path=db, channel_id=CHANNEL, requested_ids=[VIDEO, SECOND],
                               items=items, observed_at=stamp)


def read(db, channel=CHANNEL, limit=2):
    return archive_review(db_path=db, channel_id=channel, published_before=T0, limit=limit)


def test_rank_measured_views_and_reopen_after_retry(tmp_path):
    db = tmp_path/'catalog.db'
    assert read(db) == [] and not db.exists()
    batch = [item(), item(SECOND, '0')]
    assert save(db, batch) == save(db, copy.deepcopy(batch)) == 2
    assert [r['evidence'] for r in read(db)] == ['baseline_only'] * 2
    assert read(db, 'UC'+'b'*22) == []
    save(db, [item(count='110'), item(SECOND, '42')], T1)
    first, second = read(db)
    assert first['video_id'] == VIDEO and first['views_per_hour'] == 10
    assert second['view_delta'] == 42 and read(db, limit=1) == [first]
    assert not any('title' in r or 'action' in r for r in read(db))


@pytest.mark.parametrize('change', ['missing','hidden','upcoming','live','processing','invalid','absent','future'])
def test_no_stale_public_recommendation(tmp_path, change):
    db = tmp_path/'catalog.db'
    save(db, [item()])
    x = item()
    if change == 'hidden': x['status']['privacyStatus'] = 'private'
    if change in ('upcoming','live'): x['snippet']['liveBroadcastContent'] = change
    if change == 'processing': x['status']['uploadStatus'] = 'uploaded'
    if change == 'invalid': x['statistics']['viewCount'] = '-5'
    if change == 'absent': x.pop('statistics')
    if change == 'future': x['snippet']['publishedAt'] = '2027-01-01T00:00:00Z'
    assert save(db, [] if change == 'missing' else [x], T1) == 0
    assert read(db) == []


def test_failed_batches_preserve_history(tmp_path):
    db = tmp_path/'catalog.db'
    save(db, [item()])
    for batch in ([item(), item()], [item('m'*11)], [item(channel='UC'+'b'*22)]):
        with pytest.raises(ValueError, match='identity'):
            save(db, batch, T1)
    with pytest.raises(ValueError, match='conflicting'):
        save(db, [item(count='301')])
    assert read(db)[0]['view_count'] == 100
    with pytest.raises(ValueError, match='timezone'):
        save(db, [item()], '2026-12-04')
    save(db, [item(count='99')], T1)
    assert read(db)[0]['evidence'] == 'counter_decreased'
    assert read(db)[0]['views_per_hour'] is None



def test_rank_only_current_eligible_items_keep_order_and_skip_unsettled():
    from modules.ai_intelligence.video_indexer.src.archive_discovery import prioritize_visible_work
    assert prioritize_visible_work(["old", "pending", "newer", "famous", "saved", "old"],
           occupied=["outside", "saved", "pending", "saved"], unresolved=["pending"],
           reviewed=["pending", "foreign", "famous", "saved"]) == ["saved", "famous", "old", "newer"]


def test_captured_answer_is_bound_to_channel_and_preserves_copy_and_links(tmp_path, monkeypatch):
    import json
    from modules.platform_integration.youtube_shorts_scheduler.src.index_weave import build_index_metadata_context
    from modules.ai_intelligence.video_indexer.src.ask_answer import response_digest
    raw = json.dumps({"source_video_id": VIDEO, "topics": ["ball"], "content_category": "sport",
                      "viewer_description": "One great #save", "suggested_title": "The big save",
                      "segments": [{"time": "0:00", "summary": "Keeper saves a penalty."}]})
    origin = dict(capture="settled_studio_edit_answer", provider="youtube_studio_ask", identity_verified=True,
                  requested_video_id=VIDEO, response_video_id=VIDEO, response_sha256=response_digest(raw))
    data = dict(video_id=VIDEO, channel="fixture", transcript_source="gemini_summary", indexed_at=T0,
                metadata=dict(provenance=origin, retrieval_eligible=True), gemini_summary=dict(ask_response=raw))
    path = tmp_path / "fixture" / (VIDEO + ".json")
    path.parent.mkdir()
    def build(body, enabled=True):
        path.write_text(json.dumps(data), "utf8")
        return build_index_metadata_context(channel_key="fixture", video_id=VIDEO, base_dir=tmp_path,
            original_title="My title", base_description=body, enhance_description=enabled)
    body = "My original\nhttps://example.test/path"
    first = build(body)
    assert first.new_title == "My title" and first.new_description.startswith(body + "\n\n")
    assert build(first.new_description).new_description == first.new_description
    assert build(body, False).new_description == body
    escaped = raw.replace("_", r"\_").replace("#", r"\#")
    restored = build(escaped).new_description
    assert restored.startswith("One great #save\n\n") and restored.count("source_video_id") == 1
    assert build(escaped.replace("Keeper", "Other")) is None
    assert build(first.new_description + "\n[/Ask Studio video index]") is None
    assert build("a" * 4999) is None
    from modules.ai_intelligence.video_indexer.skillz.transcript_ask.executor import assess_editor
    from modules.infrastructure.shared_utilities import youtube_channel_registry as registry
    monkeypatch.setenv("YT_STUDIO_COPY_REVIEW", "1")
    monkeypatch.setenv("VIDEO_INDEXER_ARTIFACT_PATH", str(tmp_path))
    monkeypatch.setattr(registry, "get_channel_by_key", lambda key: {"id": CHANNEL})
    assert assess_editor(CHANNEL, VIDEO, "My title", body) is None
    assert assess_editor(CHANNEL, "h"*11, "My title", body) == "reused_pair"
    revised = build(body)
    assert revised.new_title == "The big save" and revised.new_description.startswith("One great #save")
    assert "https://example.test/path" in revised.new_description
    assert build(body + " newer authored text").new_title == "My title"
    data["channel"] = "other"
    assert build(body) is None
    data["channel"] = "fixture"
    origin["response_sha256"] = "0" * 64
    assert build(body) is None


def test_visible_catalog_scope_precedes_popularity_limit(tmp_path):
    db = tmp_path / "catalog.db"
    save(db, [item(), item(SECOND, "2")])
    subset = archive_review(db_path=db, channel_id=CHANNEL, published_before=T0, limit=1, video_ids=[SECOND])
    assert [row["video_id"] for row in subset] == [SECOND]


def test_visual_only_cross_channel_review_has_no_reach_or_release_authority(tmp_path):
    from modules.ai_intelligence.video_indexer.src.clip_generator import ClipGenerator
    from modules.ai_intelligence.video_indexer.src.archive_discovery import (
        CLIP_DIMENSIONS, index_clip_candidates, review_indexed_clip, find_clip_reviews)
    target = "UC" + "b" * 22
    db = tmp_path / "metadata.sqlite3"
    media = tmp_path / (VIDEO + ".mp4")
    media.write_bytes(b"fixture")
    generator = ClipGenerator()
    moment = dict(start_time=1.25, end_time=2.3, visual_observation="An insect lands on a branch")
    clip = generator.indexed_excerpt(VIDEO, [moment], 1, 4)
    assert clip.moments[0]["modality"] == "visual"
    opts = dict(db_path=db, source_path=media, duration=4, source_item=item(count="0"),
                destination=target, scores=dict.fromkeys(CLIP_DIMENSIONS, 4),
                topics=["Wildlife", "Insect"], rationale="Visible subject", clarity="Clear silhouette",
                confidence="medium", reviewer="fixture")
    with pytest.raises(ValueError, match="unknown_clip"):
        review_indexed_clip(CHANNEL, clip, **opts)
    index_clip_candidates(CHANNEL, VIDEO, [clip], db_path=db)
    assert find_clip_reviews(db_path=db, channel_id=CHANNEL) == []
    for change in (dict(source_item=item(SECOND)), dict(source_item=item(channel=target)),
                   dict(duration=3), dict(scores=dict.fromkeys(CLIP_DIMENSIONS, True)), dict(reviewer="")):
        with pytest.raises(ValueError):
            review_indexed_clip(CHANNEL, clip, **(opts | change))
    reviewed = review_indexed_clip(CHANNEL, clip, **opts)
    assert reviewed["total"] == 16 and reviewed["priority"] == "P0"
    assert reviewed["rights_status"] == "unverified" and "view_count" not in reviewed
    index_clip_candidates(CHANNEL, VIDEO, [clip], db_path=db)
    assert review_indexed_clip(CHANNEL, clip, **(opts | {"source_item": item(count="999999")})) == reviewed
    def find(**kwargs):
        return find_clip_reviews(db_path=db, **({"channel_id": CHANNEL, "destination": target} | kwargs))
    assert find(topic="INSECT", published_before=T0)[0]["start_ms"] == 1000
    assert not any([find(topic="other"), find(channel_id=target), find(destination=CHANNEL),
                    find(video_ids=[SECOND]), find(published_before="2019-01-01T00:00:00Z")])
    media.write_bytes(b"new revision")
    with pytest.raises(ValueError, match="conflicting_clip_review"):
        review_indexed_clip(CHANNEL, clip, **opts)
    clip.moments[0]["content"] = "Different footage"
    with pytest.raises(ValueError, match="conflicting_clip_evidence"):
        index_clip_candidates(CHANNEL, VIDEO, [clip], db_path=db)


def test_untimed_generic_visual_and_overlapping_evidence_stay_unrated():
    from modules.ai_intelligence.video_indexer.src.clip_generator import ClipGenerator
    generator = ClipGenerator()
    moment = dict(start_time=1, end_time=2, audio_content="A complete idea")
    for invalid in ([], [dict(moment, audio_content="", visual_description="Scene at 1")],
                    [moment, moment], [dict(moment, end_time=9)]):
        with pytest.raises(ValueError, match="missing_timed_evidence"):
            generator.indexed_excerpt(VIDEO, invalid, 0, 5)
    with pytest.raises(ValueError, match="invalid_excerpt"):
        generator.indexed_excerpt(VIDEO, [moment], 0, float("nan"))
    assert generator.indexed_excerpt(VIDEO, [moment], 0, 5).moments[0]["modality"] == "speech"


@pytest.mark.parametrize("dry,stop", [(True, False), (False, True), (False, False)])
def test_clips_layer_respects_run_and_stop(tmp_path, dry, stop):
    from types import SimpleNamespace
    from modules.ai_intelligence.video_indexer.src.clip_generator import ClipGenerator
    from modules.ai_intelligence.video_indexer.src.video_indexer import VideoIndexer
    generator = ClipGenerator()
    fake = SimpleNamespace(config=SimpleNamespace(dry_run=dry, stop_active=stop),
                           channel_config={"channel_id": CHANNEL}, artifact_path=tmp_path,
                           _get_clip_generator=lambda: generator)
    moment = dict(start_time=0, end_time=34, duration=34, engagement_score=1, audio_content="Clear evidence")
    result = VideoIndexer._process_clips(fake, VIDEO, dict(moments=[moment]))
    assert result["total_candidates"] >= 1
    assert (tmp_path / "metadata.sqlite3").exists() == (not dry and not stop)


def test_visual_downloader_reads_environment_and_reuses_media(tmp_path, monkeypatch):
    from pathlib import Path
    from types import SimpleNamespace
    from modules.ai_intelligence.video_indexer.src.visual_analyzer import VisualAnalyzer
    monkeypatch.delenv("YT_DLP_COOKIES_BROWSER", raising=False)
    class Downloader:
        def __init__(self, options):
            self.path = Path(options["outtmpl"])
            assert "cookiesfrombrowser" not in options
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def download(self, urls):
            assert len(urls) == 1 and urls[0].endswith(VIDEO)
            self.path.write_bytes(b"test")
    fake = SimpleNamespace(cache_dir=tmp_path, _get_yt_dlp=lambda: SimpleNamespace(YoutubeDL=Downloader))
    path = VisualAnalyzer.download_video(fake, VIDEO)
    assert path == str(tmp_path / (VIDEO + ".mp4"))
    assert VisualAnalyzer.download_video(fake, VIDEO) == path


def test_reused_pair_includes_first_sibling_and_survives_restart(tmp_path):
    from modules.ai_intelligence.video_indexer.src.copy_review import observe_copy, current_review, pending_reviews
    db = tmp_path / "metadata.sqlite3"
    def observe(v, title="Episode", body="Old body", channel=CHANNEL, **kwargs):
        return observe_copy(channel, v, title, body, db_path=db, **kwargs)
    assert not observe(VIDEO) and not observe(VIDEO)
    assert not observe(SECOND, channel="UC"+"z"*22)
    assert not observe(SECOND, body="Other body")
    assert observe(SECOND, "  episode ", "old  BODY") == "reused_pair"
    assert set(pending_reviews(CHANNEL, db_path=db)) == {VIDEO, SECOND}
    assert current_review(CHANNEL, VIDEO, "Episode", "Old body", db_path=db) == "reused_pair"
    assert not current_review(CHANNEL, VIDEO, "Manual change", "Old body", db_path=db)
    assert not observe(VIDEO, title="Different title", body="Different body")
    assert pending_reviews(CHANNEL, db_path=db) == [SECOND]
    assert observe(VIDEO, "  Other  ", "other") == "same_fields"
    assert observe(VIDEO, notice="no_ad_earnings") == "no_ad_earnings"
    assert b"Old body" not in db.read_bytes()


def test_replacement_requires_bound_distinct_copy_and_preserves_links(tmp_path):
    import json
    from modules.ai_intelligence.video_indexer.src.copy_review import replacement_copy
    answer = dict(source_video_id=VIDEO, content_category="nature", topics=["tree"],
                  suggested_title="An insect climbs a branch", viewer_description="Watch it move into the leaves.",
                  segments=[dict(time="0:00", summary="An insect climbs a branch.")])
    def revise(**changes):
        return replacement_copy("Old title", "Old description https://example.org/a", json.dumps(answer | changes), VIDEO)
    title, body = revise()
    assert title == answer["suggested_title"] and body.startswith(answer["viewer_description"])
    assert body.count("https://example.org/a") == 1 and body.count("[Ask Studio video index ") == 1
    for change in [dict(source_video_id=SECOND), dict(suggested_title="OLD TITLE"),
                   dict(viewer_description="Visit https://bad.test"), dict(suggested_title="a"*101),
                   dict(suggested_title="a" + chr(10) + "b"), dict(viewer_description="")]:
        with pytest.raises(ValueError):
            revise(**change)


def test_queue_failure_cannot_finish_catalog(tmp_path, monkeypatch):
    import asyncio
    import sqlite3
    from modules.ai_intelligence.video_indexer.src import archive_discovery
    from modules.ai_intelligence.video_indexer.tests.test_shorts_indexing_pass import _make_indexer
    from modules.communication.livechat.src.studio_stall import index_failure

    indexer, _ = _make_indexer(monkeypatch, tmp_path)
    rows = []
    def unavailable(candidates, channel, root):
        rows.extend(candidates)
        raise sqlite3.OperationalError("private database path")
    monkeypatch.setattr(archive_discovery, "rank_catalog_work", unavailable)
    result = asyncio.run(indexer.index_channel_videos(CHANNEL, content_type="short"))
    assert rows == ["short001", "short002"]
    assert result["error"] == "catalog_unavailable" and not result["complete_for_visible_catalog"]
    assert index_failure({"channels": {CHANNEL: result}}) == ("index_pass_failed", CHANNEL)
    assert "private database" not in str(result)
