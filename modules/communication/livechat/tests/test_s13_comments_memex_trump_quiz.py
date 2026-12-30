"""Regression tests for YT-DAE-S13 (a/b/c/d) and MAGADOOM-TRUMP-QUIZ-20261226."""

import asyncio
from datetime import datetime, timedelta
import json
from pathlib import Path
import random
import threading
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from modules.ai_intelligence.video_indexer.src.ask_answer import (
    format_rough_transcript_followup,
    is_missing_transcript_prose,
)
from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import StudioAskIndexer
from modules.communication.livechat.src.command_handler import CommandHandler
from modules.communication.livechat.src.community_monitor import CommunityMonitor
from modules.communication.livechat.src.message_processor import MessageProcessor
from modules.communication.video_comments.skillz.tars_like_heart_reply.src.comment_processor import (
    CommentProcessor,
)
from modules.communication.video_comments.src.intelligent_reply_generator import (
    CommenterProfile,
    CommenterType,
    IntelligentReplyGenerator,
)
from modules.gamification.whack_a_magat.src.quiz_engine import QuizEngine
from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
    diversify_unlisted_candidates,
    evaluate_channel_wsp15_spool,
    load_archived_calendar_audit,
    load_archived_unlisted_census,
    record_archived_census_disposition,
    refresh_all_channels_memex,
    save_archived_calendar_audit,
    save_archived_unlisted_census,
)
from modules.platform_integration.youtube_shorts_scheduler.src.schedule_inventory import parse_scheduled_row
from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import ScheduleTracker


# ============================================================================
# 1. YT-DAE-S13a: WSP 15 P0 Comment Precedence & Pre-Reaction Troll Gating
# ============================================================================


def test_wsp15_elevates_comment_engagement_to_p0_above_scheduling(tmp_path):
    channel = {
        "id": "UC-LSSlOZwpGIRIYihaz8zCw",
        "key": "move2japan",
        "name": "Move2Japan",
        "timezone": "Asia/Tokyo",
        "roles": {"comments": True, "shorts": True, "indexing": True},
        "content_types": ["short", "upload"],
    }
    ev = evaluate_channel_wsp15_spool(
        channel,
        scheduler_mem_dir=tmp_path / "mem",
        index_root=tmp_path / "idx",
        schedule_cache={},
        index_audit_cache={},
        comments_gate={"comments_stop_active": False, "comment_engagement": True, "comment_reactions": True},
        pipe_target=20,
    )
    top = ev["wsp15_next_action"]
    assert top["stage"] == "comment_engagement"
    assert top["mps_score"] == 18
    assert top["priority"] == "P0"


