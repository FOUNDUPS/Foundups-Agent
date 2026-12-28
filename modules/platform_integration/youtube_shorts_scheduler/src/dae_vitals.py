"""
DAE Vitals - Cardiovascular System for DAE Operations

Module: platform_integration/youtube_shorts_scheduler/src
WSP Reference: WSP 91 (DAEmon Observability), WSP 94 (Agent Coordination)
Status: Production

Provides real-time health monitoring for DAE operations with:
- Vitals tracking (ops/min, error rate, oops events)
- Auto-stop on critical thresholds
- Console dashboard for 0102 observation
"""

import re
import time
from dataclasses import dataclass, field
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class DAEVitals:
    """
    Cardiovascular vitals for DAE health monitoring.
    
    Tracks operational health and triggers auto-stop on critical conditions.
    """
    
    # Counters
    ops_count: int = 0
    error_count: int = 0
    oops_count: int = 0
    fallback_count: int = 0
    channels_processed: int = 0
    channels_skipped: int = 0

    # Activity tracking
    current_activity: str = "idle"
    scheduling_cycles: int = 0
    indexing_cycles: int = 0
    videos_scheduled: int = 0
    videos_indexed: int = 0
    videos_tagged: int = 0

    # Timestamps
    session_start: float = field(default_factory=time.time)
    last_heartbeat: float = field(default_factory=time.time)
    
    # Thresholds (configurable)
    error_rate_critical: float = 0.15  # 15%
    oops_critical: int = 2
    stall_timeout_seconds: float = 300  # 5 min
    
    def heartbeat(self) -> None:
        """Update last heartbeat timestamp."""
        self.last_heartbeat = time.time()
    
    def record_op(self, success: bool = True) -> None:
        """Record an operation (success or error)."""
        self.ops_count += 1
        if not success:
            self.error_count += 1
        self.heartbeat()
    
    def record_oops(self) -> None:
        """Record an oops page detection."""
        self.oops_count += 1
        self.heartbeat()
    
    def record_fallback(self, success: bool = True) -> None:
        """Record a fallback attempt."""
        self.fallback_count += 1
        if success:
            self.record_op(success=True)
        else:
            self.record_op(success=False)
    
    def record_channel(self, processed: bool = True) -> None:
        """Record a channel processing result."""
        if processed:
            self.channels_processed += 1
        else:
            self.channels_skipped += 1
        self.heartbeat()

    def record_activity_start(self, activity: str) -> None:
        """Record start of a new activity phase."""
        self.current_activity = activity
        self.heartbeat()

    def record_scheduling_cycle(self, videos_scheduled: int = 0) -> None:
        """Record a scheduling cycle completion."""
        self.scheduling_cycles += 1
        self.videos_scheduled += videos_scheduled
        self.heartbeat()

    def record_indexing_cycle(self, videos_indexed: int = 0) -> None:
        """Record an indexing cycle completion."""
        self.indexing_cycles += 1
        self.videos_indexed += videos_indexed
        self.heartbeat()

    def record_tagging(self, count: int = 1) -> None:
        """Record videos tagged with Gemini-generated hashtags."""
        self.videos_tagged += count
        self.heartbeat()
    
    @property
    def session_minutes(self) -> float:
        """Session duration in minutes."""
        return (time.time() - self.session_start) / 60
    
    @property
    def ops_per_minute(self) -> float:
        """Operations per minute."""
        if self.session_minutes <= 0:
            return 0
        return self.ops_count / self.session_minutes
    
    @property
    def error_rate(self) -> float:
        """Error rate as percentage (0.0-1.0)."""
        if self.ops_count <= 0:
            return 0.0
        return self.error_count / self.ops_count
    
    @property
    def seconds_since_heartbeat(self) -> float:
        """Seconds since last heartbeat."""
        return time.time() - self.last_heartbeat
    
    def is_stalled(self) -> bool:
        """Check if DAE is stalled (no heartbeat for stall_timeout)."""
        return self.seconds_since_heartbeat > self.stall_timeout_seconds
    
    def is_critical(self) -> bool:
        """Check if any vital is in critical state."""
        return (
            self.error_rate > self.error_rate_critical or
            self.oops_count > self.oops_critical or
            self.is_stalled()
        )
    
    def get_status_emoji(self) -> str:
        """Get status emoji based on vitals."""
        if self.is_critical():
            return "🛑"  # Critical
        elif self.error_rate > 0.05 or self.oops_count > 0:
            return "⚠️"  # Warning
        return "✅"  # Healthy
    
    def to_dashboard(self) -> str:
        """Format vitals as console dashboard for 012 observation."""
        status = self.get_status_emoji()

        # Base metrics (always show)
        parts = [
            f"[VITALS] {status}",
            f"🎯 {self.current_activity.upper()}",
            f"❤️ {self.ops_per_minute:.1f} ops/min",
            f"🩸 {self.error_rate*100:.1f}% errors",
        ]

        # Only show warnings if non-zero
        if self.oops_count > 0:
            parts.append(f"⚠️ {self.oops_count} oops")
        if self.fallback_count > 0:
            parts.append(f"🔄 {self.fallback_count} fallbacks")

        # Activity-specific metrics (only if > 0)
        if self.videos_scheduled > 0:
            parts.append(f"📅 {self.videos_scheduled} scheduled")
        if self.videos_indexed > 0:
            parts.append(f"📚 {self.videos_indexed} indexed")
        if self.videos_tagged > 0:
            parts.append(f"🏷️ {self.videos_tagged} tagged")

        # Progress (always show)
        total_channels = self.channels_processed + self.channels_skipped
        if total_channels > 0:
            parts.append(f"📂 {self.channels_processed}/{total_channels} channels")

        parts.append(f"🧠 {self.session_minutes:.0f}min")

        return " | ".join(parts)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize for telemetry/reporting."""
        return {
            "current_activity": self.current_activity,
            "ops_count": self.ops_count,
            "error_count": self.error_count,
            "error_rate": self.error_rate,
            "oops_count": self.oops_count,
            "fallback_count": self.fallback_count,
            "channels_processed": self.channels_processed,
            "channels_skipped": self.channels_skipped,
            "scheduling_cycles": self.scheduling_cycles,
            "indexing_cycles": self.indexing_cycles,
            "videos_scheduled": self.videos_scheduled,
            "videos_indexed": self.videos_indexed,
            "videos_tagged": self.videos_tagged,
            "session_minutes": self.session_minutes,
            "ops_per_minute": self.ops_per_minute,
            "is_critical": self.is_critical(),
            "is_stalled": self.is_stalled(),
        }
    
    def check_and_alert(self) -> Optional[str]:
        """
        Check vitals and return alert message if critical.
        
        Returns:
            Alert message if critical, None otherwise.
        """
        if self.is_critical():
            reasons = []
            if self.error_rate > self.error_rate_critical:
                reasons.append(f"error_rate={self.error_rate*100:.1f}%>{self.error_rate_critical*100:.0f}%")
            if self.oops_count > self.oops_critical:
                reasons.append(f"oops={self.oops_count}>{self.oops_critical}")
            if self.is_stalled():
                reasons.append(f"stalled={self.seconds_since_heartbeat:.0f}s>{self.stall_timeout_seconds:.0f}s")
            return f"[VITALS] 🛑 CRITICAL: {', '.join(reasons)}"
        return None
    
    def emit_to_telemetry(self, phase: str = "vitals_update") -> None:
        """
        Emit vitals to breadcrumb_telemetry for AI Overseer and 012 review.
        
        Stores vitals in SQLite so 012 can paste logs to 0102 later.
        """
        try:
            from modules.communication.livechat.src.breadcrumb_telemetry import get_breadcrumb_telemetry
            telemetry = get_breadcrumb_telemetry()
            
            event_type = "vitals_critical" if self.is_critical() else "vitals_update"
            telemetry.store_breadcrumb(
                source_dae="youtube_shorts_scheduler",
                phase=phase,
                event_type=event_type,
                message=self.to_dashboard(),
                metadata=self.to_dict()
            )
        except ImportError:
            pass  # Telemetry not available
        except Exception as e:
            logger.warning(f"[VITALS] Failed to emit telemetry: {e}")


# Singleton for module-level access
_vitals_instance: Optional[DAEVitals] = None


def get_dae_vitals() -> DAEVitals:
    """Get or create singleton DAEVitals instance."""
    global _vitals_instance
    if _vitals_instance is None:
        _vitals_instance = DAEVitals()
    return _vitals_instance


def reset_dae_vitals() -> DAEVitals:
    """Reset and return fresh DAEVitals instance."""
    global _vitals_instance
    _vitals_instance = DAEVitals()
    return _vitals_instance


# =============================================================================
# Unified YouTube DAE Memex, WSP 15 MPS Spooler, Complete-Channel Timeout & Schema
# =============================================================================

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from typing import List, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_SCHEDULER_MEM_DIR = Path(__file__).resolve().parent.parent / "memory"
DEFAULT_MEMEX_FILENAME = "youtube_dae_memex.json"
DEFAULT_INDEX_ROOT = REPO_ROOT / "memory" / "video_index"


def classify_wsp15_priority(mps_score: int) -> str:
    """Canonical WSP 15 Section 4 priority classification (range 4..20)."""
    if mps_score >= 16:
        return "P0"
    if mps_score >= 13:
        return "P1"
    if mps_score >= 10:
        return "P2"
    if mps_score >= 7:
        return "P3"
    return "P4"


def score_wsp15(complexity: int, importance: int, deferability: int, impact: int) -> Dict[str, Any]:
    """Compute canonical WSP 15 MPS = Complexity + Importance + Deferability + Impact."""
    c, i, d, p = (max(1, min(5, int(v))) for v in (complexity, importance, deferability, impact))
    total = c + i + d + p
    return {
        "complexity": c,
        "importance": i,
        "deferability": d,
        "impact": p,
        "mps_score": total,
        "priority": classify_wsp15_priority(total),
    }


def get_memex_path(scheduler_mem_dir: Optional[Path] = None) -> Path:
    base = Path(scheduler_mem_dir) if scheduler_mem_dir is not None else DEFAULT_SCHEDULER_MEM_DIR
    return base / DEFAULT_MEMEX_FILENAME


def load_memex(scheduler_mem_dir: Optional[Path] = None) -> Dict[str, Any]:
    path = get_memex_path(scheduler_mem_dir)
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("channels"), dict):
                return data
        except (OSError, ValueError):
            pass
    return {"schema_version": "yt_dae_memex.v1", "channels": {}, "updated_at": None}


def _memex_persistence_allowed(scheduler_mem_dir: Optional[Path] = None) -> bool:
    """Respect offline EffectGuard: forbid implicit writes under REPO_ROOT when PYTHON_DOTENV_DISABLED=1."""
    if os.getenv("PYTHON_DOTENV_DISABLED") != "1":
        return True
    if scheduler_mem_dir is None:
        return False
    try:
        resolved = Path(scheduler_mem_dir).resolve()
        return REPO_ROOT.resolve() not in (resolved, *resolved.parents)
    except OSError:
        return False


def save_memex(memex: Dict[str, Any], scheduler_mem_dir: Optional[Path] = None) -> Path:
    path = get_memex_path(scheduler_mem_dir)
    if not _memex_persistence_allowed(scheduler_mem_dir):
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    memex["schema_version"] = "yt_dae_memex.v1"
    memex["updated_at"] = datetime.now(timezone.utc).isoformat()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(memex, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    return path


def memex_audit_ttl_seconds() -> float:
    """Retention window (default 12h = 43200s) during which Memex trusts the last verified audit."""
    if os.getenv("YT_FORCE_FRESH_AUDIT", "false").strip().lower() in {"1", "true", "yes", "on"}:
        return 0.0
    try:
        return max(0.0, float(os.getenv("YT_MEMEX_AUDIT_TTL_SECONDS", "43200")))
    except ValueError:
        return 43200.0


def runtime_feature_default(env_name: str, live_default: bool = True) -> bool:
    """Resolve runtime feature flag: true in live DAE runtime, explicit opt-in inside pytest unit suites."""
    raw = os.environ.get(env_name)
    if raw is not None:
        return raw.strip().lower() in {"1", "true", "yes", "on"}
    if "PYTEST_CURRENT_TEST" in os.environ:
        return False
    return bool(live_default)


def load_archived_calendar_audit(
    channel_key: str,
    channel_id: str,
    *,
    content_type: str = "short",
    scheduler_mem_dir: Optional[Path] = None,
    ttl_seconds: Optional[float] = None,
    now_ts: Optional[float] = None,
) -> Optional[Dict[str, Any]]:
    """Return last verified healthy calendar audit from Memex when fresh, avoiding repeat Studio scans."""
    ttl = memex_audit_ttl_seconds() if ttl_seconds is None else max(0.0, float(ttl_seconds))
    if ttl <= 0.0:
        return None
    now_val = float(now_ts if now_ts is not None else time.time())
    key = str(channel_key or "").strip().lower()
    ch_row = (load_memex(scheduler_mem_dir).get("channels") or {}).get(key)
    if not isinstance(ch_row, dict) or (channel_id and ch_row.get("channel_id") not in {None, channel_id}):
        return None
    audits = ch_row.get("archived_audits")
    entry = audits.get(f"calendar_{content_type}") if isinstance(audits, dict) else None
    if not isinstance(entry, dict) or entry.get("channel_id") != channel_id:
        return None
    archived_ts = float(entry.get("archived_at_ts") or 0.0)
    if archived_ts <= 0.0 or (now_val - archived_ts) > ttl:
        return None
    report = entry.get("report")
    if not isinstance(report, dict) or report.get("status") != "complete":
        return None
    if len(report.get("conflicts") or ()) > 0 or report.get("healthy") is False:
        return None
    out = dict(report)
    out["from_memex_archive"] = True
    out["archived_at_ts"] = archived_ts
    out["archive_age_seconds"] = round(max(0.0, now_val - archived_ts), 1)
    return out


def save_archived_calendar_audit(
    channel_key: str,
    channel_id: str,
    audit_report: Dict[str, Any],
    *,
    content_type: str = "short",
    scheduler_mem_dir: Optional[Path] = None,
    now_ts: Optional[float] = None,
) -> Optional[Path]:
    """Archive a completed calendar audit in Memex so subsequent loads trust the archive."""
    if not isinstance(audit_report, dict) or not channel_key or not channel_id:
        return None
    if not _memex_persistence_allowed(scheduler_mem_dir):
        return None
    now_val = float(now_ts if now_ts is not None else time.time())
    key = str(channel_key).strip().lower()
    memex = load_memex(scheduler_mem_dir)
    channels = memex.setdefault("channels", {})
    ch_row = channels.get(key) if isinstance(channels.get(key), dict) else {"channel_id": channel_id, "channel_key": key}
    ch_row["channel_id"] = channel_id
    audits = ch_row.get("archived_audits") if isinstance(ch_row.get("archived_audits"), dict) else {}
    clean_report = {k: v for k, v in audit_report.items() if k not in {"from_memex_archive", "archive_age_seconds"}}
    audits[f"calendar_{content_type}"] = {
        "channel_id": channel_id,
        "content_type": content_type,
        "archived_at": datetime.fromtimestamp(now_val, tz=timezone.utc).isoformat(),
        "archived_at_ts": now_val,
        "report": clean_report,
    }
    ch_row["archived_audits"] = audits
    channels[key] = ch_row
    return save_memex(memex, scheduler_mem_dir)


def _get_unlisted_census_path(channel_id: str, content_type: str = "short", scheduler_mem_dir: Optional[Path] = None) -> Path:
    base = Path(scheduler_mem_dir) if scheduler_mem_dir is not None else DEFAULT_SCHEDULER_MEM_DIR
    safe_ct = "upload" if content_type == "upload" else "short"
    return base / f"unlisted_census_{safe_ct}_{channel_id}.json"


def load_archived_unlisted_census(
    channel_key: str,
    channel_id: str,
    *,
    content_type: str = "short",
    scheduler_mem_dir: Optional[Path] = None,
    ttl_seconds: Optional[float] = None,
    now_ts: Optional[float] = None,
) -> Optional[Dict[str, Any]]:
    """Load archived Unlisted census + quarantined IDs so scheduling trusts last archive without re-scanning."""
    ttl = memex_audit_ttl_seconds() if ttl_seconds is None else max(0.0, float(ttl_seconds))
    if ttl <= 0.0 or not channel_id:
        return None
    path = _get_unlisted_census_path(channel_id, content_type, scheduler_mem_dir)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("channel_id") != channel_id:
        return None
    now_val = float(now_ts if now_ts is not None else time.time())
    archived_ts = float(data.get("archived_at_ts") or 0.0)
    if archived_ts <= 0.0 or (now_val - archived_ts) > ttl:
        return None
    quarantined = data.get("quarantined") if isinstance(data.get("quarantined"), dict) else {}
    try:
        from modules.ai_intelligence.video_indexer.src.copy_review import no_ad_appeal_enabled
        reframe_appeal_on = no_ad_appeal_enabled(channel_id=channel_id, channel_key=channel_key)
    except Exception:
        reframe_appeal_on = False
    active_quarantined: Dict[str, Any] = {}
    for q_vid, q_meta in quarantined.items():
        if not isinstance(q_meta, dict):
            active_quarantined[q_vid] = q_meta
            continue
        q_reason = str(q_meta.get("reason") or "")
        recheck_ts = q_meta.get("recheck_after_ts")
        if isinstance(recheck_ts, (int, float)) and recheck_ts > 0 and now_val >= float(recheck_ts):
            continue
        if reframe_appeal_on and q_reason == "no_ad_earnings":
            # Legacy unappealed 'no_ad_earnings' entries must re-enter candidate pool for Ask Studio reframe + Appeal.
            continue
        active_quarantined[q_vid] = q_meta
    scheduled_ids = set(data.get("scheduled_ids") or ())
    raw_videos = data.get("videos") if isinstance(data.get("videos"), list) else []
    eligible = [
        v for v in raw_videos
        if isinstance(v, dict)
        and v.get("video_id")
        and v["video_id"] not in active_quarantined
        and v["video_id"] not in scheduled_ids
    ]
    return {
        "channel_key": str(channel_key or data.get("channel_key") or "").strip().lower(),
        "channel_id": channel_id,
        "content_type": content_type,
        "complete": bool(data.get("complete", True)),
        "archived_at_ts": archived_ts,
        "archive_age_seconds": round(max(0.0, now_val - archived_ts), 1),
        "videos": raw_videos,
        "eligible_videos": eligible,
        "quarantined": active_quarantined,
        "scheduled_ids": sorted(scheduled_ids),
        "from_memex_archive": True,
    }


def save_archived_unlisted_census(
    channel_key: str,
    channel_id: str,
    videos: Sequence[Dict[str, Any]],
    *,
    content_type: str = "short",
    complete: bool = True,
    quarantined: Optional[Dict[str, Any]] = None,
    scheduler_mem_dir: Optional[Path] = None,
    now_ts: Optional[float] = None,
) -> Optional[Path]:
    """Persist Unlisted census and quarantined video dispositions into Memex."""
    if not channel_id or not _memex_persistence_allowed(scheduler_mem_dir):
        return None
    now_val = float(now_ts if now_ts is not None else time.time())
    key = str(channel_key or channel_id).strip().lower()
    path = _get_unlisted_census_path(channel_id, content_type, scheduler_mem_dir)
    prev_quarantined: Dict[str, Any] = {}
    prev_scheduled: set = set()
    if path.is_file():
        try:
            prev = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(prev, dict) and prev.get("channel_id") == channel_id:
                if isinstance(prev.get("quarantined"), dict):
                    prev_quarantined.update(prev["quarantined"])
                prev_scheduled.update(prev.get("scheduled_ids") or ())
        except (OSError, ValueError):
            pass
    if isinstance(quarantined, dict):
        prev_quarantined.update(quarantined)

    dedup_videos: List[Dict[str, Any]] = []
    seen: set = set()
    for row in (videos or ()):
        if not isinstance(row, dict):
            continue
        vid = str(row.get("video_id") or "").strip()
        if not vid or vid in seen:
            continue
        seen.add(vid)
        dedup_videos.append({"video_id": vid, "title": str(row.get("title") or ""), "href": str(row.get("href") or f"/video/{vid}/edit")})

    payload = {
        "schema_version": "yt_unlisted_census.v1",
        "channel_key": key,
        "channel_id": channel_id,
        "content_type": content_type,
        "complete": bool(complete),
        "archived_at": datetime.fromtimestamp(now_val, tz=timezone.utc).isoformat(),
        "archived_at_ts": now_val,
        "videos": dedup_videos,
        "quarantined": prev_quarantined,
        "scheduled_ids": sorted(prev_scheduled & seen),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)

    eligible_cnt = sum(1 for v in dedup_videos if v["video_id"] not in prev_quarantined and v["video_id"] not in prev_scheduled)
    memex = load_memex(scheduler_mem_dir)
    channels = memex.setdefault("channels", {})
    ch_row = channels.get(key) if isinstance(channels.get(key), dict) else {"channel_id": channel_id, "channel_key": key}
    ch_row["channel_id"] = channel_id
    audits = ch_row.get("archived_audits") if isinstance(ch_row.get("archived_audits"), dict) else {}
    audits[f"unlisted_{content_type}"] = {
        "channel_id": channel_id,
        "content_type": content_type,
        "complete": bool(complete),
        "total_unlisted": len(dedup_videos),
        "quarantined_count": len(prev_quarantined),
        "eligible_count": eligible_cnt,
        "archived_at": payload["archived_at"],
        "archived_at_ts": now_val,
    }
    ch_row["archived_audits"] = audits
    channels[key] = ch_row
    save_memex(memex, scheduler_mem_dir)
    return path


def record_archived_census_disposition(
    channel_key: str,
    channel_id: str,
    video_id: str,
    disposition: str,
    *,
    reason: str = "",
    content_type: str = "short",
    scheduler_mem_dir: Optional[Path] = None,
    now_ts: Optional[float] = None,
    recheck_after_seconds: Optional[float] = None,
) -> None:
    """Record a video as 'quarantined' (e.g. no_ad_earnings, content_mismatch) or 'scheduled' in Memex census."""
    if not channel_id or not video_id or disposition not in {"quarantined", "scheduled"}:
        return
    if not _memex_persistence_allowed(scheduler_mem_dir):
        return
    now_val = float(now_ts if now_ts is not None else time.time())
    key = str(channel_key or channel_id).strip().lower()
    path = _get_unlisted_census_path(channel_id, content_type, scheduler_mem_dir)
    data: Dict[str, Any] = {}
    if path.is_file():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and loaded.get("channel_id") == channel_id:
                data = loaded
        except (OSError, ValueError):
            data = {}
    if not data:
        data = {
            "schema_version": "yt_unlisted_census.v1",
            "channel_key": key,
            "channel_id": channel_id,
            "content_type": content_type,
            "complete": False,
            "archived_at": datetime.fromtimestamp(now_val, tz=timezone.utc).isoformat(),
            "archived_at_ts": now_val,
            "videos": [],
            "quarantined": {},
            "scheduled_ids": [],
        }
    quarantined = data.get("quarantined") if isinstance(data.get("quarantined"), dict) else {}
    sched_ids = set(data.get("scheduled_ids") or ())
    if disposition == "quarantined":
        q_entry: Dict[str, Any] = {
            "reason": str(reason or "ineligible"),
            "quarantined_at": datetime.fromtimestamp(now_val, tz=timezone.utc).isoformat(),
            "quarantined_at_ts": now_val,
        }
        if isinstance(recheck_after_seconds, (int, float)) and float(recheck_after_seconds) > 0:
            q_entry["recheck_after_ts"] = round(now_val + float(recheck_after_seconds), 1)
        quarantined[video_id] = q_entry
    elif disposition == "scheduled":
        sched_ids.add(video_id)
        quarantined.pop(video_id, None)
    data["quarantined"] = quarantined
    data["scheduled_ids"] = sorted(sched_ids)
    data["updated_at_ts"] = now_val
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        return


_CLUSTER_STRIP_PATTERNS = (
    re.compile(r"(?i)^\s*highlight\s+\d{1,2}:\d{2}(?::\d{2})?\s*[-–—]\s*\d{1,2}:\d{2}(?::\d{2})?\s+from\s+"),
    re.compile(r"(?i)^\s*\d{1,2}:\d{2}(?::\d{2})?\s*[-–—]\s*\d{1,2}:\d{2}(?::\d{2})?\s+from\s+"),
    re.compile(r"(?i)^\s*clip\s+from\s+"),
    re.compile(r"(?i)\b(?:part|pt|ep|episode|clip|highlight)\s*#?\d+\b"),
    re.compile(r"(?i)\b\d{1,2}:\d{2}(?::\d{2})?\b"),
    re.compile(r"(?i)\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{1,2},?\s+\d{4}\b"),
    re.compile(r"\b20\d{2}[-/.]\d{1,2}[-/.]\d{1,2}\b"),
    re.compile(r"#\w+"),
)


def candidate_topic_cluster_key(
    video: Dict[str, Any],
    channel_key: str = "",
    *,
    fallback_idx: int = 0,
    index_root: Optional[Path] = None,
) -> str:
    """Derive a source/topic cluster key so clips from the same stream or theme don't clump."""
    vid = str((video or {}).get("video_id") or "").strip()
    ch = str(channel_key or "").strip().lower()
    if vid and ch:
        idx_dir = Path(index_root) if index_root is not None else Path(os.getenv("VIDEO_INDEXER_ARTIFACT_PATH") or DEFAULT_INDEX_ROOT)
        jf = idx_dir / ch / f"{vid}.json"
        if jf.is_file():
            try:
                jd = json.loads(jf.read_text(encoding="utf-8"))
                if isinstance(jd, dict):
                    meta = jd.get("metadata") if isinstance(jd.get("metadata"), dict) else {}
                    parent_id = str(meta.get("parent_video_id") or meta.get("source_stream_id") or jd.get("parent_video_id") or "").strip()
                    if parent_id:
                        return f"parent:{parent_id}"
                    topics = meta.get("topics") or jd.get("topics") or ()
                    cat = str(meta.get("content_category") or jd.get("content_category") or "").strip().lower()
                    if isinstance(topics, list) and topics:
                        first_topic = re.sub(r"[^a-z0-9]+", " ", str(topics[0]).lower()).strip()
                        if first_topic:
                            return f"topic:{cat}:{first_topic[:32]}"
            except (OSError, ValueError):
                pass

    raw_title = str((video or {}).get("title") or "").strip()
    cleaned = raw_title
    for pat in _CLUSTER_STRIP_PATTERNS:
        cleaned = pat.sub(" ", cleaned)
    words = [w for w in re.sub(r"[^a-z0-9]+", " ", cleaned.lower()).split() if len(w) > 1]
    if words:
        return "stem:" + " ".join(words[:4])
    return f"stride:{fallback_idx % 5}"


