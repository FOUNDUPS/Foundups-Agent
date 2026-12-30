"""Regression suite for YT-DAE-S19: Studio filter, DOM reaction state, moderator/chat memory, and 24/7 timeouts."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sqlite3
import subprocess
import threading
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote

import pytest

from modules.communication.livechat.src.studio_stall import rectify_safe_studio_stall
from modules.communication.video_comments.skillz.tars_like_heart_reply.comment_engagement_dae import (
    CommentEngagementDAE,
)
from modules.communication.video_comments.skillz.tars_like_heart_reply.src.comment_processor import (
    CommentProcessor,
)
from modules.communication.video_comments.skillz.tars_like_heart_reply.src.comment_row_context import (
    COMMENT_IDENTITY_SCRIPT,
    COMMENT_ROW_SCRIPT,
)
from modules.communication.video_comments.src.intelligent_reply_generator import (
    CommenterProfile,
    CommenterType,
    IntelligentReplyGenerator,
)
from modules.communication.video_comments.src.moderator_lookup import ModeratorLookup
from modules.infrastructure.dependency_launcher.src.dae_dependencies import STUDIO_FILTER


def test_studio_filter_matches_canonical_unresponded_newest_contract():
    decoded = json.loads(unquote(STUDIO_FILTER))
    assert decoded == [
        {
            "isDisabled": False,
            "isPinned": True,
            "name": "SORT_BY",
            "value": "SORT_BY_NEWEST",
        },
        {
            "name": "ENGAGED_STATUS",
            "value": ["COMMENT_CATEGORY_NOT_ENGAGED"],
        },
    ]


def test_navigate_to_inbox_enforces_canonical_filter_and_preserves_operator_draft():
    dae = object.__new__(CommentEngagementDAE)
    dae.channel_id = "UC-LSSlOZwpGIRIYihaz8zCw"
    dae.human = None
    navigated = []
    draft_active = {"value": False}

    class FakeDriver:
        current_url = (
            "https://studio.youtube.com/channel/UC-LSSlOZwpGIRIYihaz8zCw/comments/inbox"
            "?filter=OLD_STALE_FILTER"
        )

        def execute_script(self, _script):
            return draft_active["value"]

        def get(self, url):
            navigated.append(url)
            self.current_url = url

    dae.driver = FakeDriver()

    # When operator draft is active, do not overwrite current surface
    draft_active["value"] = True
    asyncio.run(dae.navigate_to_inbox())
    assert navigated == []

    # When clean, enforce exact canonical STUDIO_FILTER even if already on /comments/inbox
    draft_active["value"] = False
    asyncio.run(dae.navigate_to_inbox())
    expected_url = (
        f"https://studio.youtube.com/channel/{dae.channel_id}/comments/inbox?filter={STUDIO_FILTER}"
    )
    assert navigated == [expected_url]

    # Second call on canonical URL skips redundant reload
    asyncio.run(dae.navigate_to_inbox())
    assert navigated == [expected_url]


def test_modern_nested_author_and_webp_thumbnail_extract_cleanly_in_node():
    node = os.environ.get("NODE_BINARY") or shutil.which("node")
    if not node:
        pytest.skip("Node binary unavailable")

    js_harness = r"""
