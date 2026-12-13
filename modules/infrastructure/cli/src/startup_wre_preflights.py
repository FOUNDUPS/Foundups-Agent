"""WRE and WSP framework startup preflight helpers extracted from main.py."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Callable, Mapping


def _default_connect_wre_result() -> dict[str, Any]:
    return {
        "coded": "YES",
        "connection": "DISCONNECTED",
        "readiness": "DISABLED",
        "admission_allowed": False,
        "manual_enforced": False,
        "auto_enforced_now": False,
        "sample_coverage": 0,
        "total_executions": 0,
        "metric_samples": {},
        "telemetry_scope": "database_lifetime",
        "current_readiness": "UNKNOWN",
        "historical_critical_count": 0,
        "unattended_work_allowed": False,
        "alert_counts": {"critical": 0, "warning": 0},
    }


def _populate_connect_wre_result(
    result: dict[str, Any], health: Mapping[str, Any], policy: Mapping[str, Any]
) -> dict[str, Any]:
    total_executions = int(health.get("total_executions", 0))
    alerts = health.get("alerts", []) if isinstance(health.get("alerts"), list) else []
    critical_count = sum(1 for a in alerts if a.get("severity") == "critical")
    warning_count = sum(1 for a in alerts if a.get("severity") == "warning")
    metric_samples = (
        health.get("metric_samples") if isinstance(health.get("metric_samples"), dict) else {}
    )
    result.update(
        {
            "connection": "CHECKED",
            "manual_enforced": policy["manual_enforced"],
            "auto_enforced_now": policy["auto_enforced"],
            "admission_allowed": (
                policy["evidence_valid"]
                and policy["enabled"]
                and policy["readiness"] in {"READY", "UNKNOWN"}
            ),
            "sample_coverage": total_executions,
            "total_executions": total_executions,
            "metric_samples": metric_samples,
            "telemetry_scope": str(health.get("telemetry_scope", "database_lifetime")),
            "current_readiness": policy["current_readiness"],
            "historical_critical_count": policy["historical_critical"],
            "unattended_work_allowed": policy["unattended_work_allowed"],
            "alert_counts": {"critical": critical_count, "warning": warning_count},
            "readiness": policy["readiness"],
            "unknown_metrics": health.get("unknown_metrics", []),
        }
    )
    return result


def run_connect_wre(repo_root: Path, *, logger: logging.Logger) -> dict[str, Any]:
    """WSP 97 Section 4.6: --connect-wre CLI hook."""
    _ = repo_root
    result = _default_connect_wre_result()
    try:
        from modules.infrastructure.wre_core.src.dashboard_alerts import (
            DashboardAlertMonitor,
            check_dashboard_health,
        )
        from modules.infrastructure.wre_core.src.dae_preflight import dashboard_readiness

        monitor = DashboardAlertMonitor()
        health = check_dashboard_health() or {}
        policy = dashboard_readiness(health, in_watch=monitor.is_in_watch_period())
        return _populate_connect_wre_result(result, health, policy)
    except ImportError:
        result["connection"] = "PARTIAL"
        result["readiness"] = "UNKNOWN"
    except Exception as exc:
        logger.error(f"[WRE] connect-wre check failed: {exc}")
        result["connection"] = "PARTIAL"
        result["readiness"] = "UNKNOWN"
    return result


def _dispatch_preflight_failure(
    component: str,
    severity: str,
    payload: dict[str, Any],
    *,
    source: str,
    logger: logging.Logger,
    tag: str,
) -> None:
    try:
        from modules.ai_intelligence.ai_overseer.src.preflight_resolution import (
            on_preflight_fail,
        )

        on_preflight_fail(
            component=component,
            severity=severity,
            payload=payload,
            source=source,
        )
    except Exception as exc:
        logger.debug(f"[{tag}] dispatch skipped: {exc}")


def run_wre_dashboard_preflight(
    repo_root: Path,
    *,
    interactive_menu: bool = True,
    auto_enforce_fn: Callable[..., bool],
    logger: logging.Logger,
) -> bool:
    """Run WRE dashboard preflight and advisory research display at startup."""
    _ = repo_root
    if os.getenv("WRE_DASHBOARD_PREFLIGHT", "1") == "0":
        logger.info("[WRE-DASHBOARD] Startup preflight disabled")
        return True

    manual_enforced = os.getenv("WRE_DASHBOARD_PREFLIGHT_ENFORCED", "0") != "0"
    auto_enforce = auto_enforce_fn(interactive_menu=interactive_menu)

    try:
        from modules.infrastructure.wre_core.src.dashboard_alerts import (
            DashboardAlertMonitor,
            check_dashboard_health,
            print_research_report_summary,
        )
        from modules.infrastructure.wre_core.src.dae_preflight import dashboard_readiness

        print_research_report_summary()
        monitor = DashboardAlertMonitor()
        health = check_dashboard_health() or {}
        in_watch = monitor.is_in_watch_period()
        policy = dashboard_readiness(
            health, in_watch=in_watch, interactive_menu=interactive_menu
        )
        return _evaluate_wre_dashboard_health(
            health,
            in_watch=in_watch,
            policy=policy,
            manual_enforced=manual_enforced,
            logger=logger,
        )
    except Exception as exc:
        logger.error(f"[WRE-DASHBOARD] Startup preflight failed: {exc}")
        if manual_enforced or auto_enforce:
            print(f"[WRE-DASHBOARD] Preflight FAILED: {exc}")
            return False
        print(f"[WRE-DASHBOARD] Preflight warning: {exc}")
        return True


def _handle_insufficient_dashboard_data(
    *,
    total_executions: int,
    min_samples: int,
    in_watch: bool,
    allowed: bool,
    logger: logging.Logger,
) -> bool:
    watch_label = "WATCH" if in_watch else "STABLE"
    print(
        f"[WRE-DASHBOARD] preflight=UNKNOWN ({watch_label}, INSUFFICIENT_DATA) "
        f"per-metric minimum={min_samples}; historical executions={total_executions}"
    )
    _dispatch_preflight_failure(
        "wre_dashboard",
        "medium",
        {
            "samples": total_executions,
            "min_samples": min_samples,
            "insufficient_data": True,
            "likely_cause": "cold_start_or_telemetry_drop",
            "in_watch": in_watch,
            "automation_candidate": True,
        },
        source="main:run_wre_dashboard_preflight",
        logger=logger,
        tag="WRE-DASHBOARD",
    )
    if not allowed:
        print("[WRE-DASHBOARD] Startup blocked: enforced readiness requires measured evidence")
    return allowed


def _evaluate_wre_dashboard_health(
    health: Mapping[str, Any],
    *,
    in_watch: bool,
    policy: Mapping[str, Any],
    manual_enforced: bool,
    logger: logging.Logger,
) -> bool:
    total_executions = int(health.get("total_executions", 0))
    min_samples = int(health.get("min_samples", 25))
    if bool(health.get("insufficient_data", False)) and not health.get("alerts"):
        return _handle_insufficient_dashboard_data(
            total_executions=total_executions,
            min_samples=min_samples,
            in_watch=in_watch,
            allowed=bool(policy["allowed"]),
            logger=logger,
        )

    alerts = health.get("alerts", []) if isinstance(health.get("alerts"), list) else []
    critical_count = sum(1 for a in alerts if a.get("severity") == "critical")
    warning_count = sum(1 for a in alerts if a.get("severity") == "warning")
    auto_enforced = policy["auto_enforced"]
    mode_label = "WATCH" if in_watch else ("STABLE, ENFORCED" if auto_enforced else "STABLE")
    print(
        f"[WRE-DASHBOARD] preflight={policy['status']} ({mode_label}) "
        f"critical={critical_count} warnings={warning_count} "
        f"samples={total_executions}/{min_samples}"
    )
    if not policy["allowed"]:
        payload = {
            "critical": critical_count, "warnings": warning_count,
            "samples": total_executions, "min_samples": min_samples,
            "healthy": bool(health.get("healthy", True)), "in_watch": in_watch,
            "auto_enforced": auto_enforced, "manual_enforced": manual_enforced,
            "enforced": policy["enforced"], "automation_candidate": True,
        }
        _dispatch_preflight_failure(
            "wre_dashboard", "critical", payload,
            source="main:run_wre_dashboard_preflight", logger=logger, tag="WRE-DASHBOARD",
        )
        enforce_source = "AUTO" if auto_enforced else "MANUAL"
        print(f"[WRE-DASHBOARD] Startup blocked by {enforce_source} enforcement")
        return False
    return True


def run_wsp_framework_preflight(
    repo_root: Path,
    overseer: Any | None = None,
    *,
    overseer_factory: Callable[[Path], Any],
    logger: logging.Logger,
) -> bool:
    """Run WSP framework drift preflight via AI Overseer sentinel."""
    if os.getenv("WSP_FRAMEWORK_PREFLIGHT", "1") == "0":
        logger.info("[WSP-FRAMEWORK] Startup preflight disabled")
        return True

    enforced = os.getenv("WSP_FRAMEWORK_PREFLIGHT_ENFORCED", "0") != "0"
    force = os.getenv("WSP_FRAMEWORK_PREFLIGHT_FORCE", "0") == "1"
    allow_backup_only = os.getenv("WSP_FRAMEWORK_PREFLIGHT_ALLOW_BACKUP_ONLY", "1") != "0"

    try:
        if overseer is None:
            overseer = overseer_factory(repo_root)
        status = overseer.monitor_wsp_framework(force=force, emit_alert=False)
    except Exception as exc:
        logger.error(f"[WSP-FRAMEWORK] Startup preflight execution failed: {exc}")
        if enforced:
            print(f"[WSP-FRAMEWORK] Preflight FAILED: {exc}")
            return False
        print(f"[WSP-FRAMEWORK] Preflight warning: {exc}")
        return True

    return _report_wsp_framework_status(
        status, enforced=enforced, allow_backup_only=allow_backup_only, logger=logger
    )


def _report_wsp_framework_status(
    status: Mapping[str, Any],
    *,
    enforced: bool,
    allow_backup_only: bool,
    logger: logging.Logger,
) -> bool:
    available = bool(status.get("available", False))
    drift_count = int(status.get("drift_count", 0) or 0)
    framework_only_count = len(status.get("framework_only") or [])
    knowledge_only_count = len(status.get("knowledge_only") or [])
    index_issue_count = len(status.get("index_issues") or [])
    canonical_fail = (
        (not available)
        or drift_count > 0
        or framework_only_count > 0
        or index_issue_count > 0
        or (knowledge_only_count > 0 and not allow_backup_only)
    )
    cache_state = "cached" if status.get("cached") else "fresh"
    print(
        "[WSP-FRAMEWORK] preflight="
        f"{'PASS' if not canonical_fail else 'FAIL'} ({cache_state}) "
        f"drift={drift_count} framework_only={framework_only_count} "
        f"knowledge_only={knowledge_only_count} index_issues={index_issue_count}"
    )

    if canonical_fail:
        severity = "high" if (drift_count > 0 or framework_only_count > 0 or index_issue_count > 0) else "medium"
        _dispatch_preflight_failure(
            "wsp_framework",
            severity,
            {
                "available": available,
                "drift_count": drift_count,
                "framework_only_count": framework_only_count,
                "knowledge_only_count": knowledge_only_count,
                "index_issue_count": index_issue_count,
                "cache_state": cache_state,
                "enforced": enforced,
                "allow_backup_only": allow_backup_only,
            },
            source="main.py:run_wsp_framework_preflight",
            logger=logger,
            tag="WSP-FRAMEWORK",
        )
    if canonical_fail and enforced:
        print("[WSP-FRAMEWORK] Startup blocked by WSP_FRAMEWORK_PREFLIGHT_ENFORCED=1")
        return False
    return True
