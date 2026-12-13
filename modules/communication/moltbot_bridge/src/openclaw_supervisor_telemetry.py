"""Non-auth telemetry, continuity, and nudge helpers for OpenClawSupervisor."""

from __future__ import annotations

import json
import subprocess
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Mapping


def build_supervisor_metrics(supervisor: Any) -> Dict[str, Any]:
    """Return telemetry metrics (WSP 91 observability)."""
    return {
        "state": supervisor.current_state.value,
        "cycles_completed": supervisor.metrics.cycles_completed,
        "events_observed": supervisor.metrics.events_observed,
        "tasks_executed": supervisor.metrics.tasks_executed,
        "tasks_succeeded": supervisor.metrics.tasks_succeeded,
        "escalations_triggered": supervisor.metrics.escalations_triggered,
        "uptime_seconds": time.time() - supervisor.metrics.last_state_change,
        "restart_budget": {
            "max_attempts": supervisor.max_restart_attempts,
            "window_sec": supervisor.restart_window_sec,
            "attempts_in_window": supervisor._attempts_in_window(),
        },
    }


def report_escalation_nudge(
    supervisor: Any,
    reason: str,
    triage: Mapping[str, Any],
    observation: Mapping[str, Any],
) -> None:
    high_value = {
        "resident_openclaw_restart_budget_exhausted",
        "broker_or_observer_unavailable",
        "openclaw_runtime_not_registered",
    }
    if supervisor._holoindex_postmerge_only or reason not in high_value:
        return
    supervisor._emit_supervisor_nudge(
        trigger_type="supervisor_escalation",
        title=f"Supervisor escalation: {reason}",
        summary=(
            f"Supervisor reached ESCALATE state due to: {reason}. "
            f"Restart budget: {triage.get('restart_budget', {})}. "
            "Manual intervention may be required."
        ),
        priority="P0" if "budget_exhausted" in reason else "P1",
        details={
            "escalation_reason": reason,
            "restart_budget": triage.get("restart_budget"),
            "observation_keys": list(observation.keys()),
        },
    )


def report_verify_failure_nudge(
    supervisor: Any,
    plan: Mapping[str, Any],
    verify: Mapping[str, Any],
) -> None:
    if supervisor._holoindex_postmerge_only:
        return
    task = plan.get("task")
    task_id = task.get("task_id") if isinstance(task, Mapping) else None
    error = verify.get("error", "unknown")
    suffix = f" [{task_id}]" if task_id else ""
    suffix += f" ({error})" if error != "unknown" else ""
    supervisor._emit_supervisor_nudge(
        trigger_type="supervisor_verify_failure",
        title=f"Task verify failed: {plan.get('action', 'unknown')}{suffix}",
        summary=(
            f"Execution of {plan.get('action')} completed but verification failed. "
            f"Error: {error}. Reason: {plan.get('reason', '')}"
        ),
        priority="P1",
        details={
            "plan_action": plan.get("action"),
            "plan_reason": plan.get("reason"),
            "verify_error": error,
            "task_id": task_id,
            "fidelity": verify.get("fidelity"),
        },
    )


def _store_supervisor_skill_outcome(
    supervisor: Any,
    safe_plan: Dict[str, Any],
    safe_action_result: Dict[str, Any],
    safe_verify: Dict[str, Any],
    *,
    logger: Any,
) -> None:
    if not (supervisor._pattern_memory and safe_action_result.get("ok")):
        return
    try:
        from modules.infrastructure.wre_core.src.pattern_memory import SkillOutcome

        skill_name = safe_plan.get("action", "unknown")
        fidelity = float(safe_verify.get("fidelity", 0.85))
        outcome = SkillOutcome(
            execution_id=f"supervisor_{uuid.uuid4().hex[:12]}",
            skill_name=skill_name,
            agent="openclaw_supervisor",
            timestamp=datetime.now().isoformat(),
            input_context=json.dumps(safe_plan, default=str)[:2000],
            output_result=json.dumps(safe_action_result, default=str)[:2000],
            success=bool(safe_verify.get("ok", False)),
            pattern_fidelity=fidelity,
            outcome_quality=1.0 if safe_verify.get("ok") else 0.0,
            execution_time_ms=int(safe_action_result.get("execution_time_ms", 0)),
            step_count=1,
            notes=f"Supervisor cycle: {safe_plan.get('reason', '')}",
        )
        supervisor._pattern_memory.store_outcome(outcome)
        logger.debug(
            "[SUPERVISOR] REMEMBER: Stored SkillOutcome for %s (fidelity=%.3f)",
            skill_name,
            fidelity,
        )
    except Exception as exc:
        logger.debug("[SUPERVISOR] REMEMBER: PatternMemory storage skipped: %s", exc)


