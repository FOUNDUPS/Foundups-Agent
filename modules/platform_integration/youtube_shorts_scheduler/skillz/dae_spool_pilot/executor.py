# -*- coding: utf-8 -*-
"""WRE SKILLz executor for `dae_spool_pilot` (delegates to `dae_spool_memex` per WSP 84)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
    evaluate_channel_wsp15_spool,
    get_scheduled_unindexed_video_ids,
    is_channel_in_complete_timeout,
    refresh_all_channels_memex,
    run_dae_process_schema_audit,
)


async def execute_skill(
    *,
    action: str = "verify_processes",
    channel_key: str = "",
    content_type: Optional[str] = None,
    scheduler_mem_dir: Optional[Path] = None,
    index_root: Optional[Path] = None,
    probe_ports: bool = False,
) -> Dict[str, Any]:
    """Execute a bounded `dae_spool_pilot` skill action."""
    from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_key

    act = (action or "verify_processes").strip().lower()

    if act == "verify_processes":
        return run_dae_process_schema_audit(
            scheduler_mem_dir=scheduler_mem_dir,
            index_root=index_root,
            probe_ports=probe_ports,
        )

    if act == "refresh_memex":
        memex = refresh_all_channels_memex(
            scheduler_mem_dir=scheduler_mem_dir,
            index_root=index_root,
            persist=True,
        )
        return {"ok": True, "updated_at": memex.get("updated_at"), "channels": memex.get("channels", {})}

    if act == "next_question":
        entry = get_channel_by_key(channel_key)
        if not isinstance(entry, dict) or not entry.get("id"):
            return {"ok": False, "error": f"unknown_channel:{channel_key}"}
        ev = evaluate_channel_wsp15_spool(
            entry,
            scheduler_mem_dir=scheduler_mem_dir,
            index_root=index_root,
        )
        return {
            "ok": True,
            "channel_key": ev["channel_key"],
            "next_action": ev["wsp15_next_action"],
            "scheduling": ev["scheduling"],
            "all_goals_complete": ev["all_goals_complete"],
        }

    if act == "scheduled_unindexed":
        entry = get_channel_by_key(channel_key)
        if not isinstance(entry, dict) or not entry.get("id"):
            return {"ok": False, "error": f"unknown_channel:{channel_key}"}
        ids = get_scheduled_unindexed_video_ids(
            entry["id"],
            entry["key"],
            content_type=content_type,
            scheduler_mem_dir=scheduler_mem_dir,
            index_root=index_root,
        )
        return {"ok": True, "channel_key": entry["key"], "scheduled_unindexed_ids": ids}

    if act == "check_timeout":
        entry = get_channel_by_key(channel_key) or {}
        in_to, rem = is_channel_in_complete_timeout(
            channel_key,
            channel_id=entry.get("id"),
            scheduler_mem_dir=scheduler_mem_dir,
        )
        return {"ok": True, "channel_key": channel_key, "in_timeout": in_to, "remaining_seconds": rem}

    return {"ok": False, "error": f"unknown_action:{act}"}
