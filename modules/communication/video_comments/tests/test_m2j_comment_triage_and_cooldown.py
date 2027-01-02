# -*- coding: utf-8 -*-
"""Regression tests for Move2Japan comment cooldown guards, Polymer Member UC resolution & troll mockery."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import shutil
import subprocess
import threading
from types import SimpleNamespace

import pytest

from modules.communication.video_comments.skillz.skill_0_maga_mockery.executor import MagaMockerySkill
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
from modules.communication.video_comments.src.foundup_member_dossier import (
    record_member_livechat_event,
    resolve_member_channel_id,
)
from modules.communication.video_comments.src.intelligent_reply_generator import (
    CommenterType,
    IntelligentReplyGenerator,
)
from modules.communication.video_comments.src.m2j_comment_triage import resolve_row_member_and_role
from modules.infrastructure.shared_utilities.delay_utils import O12DigitalTwinPacer


def test_zero_or_unfinished_inbox_never_rolls_break_and_cap_honored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("YT_COMMENT_RANDOM_BREAKS_ENABLED", raising=False)
    dae = object.__new__(CommentEngagementDAE)
    dae._sessions_since_long_break = 10
    dae._on_break_until = 0.0
    dae._last_break_reason = None
    dae.stats = {"comments_processed": 0, "all_processed": False}

    assert dae._should_take_break(0) is False
    assert dae._should_take_break(20) is False  # Even >=15 processed stays awake when all_processed=False
    dae.stats["all_processed"] = True
    assert dae._should_take_break(25) is True

    state_file = tmp_path / ".break_state.json"
    monkeypatch.setenv("YT_012_BREAK_STATE_FILE", str(state_file))
    monkeypatch.setenv("YT_012_COMMENT_MAX_BREAK_SEC", "600")
    pacer = O12DigitalTwinPacer(state_path=state_file)
    now_ts = 1_800_000_000.0
    state_file.write_text(
        json.dumps({"on_break_started_at": now_ts, "on_break_until": now_ts + 14700.0, "last_break_reason": "very_long"}),
        encoding="utf-8",
    )
    on_brk, rem, rsn = pacer.get_active_cooldown(now_ts=now_ts + 100.0, surface="comments")
    assert on_brk is True and rem <= 500.0 and rsn == "very_long"
    assert pacer.get_active_cooldown(now_ts=now_ts + 605.0, surface="comments")[0] is False


def test_member_handle_resolution_and_resolved_channel_forwarding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dossier_root = tmp_path / "foundup_members"
    monkeypatch.setenv("YT_FOUNDUP_MEMBER_LOG_DIR", str(dossier_root))
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)

    rec = record_member_livechat_event(
        author_channel_id="UCGuHb9H1Xe-ZrKvixoD9J1w",
        author_name="@FoundUpDelegate54",
        message_text="Checking in on Move2Japan!",
        session_id="s_m2j",
        base_dir=dossier_root,
    )
    assert rec["captured"] is True
    assert resolve_member_channel_id(None, author_handle="@FoundUpDelegate54", base_dir=dossier_root) == "UCGuHb9H1Xe-ZrKvixoD9J1w"

    proc = object.__new__(CommentProcessor)
    proc.check_moderators = True
    proc.mod_lookup = None
    proc.stats = {"moderators_detected": 0}
    proc.target_channel_id = "UC-LSSlOZwpGIRIYihaz8zCw"
    proc._existing_comments_halt = lambda: False
    cdata = {"author_name": "FoundUpDelegate54", "author_handle": "@FoundUpDelegate54", "channel_id": None, "text": "Solid!"}
    res: dict = {}
    role = resolve_row_member_and_role(proc, cdata, res)
    assert role is not None and role["foundups_role"] == "foundups_member"
    assert cdata["channel_id"] is None  # Sealed anchor field untouched
    assert cdata["_resolved_author_channel_id"] == "UCGuHb9H1Xe-ZrKvixoD9J1w"
    assert res["commenter_channel_id"] == "UCGuHb9H1Xe-ZrKvixoD9J1w"


def test_polymer_browse_id_extraction_preserves_anchor_channel_id() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node binary unavailable")
    js = (
        "const vm=require('node:vm');let b='';process.stdin.on('data',c=>b+=c);process.stdin.on('end',()=>{"
        "const{s}=JSON.parse(b);class E{constructor(t,a={},x=''){this.tagName=t.toUpperCase();this.attrs={...a};"
        "this.ownText=x;this.children=[];this.parentElement=null;}append(...l){for(const e of l){e.parentElement=this;"
        "this.children.push(e);}return this;}getAttribute(k){return Object.prototype.hasOwnProperty.call(this.attrs,k)?"
        "String(this.attrs[k]):null;}get id(){return this.getAttribute('id')||'';}get href(){const r=this.getAttribute('href');"
        "return r?new URL(r,'https://studio.youtube.com').href:'';}get textContent(){return this.ownText+this.children.map(c=>"
        "c.textContent).join('');}contains(o){for(let n=o;n;n=n.parentElement)if(n===this)return true;return false;}"
        "matches(sel){return sel.split(',').map(x=>x.trim()).some(p=>(p==='ytcp-comment-thread'&&this.tagName==='YTCP-COMMENT-THREAD')||"
        "(p==='ytcp-comment'&&this.tagName==='YTCP-COMMENT')||((p==='a#name'||p==='a[href]')&&this.tagName==='A'&&!!this.getAttribute('href'))||"
        "((p==='#content-text'||p==='yt-formatted-string#content-text')&&this.id==='content-text'));}"
        "closest(sel){for(let n=this;n;n=n.parentElement)if(n.matches(sel))return n;return null;}"
        "querySelectorAll(sel){const o=[];const w=n=>{for(const c of n.children){if(c.matches(sel))o.push(c);w(c);}};w(this);return o;}"
        "querySelector(sel){return this.querySelectorAll(sel)[0]||null;}}"
        "const d=new E('document'),r=new E('ytcp-comment-thread'),o=new E('ytcp-comment',{id:'comment','comment-id':'Ugz1'});"
        "o.__data={comment:{authorEndpoint:{browseEndpoint:{browseId:'UC1deOGo-Z5hTh9bMiMmJniw'}}}};"
        "o.append(new E('a',{id:'name',href:'https://www.youtube.com/@MemberOne'},'@MemberOne'),"
        "new E('yt-formatted-string',{id:'content-text'},'Holding down Move2Japan!'));r.append(o);d.append(r);"
        "process.stdout.write(JSON.stringify(vm.runInNewContext('(function(){'+s+'}).apply(null,[0])',{document:d,URL,console:{log(){}}})));});"
    )
    out = json.loads(
        subprocess.run([node, "-e", js], input=json.dumps({"s": COMMENT_IDENTITY_SCRIPT + COMMENT_ROW_SCRIPT}),
                       capture_output=True, text=True, check=True, timeout=5).stdout
    )
    assert out["channel_id"] is None and out["polymer_author_channel_id"] == "UC1deOGo-Z5hTh9bMiMmJniw"


def test_hostile_troll_classification_and_offline_tier_mockery() -> None:
    gen = IntelligentReplyGenerator()
    troll_prof = gen.classify_commenter("DeusVult85", "Gay af. White guilt cringe.", author_channel_id=None)
    assert troll_prof.commenter_type == CommenterType.MAGA_TROLL and troll_prof.troll_score >= 0.75
    mem_prof = gen.classify_commenter("DelegateOne", "Great stream!", author_channel_id="UC1deOGo-Z5hTh9bMiMmJniw")
    assert mem_prof.commenter_type == CommenterType.MODERATOR

    offline_gen = object.__new__(IntelligentReplyGenerator)
    offline_gen._generation_lock = threading.RLock()
    offline_gen._load_reply_theme_for_surface = lambda _s: None
    offline_gen._semantic_reply_history = lambda *_a: (True, set())
    offline_gen.skill_0, offline_gen.skill_2 = MagaMockerySkill(), None
    offline_gen._call_language_model = lambda *_a, **_k: SimpleNamespace(
        success=False, response="", provider="none", model="", route_id=None, reason="route_unavailable"
    )
    offline_gen.reply_theme_is_current = lambda *_a, **_k: True

    troll_ctx = {"text": "Gay af. White guilt cringe.", "author_name": "DeusVult85", "tier": 0, "is_hostile_troll": True}
    troll_res = offline_gen.generate_reply_with_source(
        comment_text=troll_ctx["text"], author_name="DeusVult85",
        target_channel_id="UC-LSSlOZwpGIRIYihaz8zCw", semantic_context=troll_ctx,
    )
    assert troll_res.text and "#FFCPLN" in troll_res.text and CommentProcessor.is_contextual_reply_source(troll_res.source)
    assert offline_gen.inspect_reply(
        {**troll_ctx, "_reply_surface": "comments", "_generation_context": troll_res.context, "_reply_theme": troll_res.theme},
        troll_res.text,
    )["approved"] is True
