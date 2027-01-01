# -*- coding: utf-8 -*-
"""Zero-Net-Line-Growth `main.py` CLI & YouTube DAE Delegation Hook (`O2ING-SIGNAL-ARTIFACT-20261227#S04`).

Keeps root `main.py` strictly under its `WSP_62` no-growth line ceiling while providing:
  - `start_youtube_dae_o2ing_sidecar(dae, enable_o2ing=...)`
  - `stop_youtube_dae_o2ing_sidecar(o2ing_monitor)`
  - `try_dispatch_o2ing_cli(argv)` supporting:
      `--o2ing-start` (`O2ING_START`)
      `--o2ing-end` (`O2ING_END`)
      `--o2ing-mark <marker_type>` (`--o2ing-note <text>`)
      `--o2ing-summary`
      `--o2ing-replay` (executes deterministic 7-scenario replay & prints audit receipt)
      `--o2ing-reconcile-chat <session_dir> <chat_json_path>` (Stage-2 internal chat log alignment)

WSP Compliance:
  - WSP 62: Modular file <= 500 lines; zero-net-line-growth delegation from `main.py`.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import sys
from typing import Any, List, Optional

logger = logging.getLogger(__name__)

O2ING_CLI_FLAGS = frozenset({
    "--o2ing-start",
    "--o2ing-end",
    "--o2ing-mark",
    "--o2ing-summary",
    "--o2ing-replay",
    "--o2ing-reconcile-chat",
})


async def start_youtube_dae_o2ing_sidecar(dae: Any, *, enable_o2ing: bool = False) -> Optional[Any]:
    """Attach and start `O2ingEvidenceMonitor` + 7-layer `O2ingDefensiveSidecar` on `AutoModeratorDAE`."""
    if os.getenv("YT_O2ING_MONITOR_ENABLED", "true").strip().lower() not in {"1", "true", "yes", "on"}:
        return None
    try:
        from .o2ing_evidence_monitor import O2ingEvidenceMonitor

        mon = O2ingEvidenceMonitor(dae=dae, auto_start_o2ing=enable_o2ing)
        dae.o2ing_monitor = mon
        await mon.start()
        state_lbl = "ON (ARMED)" if mon.o2ing_active else "DORMANT_SENTINEL (EVENT-TRIGGERED)"
        print(f"[O2ING] Defensive 7-layer evidence sidecar READY ({state_lbl})")
        return mon
    except Exception as exc:
        logger.warning("[O2ING] Evidence sidecar unavailable (continuing daemon): %s", exc)
        return None


async def stop_youtube_dae_o2ing_sidecar(o2ing_monitor: Optional[Any]) -> None:
    if o2ing_monitor is None:
        return
    try:
        await o2ing_monitor.stop()
    except Exception as exc:
        logger.debug("[O2ING] Sidecar shutdown warning: %s", exc)


def try_dispatch_o2ing_cli(argv: Optional[List[str]] = None) -> Optional[int]:
    """Handle `--o2ing-*` CLI commands and return exit code, or `None` if not an O2ing command."""
    args = list(sys.argv if argv is None else argv)
    if len(args) <= 1 or args[1] not in O2ING_CLI_FLAGS:
        return None

    cmd = args[1]
    note_val = ""
    if "--o2ing-note" in args:
        idx = args.index("--o2ing-note")
        if idx + 1 < len(args):
            note_val = args[idx + 1]

    if cmd == "--o2ing-summary":
        from .o2ing_evidence_monitor import read_latest_o2ing_summary

        doc = read_latest_o2ing_summary()
        print(json.dumps(doc or {"status": "no_o2ing_summary_yet"}, indent=2, ensure_ascii=False))
        return 0

    if cmd == "--o2ing-replay":
        from .o2ing_replay_fixture import run_deterministic_o2ing_replay

        out_dir = None
        if len(args) >= 3 and not args[2].startswith("--"):
            out_dir = args[2]
        sealed = run_deterministic_o2ing_replay(base_dir=out_dir)
        summary = {
            "session_id": sealed["session_id"],
            "sealed": sealed["sealed"],
            "audit_json_path": sealed["audit_json_path"],
            "audit_markdown_path": sealed["audit_markdown_path"],
            "audit_report_sha256": sealed["audit_report"]["audit_report_sha256"],
            "first_failing_layer": sealed["audit_report"]["3_first_failing_layer"],
            "evidence_hash": sealed["audit_report"]["7_evidence_hash"],
        }
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 0

    if cmd == "--o2ing-reconcile-chat":
        if len(args) < 4:
            print("Usage: python main.py --o2ing-reconcile-chat <session_dir> <internal_chat.json>", file=sys.stderr)
            return 2
        from .o2ing_correlator_reports import reconcile_internal_chat_log

        s_dir = Path(args[2])
        c_path = Path(args[3])
        ev_file = s_dir / "events.jsonl"
        events = [
            json.loads(ln)
            for ln in ev_file.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        turns = json.loads(c_path.read_text(encoding="utf-8"))
        res = reconcile_internal_chat_log(events, turns if isinstance(turns, list) else turns.get("turns", []))
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    from .o2ing_evidence_monitor import enqueue_o2ing_marker

    if cmd == "--o2ing-start":
        marker_name = "we_are_o2ing"
    elif cmd == "--o2ing-end":
        marker_name = "end_o2ing"
    else:
        if len(args) < 3 or args[2].startswith("--"):
            print("Usage: python main.py --o2ing-mark <marker_type> [--o2ing-note <text>]", file=sys.stderr)
            return 2
        marker_name = args[2]

    rec = enqueue_o2ing_marker(marker_name, note=note_val, source="main_cli_012")
    print(json.dumps(rec, ensure_ascii=False))
    return 0