def remember_supervisor_cycle(
    supervisor: Any,
    observation: Dict[str, Any],
    plan_or_triage: Dict[str, Any],
    action_result: Dict[str, Any],
    verify: Dict[str, Any],
    *,
    redact_value: Callable[[Any], Any],
    record_breadcrumb: Callable[[Dict[str, Any], Dict[str, Any], Dict[str, Any]], None],
    logger: Any,
) -> None:
    supervisor.metrics.cycles_completed += 1
    if action_result.get("ok"):
        supervisor.metrics.tasks_executed += 1
        if verify.get("ok"):
            supervisor.metrics.tasks_succeeded += 1

    safe_plan = redact_value(plan_or_triage)
    safe_action_result = redact_value(action_result)
    safe_verify = redact_value(verify)

    supervisor._action_reporter(
        "supervisor_cycle",
        "recorded",
        {
            "state": supervisor.current_state.value,
            "reason": supervisor.last_reason,
            "plan": safe_plan,
            "action_result": safe_action_result,
            "verify": safe_verify,
            "git": observation.get("git", {}),
            "restart_budget": observation.get("restart_budget", {}),
            "openclaw_follow": observation.get("openclaw_follow", {}),
        },
    )
    _store_supervisor_skill_outcome(
        supervisor, safe_plan, safe_action_result, safe_verify, logger=logger
    )
    follow = observation.get("openclaw_follow", {})
    supervisor._event_cursor = int(
        follow.get("next_cursor", supervisor._event_cursor) or supervisor._event_cursor
    )
    record_breadcrumb(safe_plan, safe_action_result, safe_verify)


def create_continuity_context(
    supervisor: Any, cycle_id: str, parent_context: Any = None, *, logger: Any
) -> Any:
    """Create continuity context for a supervisor cycle."""
    try:
        from modules.communication.moltbot_bridge.src.continuity_context import (
            ContinuityManager,
        )

        return ContinuityManager.from_supervisor(
            cycle_id=cycle_id,
            state=supervisor.current_state.value,
            parent_context=parent_context,
        )
    except Exception as exc:
        logger.debug("[SUPERVISOR] Continuity context creation failed: %s", exc)
        return None


def resolve_and_link_origin_continuity(
    supervisor: Any, task: Dict[str, Any], *, logger: Any
) -> None:
    """Resolve origin continuity from task and link to current cycle context."""
    try:
        from modules.communication.moltbot_bridge.src.continuity_context import (
            ContinuityManager,
        )

        origin_ctx = ContinuityManager.resolve_origin_continuity_from_task(task)
        if origin_ctx and supervisor._continuity_context:
            supervisor._continuity_context.parent_continuity_id = origin_ctx.continuity_id
            supervisor._continuity_context.surface_metadata["origin_task_id"] = task.get("task_id")
            supervisor._continuity_context.surface_metadata["origin_resolution"] = "autonomous_task"
            logger.info(
                "[SUPERVISOR] Linked to origin continuity: %s (task=%s)",
                origin_ctx.continuity_id,
                task.get("task_id"),
            )
    except Exception as exc:
        logger.debug("[SUPERVISOR] Origin continuity resolution failed: %s", exc)


def record_continuity_breadcrumb(
    supervisor: Any,
    plan_or_triage: Dict[str, Any],
    action_result: Dict[str, Any],
    verify: Dict[str, Any],
    *,
    logger: Any,
) -> None:
    """Record a breadcrumb with continuity metadata for cross-surface tracking."""
    continuity_ctx = getattr(supervisor, "_continuity_context", None)
    if continuity_ctx is None:
        return

    try:
        from modules.infrastructure.database.src.agent_db import AgentDB

        action = plan_or_triage.get("action", plan_or_triage.get("kind", "unknown"))
        AgentDB().add_breadcrumb(
            session_id=continuity_ctx.session_id,
            action=f"supervisor_{action}",
            agent_id="openclaw_supervisor",
            data={
                "state": supervisor.current_state.value,
                "reason": plan_or_triage.get("reason", ""),
                "success": bool(verify.get("ok", False)),
                "action_ok": bool(action_result.get("ok", False)),
            },
            continuity_id=continuity_ctx.continuity_id,
            runtime_surface=continuity_ctx.surface.value,
            sender_normalized="supervisor",
            parent_continuity_id=continuity_ctx.parent_continuity_id,
        )
        logger.debug(
            "[SUPERVISOR] Breadcrumb recorded | continuity_id=%s surface=%s",
            continuity_ctx.continuity_id,
            continuity_ctx.surface.value,
        )
    except Exception as exc:
        logger.debug("[SUPERVISOR] Failed to record continuity breadcrumb: %s", exc)


def collect_git_summary(repo_root: Path) -> Dict[str, Any]:
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain", "--branch"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
        lines = result.stdout.splitlines()
        branch = lines[0].strip() if lines else "unknown"
        dirty_files = max(len(lines) - 1, 0)
        return {"branch": branch, "dirty_files": dirty_files}
    except Exception as exc:
        return {"branch": "unknown", "dirty_files": -1, "error": str(exc)[:200]}


def emit_supervisor_nudge(
    repo_root: Path,
    *,
    trigger_type: str,
    title: str,
    summary: str,
    priority: str,
    details: Dict[str, Any],
    logger: Any,
) -> bool:
    """Emit a memory nudge for high-value supervisor events."""
    try:
        from modules.communication.moltbot_bridge.src.memory_nudge_engine import (
            MemoryNudgeEngine,
            NudgeEvent,
        )

        event = NudgeEvent(
            trigger_type=trigger_type,
            title=title,
            summary=summary,
            provenance="openclaw_supervisor",
            priority=priority,
            details=details,
        )
        created = MemoryNudgeEngine(repo_root=repo_root).emit_nudges(
            [event], record_breadcrumbs=True
        )
        if created:
            logger.info("[SUPERVISOR] Emitted memory nudge: %s (%s)", title[:50], trigger_type)
            return True
        logger.debug("[SUPERVISOR] Nudge deduplicated: %s", event.signature)
        return False
    except ImportError:
        logger.debug("[SUPERVISOR] MemoryNudgeEngine not available")
        return False
    except Exception as exc:
        logger.debug("[SUPERVISOR] Failed to emit nudge: %s", exc)
        return False
