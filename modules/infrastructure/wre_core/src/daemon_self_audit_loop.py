#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Continuous 0102 daemon self-audit loop with policy-bound auto-fixes."""

from __future__ import annotations

import hashlib
import json
import logging
import math
from inspect import getattr_static
import os
import re
import sqlite3
import threading
import time
from dataclasses import asdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from modules.infrastructure.wre_core.src.daemon_self_audit_outcomes import (
    classify_fix_outcome,
    record_fix_feedback,
)
from modules.infrastructure.wre_core.src.improvement_job_contract import (
    ImprovementRiskLevel,
    ImprovementScope,
    ImprovementType,
    create_improvement_job,
)
from modules.infrastructure.wre_core.src.reddog_direction import RedDogDirector
from modules.infrastructure.shared_utilities.runtime_artifact_safety import (
    redact_runtime_text,
    runtime_operation_lock,
    secure_append_runtime_text,
    secure_read_confined_bytes,
    secure_replace_runtime_text,
    validate_runtime_root_path,
)

logger = logging.getLogger(__name__)


def resolve_daemon_self_audit_runtime_root(
    repo_root: Path | str,
    *,
    environ: Mapping[str, str] | None = None,
) -> Path:
    """Resolve the single external runtime root used by self-audit producers and consumers."""

    root = Path(repo_root).resolve()
    env = os.environ if environ is None else environ
    explicit = str(env.get("OPENCLAW_SELF_AUDIT_RUNTIME_ROOT", "")).strip()
    resident_root = str(env.get("REDDOG_RESIDENT_RUNTIME_ROOT", "")).strip()
    if explicit:
        candidate = Path(explicit)
        if not candidate.is_absolute():
            candidate = root.parent / candidate
    elif resident_root:
        base = Path(resident_root)
        if not base.is_absolute():
            base = root.parent / base
        candidate = base / "daemon_self_audit"
    else:
        slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", root.name).strip("-_")
        candidate = (
            root.parent
            / ".reddog"
            / "resident"
            / (slug or "repository")
            / "daemon_self_audit"
        )
    return validate_runtime_root_path(candidate, repo_root=root)


@dataclass
class SelfAuditEvent:
    timestamp: float
    source_file: str
    signature: str
    line: str
    recommended_fix: str
    auto_fix_attempted: bool
    auto_fix_result: str
    improvement_job_id: str = ""
    improvement_direction: str = ""
    redaction_applied: bool = False
    redaction_replacements: int = 0
    line_truncated: bool = False


@dataclass
class SelfAuditEscalation:
    timestamp: float
    signature: str
    source_file: str
    event_count: int
    recommended_fix: str
    last_fix_result: str
    dispatch_attempted: bool
    dispatch_result: str


_SCAN_ERROR_CODES = frozenset({
    "discovery_excluded", "discovery_failed", "stat_failed", "read_failed",
    "scan_failed", "scan_interrupted",
})


def _empty_scan_status(outcome="never_scanned", attempt_id=0):
    return {
        "attempt_id": attempt_id, "outcome": outcome, "event_count": None,
        "coverage": "unknown", "error_codes": [],
        "started_at_monotonic": None, "completed_at_monotonic": None,
        "last_success": None, "last_success_age_sec": None,
        "sampled_at_monotonic": None, "clock_valid": False,
    }


class _ScanStatus:
    """Volatile per-instance diagnostics, independent of the long scan lock."""

    def __init__(self, clock):
        self.clock = time.monotonic if clock is None else clock
        self.lock = threading.Lock()
        self.high_water = None
        self.result = _empty_scan_status()
        self.last_success = None

    def _now(self):
        try:
            now = self.clock()
            if type(now) not in (int, float) or not math.isfinite(now) or now < 0:
                return None
            if self.high_water is not None and now < self.high_water:
                return None
            self.high_water = now
            return now
        except Exception:
            return None

    def begin(self):
        with self.lock:
            self.result = _empty_scan_status("running", self.result["attempt_id"] + 1)
            self.result["started_at_monotonic"] = self._now()

    def inputs(self, count):
        with self.lock:
            self.result["coverage"] = "bounded" if count else "no_inputs"

    def issue(self, code):
        with self.lock:
            if self.result["outcome"] == "running" and code not in self.result["error_codes"]:
                self.result["error_codes"].append(code)

    def finish(self, count, *, failed=False):
        with self.lock:
            now = self._now()
            outcome = "failed" if failed else ("partial" if self.result["error_codes"] else "completed")
            self.result.update(outcome=outcome, event_count=count, completed_at_monotonic=now)
            if outcome != "completed":
                self.result["coverage"] = "unknown" if failed else "known_partial"
            if (outcome == "completed" and self.result["coverage"] == "bounded"
                    and now is not None and self.result["started_at_monotonic"] is not None):
                self.last_success = {
                    "attempt_id": self.result["attempt_id"],
                    "completed_at_monotonic": now, "event_count": count,
                }

    def snapshot(self):
        with self.lock:
            now = self._now()
            success = dict(self.last_success) if self.last_success is not None else None
            age = None if now is None or success is None else now - success["completed_at_monotonic"]
            return {
                **self.result, "error_codes": list(self.result["error_codes"]),
                "last_success": success, "last_success_age_sec": age,
                "sampled_at_monotonic": now, "clock_valid": now is not None,
            }


def _note_scan_issue(loop, code):
    state = getattr(loop, "_scan_status", None)
    if state is not None:
        state.issue(code)


