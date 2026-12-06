"""Metadata opt-in tests for Layer Command's local runtime adapter over LMStudioBackend."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from modules.foundups.layer_command.src.local_runtime import _create_chat_completion_with_metadata
from modules.infrastructure.shared_utilities.local_llm_backends import LMStudioBackend


def test_chat_metadata_is_opt_in_and_preserves_measured_local_usage(monkeypatch):
    backend = LMStudioBackend(
        model_id="qwen3.5-4b",
        expected_instance_id="qwen3.5-4b",
        max_retries=0,
    )
    response = SimpleNamespace(
        id="local-response",
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content='{"ok":true}'),
                finish_reason="stop",
            )
        ],
        usage=SimpleNamespace(prompt_tokens=20, completion_tokens=8, total_tokens=28),
    )
    create = MagicMock(return_value=response)
    backend._client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create))
    )
    backend._initialized = True
    monkeypatch.setattr(backend, "_require_exact_instance_unchanged", lambda: None)

    plain = backend.create_chat_completion([{"role": "user", "content": "x"}])
    assert set(plain) == {"choices"}

    packet = _create_chat_completion_with_metadata(
        backend,
        messages=[{"role": "user", "content": "x"}],
        max_tokens=1024,
        temperature=0.2,
        reasoning_effort="none",
        enable_thinking=False,
        response_format={"type": "json_object"},
    )
    assert packet["usage"] == dict(prompt_tokens=20, completion_tokens=8, total_tokens=28)
    assert packet["model_instance_id"] == "qwen3.5-4b"
    assert packet["response_id"] == "local-response"
    assert packet["finish_reason"] == "stop"
    assert "include_metadata" not in create.call_args.kwargs
