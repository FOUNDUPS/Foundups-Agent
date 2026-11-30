"""Independent immutable priority-plan checks; no inference or paid allocation."""
import copy
import json
from pathlib import Path

import pytest

from modules.foundups.layer_command.src import priority_plan as writer
from modules.foundups.layer_command.src import feedback_plan, commander_session, experiment
from modules.foundups.layer_command.tests.test_feedback_plan import inputs, read, sha


def prepare(tmp_path):
    parent, prior, policy = inputs(tmp_path)
    selected = list(policy["role_order"])
    selected[:2] = reversed(selected[:2])
    decision = tmp_path/"decision.json"
    decision.write_text(json.dumps(dict(role_order=selected, hypothesis="UNTRUSTED_HYPOTHESIS_ONLY")), encoding="utf-8")
    return parent, prior, policy, decision, selected


def test_unaccepted_plan_binds_sources_lineage_decision_and_retired_inputs(tmp_path):
    parent, prior, policy, decision, selected = prepare(tmp_path)
    before = {str(p): sha(p) for base in (parent, prior) for p in base.rglob("*") if p.is_file()}
    expected = feedback_plan.inspect_inputs(parent, prior, additional_retired_ids=[99301])
    output = tmp_path/"priority-plan"
    plan = writer.stage(output, parent, prior, decision, additional_retired_ids=[99301])
    assert plan == read(output/"plan.json") == read(output/"source-snapshot/plan.json")
    assert plan["status"] == "PLAN_ONLY" and plan["admission"] == "NOT_ADMITTED" and plan["funding"] == "UNFUNDED"
    assert plan["actual_authorized_calls"] == plan["provider_calls"] == 0
    assert plan["proposed_only"]["authorization"] is False
    derivation = plan["derivation"]
    assert derivation["version"] == "layer-command-priority-feedback-plan-1"
    allowed = []
    for index in range(3):
        order = list(policy["role_order"]); order[index:index+2] = reversed(order[index:index+2]); allowed.append(order)
    assert derivation["microchange"] == dict(version="layer-command-role-priority-microchange-1", prior_policy=policy,
        allowed_field="role_order", allowed_orders=allowed, selected_order=selected, forbid_prior_policy=True,
        behavioral_equivalence="MEASURE_AFTER_EVALUATION")
    expected_bindings = copy.deepcopy(expected["derivation"]["inputs"])
    expected_bindings["decision_sha256"] = sha(decision)
    assert derivation["inputs"] == expected_bindings
    assert derivation["public_summary_sha256"] == experiment.digest(expected["public_summary"])
    assert derivation["base_prompt_sha256"] == sha(output/"base-prompt.txt")
    assert set(derivation["source_hashes"]) == {"priority_plan.py", "priority_microchange.py", "feedback_plan.py"}
    for name, digest in derivation["source_hashes"].items():
        assert digest == sha(output/"derivation-snapshot"/name) == sha(Path(writer.__file__).with_name(name))
    for name, digest in plan["source_hashes"].items():
        assert digest == sha(output/"source-snapshot"/name) == sha(Path(writer.__file__).with_name(name))
    retired = expected["retired"]
    assert read(output/"private-retired-seeds.json") == dict(seed_role="RETIRED_NEVER_REUSE", seeds=retired)
    assert plan["future_evaluation"]["retired_seed_digest"] == experiment.digest(retired)
    assert plan["future_evaluation"]["retired_seed_count"] == len(retired)
    assert (output/"decision.json").read_bytes() == decision.read_bytes()
    raw = (output/"prompt.txt").read_bytes()
    assert raw.isascii() and 1 <= len(raw) <= 10000 and sha(output/"prompt.txt") == plan["shared_prompt_sha256"]
    assert raw.startswith(expected["base_prompt"].encode("ascii"))
    assert b"REQUIRED ROLE ORDER" in raw and b"ALLOWED SCOUT ACTIONS" not in raw
    assert b"UNTRUSTED_HYPOTHESIS_ONLY" not in raw
    assert read(output/"public-context.json") == expected["public_summary"]
    assert read(output/"feedback-input.json") == expected["feedback"]
    assert read(output/"inputs.json")["decision_path"] == str(decision.resolve())
    receipt, audit = read(output/"receipt.json"), read(output/"audit-request.json")
    assert receipt["plan_digest"] == audit["plan_digest"] == experiment.digest(plan)
    assert receipt["independent_acceptance_required"] is True and receipt["provider_calls"] == 0
    assert audit["accepted"] is False and audit["spending_authority"] is False
    for name, digest in audit["artifact_bindings"].items(): assert sha(output/name) == digest
    assert not (output/"independent-audit.json").exists()
    with pytest.raises((ValueError, FileNotFoundError)): commander_session._plan(output)
    assert before == {str(p): sha(p) for base in (parent, prior) for p in base.rglob("*") if p.is_file()}


@pytest.mark.parametrize("change", ["same", "nonadjacent", "multiple", "extra", "empty", "unicode", "oversize"])
def test_invalid_priority_decision_rejects_before_output(tmp_path, change):
    parent, prior, policy, decision, selected = prepare(tmp_path)
    value = read(decision)
    if change == "same": value["role_order"] = policy["role_order"]
    if change == "nonadjacent": value["role_order"] = [policy["role_order"][i] for i in (2, 1, 0, 3)]
    if change == "multiple": value["role_order"] = [policy["role_order"][i] for i in (1, 0, 3, 2)]
    if change == "extra": value["authorization"] = True
    if change == "empty": value["hypothesis"] = "  "
    if change == "unicode": value["hypothesis"] = "\u00f1"
    if change == "oversize": value["hypothesis"] = "A"*601
    decision.write_text(json.dumps(value), encoding="utf-8")
    output = tmp_path/"rejected"
    with pytest.raises(ValueError): writer.stage(output, parent, prior, decision)
    assert not output.exists()


def test_existing_output_is_immutable_even_before_input_reads(tmp_path):
    output = tmp_path/"existing"; output.mkdir(); (output/"marker").write_bytes(b"preserve")
    with pytest.raises(FileExistsError): writer.stage(output, tmp_path/"missing", tmp_path/"missing", tmp_path/"missing")
    assert (output/"marker").read_bytes() == b"preserve"


def test_repository_output_is_refused(tmp_path):
    output = commander_session.ROOT/"priority-output-must-not-exist"
    assert not output.exists()
    with pytest.raises(ValueError): writer.stage(output, tmp_path/"missing", tmp_path/"missing", tmp_path/"missing")
    assert not output.exists()


def test_parent_evidence_tampering_does_not_create_plan(tmp_path):
    parent, prior, policy, decision, selected = prepare(tmp_path)
    (prior/"report.json").write_bytes(b"{}")
    output = tmp_path/"tampered"
    with pytest.raises(ValueError): writer.stage(output, parent, prior, decision)
    assert not output.exists()