def diversify_unlisted_candidates(
    candidates: Sequence[Dict[str, Any]],
    *,
    channel_key: str = "",
    tracker: Any = None,
    quarantined: Optional[Dict[str, Any]] = None,
    rng: Optional[Any] = None,
    index_root: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Randomize & interleave Unlisted candidates across source/topic clusters to prevent back-to-back repeats."""
    import random as _random

    items = [dict(v) for v in (candidates or ()) if isinstance(v, dict) and v.get("video_id")]
    if len(items) <= 1:
        return items
    chooser = rng if rng is not None else _random.SystemRandom()
    q_map = quarantined if isinstance(quarantined, dict) else {}
    reservations = getattr(tracker, "reservations", {}) if tracker is not None else {}
    is_sched_fn = getattr(tracker, "is_video_scheduled", None) if tracker is not None else None

    fresh_items: List[Dict[str, Any]] = []
    tail_items: List[Dict[str, Any]] = []
    seen_ids: set = set()
    for row in items:
        vid = str(row.get("video_id") or "").strip()
        if not vid or vid in seen_ids:
            continue
        seen_ids.add(vid)
        already_handled = (
            vid in q_map
            or (isinstance(reservations, dict) and vid in reservations)
            or (callable(is_sched_fn) and bool(is_sched_fn(vid)))
        )
        if already_handled:
            tail_items.append(row)
        else:
            fresh_items.append(row)

    if len(fresh_items) <= 1:
        return fresh_items + tail_items

    clusters: Dict[str, List[Dict[str, Any]]] = {}
    for idx, row in enumerate(fresh_items):
        ckey = candidate_topic_cluster_key(row, channel_key, fallback_idx=idx, index_root=index_root)
        row["_cluster_key"] = ckey
        clusters.setdefault(ckey, []).append(row)

    for bucket in clusters.values():
        chooser.shuffle(bucket)

    active_keys = list(clusters.keys())
    chooser.shuffle(active_keys)

    interleaved: List[Dict[str, Any]] = []
    last_cluster: Optional[str] = None
    while active_keys:
        # Pick a random cluster different from last_cluster whenever >=2 clusters remain.
        eligible_keys = [k for k in active_keys if k != last_cluster] or active_keys
        # Weight slightly toward larger clusters so a huge single-stream batch gets evenly diluted,
        # without ever placing two from the same cluster adjacent while alternatives exist.
        weights = [len(clusters[k]) for k in eligible_keys]
        total_w = sum(weights)
        pick_r = chooser.uniform(0, total_w)
        acc = 0.0
        chosen_key = eligible_keys[-1]
        for k, w in zip(eligible_keys, weights):
            acc += w
            if pick_r <= acc:
                chosen_key = k
                break
        interleaved.append(clusters[chosen_key].pop())
        last_cluster = chosen_key
        if not clusters[chosen_key]:
            active_keys.remove(chosen_key)

    return interleaved + tail_items


def complete_channel_timeout_seconds(consecutive_complete: int = 1) -> float:
    """Significant timeout (default 6h = 21600s -> 12h = 43200s cap) when all channel goals are complete."""
    try:
        base = max(1800.0, float(os.getenv("YT_COMPLETE_CHANNEL_TIMEOUT_SECONDS", "21600")))
    except ValueError:
        base = 21600.0
    try:
        cap = max(base, float(os.getenv("YT_COMPLETE_CHANNEL_MAX_TIMEOUT_SECONDS", "43200")))
    except ValueError:
        cap = max(base, 43200.0)
    return min(cap, base * (2 ** min(max(1, int(consecutive_complete or 1)) - 1, 3)))


def is_channel_in_complete_timeout(
    channel_key: str,
    *,
    channel_id: Optional[str] = None,
    scheduler_mem_dir: Optional[Path] = None,
    now_ts: Optional[float] = None,
) -> Tuple[bool, float]:
    """Return (is_timed_out, remaining_seconds) when a channel's goals were all verified complete."""
    now_val = float(now_ts if now_ts is not None else time.time())
    ch_row = (load_memex(scheduler_mem_dir).get("channels") or {}).get(str(channel_key or "").strip().lower())
    if not isinstance(ch_row, dict) or (channel_id and ch_row.get("channel_id") != channel_id):
        return False, 0.0
    ct_info = ch_row.get("completion_timeout")
    if not isinstance(ct_info, dict) or ct_info.get("active") is not True:
        return False, 0.0
    rem = float(ct_info.get("timeout_until_ts") or 0.0) - now_val
    return (True, round(rem, 1)) if rem > 0 else (False, 0.0)


def _parse_slot_sort_key(date_str: str, time_str: Optional[str] = None) -> datetime:
    raw_date = " ".join(str(date_str or "").split())
    raw_time = " ".join(str(time_str or "12:00 AM").split())
    for fmt in ("%b %d, %Y %I:%M %p", "%B %d, %Y %I:%M %p"):
        try:
            return datetime.strptime(f"{raw_date} {raw_time}", fmt)
        except ValueError:
            continue
    for fmt in ("%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(raw_date, fmt)
        except ValueError:
            continue
    return datetime.min


def _inspect_tracker_surface(
    channel_id: str,
    channel_tz: Optional[str],
    content_type: str,
    *,
    scheduler_mem_dir: Path,
    pipe_target: int,
) -> Dict[str, Any]:
    """Read ScheduleTracker state for 'short' or 'upload': count, horizon_end, next_pickup_slot, IDs."""
    from .peak_window import get_peak_slots_et
    from .schedule_tracker import ScheduleTracker, channel_daily_cap

    tz_name = channel_tz or "America/New_York"
    fname = f"schedule_{channel_id}.json" if content_type == "short" else f"schedule_upload_{channel_id}.json"
    if not (scheduler_mem_dir / fname).is_file():
        return {
            "tracker_exists": False,
            "scheduled_count": 0,
            "pipe_target": pipe_target,
            "pipe_deficit": pipe_target,
            "horizon_end": None,
            "next_pickup_slot": None,
            "scheduled_video_ids": [],
        }
    try:
        tracker = ScheduleTracker(channel_id, storage_dir=scheduler_mem_dir, persist=True, content_type=content_type)
    except Exception as exc:
        return {
            "tracker_exists": True,
            "error": type(exc).__name__,
            "scheduled_count": 0,
            "pipe_target": pipe_target,
            "pipe_deficit": pipe_target,
            "horizon_end": None,
            "next_pickup_slot": None,
            "scheduled_video_ids": [],
        }

    scheduled_ids: List[str] = []
    latest_dt = datetime.min
    horizon_end: Optional[str] = None
    for slot in (tracker.occupied_slots or ()):
        if not isinstance(slot, dict):
            continue
        vid = str(slot.get("video_id") or "").strip()
        d_str, t_str = str(slot.get("date") or "").strip(), str(slot.get("time") or "").strip()
        if vid and vid not in scheduled_ids:
            scheduled_ids.append(vid)
        dt = _parse_slot_sort_key(d_str, t_str)
        if dt > latest_dt:
            latest_dt = dt
            horizon_end = f"{d_str} @ {t_str}" if t_str else d_str
    for d_str, id_list in (tracker.video_ids or {}).items():
        for vid in (id_list if isinstance(id_list, list) else ()):
            if isinstance(vid, str) and vid.strip() and vid.strip() not in scheduled_ids:
                scheduled_ids.append(vid.strip())
        dt = _parse_slot_sort_key(d_str)
        if dt > latest_dt:
            latest_dt, horizon_end = dt, d_str
    for d_str, cnt in (tracker.schedule or {}).items():
        if isinstance(cnt, int) and cnt > 0:
            dt = _parse_slot_sort_key(d_str)
            if dt > latest_dt:
                latest_dt, horizon_end = dt, d_str

    eff_tz = next(
        (
            str(s.get("timezone")).strip()
            for s in (tracker.occupied_slots or ())
            if isinstance(s, dict) and isinstance(s.get("timezone"), str) and str(s.get("timezone")).strip()
        ),
        None,
    ) or tz_name

    confirmed_future: Optional[int] = None
    if hasattr(tracker, "confirmed_future_count"):
        try:
            confirmed_future = tracker.confirmed_future_count(eff_tz)
        except Exception:
            confirmed_future = None
    if confirmed_future is None:
        now_floor = datetime.now() - timedelta(days=1)
        confirmed_future = sum(
            int(cnt)
            for d_str, cnt in (tracker.schedule or {}).items()
            if isinstance(cnt, int) and cnt > 0 and _parse_slot_sort_key(d_str) >= now_floor
        )

    next_pickup_slot: Optional[Dict[str, str]] = None
    try:
        resumed = bool(hasattr(tracker, "resume_calendar") and tracker.resume_calendar(eff_tz))
        preview = tracker.preview_copy()
        tracker.calendar_ready = False
        tracker.calendar_timezone = None
        slots = get_peak_slots_et(channel_id if content_type == "short" else None)
        max_day = 4 if content_type == "upload" else channel_daily_cap(channel_id)
        nxt = preview.get_next_available_slot(slots, max_day, channel_tz=eff_tz if resumed else None)
        if nxt:
            next_pickup_slot = {"date": nxt[0], "time": nxt[1], "timezone": eff_tz}
    except Exception:
        next_pickup_slot = None

    return {
        "tracker_exists": True,
        "scheduled_count": int(confirmed_future),
        "pipe_target": pipe_target,
        "pipe_deficit": max(0, pipe_target - int(confirmed_future)),
        "horizon_end": horizon_end,
        "next_pickup_slot": next_pickup_slot,
        "scheduled_video_ids": scheduled_ids,
    }


def _inspect_channel_indexing_and_seo(
    channel_key: str,
    scheduled_ids_by_type: Dict[str, Sequence[str]],
    *,
    index_root: Path,
) -> Dict[str, Any]:
    from modules.ai_intelligence.video_indexer.src.ask_answer import saved_ask_summary
    from modules.ai_intelligence.video_indexer.src.copy_review import audit_video_seo

    ch_dir = index_root / channel_key
    total_artifacts = 0
    ask_indexed_ids: set = set()
    preopt_count = 0
    lookup: Dict[str, Dict[str, Any]] = {}
    if ch_dir.is_dir():
        for jf in ch_dir.glob("*.json"):
            if jf.name.startswith("_"):
                continue
            total_artifacts += 1
            vid = jf.stem
            try:
                jd = json.loads(jf.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(jd, dict):
                continue
            lookup[vid] = jd
            if saved_ask_summary(jd, vid, channel_key):
                ask_indexed_ids.add(vid)
            if isinstance(jd.get("preoptimization"), dict) and jd["preoptimization"].get("unlisted_seo_ready") is True:
                preopt_count += 1

    scheduled_unindexed: List[str] = []
    scheduled_unoptimized: List[str] = []
    all_sched_count = 0
    for ct in ("short", "upload"):
        for vid in (scheduled_ids_by_type.get(ct) or ()):
            if not vid:
                continue
            all_sched_count += 1
            if vid not in ask_indexed_ids:
                if vid not in scheduled_unindexed:
                    scheduled_unindexed.append(vid)
                continue
            jd = lookup.get(vid) or {}
            cur_title = str(jd.get("title") or "").strip()
            cur_desc = str(((jd.get("description_sync") or {}).get("condensed_index")) or jd.get("description") or "").strip()
            issues = audit_video_seo(
                cur_title, cur_desc or "Indexed scheduled post description placeholder.", video_id=vid, content_type=ct, index=jd
            )
            if any(
                iss.startswith("title_") or iss.startswith("seo_title_") or iss in {"seo_chapters_missing", "seo_creation_fields_missing"}
                for iss in issues
            ) and vid not in scheduled_unoptimized:
                scheduled_unoptimized.append(vid)

    return {
        "total_artifacts": total_artifacts,
        "ask_indexed_count": len(ask_indexed_ids),
        "non_ask_backlog": max(0, total_artifacts - len(ask_indexed_ids)),
        "scheduled_total_tracked": all_sched_count,
        "scheduled_unindexed_ids": scheduled_unindexed,
        "scheduled_all_indexed": len(scheduled_unindexed) == 0,
        "scheduled_unoptimized_ids": scheduled_unoptimized,
        "unlisted_preoptimized_count": preopt_count,
    }


def get_scheduled_unindexed_video_ids(
    channel_id: str,
    channel_key: str,
    *,
    content_type: Optional[str] = None,
    scheduler_mem_dir: Optional[Path] = None,
    index_root: Optional[Path] = None,
) -> List[str]:
    """Return scheduled video IDs lacking a verified Ask Studio index."""
    from modules.ai_intelligence.video_indexer.src.ask_answer import saved_ask_summary

    mem_dir = Path(scheduler_mem_dir) if scheduler_mem_dir is not None else DEFAULT_SCHEDULER_MEM_DIR
    idx_dir = Path(index_root) if index_root is not None else Path(os.getenv("VIDEO_INDEXER_ARTIFACT_PATH") or DEFAULT_INDEX_ROOT)
    types = [content_type] if content_type in {"short", "upload"} else ["upload", "short"]
    missing: List[str] = []
    for ct in types:
        surf = _inspect_tracker_surface(channel_id, None, ct, scheduler_mem_dir=mem_dir, pipe_target=20)
        for vid in surf.get("scheduled_video_ids") or ():
            if vid in missing:
                continue
            jf = idx_dir / channel_key / f"{vid}.json"
            if not jf.is_file():
                missing.append(vid)
                continue
            try:
                jd = json.loads(jf.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                missing.append(vid)
                continue
            if not saved_ask_summary(jd, vid, channel_key):
                missing.append(vid)
    return missing


def evaluate_channel_wsp15_spool(
    channel_entry: Dict[str, Any],
    *,
    scheduler_mem_dir: Optional[Path] = None,
    index_root: Optional[Path] = None,
    schedule_cache: Optional[Dict[str, Any]] = None,
    index_audit_cache: Optional[Dict[str, Any]] = None,
    comments_gate: Optional[Dict[str, Any]] = None,
    pipe_target: Optional[int] = None,
    now_ts: Optional[float] = None,
) -> Dict[str, Any]:
    """Evaluate sequential spooling questions for a channel and assign WSP 15 MPS ratings."""
    from modules.communication.livechat.src.automation_gates import gate_snapshot

    now_val = float(now_ts if now_ts is not None else time.time())
    mem_dir = Path(scheduler_mem_dir) if scheduler_mem_dir is not None else DEFAULT_SCHEDULER_MEM_DIR
    idx_dir = Path(index_root) if index_root is not None else Path(os.getenv("VIDEO_INDEXER_ARTIFACT_PATH") or DEFAULT_INDEX_ROOT)
    if pipe_target is None:
        try:
            pipe_target = max(1, int(os.getenv("YT_SHORTS_MIN_SCHEDULED", "20")))
        except ValueError:
            pipe_target = 20
    if schedule_cache is None:
        sc_file = mem_dir / "channel_schedule_cache.json"
        try:
            schedule_cache = json.loads(sc_file.read_text(encoding="utf-8")) if sc_file.is_file() else {}
        except (OSError, ValueError):
            schedule_cache = {}
    if index_audit_cache is None:
        ia_file = idx_dir / "_channel_index_audit.json"
        try:
            index_audit_cache = json.loads(ia_file.read_text(encoding="utf-8")) if ia_file.is_file() else {}
        except (OSError, ValueError):
            index_audit_cache = {}
    gates = comments_gate if isinstance(comments_gate, dict) else gate_snapshot()

    channel_id = str(channel_entry.get("id") or "").strip()
    channel_key = str(channel_entry.get("key") or channel_id).strip().lower()
    channel_tz = channel_entry.get("timezone") or "America/New_York"
    raw_roles = channel_entry.get("roles") or ()
    roles = {str(k) for k, v in raw_roles.items() if v} if isinstance(raw_roles, dict) else {str(r) for r in raw_roles}
    content_types = list(channel_entry.get("content_types") or ["short"])

    short_sched = _inspect_tracker_surface(channel_id, channel_tz, "short", scheduler_mem_dir=mem_dir, pipe_target=pipe_target)
    upload_sched = (
        _inspect_tracker_surface(channel_id, channel_tz, "upload", scheduler_mem_dir=mem_dir, pipe_target=pipe_target)
        if "upload" in content_types
        else {"tracker_exists": False, "scheduled_count": 0, "pipe_target": 0, "pipe_deficit": 0, "horizon_end": None, "next_pickup_slot": None, "scheduled_video_ids": []}
    )

    sc_row = schedule_cache.get(channel_key) if isinstance(schedule_cache, dict) else None
    valid_sc = isinstance(sc_row, dict) and sc_row.get("channel_id") == channel_id
    unlisted_known = valid_sc and sc_row.get("inventory_complete") is True
    unlisted_count = max(0, int(sc_row.get("last_unlisted_count", 0) or 0)) if valid_sc else -1

    ia_row = index_audit_cache.get(channel_key) if isinstance(index_audit_cache, dict) else None
    index_settled_empty = bool(isinstance(ia_row, dict) and ia_row.get("channel_id") == channel_id and ia_row.get("settled_empty") is True)

    idx_seo = _inspect_channel_indexing_and_seo(
        channel_key,
        {"short": short_sched.get("scheduled_video_ids") or [], "upload": upload_sched.get("scheduled_video_ids") or []},
        index_root=idx_dir,
    )

    comments_supported = "comments" in roles
    comments_stop = bool(gates.get("comments_stop_active"))
    reactions_enabled = bool(gates.get("comment_reactions"))
    comment_reply_open = comments_supported and not comments_stop and bool(gates.get("comment_engagement"))

    tasks: List[Dict[str, Any]] = []
    has_unlisted_supply = (not unlisted_known) or (unlisted_count > 0)
    total_pipe_deficit = short_sched["pipe_deficit"] + (upload_sched["pipe_deficit"] if "upload" in content_types else 0)
    if has_unlisted_supply and total_pipe_deficit > 0:
        tasks.append({
            "stage": "schedule_refill",
            "question": "Are >=20 posts scheduled? Where do I pick up from in Memex?",
            "skill": "youtube_shorts_scheduler",
            "pickup_short": short_sched["next_pickup_slot"],
            "pickup_upload": upload_sched["next_pickup_slot"],
            **score_wsp15(2, 5, 5, 5),
        })
    if idx_seo["scheduled_unindexed_ids"]:
        tasks.append({
            "stage": "scheduled_index_audit",
            "question": "Are all currently scheduled videos Ask-Studio indexed?",
            "skill": "studio_ask_indexer",
            "target_video_ids": idx_seo["scheduled_unindexed_ids"][:6],
            **score_wsp15(2, 5, 4, 4),
        })
    if comment_reply_open:
        tasks.append({
            "stage": "comment_engagement",
            "question": "Are there unanswered viewer comments in Studio inbox? (Troll vs. non-troll evaluated pre-reaction)",
            "skill": "video_comments",
            **score_wsp15(3, 5, 5, 5),
        })
    elif comments_supported and comments_stop and reactions_enabled:
        tasks.append({
            "stage": "comment_reactions_only",
            "question": "Are deserving non-troll comments liked/hearted while reply quality stop is active?",
            "skill": "video_comments",
            **score_wsp15(2, 4, 4, 4),
        })
    if idx_seo["scheduled_unoptimized_ids"]:
        tasks.append({
            "stage": "ask_studio_title_desc_optimize",
            "question": "Are scheduled video titles, descriptions, and chapters SEO-optimized via Ask Studio?",
            "skill": "studio_ask_seo",
            "target_video_ids": idx_seo["scheduled_unoptimized_ids"][:6],
            **score_wsp15(2, 4, 4, 4),
        })
    rem_unlisted_preopt = max(0, unlisted_count - idx_seo["unlisted_preoptimized_count"]) if unlisted_count > 0 else 0
    if rem_unlisted_preopt > 0:
        tasks.append({
            "stage": "unlisted_pre_optimize",
            "question": "Can still-unlisted videos be pre-indexed and title/description-optimized for future scheduling?",
            "skill": "studio_ask_seo",
            "remaining_unlisted": rem_unlisted_preopt,
            **score_wsp15(2, 4, 3, 4),
        })
    if idx_seo["non_ask_backlog"] > 0 or (not index_settled_empty and not unlisted_known):
        tasks.append({
            "stage": "catalog_archive_index",
            "question": "Are historical public/archive videos indexed and M2M SEO-woven?",
            "skill": "studio_ask_indexer",
            "non_ask_backlog": idx_seo["non_ask_backlog"],
            **score_wsp15(2, 3, 2, 3),
        })

    tasks.sort(key=lambda t: (-t["mps_score"], -t["importance"], -t["deferability"]))
    all_goals_complete = (
        not tasks and unlisted_known and unlisted_count == 0
        and not idx_seo["scheduled_unindexed_ids"] and not idx_seo["scheduled_unoptimized_ids"]
        and idx_seo["non_ask_backlog"] == 0
    )
    top_task = tasks[0] if tasks else {
        "stage": "channel_complete_timeout",
        "question": "All scheduling, indexing, and SEO goals complete — enter significant timeout.",
        "skill": "dae_spool_pilot",
        **score_wsp15(1, 1, 1, 1),
    }

    return {
        "channel_id": channel_id,
        "channel_key": channel_key,
        "channel_name": channel_entry.get("name") or channel_key,
        "browser": (
            (channel_entry.get("browser") or {}).get("preferred_browser")
            or (channel_entry.get("browser") or {}).get("comment_browser")
            or ("edge" if (channel_entry.get("browser") or {}).get("preferred_port") == 9223 else "chrome")
        ),
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "evaluated_at_ts": now_val,
        "comments": {
            "supported": comments_supported,
            "reply_gate_open": comment_reply_open,
            "comments_stop_active": comments_stop,
            "comment_stop_reason": gates.get("comment_quality_reason") if comments_stop else None,
            "comment_incident_id": gates.get("comment_quality_incident_id") if comments_stop else None,
            "reactions_only_available": comments_supported and reactions_enabled and comments_stop,
        },
        "scheduling": {
            "unlisted_known": unlisted_known,
            "unlisted_backlog": max(0, unlisted_count),
            "short": short_sched,
            "upload": upload_sched,
        },
        "indexing_and_seo": idx_seo,
        "wsp15_next_action": top_task,
        "wsp15_queue": tasks,
        "all_goals_complete": all_goals_complete,
    }


def refresh_all_channels_memex(
    *,
    role: str = "shorts",
    scheduler_mem_dir: Optional[Path] = None,
    index_root: Optional[Path] = None,
    now_ts: Optional[float] = None,
    persist: bool = True,
) -> Dict[str, Any]:
    """Evaluate all registered channels, update completion timeouts (6h..12h), and persist Memex."""
    from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channels_readonly

    now_val = float(now_ts if now_ts is not None else time.time())
    memex = load_memex(scheduler_mem_dir)
    prev_channels = memex.get("channels") if isinstance(memex.get("channels"), dict) else {}
    updated: Dict[str, Any] = dict(prev_channels)

    for ch in get_channels_readonly(role=role):
        if not isinstance(ch, dict) or not ch.get("id") or not ch.get("key"):
            continue
        key = str(ch["key"]).strip().lower()
        prev_row = prev_channels.get(key) if isinstance(prev_channels.get(key), dict) else {}
        prev_ct = (prev_row.get("completion_timeout") or {}) if isinstance(prev_row, dict) else {}
        prev_audits = prev_row.get("archived_audits") if isinstance(prev_row.get("archived_audits"), dict) else None
        ev = None
        try:
            from .video_lab_daily_feeder import (
                evaluate_channel_wsp15_spool_with_daily_feeder,
                feeder_runtime_enabled,
            )

            if feeder_runtime_enabled():
                ev = evaluate_channel_wsp15_spool_with_daily_feeder(
                    ch, scheduler_mem_dir=scheduler_mem_dir, index_root=index_root, now_ts=now_val
                )
        except Exception:
            ev = None
        if ev is None:
            ev = evaluate_channel_wsp15_spool(ch, scheduler_mem_dir=scheduler_mem_dir, index_root=index_root, now_ts=now_val)
        if prev_audits:
            ev["archived_audits"] = prev_audits
        if ev["all_goals_complete"]:
            prev_until = float(prev_ct.get("timeout_until_ts") or 0.0)
            if prev_ct.get("active") is True and prev_until > now_val:
                ev["completion_timeout"] = prev_ct
            else:
                streak = int(prev_ct.get("consecutive_complete") or 0) + 1
                dur = complete_channel_timeout_seconds(streak)
                until_ts = now_val + dur
                ev["completion_timeout"] = {
                    "active": True,
                    "consecutive_complete": streak,
                    "timeout_seconds": dur,
                    "timeout_until_ts": until_ts,
                    "timeout_until_iso": datetime.fromtimestamp(until_ts, tz=timezone.utc).isoformat(),
                }
        else:
            ev["completion_timeout"] = {
                "active": False, "consecutive_complete": 0, "timeout_seconds": 0.0, "timeout_until_ts": 0.0, "timeout_until_iso": None
            }
        updated[key] = ev

    memex["channels"] = updated
    if persist:
        try:
            save_memex(memex, scheduler_mem_dir)
        except OSError:
            pass
    return memex


def rank_browser_channels_wsp15(
    browser_channel_keys: Sequence[str],
    *,
    scheduler_mem_dir: Optional[Path] = None,
    index_root: Optional[Path] = None,
    now_ts: Optional[float] = None,
) -> List[str]:
    """Order a browser's channel keys by highest WSP 15 MPS score first, demoting completed channels."""
    now_val = float(now_ts if now_ts is not None else time.time())
    ch_map = refresh_all_channels_memex(scheduler_mem_dir=scheduler_mem_dir, index_root=index_root, now_ts=now_val, persist=True).get("channels") or {}
    return [
        k for _, k in sorted(
            enumerate(browser_channel_keys),
            key=lambda ik: (
                1 if ((ch_map.get(ik[1].lower()) or {}).get("completion_timeout") or {}).get("active")
                and float(((ch_map.get(ik[1].lower()) or {}).get("completion_timeout") or {}).get("timeout_until_ts") or 0.0) > now_val else 0,
                -int(((ch_map.get(ik[1].lower()) or {}).get("wsp15_next_action") or {}).get("mps_score") or 4),
                -int(((ch_map.get(ik[1].lower()) or {}).get("wsp15_next_action") or {}).get("importance") or 1),
                ik[0],
            ),
        )
    ]


def get_compact_memex_telemetry(scheduler_mem_dir: Optional[Path] = None) -> Dict[str, Any]:
    channels = load_memex(scheduler_mem_dir).get("channels") or {}
    out: Dict[str, Any] = {}
    now_val = time.time()
    for key, row in channels.items():
        if not isinstance(row, dict):
            continue
        nxt = row.get("wsp15_next_action") or {}
        sched = row.get("scheduling") or {}
        ct = row.get("completion_timeout") or {}
        rem = max(0.0, float(ct.get("timeout_until_ts") or 0.0) - now_val) if ct.get("active") else 0.0
        out[key] = {
            "stage": nxt.get("stage"),
            "mps": nxt.get("mps_score"),
            "priority": nxt.get("priority"),
            "shorts_scheduled": (sched.get("short") or {}).get("scheduled_count"),
            "shorts_horizon": (sched.get("short") or {}).get("horizon_end"),
            "videos_scheduled": (sched.get("upload") or {}).get("scheduled_count"),
            "videos_horizon": (sched.get("upload") or {}).get("horizon_end"),
            "scheduled_unindexed": len((row.get("indexing_and_seo") or {}).get("scheduled_unindexed_ids") or ()),
            "timeout_remaining_s": round(rem, 0),
        }
    return out


def get_priority_historical_unindexed_video_ids(
    channel_id: str,
    channel_key: str,
    *,
    index_root: Optional[Path] = None,
    targets_path: Optional[Path] = None,
    live_catalog_path: Optional[Path] = None,
) -> List[str]:
    """Return declarative unindexed public historical & completed-LIVE target video_ids for Ask Studio indexing."""
    norm_key = str(channel_key or "").strip().lower()
    idx_dir = Path(index_root) if index_root is not None else DEFAULT_INDEX_ROOT
    p = Path(targets_path) if targets_path is not None else (
        (idx_dir.parent / "video_lab" / "historical_emergence_targets.json")
        if index_root is not None
        else (REPO_ROOT / "memory" / "video_lab" / "historical_emergence_targets.json")
    )
    recs: List[Dict[str, Any]] = []
    if p.is_file():
        try:
            manifest = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(manifest, dict) and manifest.get("schema") == "historical_sequence.v1":
                if str(manifest.get("channel_key") or "").strip().lower() == norm_key:
                    env_key = str(manifest.get("channel_id_env") or "").strip()
                    resolved_cid = (os.getenv(env_key, "").strip() if env_key else "") or str(manifest.get("channel_id") or "").strip()
                    if not resolved_cid:
                        from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_key
                        resolved_cid = str((get_channel_by_key(channel_key) or {}).get("id") or "").strip()
                    if not (channel_id and resolved_cid and resolved_cid != channel_id):
                        m_recs = [
                            r for r in (manifest.get("recordings") or ())
                            if isinstance(r, dict)
                            and str(r.get("visibility") or "").strip().lower() == "public"
                            and re.fullmatch(r"[\w-]{11}", str(r.get("video_id") or ""), re.ASCII)
                            and r.get("index_only_preserve_public_copy", True)
                        ]
                        m_recs.sort(key=lambda r: (int(r.get("priority_rank", 999)), str(r.get("published_at") or ""), str(r.get("video_id"))))
                        recs.extend(m_recs)
        except Exception:
            pass

    live_p = Path(live_catalog_path) if live_catalog_path is not None else (
        (idx_dir.parent / "video_lab" / "live_streams_catalog.json")
        if index_root is not None
        else (REPO_ROOT / "memory" / "video_lab" / "live_streams_catalog.json")
    )
    if live_p.is_file():
        try:
            lcat = json.loads(live_p.read_text(encoding="utf-8"))
            ch_row = ((lcat.get("channels") or {}).get(norm_key)) if isinstance(lcat, dict) else None
            if isinstance(ch_row, dict) and (not channel_id or not ch_row.get("channel_id") or ch_row.get("channel_id") == channel_id):
                seen_r = {str(r["video_id"]) for r in recs}
                for lr in (ch_row.get("lives") or ()):
                    if isinstance(lr, dict) and re.fullmatch(r"[\w-]{11}", str(lr.get("video_id") or ""), re.ASCII):
                        lvid = str(lr["video_id"])
                        if lvid not in seen_r and str(lr.get("visibility") or "public").lower() == "public":
                            recs.append({"video_id": lvid})
                            seen_r.add(lvid)
        except Exception:
            pass

    if not recs:
        return []
    ch_dir = idx_dir / norm_key
    out: List[str] = []
    for r in recs:
        vid = str(r["video_id"])
        jf = ch_dir / f"{vid}.json"
        if jf.is_file():
            try:
                jd = json.loads(jf.read_text(encoding="utf-8"))
                if ((jd.get("metadata") or {}).get("provenance") or {}).get("provider") == "youtube_studio_ask":
                    continue
            except (OSError, ValueError):
                pass
        if vid not in out:
            out.append(vid)
    return out


async def preoptimize_unlisted_batch(
    driver: Any,
    channel_key: str,
    channel_id: str,
    *,
    content_type: str = "short",
    max_videos: int = 2,
    index_root: Optional[Path] = None,
    stop_event: Any = None,
) -> Dict[str, Any]:
    """Pre-index & SEO-optimize still-Unlisted videos via Ask Studio while preserving Unlisted visibility."""
    from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import INDEX_ROOT, StudioAskIndexer
    from modules.ai_intelligence.video_indexer.src.video_index_store import VideoIndexStore
    from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_key
    from .content_page_scheduler import ContentPageScheduler
    from .dom_automation import YouTubeStudioDOM
    from .index_weave import build_index_metadata_context, load_index_json

    idx_dir = Path(index_root) if index_root is not None else Path(os.getenv("VIDEO_INDEXER_ARTIFACT_PATH") or INDEX_ROOT)
    dom = YouTubeStudioDOM(driver)
    cps = ContentPageScheduler(driver, dom)
    summary: Dict[str, Any] = {"channel_key": channel_key, "channel_id": channel_id, "content_type": content_type, "preoptimized": [], "skipped": [], "errors": []}
    if not cps.navigate_to_content(channel_key, content_type=content_type, visibility="UNLISTED"):
        summary["errors"].append("unlisted_catalog_navigation_failed")
        return summary

    candidates: List[Tuple[str, str]] = []
    for row in (dom.get_unlisted_videos() or ()):
        vid, title = str((row or {}).get("video_id") or "").strip(), str((row or {}).get("title") or "").strip()
        if not vid:
            continue
        existing = load_index_json(channel_key=channel_key, video_id=vid, base_dir=idx_dir)
        if isinstance(existing, dict) and isinstance(existing.get("preoptimization"), dict) and existing["preoptimization"].get("unlisted_seo_ready") is True:
            summary["skipped"].append(vid)
            continue
        candidates.append((vid, title))
        if len(candidates) >= max(1, int(max_videos)):
            break
    if not candidates:
        return summary

    reg_entry = get_channel_by_key(channel_key) or {"id": channel_id, "key": channel_key}
    store = VideoIndexStore(base_path=str(idx_dir / channel_key))
    ask_indexer = StudioAskIndexer(driver=driver, max_videos_per_cycle=len(candidates))

    for vid, row_title in candidates:
        if stop_event is not None and getattr(stop_event, "is_set", lambda: False)():
            break
        try:
            if not isinstance(load_index_json(channel_key=channel_key, video_id=vid, base_dir=idx_dir), dict):
                ask_res = await ask_indexer.ask_about_video(vid, channel_entry=reg_entry, channel_id=channel_id)
                if not ask_res.success:
                    summary["errors"].append(f"{vid}:{ask_res.error or 'ask_failed'}")
                    continue
                store.save_index(vid, ask_indexer._ask_result_to_index_data(ask_res, channel_key=channel_key, content_type=content_type))
            dom.navigate_to_video(vid)
            if str(dom.read_edit_page_visibility() or "").strip().lower() != "unlisted":
                summary["skipped"].append(vid)
                continue
            cur_title = str(dom.read_title() or row_title or "").strip() if hasattr(dom, "read_title") else row_title
            cur_desc = str(dom.read_description() or "") if hasattr(dom, "read_description") else ""
            ctx = build_index_metadata_context(
                channel_key=channel_key, video_id=vid, original_title=cur_title, base_description=cur_desc,
                inform_title=True, enhance_description=True, base_dir=idx_dir, content_type=content_type,
            )
            changed = False
            if ctx is not None:
                if ctx.new_title and ctx.new_title != cur_title:
                    dom.edit_title(ctx.new_title)
                    changed = True
                if ctx.new_description and ctx.new_description != cur_desc:
                    dom.edit_description(ctx.new_description)
                    changed = True
                if changed:
                    dom.click_save()
            jf = idx_dir / channel_key / f"{vid}.json"
            if jf.is_file():
                jd = json.loads(jf.read_text(encoding="utf-8"))
                jd["preoptimization"] = {"unlisted_seo_ready": True, "preoptimized_at": datetime.now(timezone.utc).isoformat(), "visibility_preserved": "unlisted", "metadata_updated": changed}
                jf.write_text(json.dumps(jd, indent=2, ensure_ascii=False), encoding="utf-8")
            summary["preoptimized"].append(vid)
        except Exception as exc:
            summary["errors"].append(f"{vid}:{type(exc).__name__}")
    try:
        cps.navigate_to_content(channel_key, content_type=content_type, visibility="UNLISTED")
    except Exception:
        pass
    return summary


def run_dae_process_schema_audit(
    *,
    scheduler_mem_dir: Optional[Path] = None,
    index_root: Optional[Path] = None,
    probe_ports: bool = True,
    now_ts: Optional[float] = None,
) -> Dict[str, Any]:
    """Run the 6-process YouTube DAE & DAEmon verification schema."""
    from modules.ai_intelligence.video_indexer.src.ask_answer import response_digest
    from modules.ai_intelligence.video_indexer.src.copy_review import audit_video_seo, build_seo_ask_prompt, compose_seo_copy
    from modules.communication.livechat.src.automation_gates import gate_snapshot
    from modules.communication.livechat.src.studio_stall import rectify_safe_studio_stall
    from .channel_config import is_port_available

    now_val = float(now_ts if now_ts is not None else time.time())
    memex = refresh_all_channels_memex(scheduler_mem_dir=scheduler_mem_dir, index_root=index_root, now_ts=now_val, persist=True)
    channels = memex.get("channels") or {}
    gates = gate_snapshot()

    watchdog_check = {
        "ok": callable(rectify_safe_studio_stall),
        "rectifier_wired": callable(rectify_safe_studio_stall),
        "chrome_9222_responding": is_port_available(9222) if probe_ports else None,
        "edge_9223_responding": is_port_available(9223) if probe_ports else None,
    }
    comments_stop = bool(gates.get("comments_stop_active"))
    commenting_check = {
        "ok": True,
        "question": "Are comments enabled, or gated by a quality incident?",
        "reply_gate_open": not comments_stop and bool(gates.get("comment_engagement")),
        "reactions_enabled": bool(gates.get("comment_reactions")),
        "comments_stop_active": comments_stop,
        "quality_incident_id": gates.get("comment_quality_incident_id") if comments_stop else None,
        "quality_reason": gates.get("comment_quality_reason") if comments_stop else None,
        "status": "reactions_only_quality_stop_latched" if comments_stop and gates.get("comment_reactions") else ("halted" if comments_stop else "active"),
    }
    sched_summary = {
        key: {
            "unlisted_backlog": (row.get("scheduling") or {}).get("unlisted_backlog"),
            "shorts_scheduled": ((row.get("scheduling") or {}).get("short") or {}).get("scheduled_count"),
            "shorts_horizon_end": ((row.get("scheduling") or {}).get("short") or {}).get("horizon_end"),
            "shorts_next_pickup": ((row.get("scheduling") or {}).get("short") or {}).get("next_pickup_slot"),
            "videos_scheduled": ((row.get("scheduling") or {}).get("upload") or {}).get("scheduled_count"),
            "videos_horizon_end": ((row.get("scheduling") or {}).get("upload") or {}).get("horizon_end"),
            "videos_next_pickup": ((row.get("scheduling") or {}).get("upload") or {}).get("next_pickup_slot"),
        }
        for key, row in channels.items()
    }
    scheduling_check = {"ok": len(sched_summary) > 0, "question": "Are there scheduled posts, where are they scheduled to, and where do we pick up from?", "channels": sched_summary}
    indexing_check = {
        "ok": True,
        "question": "Are the scheduled videos Ask-Studio indexed?",
        "total_scheduled_unindexed": sum(len((r.get("indexing_and_seo") or {}).get("scheduled_unindexed_ids") or ()) for r in channels.values()),
        "by_channel": {k: (r.get("indexing_and_seo") or {}).get("scheduled_unindexed_ids") or [] for k, r in channels.items()},
    }

    probe_vid = "SchemaPrb01"
    probe_ans = json.dumps({
        "source_video_id": probe_vid, "content_category": "educational", "topics": ["Japan Residency", "Startup Visa"],
        "title_optimized": False, "suggested_title": "How Japan's Startup Visa Works: Step-by-Step Residency Guide",
        "viewer_description": "Learn the exact municipal approval steps, capital requirements, and renewal timeline for Japan's Startup Visa residency pathway.",
        "segments": [{"time": "0:00", "topic": "Startup Visa Overview", "summary": "Municipal endorsement flow."}, {"time": "2:15", "topic": "Immigration Filing", "summary": "COE submission checklist."}],
    }, ensure_ascii=False, separators=(",", ":"))
    probe_index = {
        "video_id": probe_vid, "channel": "move2japan", "indexed_at": "2026-12-25T00:00:00+00:00",
        "transcript_source": "gemini_summary", "success": True,
        "metadata": {"retrieval_eligible": True, "topics": ["Japan Residency", "Startup Visa"], "provenance": {"provider": "youtube_studio_ask", "capture": "settled_studio_edit_answer", "identity_verified": True, "requested_video_id": probe_vid, "response_video_id": probe_vid, "response_sha256": response_digest(probe_ans)}},
        "gemini_summary": {"ask_response": probe_ans},
    }
    probe_prompt = build_seo_ask_prompt("0 - 0:55 from raw stream clip", probe_vid, content_type="upload")
    probe_issues = audit_video_seo("0 - 0:55 from raw stream clip", "thin", video_id=probe_vid, content_type="upload", index=probe_index)
    new_t, new_d = compose_seo_copy("0 - 0:55 from raw stream clip", "thin", probe_ans, probe_vid, content_type="upload", seo_issues=probe_issues)
    seo_ok = "\n" not in probe_prompt and new_t == "How Japan's Startup Visa Works: Step-by-Step Residency Guide" and "Chapters:\n0:00 Startup Visa Overview" in new_d
    seo_check = {"ok": seo_ok, "question": "Is Ask Studio title, description, and chapter SEO optimization operational?", "title_upgraded": new_t != "0 - 0:55 from raw stream clip", "chapters_generated": "Chapters:\n0:00" in new_d}

    spool_table = {
        k: {
            "next_stage": (r.get("wsp15_next_action") or {}).get("stage"),
            "mps_score": (r.get("wsp15_next_action") or {}).get("mps_score"),
            "priority": (r.get("wsp15_next_action") or {}).get("priority"),
            "all_goals_complete": r.get("all_goals_complete"),
            "timeout_seconds": (r.get("completion_timeout") or {}).get("timeout_seconds"),
        }
        for k, r in channels.items()
    }
    wsp15_check = {"ok": len(spool_table) > 0, "question": "Are channels rated with WSP 15 MPS and completed channels placed on significant timeout?", "channels": spool_table}

    schemas = {
        "daemon_watchdog": watchdog_check,
        "commenting_probe": commenting_check,
        "scheduling_memex": scheduling_check,
        "scheduled_indexing": indexing_check,
        "ask_studio_title_desc_seo": seo_check,
        "wsp15_spool_and_timeout": wsp15_check,
    }
    overall_ok = all(bool(chk.get("ok")) for chk in schemas.values())
    audited_at = datetime.now(timezone.utc).isoformat()
    memex["last_schema_audit"] = {"ok": overall_ok, "audited_at": audited_at, "schema_verdicts": {k: bool(v.get("ok")) for k, v in schemas.items()}}
    try:
        save_memex(memex, scheduler_mem_dir)
    except OSError:
        pass
    return {"ok": overall_ok, "audited_at": audited_at, "schemas": schemas}


# CLI test
if __name__ == "__main__":
    import time

    vitals = DAEVitals()
    
    # Simulate operations
    for i in range(10):
        vitals.record_op(success=i % 3 != 0)  # 30% failures
        time.sleep(0.1)
    
    vitals.record_oops()
    vitals.record_fallback(success=True)
    vitals.record_channel(processed=True)
    
    print(vitals.to_dashboard())
    print(f"Critical: {vitals.is_critical()}")
    alert = vitals.check_and_alert()
    if alert:
        print(alert)