def _make_comment_processor(monkeypatch, profile: CommenterProfile, comment_text: str):
    import modules.communication.video_comments.skillz.tars_like_heart_reply.src.comment_processor as cp_mod

    cp = object.__new__(CommentProcessor)
    cp.driver = SimpleNamespace(get_screenshot_as_png=lambda: b"", current_url="https://studio.youtube.com/")
    cp.human = None
    cp.stats = {"likes": 0, "hearts": 0, "replies": 0, "moderators_detected": 0}
    cp.selectors = {"like": "#like", "heart": "#heart", "comment_thread": "ytcp-comment-thread"}
    cp.VISION_DESCRIPTIONS = {"like_verify": "liked", "heart_verify": "hearted", "like_click": "like", "heart_click": "heart"}
    cp.use_vision = False
    cp.use_dom = True
    cp.ui_tars_bridge = None
    cp.check_moderators = False
    cp.mod_lookup = None
    cp.reply_debug_tags = False
    cp.video_title = "Move2Japan vlog"
    cp.target_channel_id = "UC-LSSlOZwpGIRIYihaz8zCw"
    cp.session_id = "s13_test"
    cp.like_ui_switch = True
    cp.heart_ui_switch = True
    cp._rng = random.Random(7)
    cp._snap_dir = Path(".")
    cp.behavior_profile = "0102"
    cp.randomness_mode = "dynamic"
    cp.delay_range = (0.0, 0.0)
    cp.delay_multiplier = 0.0
    cp.randomize_action_order = False
    cp.reply_basic_only = False
    cp.no_classification = False
    cp.no_semantic_state = True
    cp.action_debug = False
    cp.like_probability = 0.85
    cp.heart_probability = 0.90
    cp.reply_skip_probability = 0.50

    clicked = []
    cp._existing_comments_halt = lambda results=None: None
    cp.extract_comment_data = lambda idx: {
        "author_name": profile.name,
        "author_handle": f"@{profile.name}",
        "channel_id": profile.channel_id or "UCviewer123",
        "text": comment_text,
        "published_time": "2 hours ago",
        "is_mod": profile.is_moderator,
        "is_subscriber": profile.is_subscriber,
    }
    cp._get_context_flags = lambda d: {}
    cp.get_comment_count = lambda: 3
    cp._read_action_ui_state = lambda idx, kind: CommentProcessor._UIActionState(found=True, disabled=False, pressed=False)
    cp._capture_pre_action_snapshot = lambda **kw: None

    async def fake_click(idx, kind):
        clicked.append(kind)
        return True

    async def fake_verify(*args, **kwargs):
        return True

    async def fake_hb(*args, **kwargs):
        return None

    async def fake_await_reply(cdata):
        cdata["_generation_context"] = {"assessment": {"intent": "opinion"}}
        return ("Sharp Socratic reply?" if cdata.get("tier") == 0 else "Glad you enjoyed the episode!", "lm_studio")

    async def fake_inspect(cdata, rtext):
        return {"approved": True}

    async def fake_exec(idx, rtext, **kw):
        clicked.append(("reply", rtext, cdata_tier := kw.get("expected_comment", {}).get("tier")))
        return True

    async def fake_inspect_posted(*a, **kw):
        return {"status": "not_requested"}

    cp.click_element_dom = fake_click
    cp._verify_action_with_vision = fake_verify
    cp._thinking_heartbeat = fake_hb
    cp._await_reply_generation = fake_await_reply
    cp._inspect_reply = fake_inspect
    cp._inspect_posted_reply = fake_inspect_posted
    cp.reply_executor = SimpleNamespace(execute_reply=fake_exec, last_submission_status="verified", last_attempt_id=None, history_store=None)

    fake_gen = SimpleNamespace(
        classify_commenter=lambda **kw: profile,
        reply_theme_is_current=lambda theme: True,
        _add_0102_signature=lambda text, tier=1: text,
    )
    monkeypatch.setattr(cp_mod, "INTELLIGENT_REPLIES_AVAILABLE", True)
    monkeypatch.setattr(cp_mod, "get_reply_generator", lambda: fake_gen)
    return cp, clicked


def test_troll_gets_zero_like_zero_heart_and_socratic_reply_opportunity(monkeypatch):
    troll_profile = CommenterProfile(
        name="MagaTroll1776",
        channel_id="UCtroll000",
        is_troll=True,
        troll_score=0.95,
        commenter_type=CommenterType.MAGA_TROLL,
    )
    cp, clicked = _make_comment_processor(monkeypatch, troll_profile, "Trump did nothing wrong, fake news witch hunt!")
    res = asyncio.run(cp.engage_comment(1, do_like=True, do_heart=True, do_reply=True))
    assert res["like"] is False
    assert res["heart"] is False
    assert res["reply"] is True
    assert "like" not in clicked and "heart" not in clicked
    assert any(isinstance(c, tuple) and c[0] == "reply" and c[2] == 0 for c in clicked)


def test_non_troll_merit_hearts_and_community_monitor_fair_interleave(monkeypatch):
    good_profile = CommenterProfile(name=" SakuraFan ", commenter_type=CommenterType.REGULAR)
    cp_good, clicked_good = _make_comment_processor(
        monkeypatch, good_profile, "Thank you for explaining the Tokyo residency process so clearly!"
    )
    res_good = asyncio.run(cp_good.engage_comment(1, do_like=True, do_heart=True, do_reply=True))
    assert res_good["like"] is True and res_good["heart"] is True and res_good["reply"] is True

    low_profile = CommenterProfile(name="MehViewer", commenter_type=CommenterType.REGULAR)
    cp_low, _ = _make_comment_processor(monkeypatch, low_profile, "boring")
    res_low = asyncio.run(cp_low.engage_comment(1, do_like=True, do_heart=True, do_reply=True))
    assert res_low["like"] is True
    assert res_low["heart"] is False
    assert res_low["reply"] is True

    mon = CommunityMonitor("UCfoundups", all_channels=["UCmove2japan", "UCfoundups", "UCundaodu"])
    mon.set_live_priority("UCfoundups", "liveVid123")
    picks = [mon.get_next_channel() for _ in range(4)]
    assert picks[0] == "UCfoundups"
    assert picks[1] != "UCfoundups"
    assert picks[2] == "UCfoundups"


