"""Shared fixture and runner helpers for RedDog provider-call evidence tests."""

from __future__ import annotations

from typing import Any

from modules.communication.moltbot_bridge.src.reddog_provider_call_evidence import (
    InMemoryProviderCallEvidenceStore,
    create_precall_evidence,
)
from modules.communication.moltbot_bridge.tests.model_runtime_binding_receipt_test_helpers import (
    model_runtime_binding_receipt,
)

DIGEST_A = "sha256:" + "a" * 64
DIGEST_B = "sha256:" + "b" * 64


def precall(
    *,
    started_at_ms: int = 100,
    requested_provider: str = "openrouter",
    requested_model: str = "test/model",
):
    return create_precall_evidence(
        surface="governed_repo_audit",
        task_id="task-1",
        work_order_id="work-1",
        queue_item_id="queue-1",
        run_id="run-1",
        cycle_id=None,
        requested_provider=requested_provider,
        requested_model=requested_model,
        redacted_input_digest=DIGEST_A,
        model_runtime_binding_receipt_id="binding-1",
        model_runtime_binding_digest=DIGEST_B,
        request_metadata={"timeout_seconds": 30, "max_tokens": 100},
        started_at_ms=started_at_ms,
    )


def served_metadata() -> dict[str, Any]:
    return {
        "served_provider": "synthetic-provider",
        "served_model": "synthetic/model",
        "usage": {"input_tokens": 3, "output_tokens": 5, "total_tokens": 8},
    }


class TerminalWriteAndRecoveryReadFailureStore(InMemoryProviderCallEvidenceStore):
    def __init__(self) -> None:
        super().__init__(fail_on_transition=2)
        self.load_calls = 0

    def load(self, call_id: str):
        self.load_calls += 1
        raise RuntimeError("store_load_failed")


class RaisingText:
    def __str__(self) -> str:
        raise RuntimeError("synthetic_extraction_failure")


def configured_fusion_topology(
    monkeypatch,
    runtime_module: Any,
    *,
    env_var: str,
    expected_surface: str,
    runner: Any,
) -> tuple[dict[str, Any], list[str]]:
    monkeypatch.setenv(env_var, "foundups_fusion")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(runtime_module, "_load_foundups_fusion_runner", lambda: runner)
    binding_receipt = model_runtime_binding_receipt(runtime_surface=expected_surface)
    reasons: list[str] = []
    topology = runtime_module._model_runtime_binding(
        binding_receipt,
        reasons,
        expected_surface=expected_surface,
    )
    return topology, reasons
