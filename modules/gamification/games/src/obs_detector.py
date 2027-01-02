# -*- coding: utf-8 -*-
"""OBS Studio Runtime Detector for LiveChat Arcade Visual vs Text/Mind Game Gating.

When 012 is NOT running OBS (`obs64.exe` / `obs32.exe` or OBS WebSocket `127.0.0.1:4455`),
only pure text & Mind-Voice games (`/chess`, `/mindchess`, `/checkers`, `/mindcheckers`,
`/ttt`, `/nim`, `/rps`) are playable in YouTube LiveChat, while visual-overlay-dependent
games (`/c4`, `/connect4`, `/othello`, `/reversi`) steer players to the active text/mind games.

WSP Compliance: WSP 3, WSP 62 (<500 LOC), WSP 91 (CREATE_NO_WINDOW, bounded timeout, zero side effects).
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from typing import Tuple

TEXT_MIND_GAMES: frozenset[str] = frozenset({"chess", "checkers", "ttt", "nim", "rps"})
OBS_VISUAL_REQUIRED_GAMES: frozenset[str] = frozenset({"connect4", "othello"})

_CACHE_TTL_SEC = 15.0
_obs_cache: Tuple[float, bool] = (0.0, False)


def reset_obs_detector_cache() -> None:
    global _obs_cache
    _obs_cache = (0.0, False)


def _probe_obs_websocket_port(port: int) -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.2)
            return sock.connect_ex(("127.0.0.1", port)) == 0
    except OSError:
        return False


def _probe_obs_process_windows() -> bool:
    if not sys.platform.startswith("win"):
        return False
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    for exe_name in ("obs64.exe", "obs32.exe"):
        try:
            proc = subprocess.run(
                ["tasklist", "/FI", f"IMAGENAME eq {exe_name}", "/NH"],
                capture_output=True,
                text=True,
                timeout=1.5,
                creationflags=creationflags,
                check=False,
            )
            if exe_name.lower() in (proc.stdout or "").lower():
                return True
        except Exception:
            continue
    return False


def is_obs_running(*, force_refresh: bool = False) -> bool:
    """Return True when OBS Studio is detected running locally (or overridden via `YT_OBS_ACTIVE`)."""
    raw_override = os.getenv("YT_OBS_ACTIVE", "").strip().lower()
    if raw_override in {"1", "true", "yes", "on"}:
        return True
    if raw_override in {"0", "false", "no", "off"}:
        return False

    # Keep hermetic offline pytest runs deterministic unless YT_OBS_ACTIVE is set explicitly.
    if "PYTEST_CURRENT_TEST" in os.environ:
        return True

    global _obs_cache
    now = time.monotonic()
    cached_ts, cached_val = _obs_cache
    if not force_refresh and cached_ts > 0.0 and (now - cached_ts) < _CACHE_TTL_SEC:
        return cached_val

    try:
        ws_port = int(os.getenv("YT_OBS_PORT", "4455") or "4455")
    except ValueError:
        ws_port = 4455

    detected = _probe_obs_websocket_port(ws_port) or _probe_obs_process_windows()
    _obs_cache = (now, detected)
    return detected


def is_game_allowed_for_obs_state(game_type: str) -> Tuple[bool, str]:
    """Check whether `game_type` is available under the current OBS state."""
    gtype = (game_type or "").strip().lower()
    if gtype in TEXT_MIND_GAMES or is_obs_running():
        return True, ""
    if gtype in OBS_VISUAL_REQUIRED_GAMES:
        return (
            False,
            "📺 OBS stream overlay is OFFLINE — visual grid games (/c4, /othello) are paused! "
            "Play text & Duke-Voice Mind games now: /chess, /checkers, /ttt, /nim, or /rps!",
        )
    return True, ""