const vm = require('node:vm');
let payload = '';
process.stdin.on('data', c => payload += c);
process.stdin.on('end', () => {
  const { script } = JSON.parse(payload);
  class El {
    constructor(tag, attrs = {}, text = '') {
      this.tagName = tag.toUpperCase();
      this.attrs = { ...attrs };
      this.ownText = text;
      this.children = [];
      this.parentElement = null;
    }
    append(...els) { for (const e of els) { e.parentElement = this; this.children.push(e); } return this; }
    getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? String(this.attrs[k]) : null; }
    get id() { return this.getAttribute('id') || ''; }
    get href() { const r = this.getAttribute('href'); return r ? new URL(r, 'https://studio.youtube.com').href : ''; }
    get src() { const r = this.getAttribute('src'); return r ? new URL(r, 'https://studio.youtube.com').href : ''; }
    get textContent() { return this.ownText + this.children.map(c => c.textContent).join(''); }
    contains(o) { for (let n = o; n; n = n.parentElement) if (n === this) return true; return false; }
    atomMatches(el, part) {
      let m = part.match(/^([a-z0-9-]+)?(?:#([a-z0-9_-]+))?(?:\.([a-z0-9_-]+))?(?:\[href\])?$/i);
      if (!m) return false;
      if (m[1] && el.tagName.toLowerCase() !== m[1].toLowerCase()) return false;
      if (m[2] && el.id !== m[2]) return false;
      if (m[3] && !(el.getAttribute('class') || '').split(/\s+/).includes(m[3])) return false;
      if (part.includes('[href]') && !el.getAttribute('href')) return false;
      return true;
    }
    matches(sel) {
      return sel.split(',').map(s => s.trim()).some(part => {
        const tokens = part.split(/\s+/).filter(Boolean);
        if (!tokens.length || !this.atomMatches(this, tokens[tokens.length - 1])) return false;
        let cur = this.parentElement;
        for (let i = tokens.length - 2; i >= 0; i--) {
          while (cur && !this.atomMatches(cur, tokens[i])) cur = cur.parentElement;
          if (!cur) return false;
          cur = cur.parentElement;
        }
        return true;
      });
    }
    closest(sel) { for (let n = this; n; n = n.parentElement) if (n.matches(sel)) return n; return null; }
    querySelectorAll(sel) {
      const out = [];
      const walk = n => { for (const c of n.children) { if (c.matches(sel)) out.push(c); walk(c); } };
      walk(this);
      return out;
    }
    querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  }
  const el = (t, a, txt) => new El(t, a, txt);
  const doc = el('document');
  const row = el('ytcp-comment-thread');
  const orig = el('ytcp-comment', { id: 'comment', 'comment-id': 'UgzModernLiveRow01' });
  const aName = el('a', { id: 'name', href: 'http://www.youtube.com/@KevinS19' });
  const fmtAuthor = el('yt-formatted-string', { class: 'author-text style-scope ytcp-comment' }, '@KevinS19');
  aName.append(fmtAuthor);
  const content = el('yt-formatted-string', { id: 'content-text' }, 'Antifa FM 😊');
  const thumb = el('ytcp-comment-video-thumbnail', { id: 'video-thumbnail' }).append(
    el('div', { id: 'video-title' }, 'Antifa FM Live Broadcast'),
    el('ytcp-img-with-fallback', { id: 'video-thumbnail' }).append(
      el('img', { id: 'img-with-fallback', src: 'https://i.ytimg.com/vi_webp/-8u_0NEKa-U/default.webp' })
    )
  );
  const timeSpan = el('span', { class: 'published-time' }, '2 hours ago');
  orig.append(aName, content, thumb, timeSpan);
  row.append(orig);
  doc.append(row);
  const ctx = { document: doc, URL, console: { log() {} } };
  const extracted = vm.runInNewContext('(function(){' + script + '}).apply(null, [0])', ctx);
  process.stdout.write(JSON.stringify(extracted));
});
"""
    proc = subprocess.run(
        [node, "-e", js_harness],
        input=json.dumps({"script": COMMENT_IDENTITY_SCRIPT + COMMENT_ROW_SCRIPT}),
        capture_output=True,
        text=True,
        check=True,
        timeout=5,
    )
    extracted = json.loads(proc.stdout)
    assert extracted["author_name"] == "KevinS19"
    assert extracted["author_handle"] == "@KevinS19"
    assert extracted["author_url"] == "http://www.youtube.com/@KevinS19"
    assert extracted["comment_id"] == "UgzModernLiveRow01"
    assert extracted["video_id"] == "-8u_0NEKa-U"
    assert extracted["text"] == "Antifa FM 😊"


def test_short_positive_comment_earns_heart_and_already_liked_never_untoggles(monkeypatch):
    import modules.communication.video_comments.skillz.tars_like_heart_reply.src.comment_processor as cp_mod

    assert CommentProcessor._regular_comment_deserves_heart("Antifa FM 😊") is True
    assert CommentProcessor._regular_comment_deserves_heart("boring") is False

    cp = object.__new__(CommentProcessor)
    cp.driver = SimpleNamespace(get_screenshot_as_png=lambda: b"", current_url="https://studio.youtube.com/")
    cp.human = None
    cp.stats = {"likes": 0, "hearts": 0, "replies": 0, "moderators_detected": 0}
    cp.selectors = {"like": "#like-button", "heart": "#creator-heart-button", "comment_thread": "ytcp-comment-thread"}
    cp.VISION_DESCRIPTIONS = {"like_verify": "liked", "heart_verify": "hearted", "like_click": "like", "heart_click": "heart"}
    cp.use_vision = True
    cp.use_dom = True
    cp.ui_tars_bridge = SimpleNamespace(
        verify=lambda **_kw: (_ for _ in ()).throw(AssertionError("UI-TARS verify must not run when DOM confirms active state")),
        click=lambda **_kw: (_ for _ in ()).throw(AssertionError("UI-TARS click must not re-click DOM-clicked control")),
    )
    cp.check_moderators = True
    cp.mod_lookup = SimpleNamespace(is_active_moderator=lambda *_a, **_kw: (False, None))
    cp.reply_debug_tags = False
    cp.video_title = "Antifa FM Live"
    cp.target_channel_id = "UC-LSSlOZwpGIRIYihaz8zCw"
    cp.session_id = "s19_test"
    cp.like_ui_switch = True
    cp.heart_ui_switch = True
    cp._snap_dir = Path(".")
    cp.behavior_profile = "0102"
    cp.randomness_mode = "fixed"
    cp.delay_range = (0.0, 0.0)
    cp.delay_multiplier = 0.0
    cp.randomize_action_order = False
    cp.reply_basic_only = False
    cp.no_classification = False
    cp.no_semantic_state = True
    cp.action_debug = False
    cp.like_probability = 1.0
    cp.heart_probability = 1.0
    cp.reply_skip_probability = 0.0

    cp._existing_comments_halt = lambda results=None: None
    cp.extract_comment_data = lambda _idx: {
        "author_name": "KevinS19",
        "author_handle": "@KevinS19",
        "channel_id": None,
        "text": "Antifa FM 😊",
        "published_time": "1 hour ago",
        "is_mod": False,
        "is_subscriber": False,
        "comment_id": "Ugz123",
        "video_id": "pCxBU7UTreA",
    }
    cp._get_context_flags = lambda _d: {}
    cp.get_comment_count = lambda: 2
    cp._capture_pre_action_snapshot = lambda **_kw: None

    # Simulate Like ALREADY active (pressed=True), Heart initially unpressed then becomes pressed=True after DOM click
    dom_clicks = []
    heart_pressed = {"value": False}

    def read_ui(_idx, kind):
        if kind == "like":
            return CommentProcessor._UIActionState(found=True, disabled=False, pressed=True)
        return CommentProcessor._UIActionState(found=True, disabled=False, pressed=heart_pressed["value"])

    async def click_dom(_idx, kind):
        dom_clicks.append(kind)
        if kind == "heart":
            heart_pressed["value"] = True
        return True

    async def fake_hb(*_a, **_kw):
        return None

    async def fake_await_reply(cdata):
        cdata["_generation_context"] = {"assessment": {"intent": "appreciation"}}
        return ("Appreciate you tuning into Antifa FM!", "lm_studio")

    async def fake_inspect(_cdata, _rtext):
        return {"approved": True}

    async def fake_exec(_idx, _rtext, **_kw):
        dom_clicks.append("reply")
        return True

    async def fake_inspect_posted(*_a, **_kw):
        return {"status": "not_requested"}

    cp._read_action_ui_state = read_ui
    cp.click_element_dom = click_dom
    cp._thinking_heartbeat = fake_hb
    cp._await_reply_generation = fake_await_reply
    cp._inspect_reply = fake_inspect
    cp._inspect_posted_reply = fake_inspect_posted
    cp.reply_executor = SimpleNamespace(
        execute_reply=fake_exec,
        last_submission_status="verified",
        last_attempt_id=None,
        history_store=None,
    )

    profile = CommenterProfile(name="KevinS19", commenter_type=CommenterType.REGULAR)
    fake_gen = SimpleNamespace(
        classify_commenter=lambda **_kw: profile,
        reply_theme_is_current=lambda _t: True,
        _add_0102_signature=lambda text, tier=1: text,
    )
    monkeypatch.setattr(cp_mod, "INTELLIGENT_REPLIES_AVAILABLE", True)
    monkeypatch.setattr(cp_mod, "get_reply_generator", lambda: fake_gen)

    res = asyncio.run(cp.engage_comment(1, do_like=True, do_heart=True, do_reply=True))
    assert "like" not in dom_clicks  # Must NOT re-click an already-liked comment!
    assert dom_clicks == ["heart", "reply"]
    assert res["like"] is True and res.get("like_already_active") is True
    assert res["heart"] is True
    assert res["reply"] is True


def test_moderator_and_livechat_session_memory_personalization(tmp_path, monkeypatch):
    mod_db = tmp_path / "auto_moderator.db"
    conn = sqlite3.connect(mod_db)
    conn.execute(
        "CREATE TABLE users (user_id TEXT PRIMARY KEY, username TEXT, role TEXT, last_seen TEXT, message_count INTEGER)"
    )
    conn.execute(
        "INSERT INTO users VALUES ('UCmod001', 'Edward Thornton', 'MOD', '2026-12-27T12:00:00', 42)"
    )
    conn.commit()
    conn.close()

    chat_db = tmp_path / "chat_logs.db"
    cconn = sqlite3.connect(chat_db)
    cconn.execute(
        "CREATE TABLE chat_messages (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, user_id TEXT, username TEXT, message_text TEXT, role TEXT, timestamp REAL, created_at TEXT)"
    )
    cconn.execute(
        "INSERT INTO chat_messages (session_id, user_id, username, message_text, role, timestamp, created_at) "
        "VALUES ('s1', 'UCmod001', 'Edward Thornton', 'Holding down the stream from Hokkaido!', 'MOD', 100.0, '2026-12-27T11:00:00')"
    )
    cconn.execute(
        "INSERT INTO chat_messages (session_id, user_id, username, message_text, role, timestamp, created_at) "
        "VALUES ('s1', NULL, '@KevinS19', 'Loving the new AntifaFM ska tracks tonight', 'USER', 101.0, '2026-12-27T11:05:00')"
    )
    cconn.commit()
    cconn.close()

    conv_dir = tmp_path / "conversation"
    sess_dir = conv_dir / "session_20261227_110000"
    sess_dir.mkdir(parents=True)
    (sess_dir / "mod_messages.txt").write_text(
        "JS: Whacked three spam bots in five seconds\n"
        "Edward Thornton: Keep the jazz playlist rolling!\n",
        encoding="utf-8",
    )

    lookup = ModeratorLookup(db_path=mod_db, chat_db_path=chat_db, conversation_dir=conv_dir)
    # Match by handle without channel_id (modern Studio @handle case)
    assert lookup.is_moderator(None, username="@EdwardThornton") == (True, "Edward Thornton")
    # Match moderator purely from stripped session mod_messages.txt
    assert lookup.is_moderator(None, username="@JS") == (True, "JS")
    # Regular chatter is NOT promoted to moderator, but their chat history IS retrieved
    assert lookup.is_moderator(None, username="@KevinS19") == (False, None)

    kevin_lines = "\n".join(lookup.format_personalization_lines(author_name="@KevinS19"))
    assert "Loving the new AntifaFM ska tracks tonight" in kevin_lines
    assert "Recognized channel moderator" not in kevin_lines

    edward_lines = "\n".join(lookup.format_personalization_lines(author_name="@EdwardThornton"))
    assert "Recognized channel moderator" in edward_lines
    assert "Holding down the stream from Hokkaido!" in edward_lines
    assert "Keep the jazz playlist rolling!" in edward_lines

    # Verify IntelligentReplyGenerator._load_personalization_context bridges this memory automatically
    monkeypatch.setenv("YT_LIVECHAT_DB_PATH", str(chat_db))
    monkeypatch.setenv("YT_CONVERSATION_LOG_DIR", str(conv_dir))
    gen = object.__new__(IntelligentReplyGenerator)
    gen._generation_lock = threading.RLock()
    gen.commenter_history_store = None
    gen.chat_history_store = None
    ctx = gen._load_personalization_context(author_name="@KevinS19", author_channel_id=None)
    assert "Loving the new AntifaFM ska tracks tonight" in ctx


def test_24_7_continuous_breaks_disabled_and_idle_subpage_rectified(monkeypatch):
    # YT-DAE-S22: default-enabled bounded 012 human breaks (no 18-30h off_day unless opted in)
    monkeypatch.delenv("YT_COMMENT_RANDOM_BREAKS_ENABLED", raising=False)
    monkeypatch.delenv("YT_COMMENT_ALLOW_OFF_DAY_BREAK", raising=False)
    dae = object.__new__(CommentEngagementDAE)
    dae._sessions_since_long_break = 99
    dae._on_break_until = 0
    dae._last_break_reason = None
    assert dae._should_take_break(25) is True
    for _ in range(40):
        dur, reason = dae._calculate_break_duration()
        assert reason != "off_day"
        assert 15 * 60 <= dur <= 6 * 3600

    # Explicit opt-out disables breaks cleanly
    monkeypatch.setenv("YT_COMMENT_RANDOM_BREAKS_ENABLED", "false")
    dae._on_break_until = 9999999999.0
    dae._last_break_reason = "off_day"
    assert dae._should_take_break(25) is False
    assert dae.is_on_break() is False
    assert dae._on_break_until == 0

    # Idle /post/<id>/comments/inbox subpage auto-recovers to https://studio.youtube.com/ when no draft open
    visited = []
    draft_open = {"value": False}

    class SubpageDriver:
        current_url = "https://studio.youtube.com/post/UgkxIdlePost123/comments/inbox"
        title = "Post comments - YouTube Studio"

        def execute_script(self, script, *_args):
            if "ytcp-comment-creator" in script:
                return draft_open["value"]
            return 0

        def get(self, url):
            visited.append(url)
            self.current_url = "https://studio.youtube.com/channel/UC-LSSlOZwpGIRIYihaz8zCw"

    drv = SubpageDriver()
    draft_open["value"] = True
    held = rectify_safe_studio_stall("chrome", driver=drv)
    assert held["rectified"] is False
    assert held["reason"] == "studio_subpage_dialog_or_draft_active"

    draft_open["value"] = False
    healed = rectify_safe_studio_stall("chrome", driver=drv)
    assert healed["rectified"] is True
    assert healed["action"] == "returned_from_idle_studio_subpage"
    assert visited == ["https://studio.youtube.com/"]


def test_s20_youtube_img_emoji_extraction_and_target_matching():
    node = os.environ.get("NODE_BINARY") or shutil.which("node")
    if not node:
        pytest.skip("Node binary unavailable")

    js_harness = r"""
const vm = require('node:vm');
let payload = '';
process.stdin.on('data', c => payload += c);
process.stdin.on('end', () => {
  const { identityScript, rowScript } = JSON.parse(payload);
  class El {
    constructor(tag, attrs = {}, text = '') {
      this.tagName = tag.toUpperCase();
      this.attrs = { ...attrs };
      this.ownText = text;
      this.children = [];
      this.parentElement = null;
    }
    append(...els) { for (const e of els) { e.parentElement = this; this.children.push(e); } return this; }
    getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? String(this.attrs[k]) : null; }
    hasAttribute(k) { return this.getAttribute(k) !== null; }
    get id() { return this.getAttribute('id') || ''; }
    get isConnected() { return true; }
    get href() { const r = this.getAttribute('href'); return r ? new URL(r, 'https://studio.youtube.com').href : ''; }
    get src() { const r = this.getAttribute('src'); return r ? new URL(r, 'https://studio.youtube.com').href : ''; }
    get textContent() { return this.ownText + this.children.map(c => c.textContent).join(''); }
    contains(o) { for (let n = o; n; n = n.parentElement) if (n === this) return true; return false; }
    atomMatches(el, part) {
      let m = part.match(/^([a-z0-9-]+)?(?:#([a-z0-9_-]+))?(?:\.([a-z0-9_-]+))?(?:\[href\])?$/i);
      if (!m) return false;
      if (m[1] && el.tagName.toLowerCase() !== m[1].toLowerCase()) return false;
      if (m[2] && el.id !== m[2]) return false;
      if (m[3] && !(el.getAttribute('class') || '').split(/\s+/).includes(m[3])) return false;
      if (part.includes('[href]') && !el.getAttribute('href')) return false;
      return true;
    }
    matches(sel) {
      return sel.split(',').map(s => s.trim()).some(part => {
        const tokens = part.split(/\s+/).filter(Boolean);
        if (!tokens.length || !this.atomMatches(this, tokens[tokens.length - 1])) return false;
        let cur = this.parentElement;
        for (let i = tokens.length - 2; i >= 0; i--) {
          while (cur && !this.atomMatches(cur, tokens[i])) cur = cur.parentElement;
          if (!cur) return false;
          cur = cur.parentElement;
        }
        return true;
      });
    }
    closest(sel) { for (let n = this; n; n = n.parentElement) if (n.matches(sel)) return n; return null; }
    querySelectorAll(sel) {
      const out = [];
      const walk = n => { for (const c of n.children) { if (c.matches(sel)) out.push(c); walk(c); } };
      walk(this);
      return out;
    }
    querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  }
  const el = (t, a, txt) => new El(t, a, txt);
  const doc = el('document');
  const row = el('ytcp-comment-thread');
  const orig = el('ytcp-comment', { id: 'comment', 'comment-id': 'UgzEmojiOnlyRow01' });
  const aName = el('a', { id: 'name', href: 'http://www.youtube.com/@MiguelMarinez-nm3sk' }).append(
    el('yt-formatted-string', { class: 'author-text' }, '@MiguelMarinez-nm3sk')
  );
  const content = el('yt-formatted-string', { id: 'content-text' }).append(
    el('img', { class: 'small-emoji emoji style-scope yt-formatted-string', alt: '😂' }),
    el('img', { class: 'small-emoji emoji style-scope yt-formatted-string', alt: '😮' }),
    el('img', { class: 'small-emoji emoji style-scope yt-formatted-string', alt: '😢' })
  );
  const thumb = el('ytcp-comment-video-thumbnail', { id: 'video-thumbnail' }).append(
    el('div', { id: 'video-title' }, 'Live Commentary'),
    el('ytcp-img-with-fallback', { id: 'video-thumbnail' }).append(
      el('img', { id: 'img-with-fallback', src: 'https://i.ytimg.com/vi_webp/Y-3rA4Cxk3s/default.webp' })
    )
  );
  orig.append(aName, content, thumb, el('span', { class: 'published-time' }, '11 days ago'));
  row.append(orig);
  doc.append(row);
  const targetChannel = 'UC-LSSlOZwpGIRIYihaz8zCw';
  const ctx = {
    document: doc,
    URL,
    location: { origin: 'https://studio.youtube.com', pathname: '/channel/' + targetChannel + '/comments/inbox' },
    window: { ytcfg: { get: () => targetChannel }, yt: { config_: { CHANNEL_ID: targetChannel } } },
    console: { log() {} },
  };
  const extracted = vm.runInNewContext('(function(){' + identityScript + rowScript + '}).apply(null, [0])', ctx);
  const expected = {
    ...extracted,
    _target_channel_id: targetChannel,
    _target_channel_handle: '@Move2Japan',
  };
  const matched = vm.runInNewContext(
    '(function(row, exp){' + identityScript + '; return matchesCommentTarget(row, exp); })',
    ctx
  )(row, expected);
  process.stdout.write(JSON.stringify({ extracted, matched }));
});
"""
    proc = subprocess.run(
        [node, "-e", js_harness],
        input=json.dumps({"identityScript": COMMENT_IDENTITY_SCRIPT, "rowScript": COMMENT_ROW_SCRIPT}),
        capture_output=True,
        text=True,
        check=True,
        timeout=5,
    )
    out = json.loads(proc.stdout)
    assert out["extracted"]["text"] == "😂😮😢"
    assert out["extracted"]["comment_id"] == "UgzEmojiOnlyRow01"
    assert out["extracted"]["video_id"] == "Y-3rA4Cxk3s"
    assert out["matched"] is True
    assert CommentProcessor._regular_comment_deserves_heart(out["extracted"]["text"]) is True


def test_s20_bare_emoji_comment_abstains_from_prose_reply_without_quality_halt():
    gen = object.__new__(IntelligentReplyGenerator)
    gen._generation_lock = threading.RLock()
    gen.commenter_history_store = None
    gen.chat_history_store = None
    gen._load_reply_theme_for_surface = lambda _surface: None

    # Bare emoji reaction returns intentional "" abstention without invoking LLM assessment/writer
    assessed = []
    gen._assess_comment = lambda *_a, **_k: assessed.append(True)
    res = gen.generate_reply_with_source(
        semantic_context={"text": "😂😂😮😮😢", "receiving_channel_id": "UC-LSSlOZwpGIRIYihaz8zCw"},
        comment_text="😂😂😮😮😢",
        author_name="MiguelMarinez-nm3sk",
        target_channel_id="UC-LSSlOZwpGIRIYihaz8zCw",
    )
    assert res.text == ""
    assert assessed == []


def test_s20_local_comment_stage_timeouts_and_stuck_row_advance(monkeypatch, tmp_path):
    from types import SimpleNamespace
    import modules.ai_intelligence.ai_gateway.src.youtube_model_routing as ymr

    monkeypatch.setattr(ymr, "_incumbent_model", lambda: "qwen3.5-4b")
    seen_timeouts = []
    monkeypatch.setattr(
        ymr,
        "_local_call",
        lambda _model, _payload, *_a, request_timeout=3, **_k: seen_timeouts.append(request_timeout) or "Approved reply.",
    )
    monkeypatch.delenv("YT_LOCAL_COMMENT_STAGE_TIMEOUT_SEC", raising=False)
    monkeypatch.delenv("YT_LOCAL_COMMENT_REVIEW_TIMEOUT_SEC", raising=False)
    gw = SimpleNamespace(providers={})
    assert ymr.call_youtube_task(gw, system_prompt="s", prompt="p", stage="write", surface="comments").success
    assert ymr.call_youtube_task(gw, system_prompt="s", prompt="p", stage="review", surface="comments").success
    assert seen_timeouts == [10, 5]

    monkeypatch.setenv("YT_LOCAL_COMMENT_STAGE_TIMEOUT_SEC", "25")
    monkeypatch.setenv("YT_LOCAL_COMMENT_REVIEW_TIMEOUT_SEC", "20")
    seen_timeouts.clear()
    assert ymr.call_youtube_task(gw, system_prompt="s", prompt="p", stage="assess", surface="comments").success
    assert ymr.call_youtube_task(gw, system_prompt="s", prompt="p", stage="review", surface="comments").success
    assert seen_timeouts == [25, 20]

    # Verify engage_all_comments advances row_idx past a persisted uncleared head row instead of spinning on row 1
    dae = object.__new__(CommentEngagementDAE)
    dae.channel_id = "UC-LSSlOZwpGIRIYihaz8zCw"
    dae.session_id = "s20_test"
    dae.parent_pid = None
    dae.livechat_sender = None
    dae.human = None
    dae.stats = {"comments_processed": 0, "likes": 0, "hearts": 0, "replies": 0, "errors": 0, "moderators_detected": 0}
    dae.driver = SimpleNamespace(current_url="https://studio.youtube.com/channel/UC-LSSlOZwpGIRIYihaz8zCw/comments/inbox", refresh=lambda: None)

    async def _wait_loaded(timeout=15.0):
        return 2

    dae._wait_for_comments_loaded = _wait_loaded
    dae.get_comment_count = lambda: 2
    dae._has_empty_inbox_indicator = lambda: False

    called_indices = []

    class FakeProcessor:
        delay_multiplier = 0.0
        driver = None

        async def engage_comment(self, idx, *_a, **_k):
            called_indices.append(idx)
            if idx == 1:
                return {
                    "comment_idx": 1,
                    "comment_id": "UgzPersistedHead01",
                    "like": True,
                    "like_already_active": len(called_indices) > 1,
                    "heart": False,
                    "reply": False,
                    "did_new_action": len(called_indices) == 1,
                    "author_name": "PersistedUser",
                    "commenter_type": "regular",
                }
            return {
                "comment_idx": 2,
                "comment_id": "UgzSecondRow02",
                "like": True,
                "heart": True,
                "reply": True,
                "did_new_action": True,
                "author_name": "SecondUser",
                "commenter_type": "regular",
            }

    class FakeReplyExec:
        async def process_nested_replies(self, **_k):
            return []

    import modules.communication.livechat.src.automation_gates as gates_mod
    import modules.communication.video_comments.skillz.tars_like_heart_reply.comment_engagement_dae as dae_mod

    monkeypatch.setattr(gates_mod, "comment_stop_result", lambda: None)
    monkeypatch.setattr(dae_mod, "FAM_DAEMON_AVAILABLE", False)
    monkeypatch.setattr(dae_mod, "TELEMETRY_DIR", tmp_path)
    dae.use_vision = False
    dae._sessions_since_long_break = 0
    dae._save_break_state = lambda: None
    dae.comment_processor = FakeProcessor()
    dae.reply_executor = FakeReplyExec()
    dae._should_take_break = lambda *_a, **_k: False
    monkeypatch.setenv("YT_COMMENT_MAX_ZERO_ACTION_STREAK", "3")
    asyncio.run(dae.engage_all_comments(max_comments=3, refresh_between=True))
    assert called_indices == [1, 1, 2]


def test_s20b_multiline_quote_matching_single_word_abstention_and_cold_question_clarify():
    import json as _json
    import threading
    from types import SimpleNamespace
    from modules.communication.video_comments.src.reply_context import parse_comment_assessment

    # 1) Multi-line smart-quote, repeated-punctuation, and ordered ellipsis evidence_quote matching
    multiline_comment = (
        "I watched your breakdown on moving to rural Japan.\n"
        "“Housing vs transit” really stood out...!!\n"
        "Did you start with a language school visa or business manager route?"
    )
    smart_quote_raw = _json.dumps({
        "intent": "question",
        "meaning": "Asks about visa route after watching housing vs transit breakdown",
        "question": "Did you start with a language school visa or business manager route?",
        "stance": "unclear",
        "uncertainty": "",
        "evidence_quote": '"Housing vs transit" really stood out.!',
        "strategy": "answer",
        "theme_relevant": False,
    })
    ellipsis_raw = _json.dumps({
        "intent": "question",
        "meaning": "Asks about visa route",
        "question": "Did you start with a language school visa or business manager route?",
        "stance": "unclear",
        "uncertainty": "",
        "evidence_quote": "moving to rural Japan ... business manager route?",
        "strategy": "answer",
        "theme_relevant": False,
    })
    fabricated_raw = _json.dumps({
        "intent": "question",
        "meaning": "Fabricated quote test",
        "question": "What visa?",
        "stance": "unclear",
        "uncertainty": "",
        "evidence_quote": "completely invented quote never written by viewer",
        "strategy": "answer",
        "theme_relevant": False,
    })
    assert parse_comment_assessment(smart_quote_raw, multiline_comment) is not None
    assert parse_comment_assessment(ellipsis_raw, multiline_comment) is not None
    assert parse_comment_assessment(fabricated_raw, multiline_comment) is None

    # 2) Single-word <=6-char non-question reaction ("Cool") abstains cleanly, whereas "Why?" proceeds
    gen = object.__new__(IntelligentReplyGenerator)
    gen._generation_lock = threading.RLock()
    gen._load_reply_theme_for_surface = lambda _s: None
    gen._semantic_reply_history = lambda *_a: (True, set())
    gen._load_personalization_context = lambda **_k: ""
    gen._load_voice_memory_context = lambda *_a, **_k: ""
    calls = []

    def fake_model(system, prompt, stage, **_k):
        calls.append((stage, system, prompt))
        if stage == "assess":
            return SimpleNamespace(
                success=True,
                response=_json.dumps({
                    "intent": "question",
                    "meaning": "Asks why",
                    "question": "Why?",
                    "stance": "unclear",
                    "uncertainty": "No referent",
                    "evidence_quote": "Why?",
                    "strategy": "answer",
                    "theme_relevant": False,
                }),
                provider="lm_studio_local",
                model="qwen3.5-4b",
                route_id="test",
                reason=None,
            )
        return SimpleNamespace(
            success=True,
            response="Which part of the topic are you asking why about?",
            provider="lm_studio_local",
            model="qwen3.5-4b",
            route_id="test",
            reason=None,
        )

    gen._call_language_model = fake_model
    cool_res = gen.generate_reply_with_source(
        comment_text="Cool",
        author_name="Viewer",
        author_channel_id="UCv",
        target_channel_id="UC-LSSlOZwpGIRIYihaz8zCw",
        video_title="Some Video",
        semantic_context={"text": "Cool", "author_name": "Viewer", "tier": 1},
    )
    assert cool_res.text == ""
    assert calls == []

    # 3) Cold-worker question ("Why?", voice == "") switches assessment strategy to 'clarify' and keeps 'never invent'
    why_res = gen.generate_reply_with_source(
        comment_text="Why?",
        author_name="Viewer",
        author_channel_id="UCv",
        target_channel_id="UC-LSSlOZwpGIRIYihaz8zCw",
        video_title="Some Video",
        semantic_context={"text": "Why?", "author_name": "Viewer", "tier": 1},
    )
    assert [c[0] for c in calls] == ["assess", "write"]
    assert "never invent" in calls[1][1].lower()
    assert why_res.context["assessment"]["strategy"] == "clarify"


def test_s21_show_replies_div_wrapper_snapshot_and_opinion_history_isolation():
    import ast
    import json as _json
    import shutil
    import subprocess
    import threading
    from types import SimpleNamespace
    import modules.communication.video_comments.tests.test_studio_row_identity as sri

    # 1) Verify _reply_snapshot qualifies 0-replies baseline when Chrome 159 wraps ytcp-button-shape in DIV.style-scope.ytcp-button
    node = shutil.which("node")
    assert node, "node binary required"
    exec_path = (
        Path(__file__).resolve().parents[1]
        / "skillz" / "tars_like_heart_reply" / "src" / "reply_executor.py"
    )
    row_ctx_path = (
        Path(__file__).resolve().parents[1]
        / "skillz" / "tars_like_heart_reply" / "src" / "comment_row_context.py"
    )
    row_ast = ast.parse(row_ctx_path.read_text(encoding="utf-8"))
    values = {
        n.targets[0].id: ast.literal_eval(n.value)
        for n in row_ast.body
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
        and n.targets[0].id in {"COMMENT_IDENTITY_SCRIPT", "COMMENT_ROW_SCRIPT"}
    }
    exec_ast = ast.parse(exec_path.read_text(encoding="utf-8"))
    scripts = {"extract": values["COMMENT_IDENTITY_SCRIPT"] + values["COMMENT_ROW_SCRIPT"]}
    for action, name in (("bind", "_bind_reply_target"), ("snapshot", "_reply_snapshot"), ("submit", "_execute_reply_unverified")):
        fn = next(n for n in ast.walk(exec_ast) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name)
        ops = [
            n.args[0] for n in ast.walk(fn)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "execute_script"
            and n.args and isinstance(n.args[0], ast.BinOp)
        ]
        assert len(ops) == 1
        scripts[action] = values["COMMENT_IDENTITY_SCRIPT"] + ast.literal_eval(ops[0].right)

    wrapped_dom_js = sri.STUDIO_DOM.replace(
        "host.append(node('ytcp-button-shape').append(button));",
        "host.append(node('div',{'class':'style-scope ytcp-button'}).append(node('ytcp-button-shape').append(button)));",
        1,
    )
    assert "style-scope ytcp-button" in wrapped_dom_js
    payload = {
        "scripts": scripts,
        "operation": "delivery",
        "expected": {
            "text": "Where can I watch the film?",
            "author_name": "Aki",
            "author_handle": "@Aki",
            "channel_id": None,
            "comment_id": "UgxOriginal001",
            "video_id": "AbCdEfGhI_1",
            "author_url": "http://www.youtube.com/@Aki",
            "_target_channel_id": "UCRRRRRRRRRRRRRRRRRRRRRR",
            "_target_channel_handle": "@Creator",
        },
        "draft": "Thanks for asking.",
    }
    proc = subprocess.run([node, "-e", wrapped_dom_js], input=_json.dumps(payload), capture_output=True, text=True, check=True, timeout=5)
    out = _json.loads(proc.stdout)["result"]
    assert out["bound"] is True
    assert out["before"] == {"complete": True, "ids": [], "matching_ids": []}
    assert out["submission"]["success"] is True
    assert out["after"]["complete"] is True
    assert out["after"]["matching_ids"] == ["UgxOriginal001.NewReply001"]

    # 2) Verify opinion comment isolates prompt from stale unrelated chat_logs history and sets strategy='clarify'
    gen = object.__new__(IntelligentReplyGenerator)
    gen._generation_lock = threading.RLock()
    gen._load_reply_theme_for_surface = lambda _s: None
    gen._semantic_reply_history = lambda *_a: (True, set())
    gen._load_personalization_context = lambda **_k: 'Recent live chat messages:\n- "Hakeem Jeffries and Josh Hawley"'
    gen._load_voice_memory_context = lambda *_a, **_k: ""
    seen_write_prompts = []

    def fake_model(system, prompt, stage, **_k):
        if stage == "assess":
            return SimpleNamespace(
                success=True,
                response=_json.dumps({
                    "intent": "opinion",
                    "meaning": "Urges support for Pressley and Van Hollen",
                    "question": "",
                    "stance": "support",
                    "uncertainty": "",
                    "evidence_quote": "Pressley for house speaker",
                    "strategy": "answer",
                    "theme_relevant": False,
                }),
                provider="lm_studio_local",
                model="qwen3.5-4b",
                route_id="test",
                reason=None,
            )
        seen_write_prompts.append(prompt)
        return SimpleNamespace(
            success=True,
            response="You named Pressley and Van Hollen — which chamber vote do you think comes first?",
            provider="lm_studio_local",
            model="qwen3.5-4b",
            route_id="test",
            reason=None,
        )

    gen._call_language_model = fake_model
    # Tier-0 troll cold-memory opinion still receives Socratic open-question reply isolated from stale chat_logs history
    op_res = gen.generate_reply_with_source(
        comment_text="Call your congressman: Pressley for house speaker. Van Hollen for senate speaker.",
        author_name="JamesMod",
        author_channel_id=None,
        target_channel_id="UC-LSSlOZwpGIRIYihaz8zCw",
        video_title="Senate Discussion",
        semantic_context={"text": "Call your congressman: Pressley for house speaker. Van Hollen for senate speaker.", "author_name": "JamesMod", "tier": 0},
    )
    assert "Hakeem Jeffries" not in seen_write_prompts[0]
    assert op_res.context["history"] == ""
    assert op_res.context["assessment"]["strategy"] == "clarify"


def test_s21b_first_person_opinion_question_and_studio_window_focus():
    import json as _json
    import threading
    from types import SimpleNamespace

    # 1) Cold-memory non-troll opinion & emoji-slang unclear abstain quietly ("") while tier=0 opinion runs first-person writer + reviewer
    gen = object.__new__(IntelligentReplyGenerator)
    gen._generation_lock = threading.RLock()
    gen._load_reply_theme_for_surface = lambda _s: None
    gen._semantic_reply_history = lambda *_a: (True, set())
    gen._load_personalization_context = lambda **_k: ""
    gen._load_voice_memory_context = lambda *_a, **_k: ""
    seen = {}

    def fake_model(system, prompt, stage, **_k):
        seen[stage] = (system, prompt)
        if stage == "assess":
            if "Lol, Bro" in prompt:
                return SimpleNamespace(
                    success=True,
                    response=_json.dumps({
                        "intent": "unclear",
                        "meaning": "Slang reaction",
                        "question": "",
                        "stance": "unclear",
                        "uncertainty": "Ambiguous slang",
                        "evidence_quote": "Lol, Bro, wtf😂",
                        "strategy": "clarify",
                        "theme_relevant": False,
                    }),
                    provider="lm_studio_local",
                    model="qwen3.5-4b",
                    route_id="test",
                    reason=None,
                )
            return SimpleNamespace(
                success=True,
                response=_json.dumps({
                    "intent": "opinion",
                    "meaning": "Skeptical of narrative",
                    "question": "",
                    "stance": "unclear",
                    "uncertainty": "",
                    "evidence_quote": "Trumpnoccio knew about it a year ago",
                    "strategy": "answer",
                    "theme_relevant": False,
                }),
                provider="lm_studio_local",
                model="qwen3.5-4b",
                route_id="test",
                reason=None,
            )
        if stage == "write":
            return SimpleNamespace(
                success=True,
                response="What detail led you to think Trumpnoccio knew about it a year ago?",
                provider="lm_studio_local",
                model="qwen3.5-4b",
                route_id="test",
                reason=None,
            )
        return SimpleNamespace(
            success=True,
            response=_json.dumps({
                "addresses_comment": True,
                "coherent": True,
                "grounded": True,
                "no_internal_instructions": True,
                "relevance": 0.95,
                "coherence": 0.92,
            }),
            provider="lm_studio_local",
            model="qwen3.5-4b",
            route_id="test",
            reason=None,
        )

    gen._call_language_model = fake_model
    gen.reply_theme_is_current = lambda *_a, **_k: True

    for quiet_ctext in (
        "Trumpnoccio knew about it a year ago and made millions.",
        "Lol, Bro, wtf😂",
    ):
        quiet_res = gen.generate_reply_with_source(
            comment_text=quiet_ctext,
            author_name="Viewer",
            author_channel_id=None,
            target_channel_id="UC-LSSlOZwpGIRIYihaz8zCw",
            video_title="Nvidia Video",
            semantic_context={"text": quiet_ctext, "author_name": "Viewer", "tier": 1},
        )
        assert quiet_res.text == ""
    assert "write" not in seen

    ctext = "Trumpnoccio knew about it a year ago and made millions."
    res = gen.generate_reply_with_source(
        comment_text=ctext,
        author_name="TrollViewer",
        author_channel_id=None,
        target_channel_id="UC-LSSlOZwpGIRIYihaz8zCw",
        video_title="Nvidia Video",
        semantic_context={"text": ctext, "author_name": "TrollViewer", "tier": 0},
    )
    assert "never use meta-words" in seen["write"][0].lower()
    assert "do not use quotation marks" in seen["write"][0].lower()
    rev = gen.inspect_reply(
        {
            "text": ctext,
            "video_title": "Nvidia Video",
            "author_name": "Viewer",
            "channel_id": None,
            "_target_channel_id": "UC-LSSlOZwpGIRIYihaz8zCw",
            "_reply_surface": "comments",
            "_generation_context": res.context,
            "_reply_theme": res.theme,
        },
        res.text,
    )
    assert rev["approved"] is True
    assert "what detail led you to think" in seen["review"][0].lower()

    # 2) Verify CommentEngagementDAE._focus_studio_window_if_needed focuses studio.youtube.com without destroying active handle via .close()
    pages = {
        "h_ntp": "https://ntp.msn.com/edge/ntp?locale=ja",
        "h_studio": "https://studio.youtube.com/channel/UCVSmg5aOhP4tnQ9KFUg97qA/comments/inbox",
    }
    closed = []
    state = {"cur": "h_ntp"}

    class FakeRawDriver:
        @property
        def window_handles(self):
            return [h for h in pages if h not in closed]

        @property
        def current_url(self):
            return pages[state["cur"]]

        @property
        def switch_to(self):
            return SimpleNamespace(window=lambda h: state.__setitem__("cur", h))

        def close(self):
            closed.append(state["cur"])

    dae = object.__new__(CommentEngagementDAE)
    dae.driver = SimpleNamespace(_driver=FakeRawDriver())
    dae._focus_studio_window_if_needed()
    assert closed == []
    assert state["cur"] == "h_studio"




