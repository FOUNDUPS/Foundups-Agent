# -*- coding: utf-8 -*-
"""WSP 78 Transactional `ModuleDB("geoze_mud")` Persistence, Channel Gate & Fail-Closed Entitlement Stub."""

from __future__ import annotations

import hashlib
import logging
import os
import sqlite3
import threading
import time
from typing import Any, Callable, Dict, Optional, Set

from modules.communication.livechat.src.persona_registry import resolve_channel_key
from modules.gamification.games.geoze.src.sfx_router import get_geoze_sfx_router
from modules.infrastructure.database.src.module_db import ModuleDB
from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channels_readonly

from .blood_games_bridge import geoze_wasm_init, geoze_wasm_step
from .geoze_mud_formatter import (
    format_geoze_npc_talk_reply, format_geoze_turn_reply, format_geoze_usage, format_geoze_view, sanitize_geoze_mention,
)
from .geoze_mud_kernel import GEOZE_CMD_LOOK, is_geoze_command, parse_geoze_command, unpack_geoze_meta, unpack_geoze_state

logger = logging.getLogger(__name__)

GEOZE_SCHEMA_VERSION = 1
GRACE_DURATION_MS = 30_000
DEFAULT_COOLDOWN_MS = 2_500
DEFAULT_ENTITLEMENT_MAX_AGE_MS = 300_000
_INVALID_IDENTITY_TOKENS = frozenset({"", "unknown", "anonymous", "none", "null", "placeholder"})


class ConcurrentTurnConflictError(RuntimeError):
    """Raised when optimistic `turn_version` CAS detects a concurrent player update."""


def _env_truthy(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "y", "on"}


def _default_clock_ms() -> int:
    return int(time.time() * 1000)


def _valid_opaque_id(val: Optional[str]) -> bool:
    s = (val or "").strip()
    return bool(s) and len(s) <= 160 and s.lower() not in _INVALID_IDENTITY_TOKENS


def get_allowed_geoze_channels() -> Set[str]:
    raw = os.getenv("GEOZE_ALLOWED_CHANNELS", "move2japan").strip().lower()
    if raw == "*":
        return {str(ch.get("key", "")).strip().lower() for ch in get_channels_readonly() if ch.get("key")}
    return {tok.strip() for tok in raw.split(",") if tok.strip()}


def is_geoze_stream_authorized(receiving_channel_id: Optional[str]) -> bool:
    """Verify `GEOZE_LIVECHAT_ENABLED` and exact `channel_id` registry resolution."""
    if not _env_truthy("GEOZE_LIVECHAT_ENABLED", "false"):
        return False
    if not _valid_opaque_id(receiving_channel_id):
        return False
    resolved_key = resolve_channel_key(channel_id=str(receiving_channel_id).strip())
    if not resolved_key:
        return False
    return resolved_key.lower() in get_allowed_geoze_channels()


def derive_player_seed(receiving_channel_id: str, author_id: str) -> int:
    digest = hashlib.sha256(f"geoze:v1:{receiving_channel_id}:{author_id}".encode("utf-8")).digest()
    seed = int.from_bytes(digest[:4], "little") & 0xFFFFFFFF
    return seed if seed != 0 else 0x30313032


def _is_integrity_duplicate(exc: BaseException) -> bool:
    if isinstance(exc, sqlite3.IntegrityError):
        return True
    name = type(exc).__name__.lower()
    msg = str(exc).lower()
    return "integrity" in name or "unique" in msg or "duplicate" in msg


