"""Self-audit, skill-evolution, and autonomous/maintenance verification helpers."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable, Dict, Mapping, Optional


def get_pending_self_audit_event(
    self_audit_loop: Any, *, logger: Any
) -> Optional[Dict[str, Any]]:
    """Read first pending self-audit event from JSONL."""
    if self_audit_loop is None:
        return None
    task_log_path = getattr(self_audit_loop, "task_log_path", None)
    if task_log_path is None or not Path(task_log_path).exists():
        return None
    allowed_fixes = getattr(self_audit_loop, "allowed_fixes", set())
    if not allowed_fixes:
        return None

    try:
        lines = Path(task_log_path).read_text(encoding="utf-8").strip().split("\n")
        for line in reversed(lines[-50:]):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
                if event.get("auto_fix_attempted", False):
                    continue
                if event.get("recommended_fix", "").lower() in allowed_fixes:
                    return event
            except json.JSONDecodeError:
                continue
    except Exception as exc:
        logger.debug("[SUPERVISOR] Failed to read self-audit JSONL: %s", exc)
    return None


def collect_skill_evolution_reports(
    repo_root: Path, pattern_memory: Any, *, logger: Any
) -> tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """Collect idle-path skill evolution and mutation surface observability reports."""
    if not pattern_memory:
        return None, None
    skill_report: Optional[Dict[str, Any]] = None
    if os.getenv("OPENCLAW_SKILL_EVOLUTION_ENABLED", "0") == "1":
        skill_report = _collect_skill_evolution_report(repo_root, pattern_memory, logger=logger)
    mutation_report: Optional[Dict[str, Any]] = None
    if os.getenv("OPENCLAW_MUTATION_SURFACE_ENABLED", "0") == "1":
        mutation_report = _collect_mutation_surface_report(
            repo_root, pattern_memory, logger=logger
        )
    return skill_report, mutation_report


def _collect_skill_evolution_report(
    repo_root: Path, pattern_memory: Any, *, logger: Any
) -> Optional[Dict[str, Any]]:
    try:
        from .openclaw_skill_evolution import (
            build_skill_evolution_report,
            skill_evolution_report_due,
            write_skill_evolution_report,
        )

        if not skill_evolution_report_due(repo_root):
            return None
        report = build_skill_evolution_report(pattern_memory)
        report_path = write_skill_evolution_report(repo_root, report)
        summary = {
            "report_path": str(report_path),
            "skills_evaluated": report.get("skills_evaluated", 0),
            "candidate_count": report.get("candidate_count", 0),
            "generated_on": report.get("generated_on"),
        }
        logger.info(
            "[SUPERVISOR] Skill evolution report generated: %d skills, %d candidates",
            summary["skills_evaluated"],
            summary["candidate_count"],
        )
        return summary
    except Exception as exc:
        logger.debug("[SUPERVISOR] Skill evolution report skipped: %s", exc)
        return None


def _collect_mutation_surface_report(
    repo_root: Path, pattern_memory: Any, *, logger: Any
) -> Optional[Dict[str, Any]]:
    try:
        from .openclaw_skill_evolution import (
            build_mutation_surface_report,
            mutation_surface_report_due,
            write_mutation_surface_report,
        )

        if not mutation_surface_report_due(repo_root):
            return None
        report = build_mutation_surface_report(pattern_memory)
        report_path = write_mutation_surface_report(repo_root, report)
        summary = {
            "report_path": str(report_path),
            "enabled": report.get("enabled", False),
            "skills_evaluated": report.get("skills_evaluated", 0),
            "summary": report.get("summary", {}),
            "gates": report.get("gates", {}),
            "generated_on": report.get("generated_on"),
        }
        logger.info(
            "[SUPERVISOR] Mutation surface report generated: %d skills, summary=%s",
            summary["skills_evaluated"],
            summary["summary"],
        )
        return summary
    except Exception as exc:
        logger.debug("[SUPERVISOR] Mutation surface report skipped: %s", exc)
        return None


def _validate_libido_fidelity(
    libido_monitor: Any,
    *,
    step_description: str,
    action_result: Mapping[str, Any],
    log_prefix: str,
    logger: Any,
) -> float:
    fidelity = 0.85
    if not (libido_monitor and hasattr(libido_monitor, "validate_step_fidelity")):
        return fidelity
    try:
        validation = libido_monitor.validate_step_fidelity(
            step_description=step_description,
            step_output=str(action_result)[:500],
        )
        if isinstance(validation, dict):
            fidelity = validation.get("fidelity", 0.85)
        elif isinstance(validation, (int, float)):
            fidelity = float(validation)
        logger.debug("%s = %.3f", log_prefix, fidelity)
    except Exception as exc:
        logger.debug("%s skipped: %s", log_prefix, exc)
    return fidelity


def _write_maintenance_artifact(
    supervisor: Any,
    plan: Mapping[str, Any],
    task: Mapping[str, Any],
    action_result: Dict[str, Any],
    *,
    ok: bool,
    fidelity: float,
    error: str,
    logger: Any,
) -> None:
    try:
        from .openclaw_maintenance_selector import (
            MaintenanceSelectionResult,
            MaintenanceTask,
            write_maintenance_report,
        )

        task_id = task.get("task_id")
        family = task.get("family", "unknown")
        selection = plan.get("maintenance_selection", {})
        selection_result = MaintenanceSelectionResult(
            selected_task=MaintenanceTask(
                task_id=task_id or "",
                family=family,
                description=task.get("description", "")[:200],
                source=task.get("source", ""),
                risk_level="low",
            )
            if task_id
            else None,
            candidates_evaluated=selection.get("candidates_evaluated", 0),
            selection_reason=selection.get("selection_reason", "maintenance"),
            bundle_used=selection.get("bundle_used", False),
        )
        report_path = write_maintenance_report(
            selection_result,
            action_result,
            {"ok": ok, "fidelity": fidelity, "error": error},
            supervisor.repo_root,
        )
        logger.info("[SUPERVISOR] VERIFY: Maintenance report: %s", report_path.name)
    except Exception as exc:
        logger.debug("[SUPERVISOR] VERIFY: Maintenance report write failed: %s", exc)


def verify_autonomous_task(
    supervisor: Any, plan: Dict[str, Any], action_result: Dict[str, Any], *, logger: Any
) -> Dict[str, Any]:
    task = plan.get("task", {})
    task_id = task.get("task_id")
    task_status = None
    try:
        from modules.infrastructure.database.src.agent_db import AgentDB

        completed = AgentDB().get_autonomous_tasks(status="completed", limit=100)
        if task_id and any(item.get("task_id") == task_id for item in completed):
            task_status = "completed"
    except Exception as exc:
        logger.debug("[SUPERVISOR] VERIFY: task status check skipped: %s", exc)

    ok = bool(action_result.get("ok", False) and task_status == "completed")
    fidelity = (
        _validate_libido_fidelity(
            supervisor._libido_monitor,
            step_description=f"Task: {task_id or 'unknown'}",
            action_result=action_result,
            log_prefix="[SUPERVISOR] VERIFY: Gemma fidelity",
            logger=logger,
        )
        if ok
        else 0.85
    )
    error = action_result.get("error", "")
    if not ok and not error and task_status != "completed":
        error = "task_not_completed"
    return {
        "ok": ok,
        "status": action_result,
        "task_status": task_status,
        "error": error,
        "fidelity": fidelity,
    }


def verify_maintenance_task(
    supervisor: Any,
    plan: Dict[str, Any],
    action_result: Dict[str, Any],
    *,
    verified_maintenance_status_fn: Callable[[Any, Any, str], Any],
    logger: Any,
) -> Dict[str, Any]:
    task = plan.get("task", {})
    task_id = task.get("task_id")
    family = task.get("family", "unknown")
    task_status = None
    try:
        from modules.infrastructure.database.src.agent_db import AgentDB

        task_status = verified_maintenance_status_fn(AgentDB(), task_id, family)
    except Exception as exc:
        logger.debug("[SUPERVISOR] VERIFY: maintenance task status check skipped: %s", exc)

    ok = bool(action_result.get("ok", False) and task_status == "completed")
    fidelity = (
        _validate_libido_fidelity(
            supervisor._libido_monitor,
            step_description=f"Maintenance [{family}]: {task_id}",
            action_result=action_result,
            log_prefix="[SUPERVISOR] VERIFY: Maintenance fidelity",
            logger=logger,
        )
        if ok
        else 0.85
    )
    error = action_result.get("error", "")
    if not ok and not error and task_status != "completed":
        error = "maintenance_task_not_completed"
    _write_maintenance_artifact(
        supervisor, plan, task, action_result, ok=ok, fidelity=fidelity, error=error, logger=logger
    )
    return {
        "ok": ok,
        "status": action_result,
        "task_status": task_status,
        "error": error,
        "fidelity": fidelity,
        "family": family,
    }