def test_semantic_generator_uses_socratic_guidance_only_for_tier0():
    gen = object.__new__(IntelligentReplyGenerator)
    gen._generation_lock = threading.RLock()
    gen._load_reply_theme_for_surface = lambda s: None
    gen._semantic_reply_history = lambda *a: (True, set())
    gen._assess_comment = lambda ctx: {"intent": "opinion", "stance": "oppose", "theme_relevant": False}
    prompts = []

    def fake_contextual(comment_text, author_name, author_channel_id=None, custom_prompt=None, tier=None, video_title=None):
        prompts.append((tier, custom_prompt))
        gen._last_llm_source = "lm_studio"
        return "What part of that claim holds up against the public record?"

    gen._generate_contextual_reply = fake_contextual
    r0 = gen.generate_reply("Witch hunt hoax!", "TrollUser", target_channel_id="UC-LSSlOZwpGIRIYihaz8zCw", semantic_context={"text": "Witch hunt hoax!", "tier": 0})
    r1 = gen.generate_reply("Where is this street?", "Aki", target_channel_id="UC-LSSlOZwpGIRIYihaz8zCw", semantic_context={"text": "Where is this street?", "tier": 1})
    assert r0 and r1
    assert prompts[0][0] == 0 and "Socratic opportunity" in prompts[0][1]
    assert prompts[1][0] == 1 and "No mockery" in prompts[1][1]


# ============================================================================
# 2. YT-DAE-S13b & S13d: Memex Audit Retention + Anti-Clustering Randomization
# ============================================================================


def test_memex_retains_calendar_and_unlisted_census_and_quarantines_skips(tmp_path, monkeypatch):
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)
    mem_dir = tmp_path / "scheduler_mem"
    cid = "UC-LSSlOZwpGIRIYihaz8zCw"

    save_archived_calendar_audit(
        "move2japan", cid, {"status": "complete", "total_scheduled": 24, "conflicts": [], "heavy_days": []},
        scheduler_mem_dir=mem_dir, now_ts=1000.0,
    )
    loaded_cal = load_archived_calendar_audit("move2japan", cid, scheduler_mem_dir=mem_dir, ttl_seconds=3600, now_ts=1600.0)
    assert loaded_cal is not None and loaded_cal["from_memex_archive"] is True and loaded_cal["total_scheduled"] == 24
    assert load_archived_calendar_audit("move2japan", cid, scheduler_mem_dir=mem_dir, ttl_seconds=300, now_ts=1600.0) is None

    videos = [
        {"video_id": "3SYx0eUJ77w", "title": "Limited monetization clip"},
        {"video_id": "eligVid0001", "title": "Shibuya night walk"},
        {"video_id": "eligVid0002", "title": "Osaka street food"},
    ]
    save_archived_unlisted_census("move2japan", cid, videos, scheduler_mem_dir=mem_dir, now_ts=1000.0)
    record_archived_census_disposition("move2japan", cid, "3SYx0eUJ77w", "quarantined", reason="no_ad_earnings", scheduler_mem_dir=mem_dir, now_ts=1010.0)
    record_archived_census_disposition("move2japan", cid, "eligVid0001", "scheduled", reason="verified_schedule", scheduler_mem_dir=mem_dir, now_ts=1020.0)

    census = load_archived_unlisted_census("move2japan", cid, scheduler_mem_dir=mem_dir, ttl_seconds=3600, now_ts=1100.0)
    assert census is not None
    assert [v["video_id"] for v in census["eligible_videos"]] == ["eligVid0002"]
    assert census["quarantined"]["3SYx0eUJ77w"]["reason"] == "no_ad_earnings"

    # Refreshing Memex must preserve archived_audits
    refreshed = refresh_all_channels_memex(scheduler_mem_dir=mem_dir, index_root=tmp_path / "idx", now_ts=1200.0)
    assert "calendar_short" in refreshed["channels"]["move2japan"]["archived_audits"]