class GeozeMudStore(ModuleDB):
    """WSP 78 transactional store for `!GEOZE` lives and YouTube event receipts."""

    def __init__(
        self,
        *,
        clock_ms: Optional[Callable[[], int]] = None,
        cooldown_ms: Optional[int] = None,
        backend: str = "auto",
        sfx_router: Optional[Any] = None,
    ) -> None:
        self._clock_ms = clock_ms or _default_clock_ms
        self._cooldown_override = cooldown_ms
        self._backend = backend
        self._sfx_router = sfx_router
        self._write_guard = threading.Lock()
        super().__init__("geoze_mud")

    def _effective_cooldown_ms(self) -> int:
        if self._cooldown_override is not None:
            return max(0, int(self._cooldown_override))
        try:
            return max(0, int(os.getenv("GEOZE_PLAYER_COOLDOWN_MS", str(DEFAULT_COOLDOWN_MS)).strip()))
        except ValueError:
            return DEFAULT_COOLDOWN_MS

    def _init_tables(self) -> None:
        self.create_table(
            "players",
            """
            receiving_channel_id TEXT NOT NULL,
            author_id TEXT NOT NULL,
            schema_version INTEGER NOT NULL,
            seed INTEGER NOT NULL,
            state_lo TEXT NOT NULL,
            state_hi TEXT NOT NULL,
            turn_version INTEGER NOT NULL,
            room INTEGER NOT NULL,
            hp INTEGER NOT NULL,
            max_hp INTEGER NOT NULL,
            hydration INTEGER NOT NULL,
            nutrition INTEGER NOT NULL,
            level INTEGER NOT NULL,
            xp INTEGER NOT NULL,
            p_unlocked INTEGER NOT NULL,
            grace_until_ms INTEGER NOT NULL,
            next_allowed_ms INTEGER NOT NULL,
            updated_utc_ms INTEGER NOT NULL,
            PRIMARY KEY (receiving_channel_id, author_id)
            """,
        )
        self.create_table(
            "receipts",
            """
            receiving_channel_id TEXT NOT NULL,
            live_chat_id TEXT NOT NULL,
            message_id TEXT NOT NULL,
            author_id TEXT NOT NULL,
            accepted_version INTEGER NOT NULL,
            created_utc_ms INTEGER NOT NULL,
            PRIMARY KEY (receiving_channel_id, live_chat_id, message_id)
            """,
        )

    def get_player_snapshot(self, receiving_channel_id: str, author_id: str) -> Optional[Dict[str, Any]]:
        rows = self.select(
            "players",
            "receiving_channel_id = ? AND author_id = ?",
            (receiving_channel_id, author_id),
        )
        if not rows:
            return None
        row = dict(rows[0])
        lo = int(row["state_lo"])
        hi = int(row["state_hi"])
        st = unpack_geoze_state(lo, hi)
        return {**row, "unpacked": st}

    def process_chat_command(
        self,
        *,
        text: str,
        display_name: str,
        author_id: str,
        receiving_channel_id: Optional[str],
        live_chat_id: Optional[str],
        message_id: Optional[str],
    ) -> Optional[str]:
        """Validate binding, atomically claim receipt & apply 1 deterministic GEOZE transition."""
        if not is_geoze_command(text):
            return None
        if not is_geoze_stream_authorized(receiving_channel_id):
            return None
        if not (
            _valid_opaque_id(author_id)
            and _valid_opaque_id(live_chat_id)
            and _valid_opaque_id(message_id)
        ):
            return None

        chan_id = str(receiving_channel_id).strip()
        chat_id = str(live_chat_id).strip()
        msg_id = str(message_id).strip()
        player_id = str(author_id).strip()
        kind, action_val = parse_geoze_command(text)
        if kind == "none":
            return None

        now_ms = int(self._clock_ms())
        cooldown_ms = self._effective_cooldown_ms()
        players_tbl = self._get_full_table_name("players")
        receipts_tbl = self._get_full_table_name("receipts")
        deferred_talk: Optional[tuple[Dict[str, Any], int]] = None
        deferred_view: Optional[tuple[str, Dict[str, Any], int]] = None
        committed_sfx: Optional[tuple[str, int, Optional[Dict[str, Any]], Dict[str, Any], Dict[str, Any]]] = None
        committed_reply: Optional[str] = None
        is_new_spawn = False

        with self._write_guard:
            try:
                with self.db.get_connection() as conn:
                    # 1. Atomically claim `(receiving_channel_id, live_chat_id, message_id)`
                    try:
                        conn.execute(
                            f"""
                            INSERT INTO {receipts_tbl}
                                (receiving_channel_id, live_chat_id, message_id, author_id, accepted_version, created_utc_ms)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (chan_id, chat_id, msg_id, player_id, 0, now_ms),
                        )
                    except Exception as exc:
                        if _is_integrity_duplicate(exc):
                            return None
                        raise

                    if kind == "invalid":
                        return format_geoze_usage(display_name)

                    # 2. Load or spawn `(receiving_channel_id, author_id)` life
                    existing_rows = conn.execute(
                        f"SELECT * FROM {players_tbl} WHERE receiving_channel_id = ? AND author_id = ?",
                        (chan_id, player_id),
                    ).fetchall()

                    if not existing_rows:
                        is_new_spawn = True
                        spawn_res = self._spawn_initial_player(
                            conn, players_tbl, receipts_tbl, chan_id, chat_id, msg_id,
                            player_id, display_name, kind, action_val, now_ms, cooldown_ms,
                        )
                        if isinstance(spawn_res, str):
                            return spawn_res
                        if spawn_res[0] == "view":
                            deferred_view = spawn_res[1]
                        elif spawn_res[0] == "talk":
                            deferred_talk = spawn_res[1]
                        else:
                            prev_ver, seed_val, cur_lo, cur_hi, grace_until, next_allowed = spawn_res[1]
                    else:
                        row = dict(existing_rows[0])
                        prev_ver = int(row["turn_version"])
                        seed_val = int(row["seed"])
                        cur_lo = int(row["state_lo"])
                        cur_hi = int(row["state_hi"])
                        grace_until = int(row["grace_until_ms"])
                        next_allowed = int(row["next_allowed_ms"])

                    if deferred_talk is None and deferred_view is None:
                        cur_st = unpack_geoze_state(cur_lo, cur_hi)
                        if kind == "view":
                            conn.execute(
                                f"""
                                UPDATE {receipts_tbl} SET accepted_version = ?
                                WHERE receiving_channel_id = ? AND live_chat_id = ? AND message_id = ?
                                """,
                                (prev_ver, chan_id, chat_id, msg_id),
                            )
                            others = self._count_others_in_room(conn, players_tbl, chan_id, cur_st["room"], player_id)
                            deferred_view = (str(action_val), cur_st, others)
                        elif kind == "talk":
                            if now_ms < next_allowed:
                                rem_s = max(1, (next_allowed - now_ms + 999) // 1000)
                                prefix = sanitize_geoze_mention(display_name)
                                return f"{prefix}🐻‍❄️⏳GEOZE resting claws ({rem_s}s cooldown). Type !geoze stats to inspect.".strip()
                            talk_ver = prev_ver + 1
                            cur_tk = conn.execute(
                                f"""
                                UPDATE {players_tbl}
                                SET turn_version = ?, next_allowed_ms = ?, updated_utc_ms = ?
                                WHERE receiving_channel_id = ? AND author_id = ? AND turn_version = ?
                                """,
                                (talk_ver, now_ms + cooldown_ms, now_ms, chan_id, player_id, prev_ver),
                            )
                            if cur_tk.rowcount != 1:
                                raise ConcurrentTurnConflictError("Optimistic turn_version CAS conflict on talk")
                            conn.execute(
                                f"""
                                UPDATE {receipts_tbl} SET accepted_version = ?
                                WHERE receiving_channel_id = ? AND live_chat_id = ? AND message_id = ?
                                """,
                                (talk_ver, chan_id, chat_id, msg_id),
                            )
                            others = self._count_others_in_room(conn, players_tbl, chan_id, cur_st["room"], player_id)
                            deferred_talk = (cur_st, others)

                    if deferred_talk is None and deferred_view is None:
                        cmd_code = int(action_val)
                        if cmd_code != GEOZE_CMD_LOOK and now_ms < next_allowed:
                            rem_s = max(1, (next_allowed - now_ms + 999) // 1000)
                            prefix = sanitize_geoze_mention(display_name)
                            return f"{prefix}🐻‍❄️⏳GEOZE resting claws ({rem_s}s cooldown). Type !geoze stats to inspect.".strip()

                        in_grace = 1 if now_ms < grace_until else 0
                        next_ver = prev_ver + 1 if cmd_code != GEOZE_CMD_LOOK else prev_ver
                        new_lo, new_hi, raw_meta = geoze_wasm_step(
                            cur_lo, cur_hi, seed_val, cmd_code, in_grace, next_ver, backend=self._backend,
                        )
                        meta = unpack_geoze_meta(raw_meta)
                        new_st = unpack_geoze_state(new_lo, new_hi)
                        new_grace = max(grace_until, now_ms + GRACE_DURATION_MS) if meta["grace_renewed"] else grace_until
                        new_next_allowed = (now_ms + cooldown_ms) if meta["turn_consumed"] else next_allowed
                        final_ver = (prev_ver + 1) if (meta["turn_consumed"] or meta["grace_renewed"]) else prev_ver

                        cur = conn.execute(
                            f"""
                            UPDATE {players_tbl}
                            SET state_lo = ?, state_hi = ?, turn_version = ?,
                                room = ?, hp = ?, max_hp = ?, hydration = ?, nutrition = ?,
                                level = ?, xp = ?, p_unlocked = ?, grace_until_ms = ?,
                                next_allowed_ms = ?, updated_utc_ms = ?
                            WHERE receiving_channel_id = ? AND author_id = ? AND turn_version = ?
                            """,
                            (
                                str(new_lo), str(new_hi), final_ver,
                                new_st["room"], new_st["hp"], new_st["max_hp"],
                                new_st["hydration"], new_st["nutrition"],
                                new_st["level"], new_st["xp"], int(new_st["p_unlocked"]),
                                new_grace, new_next_allowed, now_ms,
                                chan_id, player_id, prev_ver,
                            ),
                        )
                        if cur.rowcount != 1:
                            raise ConcurrentTurnConflictError("Optimistic turn_version CAS conflict")

                        conn.execute(
                            f"""
                            UPDATE {receipts_tbl} SET accepted_version = ?
                            WHERE receiving_channel_id = ? AND live_chat_id = ? AND message_id = ?
                            """,
                            (final_ver, chan_id, chat_id, msg_id),
                        )
                        others = self._count_others_in_room(conn, players_tbl, chan_id, new_st["room"], player_id)
                        committed_sfx = (
                            f"{chan_id}:{chat_id}:{msg_id}",
                            final_ver,
                            None if is_new_spawn else cur_st,
                            new_st,
                            meta,
                        )
                        committed_reply = format_geoze_turn_reply(
                            display_name, new_st, meta, others_in_room=others, prev_st=cur_st,
                        )
            except Exception as exc:
                logger.error("[GEOZE] Atomic transaction rolled back: %s", type(exc).__name__)
                return None

        return self._finish_post_lock_dispatch(
            display_name, action_val, deferred_view, committed_sfx, committed_reply, deferred_talk
        )

    def _spawn_initial_player(
        self, conn: Any, players_tbl: str, receipts_tbl: str, chan_id: str, chat_id: str,
        msg_id: str, player_id: str, display_name: str, kind: str, action_val: Any,
        now_ms: int, cooldown_ms: int,
    ) -> Any:
        seed = derive_player_seed(chan_id, player_id)
        lo0, hi0 = geoze_wasm_init(seed, backend=self._backend)
        st0 = unpack_geoze_state(lo0, hi0)
        grace0 = now_ms + GRACE_DURATION_MS
        init_next_allowed = (now_ms + cooldown_ms) if kind == "talk" else now_ms
        conn.execute(
            f"INSERT INTO {players_tbl} (receiving_channel_id, author_id, schema_version, seed, "
            "state_lo, state_hi, turn_version, room, hp, max_hp, hydration, nutrition, level, xp, "
            "p_unlocked, grace_until_ms, next_allowed_ms, updated_utc_ms) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (chan_id, player_id, GEOZE_SCHEMA_VERSION, seed, str(lo0), str(hi0), 1, st0["room"], st0["hp"],
             st0["max_hp"], st0["hydration"], st0["nutrition"], st0["level"], st0["xp"], int(st0["p_unlocked"]),
             grace0, init_next_allowed, now_ms),
        )
        conn.execute(
            f"UPDATE {receipts_tbl} SET accepted_version = ? WHERE receiving_channel_id = ? AND live_chat_id = ? AND message_id = ?",
            (1, chan_id, chat_id, msg_id),
        )
        others = self._count_others_in_room(conn, players_tbl, chan_id, st0["room"], player_id)
        if kind == "view":
            return ("view", (str(action_val), st0, others))
        if kind == "talk":
            return ("talk", (st0, others))
        if int(action_val) == GEOZE_CMD_LOOK:
            _, _, meta0 = geoze_wasm_step(lo0, hi0, seed, GEOZE_CMD_LOOK, 1, 1, backend=self._backend)
            return format_geoze_turn_reply(display_name, st0, unpack_geoze_meta(meta0), others_in_room=others)
        return ("step", (1, seed, lo0, hi0, grace0, now_ms))

    def _finish_post_lock_dispatch(
        self, display_name: str, action_val: Any,
        deferred_view: Optional[tuple[str, Dict[str, Any], int]],
        committed_sfx: Optional[tuple[str, int, Optional[Dict[str, Any]], Dict[str, Any], Dict[str, Any]]],
        committed_reply: Optional[str],
        deferred_talk: Optional[tuple[Dict[str, Any], int]],
    ) -> Optional[str]:
        if deferred_view is not None:
            v_mode, v_st, v_others = deferred_view
            return format_geoze_view(v_mode, display_name, v_st, v_others, sfx_router=self._sfx_router)
        if committed_sfx is not None:
            r_key, f_ver, prev_sfx_st, new_sfx_st, sfx_meta = committed_sfx
            try:
                router = self._sfx_router if self._sfx_router is not None else get_geoze_sfx_router()
                router.emit_committed_turn(
                    receipt_key=r_key, turn_version=f_ver, prev_state=prev_sfx_st, new_state=new_sfx_st, meta=sfx_meta,
                )
            except Exception as exc:
                logger.debug("[GEOZE] Post-commit SFX dispatch skipped: %s", type(exc).__name__)
            return committed_reply
        assert deferred_talk is not None
        st_talk, others_talk = deferred_talk
        return format_geoze_npc_talk_reply(display_name, st_talk, str(action_val), others_in_room=others_talk)

    @staticmethod
    def _count_others_in_room(
        conn: Any, players_tbl: str, chan_id: str, room: int, exclude_player_id: str,
    ) -> int:
        rows = conn.execute(
            f"""
            SELECT COUNT(*) AS cnt FROM {players_tbl}
            WHERE receiving_channel_id = ? AND room = ? AND author_id != ? AND hp > 0
            """,
            (chan_id, int(room), exclude_player_id),
        ).fetchall()
        return int(rows[0]["cnt"]) if rows else 0


def verify_geoze_private_entitlement(
    *,
    receiving_channel_id: Optional[str],
    authenticated_channel_id: Optional[str],
    claimed_author_id: Optional[str] = None,
    verified_at_ms: Optional[int] = None,
    now_ms: Optional[int] = None,
    max_age_ms: int = DEFAULT_ENTITLEMENT_MAX_AGE_MS,
    store: Optional[GeozeMudStore] = None,
) -> Dict[str, Any]:
    """Fail-closed private GEOZE browser-chapter entitlement stub (`P` unlock -> 0 QTarra keys)."""
    deny = lambda reason: {"authorized": False, "reason": reason, "game": "geoze", "qtarra_keys": 0}
    if not _valid_opaque_id(receiving_channel_id):
        return deny("missing_receiving_channel")
    resolved_key = resolve_channel_key(channel_id=str(receiving_channel_id).strip())
    if not resolved_key or resolved_key.lower() not in get_allowed_geoze_channels():
        return deny("channel_mismatch")
    if not _valid_opaque_id(authenticated_channel_id):
        return deny("missing_identity")
    auth_id = str(authenticated_channel_id).strip()
    if claimed_author_id is not None:
        if not _valid_opaque_id(claimed_author_id) or str(claimed_author_id).strip() != auth_id:
            return deny("conflicting_identity")
    if verified_at_ms is None or not isinstance(verified_at_ms, int):
        return deny("unverified_timestamp")
    cur_ms = int(now_ms if now_ms is not None else _default_clock_ms())
    age = cur_ms - verified_at_ms
    if age < 0 or age > max(1, int(max_age_ms)):
        return deny("stale_verification")

    active_store = store or get_geoze_mud_store()
    snap = active_store.get_player_snapshot(str(receiving_channel_id).strip(), auth_id)
    if not snap or int(snap.get("p_unlocked", 0)) != 1:
        return deny("p_not_earned")
    return {
        "authorized": True,
        "reason": "p_verified",
        "game": "geoze",
        "channel_key": resolved_key.lower(),
        "geoze_level": int(snap.get("level", 1)),
        "qtarra_keys": 0,
    }


_store_singleton: Optional[GeozeMudStore] = None
_store_lock = threading.Lock()


def get_geoze_mud_store() -> GeozeMudStore:
    global _store_singleton
    with _store_lock:
        if _store_singleton is None:
            _store_singleton = GeozeMudStore()
        return _store_singleton


def reset_geoze_mud_store_for_tests() -> None:
    global _store_singleton
    with _store_lock:
        _store_singleton = None