def _attempt_scan(loop, *, propagate):
    with loop._scan_lock:
        loop._scan_status.begin()
        try:
            count = loop._scan_once_locked()
            if type(count) is not int or count < 0:
                raise ValueError("invalid_scan_count")
        except BaseException as exc:
            loop._scan_status.issue("scan_failed" if isinstance(exc, Exception) else "scan_interrupted")
            loop._scan_status.finish(None, failed=True)
            if propagate or not isinstance(exc, Exception):
                raise
        else:
            loop._scan_status.finish(count)
        return loop._scan_status.snapshot()


def _valid_scan_snapshot(status):
    if type(status) is not dict or set(status) != set(_empty_scan_status()):
        return False
    count = status["event_count"]
    if type(status["attempt_id"]) is not int or status["attempt_id"] < 1:
        return False
    if status["outcome"] not in {"completed", "partial", "failed"}:
        return False
    if (status["outcome"] == "failed" and count is not None
            or status["outcome"] != "failed" and (type(count) is not int or count < 0)):
        return False
    if status["coverage"] not in {"bounded", "no_inputs", "known_partial", "unknown"}:
        return False
    codes = status["error_codes"]
    if type(codes) is not list or len(codes) > len(_SCAN_ERROR_CODES) or not all(
        type(code) is str and code in _SCAN_ERROR_CODES for code in codes
    ):
        return False
    if len(set(codes)) != len(codes):
        return False
    times = ("started_at_monotonic", "completed_at_monotonic",
             "sampled_at_monotonic", "last_success_age_sec")
    if not all(_valid_scan_time(status[key]) for key in times):
        return False
    return (type(status["clock_valid"]) is bool and _valid_scan_success(status["last_success"])
            and _coherent_scan_snapshot(status))


def _coherent_scan_snapshot(status):
    outcome, coverage, codes = status["outcome"], status["coverage"], status["error_codes"]
    if outcome == "completed" and (coverage not in {"bounded", "no_inputs"} or codes):
        return False
    if outcome == "partial" and (coverage != "known_partial" or not codes):
        return False
    if outcome == "failed" and (coverage != "unknown" or not codes):
        return False
    if coverage == "no_inputs" and status["event_count"] != 0:
        return False
    started, completed, sampled = (status[key] for key in (
        "started_at_monotonic", "completed_at_monotonic", "sampled_at_monotonic"))
    known_times = [value for value in (started, completed, sampled) if value is not None]
    if any(left > right for left, right in zip(known_times, known_times[1:])):
        return False
    if status["clock_valid"] != (sampled is not None):
        return False
    qualified = (outcome == "completed" and coverage == "bounded"
                 and started is not None and completed is not None)
    success, age = status["last_success"], status["last_success_age_sec"]
    if success is None:
        return age is None and not qualified
    success_id, attempt_id = success["attempt_id"], status["attempt_id"]
    success_time = success["completed_at_monotonic"]
    if success_id > attempt_id or (qualified and success_id != attempt_id):
        return False
    if success_id == attempt_id:
        if (not qualified or success["event_count"] != status["event_count"]
                or success_time != completed):
            return False
    elif known_times and success_time > known_times[0]:
        return False
    expected_age = None if sampled is None else sampled - success_time
    return age == expected_age


def _valid_scan_time(value):
    return value is None or (type(value) in (int, float) and math.isfinite(value) and value >= 0)


def _valid_scan_success(success):
    if success is None:
        return True
    if type(success) is not dict or set(success) != {"attempt_id", "completed_at_monotonic", "event_count"}:
        return False
    return (type(success["attempt_id"]) is int and success["attempt_id"] > 0
            and type(success["event_count"]) is int and success["event_count"] >= 0
            and success["completed_at_monotonic"] is not None
            and _valid_scan_time(success["completed_at_monotonic"]))


def observe_self_audit_status(loop, *, enabled):
    """Project one scan result; legacy collaborators never acquire invented status."""
    if not enabled or loop is None:
        return _empty_scan_status("disabled" if not enabled else "absent", None)
    try:
        if callable(getattr_static(loop, "scan_once_with_status", None)):
            result = loop.scan_once_with_status()
            if not _valid_scan_snapshot(result):
                return _empty_scan_status("unavailable", None)
            return {**result, "error_codes": list(result["error_codes"]),
                    "last_success": dict(result["last_success"]) if result["last_success"] is not None else None}
        scan = getattr(loop, "scan_once", None)
        if not callable(scan):
            return _empty_scan_status("absent", None)
        count = scan()
        result = _empty_scan_status("unavailable", None)
        if type(count) is int and count >= 0:
            result["event_count"] = count
        return result
    except Exception:
        result = _empty_scan_status("failed", None)
        result["error_codes"] = ["scan_failed"]
        return result


def _initialize_scan_owner(loop, monotonic_clock):
    loop.runtime_root = loop._resolve_runtime_root()
    loop.task_log_path = loop.runtime_root / "daemon_self_audit_tasks.jsonl"
    loop.improvement_job_log_path = (
        loop.runtime_root / "daemon_self_audit_improvement_jobs.jsonl"
    )
    loop.escalation_log_path = loop.runtime_root / "daemon_self_audit_escalations.jsonl"
    loop.state_path = loop.runtime_root / "daemon_self_audit_state.json"
    loop._offsets: Dict[str, int] = {}
    loop._seen: Dict[str, float] = {}
    loop._last_fix_at: Dict[str, float] = {}
    loop._fix_stats: Dict[str, Dict[str, Any]] = {}
    loop._signature_stats: Dict[str, Dict[str, Any]] = {}
    loop._last_escalation_at: Dict[str, float] = {}
    loop._thread: Optional[threading.Thread] = None
    loop._stop = threading.Event()
    loop._scan_lock = threading.Lock()
    loop._state_loaded_mtime_ns = 0
    loop._scan_status = _ScanStatus(monotonic_clock)
    loop._load_state()


