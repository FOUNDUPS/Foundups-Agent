# -*- coding: utf-8 -*-
"""Game Manager — Orchestrates 7 Blood v0.0.26 WASM LiveChat Arcade & Mind Board Games.

Supported Games (2-player viewer vs viewer AND 1-player vs `0102` Blood WASM AI):
  1. `chess`    — Mind Chess (`ChessEngine` + Blood WASM + Duke/Quake PC speaker voice)
  2. `checkers` — Mind Checkers (`CheckersEngine` + jump/king AI + Duke/Quake PC speaker voice)
  3. `connect4` — 7x6 Gravity Connect-4 (`Connect4Engine` + 4-ply Alpha-Beta AI)
  4. `ttt`      — 3x3 Tic-Tac-Toe (`TicTacToeEngine` + unbeatable Minimax AI)
  5. `othello`  — 8x8 Reversi / Othello (`OthelloEngine` + Corner-Weighted AI)
  6. `nim`      — 21-Stones Mind Duel (`NimEngine` + `mod 4` optimal AI)
  7. `rps`      — Rock-Paper-Scissors (`resolve_rps_vs_ai` Markov counter AI)
"""

from __future__ import annotations

import json, logging, os, random, threading, time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .mind_game_announcer import (
    MIND_GAMES,
    announce_ai_game_start,
    announce_mind_game_start,
    announce_mind_illegal_move,
    announce_mind_move_removed,
    announce_mind_turn,
    build_turn_step_payload,
)

logger = logging.getLogger(__name__)
AI_USER_ID, AI_DISPLAY_NAME, STALE_GAME_TIMEOUT_SEC = "0102_BLOOD_AI", "0102", 900.0
GAME_ORDER = ("chess", "checkers", "connect4", "ttt", "othello", "nim")
GAME_HINTS = {
    "chess": "/chess e2e4 | /chess mind | /chess remove",
    "checkers": "/checkers b3c4 | /checkers mind | /checkers remove",
    "connect4": "/c4 4 (column 1-7)",
    "ttt": "/ttt 5 (cell 1-9)",
    "othello": "/othello d3 (square a1-h8)",
    "nim": "/nim 2 (take 1-3 stones)",
}


def _resolve_state_dir() -> Optional[Path]:
    override = os.getenv("YT_GAMES_STATE_DIR", "").strip()
    if os.getenv("PYTHON_DOTENV_DISABLED") == "1" or "PYTEST_CURRENT_TEST" in os.environ:
        return Path(override) if override else None
    return Path(override) if override else (Path(__file__).resolve().parents[4] / ".data" / "livechat_games")


@dataclass
class GameState:
    game_type: str; white_player: str; black_player: str; white_id: str; black_id: str
    current_turn: str; board_fen: str; moves: list; started_at: str; status: str
    last_move: str = ""; chat_board: str = ""; updated_ts: float = field(default_factory=time.time)
    board_history: List[str] = field(default_factory=list); captures_count: int = 0
    turn_history: List[str] = field(default_factory=list); captures_history: List[int] = field(default_factory=list)


