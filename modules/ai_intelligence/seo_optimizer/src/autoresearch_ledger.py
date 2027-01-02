# -*- coding: utf-8 -*-
"""Canonical Auto-Research Measure Accounting Ledger & SEO Metadata Scorer.

Powered by `Blood v0.0.26` WASM (`seo_kernel.wasm`) for deterministic YouTube
SEO metadata quality scoring, WSP 15 zero-unlisted reschedule prioritization,
and 24h / 72h / 7d post-intervention view-velocity lift evaluation.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Sequence

from .seo_wasm_bridge import (
    FLAG_GENERIC_TEMPLATE_SPAM,
    FLAG_HAS_ASK_GROUNDING,
    FLAG_LONG_FORM_UPLOAD,
    FLAG_PLACEHOLDER_OR_HIGHLIGHT,
    FLAG_TOPIC_ALIGNED,
    VERDICT_NAMES,
    evaluate_autoresearch_lift,
    score_seo_metadata,
)

AUTORESEARCH_LEDGER_FILENAME = "_seo_autoresearch_ledger.json"
AUTORESEARCH_EVENTS_FILENAME = "_seo_autoresearch_events.jsonl"
DEFAULT_PROTECTED_VIDEO_IDS = frozenset({"t75gG4gMgVE"})
_HASHTAG_RE = re.compile(r"#\w{2,40}")
_CHAPTER_RE = re.compile(r"(?m)^\s*(?:\d+:)?\d{1,2}:\d{2}\s+\S")
_TEMPLATE_SPAM_RE = re.compile(
    r"(?:anti[-\s]?fascist\s+music\s+exposing|ffcpln\s+music|subscribe\s+for\s+more)",
    re.IGNORECASE,
)


def env_truthy(name: str, default: str = "0") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


def zero_unlisted_reschedule_enabled() -> bool:
    return (
        env_truthy("YT_ZERO_UNLISTED_SEO_RESCHEDULE_ENABLED", "0")
        or env_truthy("YT_PUBLIC_RESCHEDULE_APPLY", "0")
        or env_truthy("YT_PUBLIC_ENHANCE_APPLY", "0")
    )


def is_protected_video(video_id: str) -> bool:
    vid = str(video_id or "").strip()
    if not vid:
        return True
    extra = {tok.strip() for tok in os.getenv("YT_PROTECTED_TITLE_VIDEO_IDS", "").split(",") if tok.strip()}
    return vid in (DEFAULT_PROTECTED_VIDEO_IDS | extra)


def channel_effective_pipe_target(
    channel_key: str,
    base_target: int,
    channel_config: Optional[Dict[str, Any]] = None,
) -> int:
    key = str(channel_key or "").strip().lower()
    env_key = f"YT_PIPE_TARGET_{re.sub(r'[^A-Z0-9]+', '_', key.upper())}"
    raw_override = os.getenv(env_key, "").strip()
    if raw_override:
        try:
            val = int(raw_override)
            if val > 0:
                return val
        except ValueError:
            pass
    if base_target <= 0:
        return 0
    cfg = channel_config
    if not isinstance(cfg, dict) and key:
        try:
            from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_key

            cfg = get_channel_by_key(key) or {}
        except Exception:
            cfg = {}
    shorts = (cfg.get("shorts") or {}) if isinstance(cfg, dict) else {}
    reg_target = shorts.get("pipe_target")
    if isinstance(reg_target, int) and reg_target > base_target:
        return reg_target
    return int(base_target)


def score_video_seo_copy(
    title: str,
    description: str,
    *,
    content_type: str = "short",
    has_ask_grounding: bool = False,
    topic_aligned: bool = True,
    backend: str = "auto",
) -> Dict[str, Any]:
    """Evaluate title + description quality (`0..10000` bp) through Blood `seo_kernel.wasm`."""
    t_str = str(title or "").strip()
    d_body = str(description or "").split("[Ask Studio video index ", 1)[0].strip()
    t_tags = len(_HASHTAG_RE.findall(t_str))
    d_tags = len(_HASHTAG_RE.findall(d_body))
    chapters = len(_CHAPTER_RE.findall(d_body))
    flags = 0
    if content_type == "upload":
        flags |= FLAG_LONG_FORM_UPLOAD
    if re.search(r"\bhighlight\b", t_str, re.IGNORECASE) or not t_str:
        flags |= FLAG_PLACEHOLDER_OR_HIGHLIGHT
    if _TEMPLATE_SPAM_RE.search(t_str):
        flags |= FLAG_GENERIC_TEMPLATE_SPAM
    if has_ask_grounding:
        flags |= FLAG_HAS_ASK_GROUNDING
    if topic_aligned:
        flags |= FLAG_TOPIC_ALIGNED
    tier, issue_mask, score_bp = score_seo_metadata(
        len(t_str), t_tags, len(d_body), d_tags, chapters, flags, backend=backend
    )
    return {
        "tier": tier,
        "issue_mask": issue_mask,
        "score_bp": score_bp,
        "score_pct": round(score_bp / 100.0, 2),
        "title_hashtags": t_tags,
        "desc_hashtags": d_tags,
        "chapters": chapters,
    }


def _default_index_root() -> Path:
    from modules.platform_integration.youtube_shorts_scheduler.src.index_weave import get_index_base_dir

    return get_index_base_dir()


def persistence_allowed(base_dir: Optional[Path]) -> bool:
    if os.getenv("PYTHON_DOTENV_DISABLED") != "1":
        return True
    if base_dir is None:
        return False
    repo_root = Path(__file__).resolve().parents[4]
    try:
        resolved = Path(base_dir).resolve()
        return repo_root.resolve() not in (resolved, *resolved.parents)
    except OSError:
        return False


_persistence_allowed = persistence_allowed


class SEOAutoResearchLedger:
    """Measure-accounting ledger tracking before/after view velocity across 24h, 72h, and 7d checkpoints."""

    def __init__(self, channel_key: str, *, base_dir: Optional[Path] = None):
        self.channel_key = str(channel_key or "unknown").strip().lower()
        self.root = Path(base_dir) if base_dir is not None else _default_index_root()
        self.channel_dir = self.root / self.channel_key
        self.ledger_path = self.channel_dir / AUTORESEARCH_LEDGER_FILENAME
        self.events_path = self.channel_dir / AUTORESEARCH_EVENTS_FILENAME

    def load(self) -> Dict[str, Any]:
        if self.ledger_path.is_file():
            try:
                doc = json.loads(self.ledger_path.read_text(encoding="utf-8"))
                if isinstance(doc, dict) and isinstance(doc.get("experiments"), dict):
                    return doc
            except (OSError, ValueError):
                pass
        return {
            "schema_version": "yt_seo_autoresearch_ledger.v2_blood",
            "channel": self.channel_key,
            "updated_at": None,
            "last_pass_ts": 0.0,
            "summary": {"total_interventions": 0, "lift_confirmed": 0, "neutral": 0, "underperformed": 0},
            "experiments": {},
        }

    def save(self, doc: Dict[str, Any]) -> Optional[Path]:
        if not _persistence_allowed(self.root):
            return None
        doc["schema_version"] = "yt_seo_autoresearch_ledger.v2_blood"
        doc["channel"] = self.channel_key
        doc["updated_at"] = datetime.now(timezone.utc).isoformat()
        try:
            self.channel_dir.mkdir(parents=True, exist_ok=True)
            tmp = self.ledger_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, self.ledger_path)
            return self.ledger_path
        except OSError:
            return None

    def _append_event(self, event: Dict[str, Any]) -> None:
        if not _persistence_allowed(self.root):
            return
        try:
            self.channel_dir.mkdir(parents=True, exist_ok=True)
            with self.events_path.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(event, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def is_in_cooldown(
        self,
        video_id: str,
        *,
        now_ts: Optional[float] = None,
        cooldown_hours: Optional[float] = None,
    ) -> bool:
        if is_protected_video(video_id):
            return True
        now_val = float(now_ts if now_ts is not None else time.time())
        if cooldown_hours is None:
            try:
                cooldown_hours = max(1.0, float(os.getenv("YT_SEO_AUTORESEARCH_COOLDOWN_HOURS", "168")))
            except ValueError:
                cooldown_hours = 168.0
        exp = (self.load().get("experiments") or {}).get(video_id)
        if not isinstance(exp, dict):
            return False
        rec_ts = float(exp.get("recorded_at_ts") or 0.0)
        return rec_ts > 0.0 and (now_val - rec_ts) < (cooldown_hours * 3600.0)

    def record_intervention(
        self,
        *,
        channel_id: str,
        video_id: str,
        action: str,
        views_before: int,
        age_days_before: float,
        title_before: str,
        title_after: str,
        description_before: str,
        description_after: str,
        visibility_before: str,
        applied_hashtags: Sequence[str] = (),
        topics: Sequence[str] = (),
        scheduled_slot: Optional[str] = None,
        content_type: str = "short",
        prompt_chars: int = 0,
        ask_elapsed_ms: int = 0,
        now_ts: Optional[float] = None,
    ) -> Dict[str, Any]:
        from modules.platform_integration.youtube_shorts_scheduler.src.low_view_recovery import record_rsi_experiment

        now_val = float(now_ts if now_ts is not None else time.time())
        iso_now = datetime.fromtimestamp(now_val, tz=timezone.utc).isoformat()
        exp_id = f"seores-{self.channel_key}-{video_id}-{int(now_val)}"
        safe_age = max(1.0, float(age_days_before or 1.0))
        vpd_before = round(max(0, int(views_before)) / safe_age, 4)
        seo_before = score_video_seo_copy(title_before, description_before, content_type=content_type)
        seo_after = score_video_seo_copy(
            title_after, description_after, content_type=content_type, has_ask_grounding=True, topic_aligned=True
        )
        tags = [t for t in (applied_hashtags or ()) if isinstance(t, str) and re.fullmatch(r"#\w{2,40}", t)][:8]
        doc = self.load()
        prev = doc["experiments"].get(video_id) if isinstance(doc["experiments"].get(video_id), dict) else {}
        revision = int(prev.get("revision") or 0) + 1
        entry = {
            "experiment_id": exp_id,
            "revision": revision,
            "channel_key": self.channel_key,
            "channel_id": channel_id,
            "video_id": video_id,
            "content_type": content_type,
            "action": action,
            "recorded_at": iso_now,
            "recorded_at_ts": now_val,
            "baseline": {
                "views_before": max(0, int(views_before)),
                "age_days_before": round(safe_age, 2),
                "views_per_day_before": vpd_before,
                "visibility_before": visibility_before,
                "title_before": title_before,
                "seo_score_bp_before": seo_before["score_bp"],
                "title_sha256_before": hashlib.sha256((title_before or "").encode("utf-8")).hexdigest(),
                "description_sha256_before": hashlib.sha256((description_before or "").encode("utf-8")).hexdigest(),
            },
            "intervention": {
                "title_after": title_after,
                "seo_score_bp_after": seo_after["score_bp"],
                "seo_score_delta_bp": seo_after["score_bp"] - seo_before["score_bp"],
                "title_sha256_after": hashlib.sha256((title_after or "").encode("utf-8")).hexdigest(),
                "description_sha256_after": hashlib.sha256((description_after or "").encode("utf-8")).hexdigest(),
                "applied_hashtags": tags,
                "topics": [str(t) for t in (topics or ()) if str(t).strip()][:6],
                "scheduled_slot": scheduled_slot,
                "prompt_chars": int(prompt_chars),
                "ask_elapsed_ms": int(ask_elapsed_ms),
            },
            "checkpoints": {},
            "latest_verdict": "PENDING_24H",
        }
        doc["experiments"][video_id] = entry
        doc["last_pass_ts"] = now_val
        doc.setdefault("summary", {})["total_interventions"] = (
            int(doc.get("summary", {}).get("total_interventions") or 0) + 1
        )
        self.save(doc)
        self._append_event({"event": "seo_intervention_recorded", **entry})
        if persistence_allowed(self.root):
            record_rsi_experiment(
                self.channel_key,
                video_id=video_id,
                action=action,
                baseline_views=max(0, int(views_before)),
                hashtags=tags,
                slot_et=scheduled_slot,
                content_type=content_type,
                base_dir=self.root,
                now=datetime.fromtimestamp(now_val, tz=timezone.utc),
            )
        return entry

    def evaluate_checkpoints(
        self,
        rows: Sequence[Dict[str, Any]],
        *,
        now_ts: Optional[float] = None,
    ) -> Dict[str, Any]:
        from modules.platform_integration.youtube_shorts_scheduler.src.low_view_recovery import numeric_views

        now_val = float(now_ts if now_ts is not None else time.time())
        doc = self.load()
        exps = doc.get("experiments") or {}
        views_map: Dict[str, int] = {}
        for row in rows or ():
            if not isinstance(row, dict) or not isinstance(row.get("video_id"), str):
                continue
            v = numeric_views(row.get("views_text")) if "views_text" in row else row.get("views")
            if isinstance(v, int) and v >= 0:
                views_map[row["video_id"]] = v

        windows = (("24h", 86400), ("72h", 259200), ("7d", 604800))
        changed = False
        lift_cnt = neutral_cnt = under_cnt = evaluated = 0
        promoted_tags: Dict[str, int] = {}

        for vid, exp in exps.items():
            if not isinstance(exp, dict):
                continue
            if vid in views_map:
                cur_views = views_map[vid]
                rec_ts = float(exp.get("recorded_at_ts") or 0.0)
                elapsed_s = int(max(0.0, now_val - rec_ts)) if rec_ts > 0 else 0
                base = exp.get("baseline") or {}
                v_before = int(base.get("views_before") or 0)
                age_x100 = max(100, int(round(float(base.get("age_days_before") or 1.0) * 100)))
                cps = exp.setdefault("checkpoints", {})

                for label, thresh_s in windows:
                    if elapsed_s >= thresh_s and label not in cps:
                        verdict_code, _, ratio_bp, pos_delta = evaluate_autoresearch_lift(
                            elapsed_s, v_before, age_x100, cur_views
                        )
                        verdict = VERDICT_NAMES.get(verdict_code, "NEUTRAL")
                        delta_v = cur_views - v_before
                        cps[label] = {
                            "evaluated_at": datetime.fromtimestamp(now_val, tz=timezone.utc).isoformat(),
                            "views_observed": cur_views,
                            "delta_views": delta_v,
                            "positive_lift": pos_delta,
                            "velocity_ratio": round(ratio_bp / 10000.0, 3),
                            "verdict": verdict,
                        }
                        exp["latest_verdict"] = verdict
                        evaluated += 1
                        changed = True
                        self._record_wre_outcome(exp, cps[label], window=label)

            verdict_now = str(exp.get("latest_verdict") or "")
            if verdict_now == "LIFT_CONFIRMED":
                lift_cnt += 1
                latest_cp = next(
                    (exp.get("checkpoints", {}).get(w) for w in ("7d", "72h", "24h") if w in (exp.get("checkpoints") or {})),
                    {},
                )
                gain = max(1, int((latest_cp or {}).get("delta_views") or 1))
                for t in (exp.get("intervention") or {}).get("applied_hashtags") or ():
                    promoted_tags[t] = promoted_tags.get(t, 0) + gain
            elif verdict_now == "UNDERPERFORMED":
                under_cnt += 1
            elif verdict_now == "NEUTRAL":
                neutral_cnt += 1

        doc["summary"] = {
            "total_interventions": len(exps),
            "lift_confirmed": lift_cnt,
            "neutral": neutral_cnt,
            "underperformed": under_cnt,
            "promoted_hashtags": promoted_tags,
        }
        if changed:
            self.save(doc)
        return {"evaluated_now": evaluated, **doc["summary"]}

    @staticmethod
    def _record_wre_outcome(exp: Dict[str, Any], checkpoint: Dict[str, Any], *, window: str) -> None:
        if os.getenv("PYTHON_DOTENV_DISABLED") == "1" or "PYTEST_CURRENT_TEST" in os.environ:
            return
        try:
            from modules.infrastructure.wre_core.src.pattern_memory import PatternMemory, SkillOutcome

            verdict = checkpoint.get("verdict", "NEUTRAL")
            quality = 1.0 if verdict == "LIFT_CONFIRMED" else (0.55 if verdict == "NEUTRAL" else 0.2)
            PatternMemory().store_outcome(
                SkillOutcome(
                    execution_id=f"seo-autoresearch-{uuid.uuid4().hex[:12]}",
                    skill_name="seo_optimizer_blood_autoresearch",
                    agent="0102",
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    input_context=json.dumps(
                        {"channel": exp.get("channel_key"), "video_id": exp.get("video_id"), "window": window}
                    ),
                    output_result=json.dumps(checkpoint),
                    success=verdict != "UNDERPERFORMED",
                    pattern_fidelity=1.0,
                    outcome_quality=quality,
                    execution_time_ms=int((exp.get("intervention") or {}).get("ask_elapsed_ms") or 0),
                    step_count=1,
                    notes=f"verdict={verdict} delta={checkpoint.get('delta_views')}",
                )
            )
        except Exception:
            pass