def test_anti_clustering_candidate_interleaving_and_randomized_calendar_slots(tmp_path):
    # 6 clips from the exact same livestream + 6 clips from diverse topics
    burst = [
        {"video_id": f"liveClip00{i}", "title": f"Highlight 7:4{i}:00 - 7:4{i}:55 from Move2Japan is live!"}
        for i in range(6)
    ] + [
        {"video_id": "kyotoAutumn1", "title": "Kyoto Autumn Temple Guide"},
        {"video_id": "startupVisa2", "title": "Japan Startup Visa Requirements"},
        {"video_id": "ramenShop003", "title": "Hidden Tokyo Ramen Counter"},
        {"video_id": "shinkansen04", "title": "Shinkansen Green Car Review"},
        {"video_id": "fukuiOnsen05", "title": "Fukui Onsen Snow Trip"},
        {"video_id": "konbiniTips6", "title": "7-Eleven Japan Hacks"},
    ]
    diversified = diversify_unlisted_candidates(burst, channel_key="move2japan", rng=random.Random(42), index_root=tmp_path)
    assert len(diversified) == 12
    # Verify two clips from "Move2Japan is live!" are NOT clumped 6-in-a-row at the front
    first_six_live = sum(1 for row in diversified[:6] if row["video_id"].startswith("liveClip"))
    assert first_six_live <= 4
    adjacent_same_cluster = sum(
        1 for a, b in zip(diversified, diversified[1:]) if a.get("_cluster_key") == b.get("_cluster_key")
    )
    assert adjacent_same_cluster <= 1

    # Randomized calendar slot allocation keeps exact ScheduleTracker tracking across days & times
    cid = "UC" + "z" * 22
    zone = "America/New_York"
    tracker = ScheduleTracker(cid, tmp_path / "cal")
    inv = {
        "status": "complete", "channel_id": cid, "channel_verified": True, "filter_verified": True,
        "start_verified": True, "pagination_complete": True, "pages_read": 1,
        "rows_seen": 0, "rows_parsed": 0, "total_scheduled": 0, "issues": [], "unparsed_rows": [], "videos": [],
    }
    assert tracker.sync_from_youtube([], inventory=inv)
    tracker.bind_calendar_timezone(zone)

    start = datetime(2099, 5, 1)
    rng = random.Random(99)
    chosen_slots = []
    for i in range(6):
        slot = tracker.allocate_randomized_slot(
            ["08:00", "12:00", "20:00"], max_per_day=3, start_date=start, end_date=start + timedelta(days=10),
            channel_tz=zone, spread_days=5, rng=rng,
        )
        assert slot is not None
        vid = f"randVid000{i}"
        tracker.reserve_slot(vid, slot[0], slot[1], zone)
        chosen_slots.append(slot)

    unique_dates = {d for d, _ in chosen_slots}
    unique_times = {t for _, t in chosen_slots}
    assert len(unique_dates) >= 3, f"Expected multi-day dispersion across spread window, got {chosen_slots}"
    assert len(unique_times) >= 3, f"Expected varied jittered times, got {chosen_slots}"
    assert len(tracker.reservations) == 6


# ============================================================================
# 3. YT-DAE-S13c: Ask Studio Missing-Caption Prose Detection & Whisper Bridge
# ============================================================================