class GameManager:
    """Manages active 2-player & vs-0102 AI games, Mind Chess/Checkers history, and voice callouts."""

    def __init__(self, *, voice_announcer: Any = None) -> None:
        self._lock = threading.Lock()
        self._waiting: Dict[str, Optional[Tuple[str, str]]] = {g: None for g in GAME_ORDER}
        self._active: Dict[str, Optional[GameState]] = {g: None for g in GAME_ORDER}
        self._rps_history: Dict[str, List[int]] = {}
        self._rps_stats: Dict[str, Dict[str, int]] = {}
        self._engines: Dict[str, Any] = {}
        self._voice_announcer = voice_announcer

    @property
    def _active_chess(self) -> Optional[GameState]:
        return self._active["chess"]

    @property
    def _active_checkers(self) -> Optional[GameState]:
        return self._active["checkers"]

    def _get_engine(self, game_type: str) -> Any:
        if game_type not in self._engines:
            if game_type == "chess":
                from .chess_engine import ChessEngine; self._engines[game_type] = ChessEngine()
            elif game_type == "checkers":
                from .checkers_engine import CheckersEngine; self._engines[game_type] = CheckersEngine()
            elif game_type == "connect4":
                from .arcade_engines import Connect4Engine; self._engines[game_type] = Connect4Engine()
            elif game_type == "ttt":
                from .arcade_engines import TicTacToeEngine; self._engines[game_type] = TicTacToeEngine()
            elif game_type == "othello":
                from .arcade_engines import OthelloEngine; self._engines[game_type] = OthelloEngine()
            elif game_type == "nim":
                from .arcade_engines import NimEngine; self._engines[game_type] = NimEngine()
            else:
                raise ValueError(f"Unsupported game_type: {game_type}")
        return self._engines[game_type]

    def _expire_if_stale(self, game_type: str) -> None:
        g = self._active.get(game_type)
        if g is not None and (time.time() - g.updated_ts) > STALE_GAME_TIMEOUT_SEC:
            self._active[game_type] = None

    def join_game(
        self, game_type: str, username: str, user_id: str, *, vs_ai: bool = False, force_new: bool = False,
    ) -> Dict[str, Any]:
        started_payload: Optional[Dict[str, Any]] = None
        with self._lock:
            self._expire_if_stale(game_type)
            active = self._active.get(game_type)
            if active is not None:
                in_this = user_id in (active.white_id, active.black_id)
                if force_new and (in_this or active.black_id == AI_USER_ID):
                    self._active[game_type] = None
                elif in_this:
                    return {"status": "already_playing", "message": f"@{username} you're already in {game_type}! ({GAME_HINTS[game_type]} or !resign)"}
                else:
                    return {"status": "game_in_progress", "message": f"@{username} a {game_type} game ({active.white_player} vs {active.black_player}) is in progress!"}

            if vs_ai:
                self._waiting[game_type] = None
                started_payload = self._start_match_locked(game_type, (username, user_id), (AI_DISPLAY_NAME, AI_USER_ID), human_first=True)
            else:
                waiting = self._waiting.get(game_type)
                if waiting is not None and waiting[1] == user_id:
                    return {"status": "already_waiting", "message": f"@{username} you're already waiting for an opponent... (or type /{game_type} ai to battle 0102!)"}
                if waiting is None:
                    self._waiting[game_type] = (username, user_id)
                    cmd = "/c4" if game_type == "connect4" else f"/{game_type}"
                    return {"status": "waiting", "message": f"@{username} waiting for opponent... Type {cmd} to join (or {cmd} ai vs 0102)!"}
                p1, p2 = waiting, (username, user_id)
                self._waiting[game_type] = None
                started_payload = self._start_match_locked(game_type, p1, p2, human_first=False)

        if started_payload:
            g = started_payload["game"]
            if vs_ai:
                started_payload["voice"] = announce_ai_game_start(
                    game_type, username, announcer=self._voice_announcer
                )
            elif game_type in MIND_GAMES:
                started_payload["voice"] = announce_mind_game_start(
                    game_type, g.white_player, g.black_player, announcer=self._voice_announcer
                )
        return started_payload

    def _start_match_locked(
        self, game_type: str, p1: Tuple[str, str], p2: Tuple[str, str], *, human_first: bool
    ) -> Dict[str, Any]:
        players = [p1, p2]
        if not human_first:
            random.shuffle(players)
        white, black = players
        engine = self._get_engine(game_type)
        init_board = engine.new_game()
        chat_preview = engine.compact_chat_board(init_board) if hasattr(engine, "compact_chat_board") else ""
        game = GameState(
            game_type=game_type, white_player=white[0], black_player=black[0],
            white_id=white[1], black_id=black[1], current_turn="white",
            board_fen=init_board, moves=[], started_at=datetime.now().isoformat(),
            status="active", chat_board=chat_preview, board_history=[init_board],
            turn_history=["white"], captures_history=[0],
        )
        self._active[game_type] = game
        self._persist_state(game)
        p1_label = "X" if game_type == "ttt" else ("🔴" if game_type == "connect4" else ("black" if game_type == "othello" else "white"))
        p2_label = "O" if game_type == "ttt" else ("🟡" if game_type == "connect4" else ("white" if game_type == "othello" else "black"))
        title = f"MIND {game_type.upper()}" if game_type in MIND_GAMES else game_type.upper()
        return {
            "status": "started",
            "message": f"🧠 GAME ON ({title})! @{white[0]} ({p1_label}) vs @{black[0]} ({p2_label}) | @{white[0]} your move! ({GAME_HINTS[game_type]})",
            "game": game,
        }

    def join_chess(self, username: str, user_id: str, *, vs_ai: bool = False, force_new: bool = False) -> Dict[str, Any]:
        return self.join_game("chess", username, user_id, vs_ai=vs_ai, force_new=force_new)

    def join_checkers(self, username: str, user_id: str, *, vs_ai: bool = False, force_new: bool = False) -> Dict[str, Any]:
        return self.join_game("checkers", username, user_id, vs_ai=vs_ai, force_new=force_new)

    def _find_game_for_user_locked(self, user_id: str, preferred_type: Optional[str] = None) -> Optional[GameState]:
        if preferred_type:
            return self._active.get(preferred_type)
        for gtype in GAME_ORDER:
            g = self._active.get(gtype)
            if g is not None and user_id in (g.white_id, g.black_id):
                return g
        return next((self._active[g] for g in GAME_ORDER if self._active.get(g) is not None), None)

    def make_move(self, username: str, user_id: str, move: str, *, game_type: Optional[str] = None) -> Dict[str, Any]:
        voice_steps: List[Dict[str, Any]] = []
        gtype_used: Optional[str] = None
        captures_total = 0
        out_payload: Dict[str, Any] = {}
        illegal_actor: Optional[str] = None

        with self._lock:
            game = self._find_game_for_user_locked(user_id, preferred_type=game_type)
            if game is None:
                return {"status": "no_game", "message": f"@{username} no active game! Type /chess, /checkers, /c4, /ttt, /othello, /nim, or /rps."}
            gtype_used = game.game_type
            is_white, is_black = (user_id == game.white_id), (user_id == game.black_id)
            if not (is_white or is_black):
                return {"status": "not_playing", "message": f"@{username} you're not in this {game.game_type} game!"}

            player_color = "white" if is_white else "black"
            if game.current_turn != player_color:
                opp_name = game.white_player if game.current_turn == "white" else game.black_player
                return {"status": "not_your_turn", "message": f"@{username} wait your turn! It's @{opp_name}'s move."}

            step_out = self._apply_single_turn_locked(game, move, player_color)
            if step_out["status"] == "invalid_move":
                illegal_actor, out_payload = username, step_out
            else:
                voice_steps.append(step_out["voice_step"])
                out_payload = step_out
                if step_out["status"] == "moved":
                    human_desc, ai_descs = step_out["chat_step"], []
                    for _ in range(16):
                        next_id = game.white_id if game.current_turn == "white" else game.black_id
                        if next_id != AI_USER_ID or game.status != "active":
                            break
                        ai_move = self._pick_ai_move_locked(game)
                        if not ai_move:
                            break
                        ai_out = self._apply_single_turn_locked(game, ai_move, game.current_turn)
                        voice_steps.append(ai_out["voice_step"])
                        ai_descs.append(str(ai_out.get("chat_step") or ai_move))
                        if ai_out["status"] in {"checkmate", "win", "draw"}:
                            ai_out["message"] = f"You: {human_desc} -> 🤖0102: {' -> '.join(ai_descs)} | {ai_out['message']}"
                            out_payload = ai_out
                            break
                    if ai_descs and out_payload.get("status") == "moved":
                        board_hint = f" | {game.chat_board}" if game.chat_board and game.game_type != "chess" else ""
                        out_payload = {
                            "status": "moved",
                            "move_label": step_out["move_label"],
                            "message": f"You: {human_desc} -> 🤖0102: {' -> '.join(ai_descs)}{board_hint} | @{username} your move!",
                        }
                captures_total = game.captures_count

        if gtype_used in MIND_GAMES:
            if illegal_actor:
                out_payload["voice"] = announce_mind_illegal_move(gtype_used, illegal_actor, announcer=self._voice_announcer)
            elif voice_steps:
                out_payload["voice"] = announce_mind_turn(
                    gtype_used, voice_steps, capture_count=captures_total, announcer=self._voice_announcer
                )
        return out_payload

    def _pick_ai_move_locked(self, game: GameState) -> Optional[str]:
        engine = self._get_engine(game.game_type)
        if game.game_type == "chess":
            return engine.pick_ai_move(game.board_fen, depth=2)
        if game.game_type == "checkers":
            return engine.pick_ai_move(game.board_fen, is_white_turn=(game.current_turn == "white"))
        if hasattr(engine, "pick_ai_move"):
            return engine.pick_ai_move(game.board_fen, ai_player=(1 if game.current_turn == "white" else 2))
        return None

    def _apply_single_turn_locked(self, game: GameState, move: str, player_color: str) -> Dict[str, Any]:
        engine = self._get_engine(game.game_type)
        if game.game_type == "chess":
            result = engine.make_move(game.board_fen, move)
        elif game.game_type == "checkers":
            result = engine.make_move(game.board_fen, move, expected_color=player_color)
        else:
            result = engine.make_move(game.board_fen, move, player=(1 if player_color == "white" else 2))

        actor = game.white_player if player_color == "white" else game.black_player
        defender = game.black_player if player_color == "white" else game.white_player
        if not result.get("valid"):
            return {"status": "invalid_move", "message": f"@{actor} invalid move '{move}'! {result.get('error', 'Try again.')}"}

        move_label = str(result.get("move_san") or move)
        game.board_fen = result["board"]
        game.board_history.append(game.board_fen)
        game.moves.append(move_label)
        game.last_move = move_label
        game.updated_ts = time.time()
        if result.get("captured_piece"):
            game.captures_count += 1
        if hasattr(engine, "compact_chat_board"):
            game.chat_board = engine.compact_chat_board(game.board_fen)
        if not result.get("pass_turn"):
            game.current_turn = "black" if game.current_turn == "white" else "white"
        game.turn_history.append(game.current_turn)
        game.captures_history.append(game.captures_count)

        winner_slot = result.get("winner_slot") or result.get("winner") or player_color
        winner = game.white_player if winner_slot == "white" else game.black_player
        loser = game.black_player if winner_slot == "white" else game.white_player
        chat_step, voice_step = build_turn_step_payload(
            result=result, move_label=move_label, actor=actor, defender=defender, winner=winner, loser=loser
        )

        if result.get("checkmate"):
            game.status, voice_step["status"] = f"{player_color}_wins", "checkmate"
            self._persist_state(game); self._active[game.game_type] = None
            return {"status": "checkmate", "move_label": move_label, "chat_step": chat_step, "voice_step": voice_step, "message": f"💀 CHECKMATE! @{winner} defeats @{loser} ({chat_step})! GG!"}

        if result.get("stalemate") or result.get("draw"):
            game.status, voice_step["status"] = "draw", "draw"
            self._persist_state(game); self._active[game.game_type] = None
            return {"status": "draw", "move_label": move_label, "chat_step": chat_step, "voice_step": voice_step, "message": f"DRAW ({game.game_type.upper()})! @{game.white_player} vs @{game.black_player} — well played!"}

        if result.get("no_pieces") or result.get("win"):
            game.status, voice_step["status"] = f"{winner_slot}_wins", "win"
            self._persist_state(game); self._active[game.game_type] = None
            return {"status": "win", "move_label": move_label, "chat_step": chat_step, "voice_step": voice_step, "message": f"🏆 @{winner} WINS {game.game_type.upper()} over @{loser} ({chat_step})!"}

        self._persist_state(game)
        next_player = game.white_player if game.current_turn == "white" else game.black_player
        board_snip = f" [{game.chat_board}]" if game.chat_board and game.game_type in ("checkers", "ttt", "nim", "othello") else ""
        return {"status": "moved", "move_label": move_label, "chat_step": chat_step, "voice_step": voice_step, "message": f"{chat_step}{board_snip} | @{next_player} your move!"}

    def undo_move(self, username: str, user_id: str, *, game_type: Optional[str] = None) -> Dict[str, Any]:
        removed: List[str] = []
        turn_player, target_gtype = "", ""
        with self._lock:
            game = self._find_game_for_user_locked(user_id, preferred_type=game_type)
            if game is None:
                return {"status": "no_game", "message": f"@{username} no active game to remove a move from!"}
            if user_id not in (game.white_id, game.black_id):
                return {"status": "not_playing", "message": f"@{username} only active players can remove a move!"}
            if not game.moves or len(game.board_history) < 2:
                return {"status": "nothing_to_undo", "message": f"@{username} no moves recorded yet to remove!"}

            if len(game.turn_history) < len(game.board_history):
                game.turn_history = ["white"] + ["black" if i % 2 == 1 else "white" for i in range(1, len(game.board_history))]
            if len(game.captures_history) < len(game.board_history):
                game.captures_history = [0] * (len(game.board_history) - 1) + [game.captures_count]

            vs_ai = AI_USER_ID in (game.white_id, game.black_id)
            human_color = "white" if user_id == game.white_id else "black"
            while len(game.board_history) > 1 and game.moves:
                removed.append(str(game.moves.pop()))
                game.board_history.pop()
                game.turn_history.pop()
                game.captures_history.pop()
                if not vs_ai or game.turn_history[-1] == human_color:
                    break

            removed.reverse()
            game.board_fen = game.board_history[-1]
            game.current_turn = game.turn_history[-1]
            game.captures_count = game.captures_history[-1]
            game.last_move = game.moves[-1] if game.moves else ""
            game.updated_ts = time.time()
            engine = self._get_engine(game.game_type)
            if hasattr(engine, "compact_chat_board"):
                game.chat_board = engine.compact_chat_board(game.board_fen)
            self._persist_state(game)
            turn_player = game.white_player if game.current_turn == "white" else game.black_player
            target_gtype = game.game_type

        res: Dict[str, Any] = {"status": "move_removed", "removed_moves": removed, "message": f"⏪ MOVE REMOVED ({', '.join(removed)})! @{turn_player} your move!"}
        if target_gtype in MIND_GAMES:
            res["voice"] = announce_mind_move_removed(target_gtype, username, removed, turn_player, announcer=self._voice_announcer)
        return res

    def get_mind_board(self, username: str, game_type: Optional[str] = None, *, user_id: str = "") -> Dict[str, Any]:
        with self._lock:
            game = self._find_game_for_user_locked(user_id, preferred_type=game_type) if game_type else None
            if game is None and not game_type:
                if user_id:
                    for mg in MIND_GAMES:
                        cand = self._active.get(mg)
                        if cand is not None and user_id in (cand.white_id, cand.black_id):
                            game = cand
                            break
                if game is None:
                    game = self._active.get("chess") or self._active.get("checkers")
            if game is None:
                return {"status": "no_game", "message": f"@{username} no active Mind Chess or Mind Checkers game!"}
            engine = self._get_engine(game.game_type)
            summary = engine.mind_board_summary(game.board_fen) if hasattr(engine, "mind_board_summary") else game.chat_board
            turn = game.white_player if game.current_turn == "white" else game.black_player
            return {"status": "mind_board", "message": f"{summary} | @{turn} to move"}

    def play_rps(self, username: str, user_id: str, choice: str) -> Dict[str, Any]:
        from .arcade_engines import resolve_rps_vs_ai

        with self._lock:
            hist = self._rps_history.setdefault(user_id, [])
            res = resolve_rps_vs_ai(choice, hist)
            if not res["valid"]:
                return {"status": "invalid_move", "message": f"@{username} {res['error']}"}
            st = self._rps_stats.setdefault(user_id, {"W": 0, "L": 0, "D": 0})
            st[{"WIN": "W", "LOSS": "L", "DRAW": "D"}[res["outcome"]]] += 1
            tag = "🔥 YOU WIN!" if res["outcome"] == "WIN" else ("🤖 0102 WINS!" if res["outcome"] == "LOSS" else "⚡ TIE!")
            return {"status": "rps_done", "message": f"@{username} {res['human_label']} vs 0102 {res['ai_label']} -> {tag} ({st['W']}W-{st['L']}L-{st['D']}D)"}

    def resign(self, username: str, user_id: str, *, game_type: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            target_type = next((g for g in ([game_type] if game_type in GAME_ORDER else GAME_ORDER) if self._active.get(g) is not None and user_id in (self._active[g].white_id, self._active[g].black_id)), None)
            if target_type is None:
                for gtype in GAME_ORDER:
                    w = self._waiting.get(gtype)
                    if w is not None and w[1] == user_id:
                        self._waiting[gtype] = None
                        return {"status": "left_queue", "message": f"@{username} left the {gtype} queue."}
                return {"status": "no_game", "message": f"@{username} you're not in a game!"}
            game = self._active[target_type]
            assert game is not None
            winner = game.black_player if user_id == game.white_id else game.white_player
            game.status = "resigned"
            self._persist_state(game); self._active[target_type] = None
            return {"status": "resigned", "message": f"@{username} resigned {target_type}! @{winner} wins!"}

    def get_board(self, username: str, game_type: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            game = self._active.get(game_type) if game_type in GAME_ORDER else next((self._active[g] for g in GAME_ORDER if self._active.get(g) is not None), None)
            if game is None:
                return {"status": "no_game", "message": f"@{username} no active game! Type /games to play."}
            engine = self._get_engine(game.game_type)
            board_text = engine.board_to_text(game.board_fen) if hasattr(engine, "board_to_text") else game.chat_board
            chat_line = engine.mind_board_summary(game.board_fen) if hasattr(engine, "mind_board_summary") else (engine.compact_chat_board(game.board_fen) if hasattr(engine, "compact_chat_board") else "")
            turn = game.white_player if game.current_turn == "white" else game.black_player
            return {"status": "board", "message": f"{game.game_type.upper()} | {game.white_player} vs {game.black_player} | @{turn}'s turn" + (f" | {chat_line}" if chat_line else ""), "board": board_text}

    def _persist_state(self, game: GameState) -> None:
        state_dir = _resolve_state_dir()
        if state_dir is None:
            return
        try:
            state_dir.mkdir(parents=True, exist_ok=True)
            payload = json.dumps(asdict(game), indent=2, ensure_ascii=False)
            (state_dir / f"{game.game_type}_state.json").write_text(payload, encoding="utf-8")
            (state_dir / "arcade_state.json").write_text(payload, encoding="utf-8")
        except OSError as exc:
            logger.debug("[GAMES] State persist skipped: %s", exc)


_game_manager: Optional[GameManager] = None
_manager_lock = threading.Lock()


def get_game_manager() -> GameManager:
    global _game_manager
    with _manager_lock:
        if _game_manager is None:
            _game_manager = GameManager()
        return _game_manager