def _scan_log_files(loop) -> List[Path]:
    raw = os.getenv(
        "OPENCLAW_SELF_AUDIT_LOG_GLOBS",
        "holo_index/logs/**/*.log;logs/**/*.log;holo_index/logs/telemetry/**/*.jsonl",
    )
    globs = [part.strip() for part in re.split(r"[;,\n]+", raw) if part.strip()]
    files: List[Path] = []
    for pattern in globs:
        if not loop._valid_log_glob(pattern):
            _note_scan_issue(loop, "discovery_excluded")
            continue
        try:
            files.extend(loop.repo_root.glob(pattern))
        except (OSError, ValueError):
            _note_scan_issue(loop, "discovery_failed")
            raise
    # stable ordering for deterministic state writes
    resolved: set[Path] = set()
    for path in files:
        try:
            candidate = path.resolve()
        except (OSError, ValueError):
            _note_scan_issue(loop, "discovery_failed")
            continue
        try:
            candidate.relative_to(loop.repo_root)
        except ValueError:
            _note_scan_issue(loop, "discovery_excluded")
            continue
        try:
            if candidate.is_file():
                resolved.add(candidate)
            else:
                _note_scan_issue(loop, "discovery_excluded")
        except OSError:
            _note_scan_issue(loop, "discovery_failed")
            raise
    return sorted(resolved)


def _read_scan_lines(loop, path: Path) -> List[str]:
    key = str(path)
    try:
        size = path.stat().st_size
    except Exception:
        _note_scan_issue(loop, "stat_failed")
        return []

    offset = int(loop._offsets.get(key, 0))
    if offset > size:
        offset = 0
    read_from = max(0, size - loop.max_read_bytes) if offset == 0 else offset
    try:
        raw, next_offset = secure_read_confined_bytes(
            path,
            allowed_root=loop.repo_root,
            offset=read_from,
            max_bytes=loop.max_read_bytes,
        )
        if path == loop.repo_root / "logs" / "foundups_agent.log" and raw and not raw.endswith(b"\n"):
            # A producer can still be writing the last record, or a bounded
            # read can split it. Re-read that suffix on the next cycle.
            boundary = raw.rfind(b"\n") + 1
            if boundary or len(raw) < loop.max_read_bytes:
                next_offset -= len(raw) - boundary
                raw = raw[:boundary]
        text = raw.decode("utf-8", errors="replace")
        loop._offsets[key] = next_offset
    except (OSError, ValueError):
        _note_scan_issue(loop, "read_failed")
        return []
    return text.splitlines()