def test_ask_studio_missing_caption_prose_detection_and_whisper_bridge(monkeypatch):
    prose = (
        "I can't review the actual content of Highlight 7:46:58 - 7:51:58 from Move2Japan is live! "
        "right now because there are no captions or description available for this 5-minute clip, "
        "and I'm not able to watch the video directly. Without a transcript or summary of what happens "
        "in the clip, I can't ground the searchable topic terms, title, description hook, or chapter timestamps. "
        "If you'd like to paste a rough transcript, I'll put together the exact JSON index right away."
    )
    assert is_missing_transcript_prose(prose) is True
    valid_json = json.dumps({
        "source_video_id": "dUQ90udCvIU",
        "content_category": "japan_living",
        "topics": ["Tokyo Cost of Living", "Shibuya Walk"],
        "suggested_title": "Tokyo Night Walk: Real Cost of Living Breakdown in Shibuya",
        "viewer_description": "A candid breakdown of daily living costs in Tokyo.",
        "segments": [{"time": "0:00", "topic": "Shibuya Rent", "summary": "Comparing apartment costs."}],
    })
    assert is_missing_transcript_prose(valid_json) is False

    followup = format_rough_transcript_followup(
        "dUQ90udCvIU",
        [{"time": "0:00", "text": "Walking through Shibuya talking about Tokyo rent."}, {"time": "2:15", "text": "Transit pass savings."}],
    )
    assert "dUQ90udCvIU" in followup and "[0:00] Walking through Shibuya" in followup and "\n" not in followup

    # Verify StudioAskIndexer bridges prose -> local transcript -> grounded JSON, and fails cleanly when silent
    idx = StudioAskIndexer(driver=MagicMock())
    idx.human = None
    async def fake_verify_ctx(*a, **kw):
        return (True, "ok")

    monkeypatch.setattr(idx, "_select_studio_target", lambda: True)
    monkeypatch.setattr(idx, "_set_channel_context", lambda cid: None)
    monkeypatch.setattr(idx, "_verify_channel_context", fake_verify_ctx)
    monkeypatch.setattr(idx, "_verified_answer_editor", lambda *a, **kw: True)

    async def fast_ready(*a, **kw):
        return "ready"

    async def zero_delay(*a, **kw):
        return None

    prompt_box = MagicMock()
    prompt_box.get_attribute.return_value = ""
    prompt_box.text = ""
    monkeypatch.setattr(idx, "_open_ask_studio_ready", fast_ready)
    monkeypatch.setattr(idx, "_human_delay", zero_delay)
    monkeypatch.setattr(idx, "_first_element", lambda sels: prompt_box)
    typed_prompts = []
    monkeypatch.setattr(idx, "_type_prompt_human", lambda box, p: typed_prompts.append(p))
    monkeypatch.setattr(idx, "_submit_ask_prompt", lambda box: "button")

    answers = iter([prose, valid_json])

    async def fake_scrape(prompt="", **kw):
        ans = next(answers)
        idx._settled_answer = (prompt, ans)
        return ans

    monkeypatch.setattr(idx, "_scrape_ask_response", fake_scrape)
    monkeypatch.setattr(
        idx,
        "_transcribe_local_fallback_segments",
        lambda vid, cid=None: [{"time": "0:00", "text": "Shibuya apartment rent breakdown"}],
    )
    idx.driver.current_url = "https://studio.youtube.com/video/dUQ90udCvIU/edit"
    idx.driver.title = "Video details - YouTube Studio"
    idx.driver.current_window_handle = "tab1"

    bridged = asyncio.run(
        idx.ask_about_video("dUQ90udCvIU", channel_entry={"id": "UC-LSSlOZwpGIRIYihaz8zCw", "key": "move2japan"})
    )
    assert bridged.success is True
    assert len(typed_prompts) == 2
    assert "Transcript: [0:00] Shibuya apartment rent breakdown" in typed_prompts[1]

    # Silent clip case -> clean studio_source_unavailable + panel close
    panel_closed = []
    monkeypatch.setattr(idx, "_close_ask_studio_panel", lambda: panel_closed.append(True))
    monkeypatch.setattr(idx, "_transcribe_local_fallback_segments", lambda vid, cid=None: [])
    answers_silent = iter([prose])
    monkeypatch.setattr(idx, "_scrape_ask_response", lambda prompt="", **kw: asyncio.sleep(0, result=next(answers_silent)))

    silent_res = asyncio.run(
        idx.ask_about_video("dUQ90udCvIU", channel_entry={"id": "UC-LSSlOZwpGIRIYihaz8zCw", "key": "move2japan"})
    )
    assert silent_res.success is False
    assert silent_res.error == "studio_source_unavailable"
    assert panel_closed == [True]


# ============================================================================
# 4. MAGADOOM-TRUMP-QUIZ-20261226: !trump & /trump Fact Quiz Expansion
# ============================================================================


