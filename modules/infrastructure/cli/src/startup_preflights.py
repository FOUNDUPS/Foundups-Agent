"""Startup preflight checks and CLI utilities extracted from main.py."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Mapping


def search_with_holoindex(query: str) -> None:
    """Use HoloIndex for semantic code search (WSP 87)."""
    try:
        ssd_path = os.getenv("HOLO_SSD_PATH", "E:/HoloIndex")
        cmd = [
            sys.executable,
            "holo_index.py",
            "--search",
            query,
            "--ssd",
            ssd_path,
            "--top-k",
            "10",
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        if result.returncode == 0:
            print(result.stdout)
        else:
            print("[ERROR] HoloIndex search failed:")
            print(result.stderr or result.stdout)
    except Exception as e:
        print(f"[ERROR] HoloIndex search failed: {e}")


def run_openclaw_security_preflight(
    repo_root: Path,
    overseer: Any | None = None,
    *,
    overseer_factory: Callable[[Path], Any],
    logger: logging.Logger,
) -> bool:
    """Run OpenClaw security preflight via AI Overseer sentinel."""
    if os.getenv("OPENCLAW_SECURITY_PREFLIGHT", "1") == "0":
        logger.info("[SECURITY] OpenClaw startup preflight disabled")
        return True

    runtime_24x7 = os.getenv("OPENCLAW_24X7", "0") != "0"
    enforced_default = "1" if runtime_24x7 else "0"
    force_default = "1" if runtime_24x7 else "0"
    enforced = os.getenv("OPENCLAW_SECURITY_PREFLIGHT_ENFORCED", enforced_default) != "0"
    force = os.getenv("OPENCLAW_SECURITY_PREFLIGHT_FORCE", force_default) == "1"

    try:
        if overseer is None:
            overseer = overseer_factory(repo_root)
        status = overseer.monitor_openclaw_security(force=force)
    except Exception as exc:
        logger.error(f"[SECURITY] OpenClaw preflight execution failed: {exc}")
        if enforced:
            print(f"[SECURITY] OpenClaw preflight FAILED: {exc}")
            return False
        print(f"[SECURITY] OpenClaw preflight warning: {exc}")
        return True

    passed = bool(status.get("passed", False))
    message = status.get("message", "no message")
    cache_state = "cached" if status.get("cached") else "fresh"
    print(
        f"[SECURITY] OpenClaw preflight: {'PASS' if passed else 'FAIL'} "
        f"({cache_state}) - {message}"
    )

    if not passed and enforced:
        print("[SECURITY] Startup blocked by OPENCLAW_SECURITY_PREFLIGHT_ENFORCED=1")
        return False
    return True


def run_ironclaw_runtime_preflight(
    repo_root: Path,
    *,
    logger: logging.Logger,
) -> bool:
    """Validate IronClaw runtime readiness before startup when active."""
    _ = repo_root

    if os.getenv("OPENCLAW_IRONCLAW_PREFLIGHT", "1") == "0":
        logger.info("[IRONCLAW] Startup preflight disabled")
        return True

    backend = os.getenv("OPENCLAW_CONVERSATION_BACKEND", "openclaw").strip().lower() or "openclaw"
    always = os.getenv("OPENCLAW_IRONCLAW_PREFLIGHT_ALWAYS", "0") != "0"
    if backend != "ironclaw" and not always:
        print(f"[IRONCLAW] preflight=SKIP backend={backend}")
        return True

    allow_local_fallback = os.getenv("OPENCLAW_IRONCLAW_ALLOW_LOCAL_FALLBACK", "0") != "0"
    enforced_default = "1" if backend == "ironclaw" and not allow_local_fallback else "0"
    enforced = os.getenv("OPENCLAW_IRONCLAW_PREFLIGHT_ENFORCED", enforced_default) != "0"

    try:
        from modules.communication.moltbot_bridge.src.ironclaw_gateway_client import (
            IronClawGatewayClient,
        )

        status = IronClawGatewayClient().startup_probe()
    except Exception as exc:
        logger.error(f"[IRONCLAW] Startup preflight execution failed: {exc}")
        if enforced:
            print(f"[IRONCLAW] preflight=FAIL backend={backend} error={type(exc).__name__}")
            print("[IRONCLAW] Startup blocked by OPENCLAW_IRONCLAW_PREFLIGHT_ENFORCED=1")
            return False
        print(f"[IRONCLAW] preflight=WARN backend={backend} error={type(exc).__name__}")
        return True

    return _report_ironclaw_status(status, backend=backend, enforced=enforced)


def _report_ironclaw_status(
    status: Mapping[str, Any], *, backend: str, enforced: bool
) -> bool:
    passed = bool(status.get("ok", False))
    runtime_backend = str(status.get("backend") or "none")
    detail = str(status.get("detail") or "no-detail")
    print(
        f"[IRONCLAW] preflight={'PASS' if passed else 'FAIL'} "
        f"backend={backend} resolved={runtime_backend} detail={detail}"
    )

    remediation = status.get("remediation") or []
    if remediation and not passed:
        print(f"[IRONCLAW] next={str(remediation[0])[:200]}")

    if not passed and enforced:
        print("[IRONCLAW] Startup blocked by OPENCLAW_IRONCLAW_PREFLIGHT_ENFORCED=1")
        return False
    return True


def run_dependency_security_preflight(
    repo_root: Path,
    *,
    logger: logging.Logger,
) -> bool:
    """Run dependency/CVE preflight at startup."""
    if os.getenv("OPENCLAW_DEP_SECURITY_PREFLIGHT", "1") == "0":
        logger.info("[DEP-SECURITY] Startup preflight disabled")
        return True

    runtime_24x7 = os.getenv("OPENCLAW_24X7", "0") != "0"
    enforced_default = "1" if runtime_24x7 else "0"
    enforced = os.getenv("OPENCLAW_DEP_SECURITY_PREFLIGHT_ENFORCED", enforced_default) != "0"
    force = os.getenv("OPENCLAW_DEP_SECURITY_PREFLIGHT_FORCE", "0") == "1"

    try:
        from modules.infrastructure.wre_core.src.dependency_security_preflight import (
            run_dependency_security_preflight as run_dep_preflight,
        )

        status = run_dep_preflight(repo_root=repo_root, force=force)
    except Exception as exc:
        logger.error(f"[DEP-SECURITY] Startup preflight execution failed: {exc}")
        if enforced:
            print(f"[DEP-SECURITY] Preflight FAILED: {exc}")
            return False
        print(f"[DEP-SECURITY] Preflight warning: {exc}")
        return True

    return report_dependency_security_status(status, enforced=enforced, logger=logger)


def report_dependency_security_status(
    status: Mapping[str, Any],
    *,
    enforced: bool,
    logger: logging.Logger,
) -> bool:
    totals = status.get("totals", {})
    critical = int(totals.get("critical", 0) or 0)
    high = int(totals.get("high", 0) or 0)
    unknown = int(totals.get("unknown", 0) or 0)
    tool_failures = int(status.get("tool_failures", 0) or 0)
    evidence_failures = int(status.get("evidence_failures", 0) or 0)
    cached = bool(status.get("cached", False))
    passed = bool(status.get("passed", False))
    degraded = bool(status.get("degraded", False))
    cache_state = "cached" if cached else "fresh"
    decision = "PASS" if passed else ("WARN" if degraded else "FAIL")
    findings = (
        "counts=WITHHELD"
        if status.get("counts_withheld", False)
        else f"critical={critical} high={high} unknown={unknown}"
    )
    print(
        f"[DEP-SECURITY] preflight={decision} ({cache_state}) "
        f"{findings} "
        f"tool_failures={tool_failures} evidence_failures={evidence_failures}"
    )

    if not passed:
        _dispatch_dependency_failure(
            status,
            critical=critical,
            high=high,
            unknown=unknown,
            tool_failures=tool_failures,
            evidence_failures=evidence_failures,
            cache_state=cache_state,
            enforced=enforced,
            logger=logger,
        )

    if not passed and enforced:
        print("[DEP-SECURITY] Startup blocked by OPENCLAW_DEP_SECURITY_PREFLIGHT_ENFORCED=1")
        return False
    return True


def _dispatch_dependency_failure(
    status: Mapping[str, Any], *, logger: logging.Logger, **values: object
) -> None:
    try:
        from modules.ai_intelligence.ai_overseer.src.preflight_resolution import (
            on_preflight_fail,
        )

        severity, payload = dependency_failure_payload(status, **values)
        on_preflight_fail(
            component="dep_security",
            severity=severity,
            payload=payload,
            source="main.py:run_dep_security_preflight",
        )
    except Exception as exc:
        logger.debug(f"[DEP-SECURITY] preflight dispatch failed: {exc}")


def dependency_failure_payload(
    status: Mapping[str, Any], **values: object
) -> tuple[str, dict[str, object]]:
    payload = dict(values)
    if bool(status.get("counts_withheld", False)):
        payload.pop("critical", None)
        payload.pop("high", None)
        payload.pop("unknown", None)
        payload["counts_withheld"] = True
        payload["cache_authority"] = str(status.get("cache_authority", "ADVISORY_ONLY"))
        return "medium", payload
    critical = int(payload.get("critical", 0) or 0)
    high = int(payload.get("high", 0) or 0)
    return ("critical" if critical > 0 else "high" if high > 0 else "medium"), payload


def _int_env(name: str, default: int = 0) -> int:
    raw = os.getenv(name, str(default))
    try:
        return int(raw or default)
    except (TypeError, ValueError):
        return default


def _legacy_env_hygiene_counts(env_path: Path) -> tuple[int, int, int]:
    try:
        from modules.infrastructure.shared_utilities.env_managed import _parse_env_lines

        text = env_path.read_text(encoding="utf-8", errors="replace")
        _values, _order, orphan_rows, duplicate_counts = _parse_env_lines(text.splitlines())
        return len(duplicate_counts), sum(duplicate_counts.values()), len(orphan_rows)
    except Exception:
        seen: set[str] = set()
        duplicate_key_set: set[str] = set()
        fallback_orphans = 0
        fallback_overwrites = 0
        for raw in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if "=" not in raw:
                fallback_orphans += 1
                continue
            key = raw.split("=", 1)[0].strip()
            if not key:
                fallback_orphans += 1
                continue
            if key in seen:
                duplicate_key_set.add(key)
                fallback_overwrites += 1
            else:
                seen.add(key)
        return len(duplicate_key_set), fallback_overwrites, fallback_orphans


def run_env_hygiene_preflight(repo_root: Path, *, logger: logging.Logger) -> bool:
    """Run startup env-hygiene preflight based on managed-env parser stats."""
    if os.getenv("FOUNDUPS_ENV_PREFLIGHT", "1") == "0":
        logger.info("[ENV-HYGIENE] Startup preflight disabled")
        return True

    enforced = os.getenv("FOUNDUPS_ENV_PREFLIGHT_ENFORCED", "0") != "0"
    duplicate_keys = _int_env("FOUNDUPS_ENV_DUPLICATE_KEYS", 0)
    duplicate_overwrites = _int_env("FOUNDUPS_ENV_DUPLICATE_OVERWRITES", 0)
    orphan_lines = _int_env("FOUNDUPS_ENV_ORPHAN_LINES", 0)
    env_mode = os.getenv("FOUNDUPS_ENV_MODE", "legacy")
    active_file = os.getenv("FOUNDUPS_ENV_ACTIVE_FILE", str(repo_root / ".env"))
    active_name = Path(active_file).name if active_file else ".env"

    stats_missing = (
        "FOUNDUPS_ENV_DUPLICATE_KEYS" not in os.environ
        and "FOUNDUPS_ENV_ORPHAN_LINES" not in os.environ
    )
    env_path = Path(active_file) if active_file else repo_root / ".env"
    if stats_missing and env_path.exists():
        duplicate_keys, duplicate_overwrites, orphan_lines = _legacy_env_hygiene_counts(env_path)
        env_mode = "legacy_scan"

    has_hygiene_issues = duplicate_keys > 0 or orphan_lines > 0
    status = "WARN" if has_hygiene_issues else "PASS"
    print(
        f"[ENV-HYGIENE] preflight={status} mode={env_mode} "
        f"duplicates={duplicate_keys} orphan={orphan_lines} "
        f"overwrites={duplicate_overwrites} file={active_name}"
    )

    if has_hygiene_issues and enforced:
        print("[ENV-HYGIENE] Startup blocked by FOUNDUPS_ENV_PREFLIGHT_ENFORCED=1")
        return False
    return True


def _report_brain_artifact_status(status: Mapping[str, Any]) -> bool:
    if not status.get("ran"):
        signature = status.get("signature", {})
        print(
            f"[BRAIN-MEMORY] preflight=PASS (unchanged) "
            f"conversations={signature.get('conversation_count', 0)} "
            f"revisions={signature.get('revision_files', 0)}"
        )
        return True
    summary = status.get("summary", {})
    print(
        f"[BRAIN-MEMORY] preflight=PASS ({status.get('reason', 'updated')}) "
        f"artifacts={summary.get('total_artifacts', 0)} "
        f"dpo={summary.get('dpo_pairs', 0)} "
        f"sft={summary.get('sft_examples', 0)}"
    )
    return True


def run_brain_artifact_preflight(repo_root: Path, *, logger: logging.Logger) -> bool:
    """Refresh brain-artifact memory only when upstream signature changes."""
    _ = repo_root
    if os.getenv("BRAIN_ARTIFACT_PREFLIGHT", "1") == "0":
        logger.info("[BRAIN-MEMORY] Startup preflight disabled")
        return True

    enforced = os.getenv("BRAIN_ARTIFACT_PREFLIGHT_ENFORCED", "0") != "0"
    force = os.getenv("BRAIN_ARTIFACT_PREFLIGHT_FORCE", "0") == "1"
    try:
        from modules.infrastructure.wre_core.scripts.extract_brain_artifacts import (
            DEFAULT_BRAIN_DIR,
            DEFAULT_OUTPUT_DIR,
            refresh_artifacts_if_needed,
        )

        if not DEFAULT_BRAIN_DIR.exists():
            print(f"[BRAIN-MEMORY] preflight=PASS (missing) dir={DEFAULT_BRAIN_DIR}")
            return True
        status = refresh_artifacts_if_needed(
            brain_dir=DEFAULT_BRAIN_DIR,
            output_dir=DEFAULT_OUTPUT_DIR,
            force=force,
            copy_files=False,
        )
    except Exception as exc:
        logger.error(f"[BRAIN-MEMORY] Startup preflight failed: {exc}")
        if enforced:
            print(f"[BRAIN-MEMORY] preflight=FAIL error={exc}")
            return False
        print(f"[BRAIN-MEMORY] preflight=WARN error={exc}")
        return True
    return _report_brain_artifact_status(status)