class DaemonSelfAuditLoop:
    """Tails daemon logs and proposes RedDog-directed dry-run improvement jobs."""

    ERROR_PATTERNS = [
        re.compile(r"\[ERROR\]", re.IGNORECASE),
        re.compile(r"traceback", re.IGNORECASE),
        re.compile(r"exception", re.IGNORECASE),
        re.compile(r"ironclaw runtime is unavailable", re.IGNORECASE),
        re.compile(r"health endpoint unavailable", re.IGNORECASE),
        re.compile(r"connectionerror", re.IGNORECASE),
        re.compile(r"paerrorcode\s*-9984", re.IGNORECASE),
        re.compile(r"unique constraint failed", re.IGNORECASE),
    ]

    # Noise signatures to ignore -- these match ERROR_PATTERNS but are not actionable
    NOISE_SIGNATURES = [
        "traceback (most recent call last):",  # generic traceback header
        "raise exception_class(message, screen, stacktrace)",  # Selenium generic raise
        "ntdll!rtlinitializeexceptionchain",  # Windows crash stack noise
        "from fastapi import fastapi",  # import line in stack trace
    ]

    def __init__(self, repo_root: Path, *, monotonic_clock=None):
        self.repo_root = Path(repo_root).resolve()
        self.interval_sec = float(os.getenv("OPENCLAW_SELF_AUDIT_INTERVAL_SEC", "5"))
        self.max_read_bytes = int(os.getenv("OPENCLAW_SELF_AUDIT_MAX_READ_BYTES", "65536"))
        self.dedupe_window_sec = int(os.getenv("OPENCLAW_SELF_AUDIT_DEDUPE_WINDOW_SEC", "120"))
        self.improvement_proposals_enabled = (
            os.getenv("OPENCLAW_SELF_AUDIT_IMPROVEMENT_PROPOSALS", "1").strip() == "1"
        )
        # Legacy command dispatch is retired. Environment variables are not
        # signed authority; remediation must enter the resident WRE queue.
        self.legacy_process_dispatch_enabled = False
        self.auto_fix_enabled = (
            os.getenv("OPENCLAW_SELF_AUDIT_AUTO_FIX", "0").strip() == "1"
            and os.getenv("OPENCLAW_SELF_AUDIT_ALLOW_LEGACY_AUTO_FIX", "0").strip() == "1"
        )
        self.allowed_fixes = {
            part.strip().lower()
            for part in os.getenv(
                "OPENCLAW_SELF_AUDIT_ALLOWED_FIXES",
                "start_ironclaw_gateway,diagnose_microphone_device,verify_dae_event_store",
            ).split(",")
            if part.strip()
        }
        self.fix_cooldown_sec = int(os.getenv("OPENCLAW_SELF_AUDIT_FIX_COOLDOWN_SEC", "120"))
        self.allow_shell_start_cmd = False
        self.ironclaw_start_retry_count = max(
            0, int(os.getenv("IRONCLAW_START_RETRY_COUNT", "3"))
        )
        self.ironclaw_start_retry_delay_sec = max(
            0.0, float(os.getenv("IRONCLAW_START_RETRY_DELAY_SEC", "5"))
        )
        self.enable_telemetry = os.getenv("OPENCLAW_SELF_AUDIT_TELEMETRY", "1").strip() == "1"
        self.escalate_after = int(os.getenv("OPENCLAW_SELF_AUDIT_ESCALATE_AFTER", "3"))
        self.escalation_window_sec = int(
            os.getenv("OPENCLAW_SELF_AUDIT_ESCALATION_WINDOW_SEC", "900")
        )
        self.escalation_cooldown_sec = int(
            os.getenv("OPENCLAW_SELF_AUDIT_ESCALATION_COOLDOWN_SEC", "600")
        )
        self.escalation_cmd = os.getenv("OPENCLAW_SELF_AUDIT_ESCALATE_CMD", "").strip()
        self.escalation_dispatch_enabled = False
        self.escalation_allow_shell = False

        _initialize_scan_owner(self, monotonic_clock)

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="daemon-self-audit", daemon=True)
        self._thread.start()

    def stop(self, timeout_sec: float = 2.0) -> None:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout_sec)
        self._save_state()

    def scan_once(self) -> int:
        """Run one scan cycle. Returns number of events opened."""
        return _attempt_scan(self, propagate=True)["event_count"]

    def scan_once_with_status(self) -> Dict[str, Any]:
        """Return this attempt's isolated status; ordinary failure remains diagnostic."""
        return _attempt_scan(self, propagate=False)

    def get_scan_status(self) -> Dict[str, Any]:
        """Read instance-local status and monotonic age; neither implies health."""
        return self._scan_status.snapshot()

    def _scan_once_locked(self) -> int:
        with runtime_operation_lock(self.runtime_root / "daemon_self_audit.scan"):
            self._refresh_state_if_changed()
            return self._scan_once_with_lease()

    def _scan_once_with_lease(self) -> int:
        events = 0
        log_files = self._resolve_log_files()
        self._scan_status.inputs(len(log_files))
        for log_file in log_files:
            start_offset = self._offsets.get(str(log_file), 0)
            lines = self._tail_new_lines(log_file)
            for line in lines:
                if "[STUDIO-STALL] " in line and log_file == self.repo_root / "logs" / "foundups_agent.log":
                    from modules.communication.livechat.src.studio_stall import read_stall
                    observation = read_stall(line)
                    if observation is not None:
                        try:
                            self.record_studio_review(log_file, observation)
                        except Exception:
                            self._offsets[str(log_file)] = start_offset
                            raise
                        events += 1
                        continue
                redacted = redact_runtime_text(line, max_chars=4096)
                safe_line = redacted.text.strip()
                if not safe_line:
                    continue
                if not self._is_error_line(safe_line):
                    continue
                signature = self._normalize_signature(safe_line)
                if self._is_noise_signature(signature):
                    continue
                if self._is_duplicate(signature):
                    continue
                self._seen[signature] = time.time()
                event = self._open_fix_task(
                    log_file,
                    signature,
                    safe_line,
                    redaction_replacements=redacted.replacements,
                    line_truncated=redacted.truncated,
                )
                self._persist_event(event)
                self._increment_counter("self_audit_events_total")
                self._record_signature_event(event)
                self._maybe_escalate(event)
                events += 1
        self._save_state()
        return events

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.scan_once()
            except Exception:
                # Keep loop alive under all conditions.
                pass
            self._stop.wait(max(self.interval_sec, 1.0))

    def _resolve_log_files(self) -> List[Path]:
        return _scan_log_files(self)

    @staticmethod
    def _valid_log_glob(pattern: str) -> bool:
        if not pattern or "\x00" in pattern:
            return False
        normalized = pattern.replace("\\", "/")
        if normalized.startswith(("/", "//?/", "//./")):
            return False
        if re.match(r"^[a-zA-Z]:", normalized):
            return False
        return ".." not in Path(normalized).parts

    def _tail_new_lines(self, path: Path) -> List[str]:
        return _read_scan_lines(self, path)

    def _is_error_line(self, line: str) -> bool:
        return any(p.search(line) for p in self.ERROR_PATTERNS)

    @staticmethod
    def _normalize_signature(line: str) -> str:
        safe = redact_runtime_text(line, max_chars=4096).text
        stripped = re.sub(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}[,.\d]*", "", safe)
        stripped = re.sub(r"\b[0-9a-f]{8,}\b", "<hex>", stripped, flags=re.IGNORECASE)
        stripped = re.sub(r"\s+", " ", stripped).strip().lower()
        return stripped[:240]

    def _is_duplicate(self, signature: str) -> bool:
        now = time.time()
        last = float(self._seen.get(signature, 0))
        return (now - last) < max(self.dedupe_window_sec, 1)

    def _is_noise_signature(self, signature: str) -> bool:
        """Return True if signature matches a known noise pattern (not actionable)."""
        return any(noise in signature for noise in self.NOISE_SIGNATURES)

    def _recommend_fix(self, signature: str) -> str:
        candidates: List[str]
        if (
            "ironclaw runtime is unavailable" in signature
            or "health endpoint unavailable" in signature
            or "connectionerror" in signature
        ):
            candidates = ["start_ironclaw_gateway"]
        elif (
            "paerrorcode -9984" in signature
            or "incompatible host api specific stream info" in signature
        ):
            candidates = ["diagnose_microphone_device"]
        elif "unique constraint failed" in signature and "dae_events.sequence_id" in signature:
            candidates = ["verify_dae_event_store"]
        else:
            candidates = ["inspect_log_and_create_patch_task"]

        scored = sorted(
            ((self._fix_score(name), name) for name in candidates),
            reverse=True,
        )
        return scored[0][1]

    def _fix_score(self, fix_name: str) -> float:
        stats = self._fix_stats.get(fix_name, {})
        attempts = int(stats.get("attempts", 0))
        successes = int(stats.get("successes", 0))
        failures = int(stats.get("failures", 0))
        success_rate = (successes / attempts) if attempts else 0.5
        failure_rate = (failures / attempts) if attempts else 0.0
        allow_bonus = 0.2 if fix_name in self.allowed_fixes else 0.0
        return success_rate - (failure_rate * 0.5) + allow_bonus

    def _open_fix_task(
        self,
        source_file: Path,
        signature: str,
        line: str,
        *,
        redaction_replacements: int = 0,
        line_truncated: bool = False,
    ) -> SelfAuditEvent:
        safe_signature = self._normalize_signature(signature)
        safe_line_result = redact_runtime_text(line, max_chars=600)
        safe_line = safe_line_result.text
        recommended = self._recommend_fix(signature)
        attempted = False
        result = "not_attempted"
        improvement_job_id = ""
        improvement_direction = ""
        if self.improvement_proposals_enabled:
            improvement_job_id, improvement_direction = self._emit_improvement_proposal(
                source_file=source_file,
                signature=safe_signature,
                line=safe_line,
                recommended_fix=recommended,
            )
            if improvement_job_id:
                result = f"improvement_job_proposed:{improvement_job_id}"
        process_fix_blocked = (
            recommended == "start_ironclaw_gateway"
            and not self.legacy_process_dispatch_enabled
        )
        if self.auto_fix_enabled and recommended in self.allowed_fixes and not process_fix_blocked:
            attempted, result = self._apply_fix_with_telemetry(recommended)
        safe_result = redact_runtime_text(result, max_chars=600).text
        self._record_fix_feedback(recommended, attempted, safe_result)
        return SelfAuditEvent(
            timestamp=time.time(),
            source_file=str(source_file),
            signature=safe_signature,
            line=safe_line,
            recommended_fix=recommended,
            auto_fix_attempted=attempted,
            auto_fix_result=safe_result,
            improvement_job_id=improvement_job_id,
            improvement_direction=improvement_direction,
            redaction_applied=(redaction_replacements + safe_line_result.replacements) > 0,
            redaction_replacements=(
                redaction_replacements + safe_line_result.replacements
            ),
            line_truncated=line_truncated or safe_line_result.truncated,
        )

    def _apply_fix_with_telemetry(self, fix_name: str) -> Tuple[bool, str]:
        prefix = "self_audit_diagnostic" if fix_name == "verify_dae_event_store" else "self_audit_auto_fix"
        self._increment_counter(f"{prefix}_attempts")
        attempted, result = self._apply_policy_fix(fix_name)
        outcome = classify_fix_outcome(fix_name, attempted, result)
        if outcome in {"success", "diagnostic_success"}:
            self._increment_counter(f"{prefix}_success")
        elif outcome == "failure":
            self._increment_counter(f"{prefix}_fail")
        return attempted, result

    def record_studio_review(self, source_file: Path, observation: dict) -> str:
        """Intake a content-free browser incident without running a fix or taking the browser."""
        from modules.infrastructure.foundups_vision.src.ui_tars_bridge import diagnose_studio_stall
        from modules.infrastructure.wre_core.src.wre_auto_researcher import WREAutoResearcher
        from modules.communication.livechat.src.studio_stall import validate_stall
        if validate_stall(observation) is None or source_file != self.repo_root / "logs" / "foundups_agent.log":
            raise ValueError("invalid_studio_review_observation")
        identity = json.dumps(observation, sort_keys=True, separators=(",", ":"), allow_nan=False)
        ticket = "YT-" + hashlib.sha256(identity.encode()).hexdigest()[:16]
        with runtime_operation_lock(self.runtime_root / ticket):
            history = []
            if self.task_log_path.exists():
                existing, end = secure_read_confined_bytes(self.task_log_path, allowed_root=self.runtime_root,
                                                          max_bytes=8 * 1024 * 1024)
                if end < self.task_log_path.stat().st_size:
                    raise ValueError("self_audit_task_read_incomplete")
                history = [json.loads(line) for line in existing.splitlines() if line.strip()]
                if any(row.get("ticket_id") == ticket for row in history):
                    return ticket
            research = WREAutoResearcher.review_studio_history(observation, history)
            try:
                diagnosis = diagnose_studio_stall(observation)
            except Exception:
                diagnosis = {"status": "unavailable"}
            scope = {"scheduling": "modules/platform_integration/youtube_shorts_scheduler",
                     "indexing": "modules/ai_intelligence/video_indexer",
                     "comments": "modules/communication/livechat"}[observation["phase"]]
            job_id, direction = "", ""
            if self.improvement_proposals_enabled:
                try:
                    job_id, direction = self._emit_improvement_proposal(
                        source_file=source_file, signature=ticket, line=identity,
                        recommended_fix="inspect_log_and_create_patch_task", module_path=scope, ticket=ticket)
                except (OSError, ValueError):
                    direction = "proposal_unavailable"
            event = SelfAuditEvent(time.time(), self._relative_source_path(source_file), ticket, identity,
                                   "inspect_log_and_create_patch_task", False, "review_pending", job_id, direction)
            row = dict(asdict(event), ticket_id=ticket, observation=observation, diagnosis=diagnosis,
                       research=research)
            secure_append_runtime_text(self.task_log_path, json.dumps(row, ensure_ascii=True) + "\n",
                                       repo_root=self.repo_root, allowed_root=self.runtime_root,
                                       validate_existing=_validate_jsonl)
            return ticket

    def _emit_improvement_proposal(
        self,
        *,
        source_file: Path,
        signature: str,
        line: str,
        recommended_fix: str,
        module_path: str = "modules/infrastructure/wre_core",
        ticket: str | None = None,
    ) -> Tuple[str, str]:
        signature = self._normalize_signature(signature)
        line = redact_runtime_text(line, max_chars=600).text
        rel_source = self._relative_source_path(source_file)
        improvement_type = self._improvement_type_for_fix(recommended_fix)
        scope = ImprovementScope(
            module_path=module_path,
            file_paths=[] if ticket else [rel_source],
            wsp_refs=["WSP 15", "WSP 48", "WSP 50", "WSP 97"],
        )
        finding_digest = hashlib.sha256(signature.encode("utf-8")).hexdigest()[:16]
        job = create_improvement_job(
            finding_id=f"daemon_self_audit:{finding_digest}",
            improvement_type=improvement_type,
            scope=scope,
            risk_level=ImprovementRiskLevel.LOW,
            requested_by="daemon_self_audit_loop",
            idempotency_key=ticket,
            payload={
                "source_file": rel_source,
                "signature": signature,
                "line": line[:600],
                "recommended_fix": recommended_fix,
                "legacy_auto_fix_attempted": False,
            },
        )
        directed = RedDogDirector(requested_by="daemon_self_audit_loop").direct([job])[0]
        row = {
            "timestamp": time.time(),
            "job": job.to_dict(),
            "direction": directed.to_dict(),
            "no_execution_performed": True,
            "no_subprocess_performed": True,
            "no_queue_mutation_performed": True,
            "no_pattern_memory_write_performed": True,
        }
        if ticket:
            from modules.infrastructure.wre_core.src.wre_auto_researcher import WREAutoResearcher
            try:
                row["repair_review"] = WREAutoResearcher.review_studio_repair_route(ticket, directed)
            except Exception:
                # A catalog failure must not discard the original incident and proposal.
                row["repair_review"] = {"ticket_id": ticket, "status": "route_evaluation_unavailable"}
        def validate(existing):
            _validate_jsonl(existing)
            if ticket and any(json.loads(line).get("job", {}).get("job_id") == job.job_id
                              for line in existing.splitlines() if line.strip()):
                raise _ExistingImprovementJob

        try:
            secure_append_runtime_text(
                self.improvement_job_log_path, json.dumps(row, ensure_ascii=True, default=str) + "\n",
                repo_root=self.repo_root, allowed_root=self.runtime_root, validate_existing=validate)
        except _ExistingImprovementJob:
            pass
        return job.job_id, directed.direction.value

    def _relative_source_path(self, source_file: Path) -> str:
        try:
            return str(source_file.resolve().relative_to(self.repo_root)).replace("\\", "/")
        except ValueError:
            return str(source_file.resolve()).replace("\\", "/")

    @staticmethod
    def _improvement_type_for_fix(recommended_fix: str) -> ImprovementType:
        if recommended_fix == "verify_dae_event_store":
            return ImprovementType.DRIFT_CORRECTION
        if recommended_fix == "diagnose_microphone_device":
            return ImprovementType.FMAS_SCAN
        return ImprovementType.MODULE_REPAIR

    def _record_signature_event(self, event: SelfAuditEvent) -> None:
        now = event.timestamp
        stats = self._signature_stats.setdefault(
            event.signature,
            {
                "count": 0,
                "first_seen": now,
                "last_seen": now,
                "recommended_fix": event.recommended_fix,
                "last_fix_result": event.auto_fix_result,
            },
        )

        first_seen = float(stats.get("first_seen", now))
        if (now - first_seen) > max(self.escalation_window_sec, 1):
            stats["count"] = 0
            stats["first_seen"] = now

        stats["count"] = int(stats.get("count", 0)) + 1
        stats["last_seen"] = now
        stats["recommended_fix"] = event.recommended_fix
        stats["last_fix_result"] = event.auto_fix_result

    def _maybe_escalate(self, event: SelfAuditEvent) -> None:
        stats = self._signature_stats.get(event.signature, {})
        count = int(stats.get("count", 0))
        if count < max(self.escalate_after, 1):
            return
        if classify_fix_outcome(
            event.recommended_fix, event.auto_fix_attempted, event.auto_fix_result
        ) == "success":
            return

        now = event.timestamp
        last_escalated = float(self._last_escalation_at.get(event.signature, 0))
        if (now - last_escalated) < max(self.escalation_cooldown_sec, 1):
            return
        self._last_escalation_at[event.signature] = now

        dispatch_attempted = False
        dispatch_result = "not_configured"
        if self.escalation_cmd:
            if self.escalation_dispatch_enabled:
                dispatch_attempted, dispatch_result = self._dispatch_escalation_command(
                    self.escalation_cmd
                )
                if dispatch_attempted and dispatch_result.startswith("dispatched"):
                    self._increment_counter("self_audit_escalation_dispatch_success")
                elif dispatch_attempted:
                    self._increment_counter("self_audit_escalation_dispatch_fail")
            else:
                dispatch_result = "legacy_escalation_dispatch_disabled"

        escalation = SelfAuditEscalation(
            timestamp=now,
            signature=event.signature,
            source_file=event.source_file,
            event_count=count,
            recommended_fix=str(stats.get("recommended_fix", event.recommended_fix)),
            last_fix_result=str(stats.get("last_fix_result", event.auto_fix_result)),
            dispatch_attempted=dispatch_attempted,
            dispatch_result=dispatch_result,
        )
        self._persist_escalation(escalation)
        self._increment_counter("self_audit_escalations_total")

    def _dispatch_escalation_command(self, cmd: str) -> Tuple[bool, str]:
        del cmd
        return False, "legacy_process_dispatch_disabled"

    @staticmethod
    def _is_successful_fix_result(result: str) -> bool:
        return classify_fix_outcome("", True, result) == "success"

    def _record_fix_feedback(self, fix_name: str, attempted: bool, result: str) -> None:
        record_fix_feedback(
            self._fix_stats, fix_name, attempted, result,
            attempted_at=time.time() if attempted else None,
        )

    def _apply_policy_fix(self, fix_name: str) -> Tuple[bool, str]:
        now = time.time()
        last = float(self._last_fix_at.get(fix_name, 0))
        if (now - last) < max(self.fix_cooldown_sec, 1):
            return False, "cooldown_active"
        self._last_fix_at[fix_name] = now

        if fix_name == "start_ironclaw_gateway":
            cmd = os.getenv("IRONCLAW_START_CMD", "").strip()
            if not cmd:
                return False, "IRONCLAW_START_CMD not set"
            return self._dispatch_start_command_with_retry(cmd)
        if fix_name == "diagnose_microphone_device":
            return self._diagnose_microphone_device()
        if fix_name == "verify_dae_event_store":
            return self._verify_dae_event_store()
        return False, "no_policy_handler"

    def _dispatch_start_command(self, cmd: str) -> Tuple[bool, str]:
        del cmd
        return False, "legacy_process_dispatch_disabled"

    def _dispatch_start_command_with_retry(self, cmd: str) -> Tuple[bool, str]:
        # Dispatch once; daemon start is fire-and-forget (Popen).
        dispatched, detail = self._dispatch_start_command(cmd)
        if not dispatched:
            return False, f"dispatch_failed:{detail}"

        # Dispatch succeeded -> fix was attempted. Health polling annotates
        # the result string but does not flip the "attempted" flag.
        if self.ironclaw_start_retry_count <= 0:
            return True, detail

        last_health_detail = "no_health_attempt"
        for attempt in range(1, self.ironclaw_start_retry_count + 1):
            time.sleep(self.ironclaw_start_retry_delay_sec)
            healthy, last_health_detail = self._verify_ironclaw_health()
            if healthy:
                return True, f"healthy_after_{attempt}_attempt(s):{detail}"
        # Dispatch ran but health never came up. "attempted=True"; the
        # result string omits the dispatch success marker so
        # _is_successful_fix_result classifies this as a failure.
        return True, (
            f"attempted_but_unhealthy_after_{self.ironclaw_start_retry_count}_attempt(s):"
            f"{last_health_detail}"
        )

    def _verify_ironclaw_health(self) -> Tuple[bool, str]:
        base = os.getenv("IRONCLAW_BASE_URL", "http://127.0.0.1:3000").strip().rstrip("/")
        if not base:
            return False, "no_base_url"
        timeout = max(1.0, float(os.getenv("IRONCLAW_TIMEOUT_SEC", "5")))
        url = f"{base}/health"
        try:
            from urllib.request import Request, urlopen

            req = Request(url, method="GET")
            with urlopen(req, timeout=timeout) as resp:
                status = int(getattr(resp, "status", 200))
                if 200 <= status < 300:
                    return True, f"health_ok:{status}"
                # 3xx/4xx/5xx: reachable but not reporting healthy.
                return False, f"health_bad_status:{status}"
        except Exception as exc:
            return False, f"health_error:{exc.__class__.__name__}"

    def _diagnose_microphone_device(self) -> Tuple[bool, str]:
        report_path = self.runtime_root / "microphone_diagnostics.json"
        payload: Dict[str, Any] = {"timestamp": time.time(), "status": "unknown"}
        try:
            import sounddevice as sd  # type: ignore

            devices = sd.query_devices()
            payload.update(
                {
                    "status": "ok",
                    "default_device": sd.default.device,
                    "device_count": len(devices),
                    "input_devices": [
                        {
                            "name": d.get("name"),
                            "index": idx,
                            "max_input_channels": d.get("max_input_channels", 0),
                            "default_samplerate": d.get("default_samplerate"),
                        }
                        for idx, d in enumerate(devices)
                        if int(d.get("max_input_channels", 0)) > 0
                    ],
                }
            )
        except Exception as exc:
            payload.update(
                {"status": "error", "error": redact_runtime_text(exc, max_chars=600).text}
            )
            secure_replace_runtime_text(
                report_path,
                json.dumps(payload, indent=2),
                repo_root=self.repo_root,
                allowed_root=self.runtime_root,
            )
            return False, "microphone_diagnostics_failed"

        secure_replace_runtime_text(
            report_path,
            json.dumps(payload, indent=2),
            repo_root=self.repo_root,
            allowed_root=self.runtime_root,
        )
        return True, "microphone_diagnostics_written"

    def _verify_dae_event_store(self) -> Tuple[bool, str]:
        db_candidates = [
            self.repo_root / "modules/infrastructure/dae_daemon/memory/dae_audit.db",
            self.repo_root / "modules/infrastructure/dae_daemon/data/dae_audit.db",
        ]
        db_path = next((p for p in db_candidates if p.exists()), None)
        if db_path is None:
            return False, "dae_event_store_not_found"

        report_path = self.runtime_root / "dae_event_store_health.json"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with sqlite3.connect(str(db_path)) as conn:
                integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
                total = conn.execute("SELECT COUNT(*) FROM dae_events").fetchone()[0]
                max_seq = conn.execute("SELECT MAX(sequence_id) FROM dae_events").fetchone()[0] or 0
                dupes = conn.execute(
                    """
                    SELECT COUNT(*) FROM (
                      SELECT sequence_id FROM dae_events
                      GROUP BY sequence_id HAVING COUNT(*) > 1
                    )
                    """
                ).fetchone()[0]

            payload = {
                "timestamp": time.time(),
                "db_path": str(db_path),
                "integrity_check": integrity,
                "total_events": total,
                "max_sequence_id": max_seq,
                "duplicate_sequence_rows": dupes,
            }
            secure_replace_runtime_text(
                report_path,
                json.dumps(payload, indent=2),
                repo_root=self.repo_root,
                allowed_root=self.runtime_root,
            )
            if integrity != "ok" or int(dupes) > 0:
                return False, "event_store_integrity_failed"
            return True, "event_store_verified"
        except Exception as exc:
            payload = {
                "timestamp": time.time(),
                "db_path": str(db_path),
                "error": redact_runtime_text(exc, max_chars=600).text,
            }
            secure_replace_runtime_text(
                report_path,
                json.dumps(payload, indent=2),
                repo_root=self.repo_root,
                allowed_root=self.runtime_root,
            )
            return False, "event_store_verify_exception"

    def _get_pattern_memory(self) -> Any:
        if not self.enable_telemetry:
            return None
        try:
            from modules.infrastructure.wre_core.src.pattern_memory import PatternMemory
            return PatternMemory()
        except Exception as exc:
            logger.debug("[SELF-AUDIT] PatternMemory unavailable: %s", exc)
            return None

    def _increment_counter(self, counter_name: str, delta: int = 1) -> None:
        memory = self._get_pattern_memory()
        if memory is None:
            return
        try:
            memory.increment_counter(counter_name, delta)
        except Exception as exc:
            logger.debug("[SELF-AUDIT] counter increment failed (%s): %s", counter_name, exc)
        finally:
            try:
                memory.close()
            except Exception as exc:
                logger.debug("[SELF-AUDIT] counter close failed (%s): %s", counter_name, exc)

    def _persist_event(self, event: SelfAuditEvent) -> None:
        row = asdict(event)
        for field in ("signature", "line", "auto_fix_result", "improvement_direction"):
            row[field] = redact_runtime_text(row.get(field), max_chars=600).text
        secure_append_runtime_text(
            self.task_log_path,
            json.dumps(row, ensure_ascii=True) + "\n",
            repo_root=self.repo_root,
            allowed_root=self.runtime_root,
            validate_existing=_validate_jsonl,
        )

    def _persist_escalation(self, escalation: SelfAuditEscalation) -> None:
        row = {
            "timestamp": escalation.timestamp,
            "signature": redact_runtime_text(escalation.signature, max_chars=240).text,
            "source_file": escalation.source_file,
            "event_count": escalation.event_count,
            "recommended_fix": escalation.recommended_fix,
            "last_fix_result": redact_runtime_text(
                escalation.last_fix_result, max_chars=600
            ).text,
            "dispatch_attempted": escalation.dispatch_attempted,
            "dispatch_result": redact_runtime_text(
                escalation.dispatch_result, max_chars=600
            ).text,
        }
        secure_append_runtime_text(
            self.escalation_log_path,
            json.dumps(row, ensure_ascii=True) + "\n",
            repo_root=self.repo_root,
            allowed_root=self.runtime_root,
            validate_existing=_validate_jsonl,
        )

    def _load_state(self) -> None:
        if not self.state_path.exists():
            self._state_loaded_mtime_ns = 0
            return
        try:
            payload = json.loads(self.state_path.read_text(encoding="utf-8"))
            self._offsets = dict(payload.get("offsets", {}))
            self._seen = {k: float(v) for k, v in (payload.get("seen", {}) or {}).items()}
            self._last_fix_at = {
                k: float(v) for k, v in (payload.get("last_fix_at", {}) or {}).items()
            }
            self._fix_stats = dict(payload.get("fix_stats", {}) or {})
            self._signature_stats = dict(payload.get("signature_stats", {}) or {})
            self._last_escalation_at = {
                k: float(v) for k, v in (payload.get("last_escalation_at", {}) or {}).items()
            }
            self._state_loaded_mtime_ns = self.state_path.stat().st_mtime_ns
        except Exception:
            self._offsets = {}
            self._seen = {}
            self._last_fix_at = {}
            self._fix_stats = {}
            self._signature_stats = {}
            self._last_escalation_at = {}

    def _refresh_state_if_changed(self) -> None:
        try:
            current_mtime = self.state_path.stat().st_mtime_ns
        except OSError:
            current_mtime = 0
        if current_mtime > self._state_loaded_mtime_ns:
            self._load_state()

    def _save_state(self) -> None:
        payload = {
            "offsets": self._offsets,
            "seen": self._seen,
            "last_fix_at": self._last_fix_at,
            "fix_stats": self._fix_stats,
            "signature_stats": self._signature_stats,
            "last_escalation_at": self._last_escalation_at,
        }
        secure_replace_runtime_text(
            self.state_path,
            json.dumps(payload, indent=2),
            repo_root=self.repo_root,
            allowed_root=self.runtime_root,
        )
        self._state_loaded_mtime_ns = self.state_path.stat().st_mtime_ns

    def _resolve_runtime_root(self) -> Path:
        return resolve_daemon_self_audit_runtime_root(self.repo_root)


class _ExistingImprovementJob(Exception):
    """A prior intake already persisted this exact proposal."""


def _validate_jsonl(existing: str) -> None:
    for line_number, raw in enumerate(existing.splitlines(), start=1):
        if not raw.strip():
            continue
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"daemon_self_audit_jsonl_invalid:{line_number}") from exc
        if not isinstance(payload, dict):
            raise ValueError(f"daemon_self_audit_jsonl_not_object:{line_number}")