def test_trump_quiz_bank_validation_routing_bounds_and_session_safety(tmp_path, monkeypatch):
    engine = QuizEngine(db_path=str(tmp_path / "quiz.db"))
    assert len(engine.trump_questions) >= 18
    qids = {q.question_id for q in engine.trump_questions}
    for expected_id in ("TR-EP-001", "TR-BIZ-001", "TR-LAW-001", "TR-CRYP-001", "TR-CRYP-002", "TR-CLEM-001", "TR-BIO-001", "TR-REL-001"):
        assert expected_id in qids

    # Every question & answer with a 25-char @mention must fit YouTube Live Chat's <=200 char ceiling
    mention = "@LongDisplayNameViewer12"
    budget = len(mention) + 1
    for q in engine.trump_questions:
        prompt_msg = engine._format_compact_question(q, max_chars=200 - budget)
        assert len(f"{mention} {prompt_msg}") <= 200, f"Over 200 chars: {mention} {prompt_msg}"

    # Fail-closed CSV checks: reject DRAFT_REVIEW_REQUIRED or formula injection
    bad_csv = tmp_path / "bad.csv"
    src_csv = Path(engine.trump_csv_path).read_text(encoding="utf-8")
    bad_csv.write_text(src_csv.replace("REVIEW_APPROVED", "DRAFT_REVIEW_REQUIRED", 1), encoding="utf-8")
    with pytest.raises(ValueError, match="unapproved"):
        QuizEngine.validate_trump_quiz_csv(str(bad_csv))

    formula_csv = tmp_path / "formula.csv"
    formula_csv.write_text(src_csv.replace("Trump said about 15 years", "=CMD|' /C calc'!A0", 1), encoding="utf-8")
    with pytest.raises(ValueError, match="formula_injection"):
        QuizEngine.validate_trump_quiz_csv(str(formula_csv))

    # Exact token detection in MessageProcessor (no !trumpet false match, no MAGA trigger on !trump)
    mp_check = object.__new__(MessageProcessor)
    assert mp_check._check_whack_command("!trump") is True
    assert mp_check._check_whack_command("/TRUMP") is True
    assert mp_check._check_whack_command("!trump 3") is True
    assert mp_check._check_whack_command("!trumpet solo") is False
    assert mp_check._check_whack_command("!10") is False

    # CommandHandler routing: !trump start -> out-of-range !trump 9 preserves session -> !1 answers with [Ref: TR-...]
    import modules.gamification.whack_a_magat.src.whack as whack_mod
    fake_profile = SimpleNamespace(score=0, monthly_score=0, rank="Grunt", level=1, frag_count=0)
    monkeypatch.setattr(whack_mod, "get_profile", lambda uid, uname="Unknown": fake_profile)
    monkeypatch.setattr(
        whack_mod,
        "_profiles_repo",
        SimpleNamespace(save=lambda p: None, get_or_create=lambda uid, uname="Unknown": fake_profile),
    )

    ch = CommandHandler(timeout_manager=MagicMock())
    ch.quiz_engine = engine

    start_resp = ch.handle_whack_command("!trump", "SubscriberOne", "uid_sub_1", "USER", is_member=True)
    assert start_resp is not None and len(start_resp) <= 200 and "[TR-" in start_resp
    active_q = engine.sessions["uid_sub_1"].current_question
    assert active_q is not None

    # Out-of-range answer must NOT wipe active session
    bad_ans = engine.handle_trump_quiz_command("uid_sub_1", "SubscriberOne", "9", mention_budget=20)
    assert "Invalid choice" in bad_ans
    assert engine.sessions["uid_sub_1"].current_question is active_q

    # Answer via shared !1..4 shortcut (must count only ONCE in flood detector and include [Ref: TR-...])
    flood_before = len(ch.flood_detector.command_timestamps)
    correct_num = active_q.correct_index + 1
    ans_resp = ch.handle_whack_command(f"!{correct_num}", "SubscriberOne", "uid_sub_1", "USER", is_member=True)
    flood_after = len(ch.flood_detector.command_timestamps)
    assert flood_after - flood_before == 1
    assert ans_resp is not None and len(ans_resp) <= 200
    assert f"[Ref: {active_q.question_id}]" in ans_resp

    # /quizboard is unshadowed (no longer swallowed by startswith('/quiz'))
    board_resp = ch.handle_whack_command("/quizboard", "SubscriberOne", "uid_sub_1", "USER", is_member=True)
    assert "QUIZ LEADERBOARD" in board_resp
