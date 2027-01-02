# -*- coding: utf-8 -*-
"""Offline unit, Blood WASM differential parity, persistence, and fail-closed entitlement tests for `!GEOZE`."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import List
import pytest

from modules.communication.livechat.src.chat_sender import ChatSender
from modules.gamification.games.src.blood_games_bridge import (
    geoze_wasm_init,
    geoze_wasm_step,
    verify_games_wasm_artifact,
)
from modules.gamification.games.src.geoze_mud_db import (
    GeozeMudStore,
    derive_player_seed,
    reset_geoze_mud_store_for_tests,
    verify_geoze_private_entitlement,
)
from modules.gamification.games.src.geoze_mud_kernel import (
    DIR_NAMES,
    GEOZE_CMD_LOOK,
    GEOZE_CMD_RESTART,
    GEOZE_CMD_SEARCH,
    geoze_hint_dir,
    is_geoze_command,
    parse_geoze_command,
    unpack_geoze_meta,
    unpack_geoze_state,
)
from modules.infrastructure.database.src.db_manager import DatabaseManager

SYNTH_M2J_CHANNEL_ID = "UC-LSSlOZwpGIRIYihaz8zCw"
SYNTH_OTHER_CHANNEL_ID = "UCSNTUXjAgpd4sgWYP0xoJgw"
SYNTH_CHAT_ID = "LC_SYNTH_GEOZE_01"


@pytest.fixture
def isolated_geoze_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "geoze_test.sqlite3"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("FOUNDUPS_DB_ENGINE", "sqlite")
    monkeypatch.setenv("FOUNDUPS_DB_PATH", str(db_file))
    monkeypatch.setenv("GEOZE_LIVECHAT_ENABLED", "true")
    monkeypatch.setenv("GEOZE_ALLOWED_CHANNELS", "move2japan")
    DatabaseManager.reset_for_tests()
    reset_geoze_mud_store_for_tests()
    yield db_file
    reset_geoze_mud_store_for_tests()
    DatabaseManager.reset_for_tests()


def test_blood_wasm_vs_python_geoze_exact_differential_parity() -> None:
    info = verify_games_wasm_artifact()
    assert info["host_imports"] == 0
    for seed in (0, 1, 2, 7, 42, 1337, 0xCAFEBABE):
        w_lo, w_hi = geoze_wasm_init(seed, backend="wasm")
        p_lo, p_hi = geoze_wasm_init(seed, backend="python")
        assert (w_lo, w_hi) == (p_lo, p_hi)
        st0 = unpack_geoze_state(w_lo, w_hi)
        assert (st0["hp"], st0["max_hp"], st0["hydration"], st0["nutrition"], st0["level"]) == (3, 3, 8, 8, 1)
        for turn_no, cmd in enumerate((0, 7, 8, 21, 19, 20, 18, 17, 3, 10, 11, 12, 13, 9, 15, 16), start=1):
            in_grace = 1 if turn_no <= 6 else 0
            w_out = geoze_wasm_step(w_lo, w_hi, seed, cmd, in_grace, turn_no, backend="wasm")
            p_out = geoze_wasm_step(p_lo, p_hi, seed, cmd, in_grace, turn_no, backend="python")
            assert w_out == p_out, f"Mismatch at seed={seed} turn={turn_no} cmd={cmd}"
            w_lo, w_hi, _ = w_out
            p_lo, p_hi = w_lo, w_hi


def test_exact_token_grammar_and_canonical_geoze_naming() -> None:
    assert is_geoze_command("!geoze") is True
    assert is_geoze_command("  !GEOZE   Hunt ") is True
    assert is_geoze_command("!geozex") is False
    assert is_geoze_command("!geoze123") is False
    assert is_geoze_command("/geoze") is False
    assert is_geoze_command("hello !geoze") is False
    assert parse_geoze_command("!GEOZE")[0] == "kernel"
    assert parse_geoze_command("!GEOZE actions") == ("view", "actions")
    assert parse_geoze_command("!GEOZE stats") == ("view", "stats")
    assert parse_geoze_command("!GEOZE skills") == ("view", "skills")
    assert parse_geoze_command("!GEOZE unknown_spell")[0] == "invalid"


def test_reading_grace_no_idle_drain_gradual_move_cost_tun_and_death_restart(
    isolated_geoze_db: Path,
) -> None:
    clock = [1_000_000]
    store = GeozeMudStore(clock_ms=lambda: clock[0], cooldown_ms=0, backend="python")
    p_id = "UC_SYNTH_PLAYER_GRACE"

    r0 = store.process_chat_command(
        text="!GEOZE", display_name="ExplorerAlpha", author_id=p_id,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="m0",
    )
    assert r0 is not None and "GEOZE" in r0 and len(r0) <= 200
    for bad_alias in ("jo" + "sie", "jo" + "si", "g" + "ze"):
        assert bad_alias not in r0.lower()

    # Idle for 29,999 ms, 30,000 ms, and 60,000 ms causes ZERO resource drain
    for delta in (29_999, 30_000, 60_000):
        clock[0] = 1_000_000 + delta
        snap = store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p_id)
        assert snap is not None
        assert (snap["hp"], snap["hydration"], snap["nutrition"]) == (3, 8, 8)

    # During fresh 30s grace (renewed by `!geoze look`), moving costs zero hydration/nutrition
    store.process_chat_command(
        text="!geoze look", display_name="ExplorerAlpha", author_id=p_id,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="m_look",
    )
    clock[0] += 5_000
    store.process_chat_command(
        text="!geoze south", display_name="ExplorerAlpha", author_id=p_id,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="m_s1",
    )
    snap_grace = store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p_id)
    assert snap_grace is not None and (snap_grace["hydration"], snap_grace["nutrition"]) == (8, 8)

    # Leaving Soil Crag (`east` to Scent Patch) WITHOUT `!geoze hide` triggers 1 survivable predator hit (3 -> 2 HP)
    clock[0] += 35_000  # expire grace
    ambush = store.process_chat_command(
        text="!geoze east", display_name="ExplorerAlpha", author_id=p_id,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="m_e_ambush",
    )
    snap_hit = store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p_id)
    assert ambush and snap_hit is not None
    assert snap_hit["hp"] == 2 and snap_hit["nutrition"] == 7  # 2nd move after grace drained -1 Nut

    # Cryptobiotic Tun -> blocks moves -> Wake -> Sip rehydrates
    tun_msg = store.process_chat_command(
        text="!geoze tun", display_name="ExplorerAlpha", author_id=p_id,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="m_tun",
    )
    hold_msg = store.process_chat_command(
        text="!geoze north", display_name="ExplorerAlpha", author_id=p_id,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="m_hold",
    )
    wake_msg = store.process_chat_command(
        text="!geoze wake", display_name="ExplorerAlpha", author_id=p_id,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="m_wake",
    )
    sip_msg = store.process_chat_command(
        text="!geoze sip", display_name="ExplorerAlpha", author_id=p_id,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="m_sip",
    )
    assert tun_msg and "Tun" in tun_msg
    assert hold_msg and "Tun shield holds" in hold_msg
    assert wake_msg and "!geoze sip" in wake_msg
    assert sip_msg and "Awake" in sip_msg

    # Deliberately trigger death via unhidden predator charges (`4 -> W -> 3 -> E -> 4` twice) & test restart
    for idx in range(6):
        mv = "west" if idx % 2 == 0 else "east"
        store.process_chat_command(
            text=f"!geoze {mv}", display_name="ExplorerAlpha", author_id=p_id,
            receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id=f"m_die_{idx}",
        )
        if store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p_id)["hp"] == 0:
            break
    assert store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p_id)["hp"] == 0
    dead_hold = store.process_chat_command(
        text="!geoze hunt", display_name="ExplorerAlpha", author_id=p_id,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="m_dead_try",
    )
    assert dead_hold and "!geoze restart" in dead_hold
    rebirth = store.process_chat_command(
        text="!geoze restart", display_name="ExplorerAlpha", author_id=p_id,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="m_rebirth",
    )
    snap_reborn = store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p_id)
    assert rebirth and snap_reborn is not None
    assert (snap_reborn["hp"], snap_reborn["hydration"], snap_reborn["nutrition"], snap_reborn["room"]) == (3, 8, 8, 0)


def test_every_seed_vault_reachable_level_up_required_and_p_persists_across_restart(
    isolated_geoze_db: Path,
) -> None:
    # Find 3 synthetic author IDs covering all 3 seeded vault chambers (`5`, `6`, `7`)
    by_vault = {}
    for idx in range(60):
        cand = f"UC_SYNTH_SEED_{idx:03d}"
        v_room = 5 + (derive_player_seed(SYNTH_M2J_CHANNEL_ID, cand) % 3)
        by_vault.setdefault(v_room, cand)
        if len(by_vault) == 3:
            break
    assert set(by_vault.keys()) == {5, 6, 7}

    clock = [2_000_000]
    store = GeozeMudStore(clock_ms=lambda: clock[0], cooldown_ms=0, backend="wasm")

    for target_vault, pid in by_vault.items():
        mid = 0
        def send(cmd_text: str) -> str:
            nonlocal mid
            mid += 1
            out = store.process_chat_command(
                text=cmd_text, display_name="RuneWalker01", author_id=pid,
                receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID,
                message_id=f"{pid}_{mid}",
            )
            assert out is not None and len(out) <= 200
            return out

        send("!GEOZE")
        # Early search at spawn NEVER awards P
        early_msg = send("!geoze search")
        assert "No seam" in early_msg
        assert store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, pid)["p_unlocked"] == 0

        # Train & level up GEOZE to Level >= 2 using RuneQuest skills (`graze`, `hide`, `track`, `hunt`, `sip`)
        send("!geoze graze")
        send("!geoze hide")
        send("!geoze track")
        for _ in range(4):
            snap = store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, pid)
            if snap["level"] >= 2:
                break
            if snap["hp"] <= 1:
                send("!geoze sip")
                send("!geoze graze")
                send("!geoze rest")
            send("!geoze hunt")
        assert store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, pid)["level"] >= 2

        # Navigate deterministically along `geoze_hint_dir` hiding in predator rooms
        for _ in range(6):
            st = store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, pid)["unpacked"]
            if st["room"] == target_vault:
                break
            if st["room"] in (1, 3, 6) and not st["hidden"]:
                send("!geoze hide")
            step_dir = DIR_NAMES[geoze_hint_dir(st["room"], target_vault)]
            send(f"!geoze {step_dir}")

        assert store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, pid)["room"] == target_vault
        found_msg = ""
        for _ in range(5):
            found_msg = send("!geoze search")
            if store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, pid)["p_unlocked"] == 1:
                break
        assert store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, pid)["p_unlocked"] == 1
        assert "P found" in found_msg and "http" not in found_msg.lower() and pid not in found_msg

        # P survives `!geoze restart` and verify_geoze_private_entitlement passes ONLY for verified matching identity
        send("!geoze restart")
        assert store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, pid)["p_unlocked"] == 1
        ok_ent = verify_geoze_private_entitlement(
            receiving_channel_id=SYNTH_M2J_CHANNEL_ID,
            authenticated_channel_id=pid,
            claimed_author_id=pid,
            verified_at_ms=clock[0],
            now_ms=clock[0] + 1_000,
            store=store,
        )
        assert ok_ent["authorized"] is True and ok_ent["qtarra_keys"] == 0


def test_fail_closed_entitlement_duplicate_receipts_cooldown_restart_concurrency_and_unicode(
    isolated_geoze_db: Path,
) -> None:
    clock = [5_000_000]
    store = GeozeMudStore(clock_ms=lambda: clock[0], cooldown_ms=3_000, backend="python")
    p1, p2 = "UC_SYNTH_A", "UC_SYNTH_B"

    # Two independent players in same room see anonymous (+1 GEOZE) count & valid mentions on long Unicode names
    long_unicode = "山田太郎_水熊虫冒険者_" * 6
    m1 = store.process_chat_command(
        text="!geoze", display_name=long_unicode, author_id=p1,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="u1",
    )
    m2 = store.process_chat_command(
        text="!geoze", display_name="@everyone", author_id=p2,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="u2",
    )
    assert m1 and len(m1) <= 200
    assert m2 and "(+1 GEOZE)" in m2 and "@everyone" not in m2 and len(m2) <= 200
    sender_probe = object.__new__(ChatSender)
    assert "@" not in m2  # `@everyone` stripped safely so ChatSender never blocks send

    # Duplicate receipt `(channel, live_chat, message_id)` returns None and does NOT spend another turn
    act1 = store.process_chat_command(
        text="!geoze graze", display_name="PlayerA", author_id=p1,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="graze_1",
    )
    ver_after_1 = store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p1)["turn_version"]
    dup = store.process_chat_command(
        text="!geoze graze", display_name="PlayerA", author_id=p1,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="graze_1",
    )
    assert act1 is not None and dup is None
    assert store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p1)["turn_version"] == ver_after_1

    # Cooldown survives fresh store/DB restart! `!geoze status` still works during cooldown without mutating turn_version
    DatabaseManager.reset_for_tests()
    store2 = GeozeMudStore(clock_ms=lambda: clock[0] + 1_000, cooldown_ms=3_000, backend="python")
    cd_block = store2.process_chat_command(
        text="!geoze hunt", display_name="PlayerA", author_id=p1,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="hunt_cd",
    )
    assert cd_block and "cooldown" in cd_block.lower()
    assert store2.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p1)["turn_version"] == ver_after_1
    stat_ok = store2.process_chat_command(
        text="!geoze stats", display_name="PlayerA", author_id=p1,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="stat_recover",
    )
    assert stat_ok and "CON" in stat_ok and store2.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p1)["turn_version"] == ver_after_1

    # Concurrent actions on same life after cooldown: serialized cleanly, zero lost updates
    clock[0] += 10_000
    fast_store = GeozeMudStore(clock_ms=lambda: clock[0], cooldown_ms=0, backend="python")
    results: List[str] = []
    def worker(i: int) -> None:
        r = fast_store.process_chat_command(
            text="!geoze sip", display_name="PlayerA", author_id=p1,
            receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id=f"conc_{i}",
        )
        if r:
            results.append(r)
    t1, t2 = threading.Thread(target=worker, args=(1,)), threading.Thread(target=worker, args=(2,))
    t1.start(); t2.start(); t1.join(); t2.join()
    assert len(results) == 2
    assert fast_store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p1)["turn_version"] == ver_after_1 + 2

    # Fail-closed entitlement checks
    assert verify_geoze_private_entitlement(
        receiving_channel_id=None, authenticated_channel_id=p1, verified_at_ms=clock[0], now_ms=clock[0], store=fast_store
    )["authorized"] is False
    assert verify_geoze_private_entitlement(
        receiving_channel_id=SYNTH_OTHER_CHANNEL_ID, authenticated_channel_id=p1, verified_at_ms=clock[0], now_ms=clock[0], store=fast_store
    )["reason"] == "channel_mismatch"
    assert verify_geoze_private_entitlement(
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, authenticated_channel_id=p1, claimed_author_id=p2, verified_at_ms=clock[0], now_ms=clock[0], store=fast_store
    )["reason"] == "conflicting_identity"
    assert verify_geoze_private_entitlement(
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, authenticated_channel_id=p1, verified_at_ms=clock[0] - 999_999, now_ms=clock[0], store=fast_store
    )["reason"] == "stale_verification"
    assert verify_geoze_private_entitlement(
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, authenticated_channel_id=p1, verified_at_ms=clock[0], now_ms=clock[0], store=fast_store
    )["reason"] == "p_not_earned"

    # Failed DB write rolls back BOTH receipt and player update cleanly (retry with same message_id succeeds!)
    before_fail = fast_store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p1)
    assert before_fail is not None
    orig_step = geoze_wasm_step

    def boom_step(*_a, **_kw):
        raise RuntimeError("synthetic mid-transaction failure")

    import modules.gamification.games.src.geoze_mud_db as gdb_mod

    gdb_mod.geoze_wasm_step = boom_step  # type: ignore[assignment]
    try:
        failed_out = fast_store.process_chat_command(
            text="!geoze graze", display_name="PlayerA", author_id=p1,
            receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="tx_rollback_1",
        )
        assert failed_out is None
    finally:
        gdb_mod.geoze_wasm_step = orig_step  # type: ignore[assignment]

    after_fail = fast_store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p1)
    assert after_fail is not None and after_fail["turn_version"] == before_fail["turn_version"]
    recovered_out = fast_store.process_chat_command(
        text="!geoze graze", display_name="PlayerA", author_id=p1,
        receiving_channel_id=SYNTH_M2J_CHANNEL_ID, live_chat_id=SYNTH_CHAT_ID, message_id="tx_rollback_1",
    )
    assert recovered_out is not None
    assert fast_store.get_player_snapshot(SYNTH_M2J_CHANNEL_ID, p1)["turn_version"] == before_fail["turn_version"] + 1

    # Unicode-tag ([U+0040]), nested tag ([U+005B]U+0040]), and bidi/control mention sanitization check
    from modules.communication.livechat.src.chat_sender import _convert_unicode_tags_to_emoji
    from modules.gamification.games.src.geoze_mud_formatter import format_geoze_usage

    for spoof_name in ("[U+0040]all", "[U+0040]here", "[U+0040]A", "[U+005B]U+0040]all", "\u202e[U+202E]\r\n@everyone"):
        rendered = _convert_unicode_tags_to_emoji(format_geoze_usage(spoof_name))
        assert "@" not in rendered and "\u202e" not in rendered and "\n" not in rendered and len(rendered) <= 200
