"""Read-only audit handoff checks with an injected model and local evidence."""
import json

import pytest

from modules.communication.moltbot_bridge.src import reddog_readonly_worker_prompt as prompt
from modules.communication.moltbot_bridge.tests import test_reddog_readonly_audit_task_executor as fixtures


isolated_agent_db = fixtures.isolated_agent_db


def _run(root, runner):
    return fixtures.execute_reddog_readonly_audit_task(
        task_context=fixtures._model_context(root),
        repo_root=root,
        task_id="task-1",
        model_runner=runner,
        holoindex_adapter=fixtures._FakeQueryAdapter(),
        codeindex_adapter=fixtures._FakeQueryAdapter(),
    )


def test_worker_handoff_uses_wre_contract_without_principal_identifier(tmp_path):
    runner = fixtures._EchoEvidenceModelRunner()
    result = _run(fixtures._repo(tmp_path), runner)
    assert result.accepted
    message = runner.calls[0]["prompt"]
    assert "principal-012" not in message
    contract = json.loads(message)["worker_contract"]
    assert contract["self"] == "0102"
    assert contract["external_principal"] == "012"
    assert contract["role"] == "worker"
    assert contract["origin"] == "internal_handoff"
    assert contract["source_revision"] == "abc123"
    assert "WSP_00" in contract["protocols_in_order"][0]
    assert "WSP_97" in contract["protocols_in_order"][1]
    expected = prompt.build_worker_wsp97_prompt_contract(role="worker")
    assert contract["required_actions"] == list(expected.required_actions)
    assert contract["mantra_stages"] == list(expected.mantra_stages)
    assert "Never inherit" in " ".join(contract["instructions"])


def test_missing_wre_contract_blocks_provider(tmp_path, monkeypatch):
    def unavailable(**kwargs):
        raise OSError("unavailable")

    monkeypatch.setattr(prompt, "build_worker_wsp97_prompt_contract", unavailable)
    runner = fixtures._EchoEvidenceModelRunner()
    result = _run(fixtures._repo(tmp_path), runner)
    assert not result.accepted
    assert "REJECT_WORKER_CONTRACT_UNAVAILABLE" in result.rejection_reasons
    assert not runner.calls


@pytest.mark.parametrize("ref", [None, "", "   ", "different"])
def test_assignment_cannot_supply_or_change_trusted_principal(ref):
    with pytest.raises(prompt.WorkerContractUnavailable):
        prompt.audit_prompt_payload(
            assignment={"principal_id": "untrusted"},
            allocation={}, principal_ref=ref, source_revision="a" * 40,
        )
