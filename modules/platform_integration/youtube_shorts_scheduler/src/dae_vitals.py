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



# WSP 62 Modular Extraction: WSP 15 Spooler, Complete-Channel Timeouts & Schema Audit
from .dae_wsp15_spool import (
    _inspect_channel_indexing_and_seo,
    _inspect_tracker_surface,
    _parse_slot_sort_key,
    complete_channel_timeout_seconds,
    evaluate_channel_wsp15_spool,
    get_compact_memex_telemetry,
    get_priority_historical_unindexed_video_ids,
    get_scheduled_unindexed_video_ids,
    is_channel_in_complete_timeout,
    rank_browser_channels_wsp15,
    refresh_all_channels_memex,
    run_dae_process_schema_audit,
)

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
