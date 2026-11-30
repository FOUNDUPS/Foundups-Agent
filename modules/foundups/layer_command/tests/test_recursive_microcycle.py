"""Real referee feedback loops with explicit synthetic AI role responses."""
import copy
import json

import pytest

from modules.foundups.layer_command.src import commander_session as session
from modules.foundups.layer_command.src import recursive_microcycle as loop
from modules.foundups.layer_command.tests.test_feedback_plan import inputs, read


def fixtures(policy):
    pairs = []
    for action in ("observe", "baseline"):
        changed = copy.deepcopy(policy); changed["scout_action"] = action
        pairs.append(dict(strategy=json.dumps(dict(scout_action=action, hypothesis="One measured scout decision.")),
            commander=json.dumps(dict(policy=changed, reflection="Change only the chosen scout mode; measure the result."))))
    return pairs


def test_two_cycles_consume_measured_wre_feedback_and_resume_without_asks(tmp_path, monkeypatch):
    parent, prior, policy = inputs(tmp_path)
    pairs = fixtures(policy); output = tmp_path/"loop"
    args = dict(cycles=2, mode="OFFLINE_FIXTURE", offline_responses=pairs)
    result = loop.run(output, None, parent, prior, [[95101],[95102]], **args)
    assert result["status"] == "complete", result
    assert len(result["results"]) == 2 and result["pending"] is None
    first = read(output/"cycle-001/result.json")
    second = read(output/"cycle-002/result.json")
    context = read(output/"cycle-002/strategy-context.json")
    assert first["matches_completed"] == second["matches_completed"] == 16
    assert first["memory_event_ids_consumed"] == []
    assert len(second["memory_event_ids_consumed"]) == 1
    assert context["prior_loop_observations"][0]["gain"] == first["gain"]
    assert context["public_observation"]["prior_policy"]["scout_action"] == "observe"
    assert second["scout_action"] == "baseline"
    assert len(loop._memory(output)) == 2
    assert read(output/"cycle-002/session/report.json")["model_calls"] == 0
    monkeypatch.setattr(loop, "_route", lambda *a:pytest.fail("resume cannot call an AI owner"))
    assert loop.run(output, None, parent, prior, [[95101],[95102]], resume=True, **args) == result
    assert len(loop._memory(output)) == 2


def test_out_of_scope_valid_policy_stops_before_game_evaluation(tmp_path):
    parent, prior, policy = inputs(tmp_path)
    pairs = fixtures(policy)
    bad = json.loads(pairs[0]["commander"])
    bad["policy"]["base_policy"]["parameters"]["aggression"] = .91
    pairs[0]["commander"] = json.dumps(bad)
    output = tmp_path/"bad"
    result = loop.run(output, None, parent, prior, [[95201]], cycles=1,
        mode="OFFLINE_FIXTURE", offline_responses=pairs[:1])
    assert result["status"] == "halted" and "invalid_microchange_proposal" in result["reason"]
    assert not (output/"cycle-001/session/evaluation").exists()
    inner = read(output/"cycle-001/session/report.json")
    assert inner["pending_call"] is None and len(inner["provider_evidence"]) == 1


def test_unknown_strategy_effect_is_preserved_and_never_retried(tmp_path, monkeypatch):
    parent, prior, policy = inputs(tmp_path)
    pairs = fixtures(policy)[:1]; output = tmp_path/"unknown"; calls = []
    def failed(*args):
        calls.append(1)
        assert read(output/"report.json")["pending"]["phase"] == "strategy"
        raise RuntimeError("simulated uncertain effect")
    monkeypatch.setattr(session.CannedRuntime, "ask", failed)
    args = dict(cycles=1, mode="OFFLINE_FIXTURE", offline_responses=pairs)
    result = loop.run(output, None, parent, prior, [[95301]], **args)
    assert result["status"] == "halted" and result["pending"]["phase"] == "strategy"
    assert loop.run(output, None, parent, prior, [[95301]], resume=True, **args) == result
    assert len(calls) == 1


def test_repeated_strategy_refuses_after_durable_accounting(tmp_path):
    parent, prior, policy = inputs(tmp_path)
    pairs = fixtures(policy)[:1]
    pairs[0]["strategy"] = json.dumps(dict(scout_action="move", hypothesis="Repeat the known policy."))
    output = tmp_path/"repeat"
    result = loop.run(output, None, parent, prior, [[95401]], cycles=1,
        mode="OFFLINE_FIXTURE", offline_responses=pairs)
    assert result["status"] == "halted" and "INVALID_DECISION" in result["reason"]
    assert (output/"cycle-001/strategy-settled.json").exists()
    assert result["pending"] is None and not (output/"cycle-001/session").exists()


def test_known_rejection_gets_one_new_bound_repair_with_parent_wre(tmp_path):
    parent, prior, policy = inputs(tmp_path)
    pairs = fixtures(policy)
    pairs[1]["strategy"] = json.dumps(dict(scout_action="move",hypothesis="An invalid repeated choice."))
    output = tmp_path/"first"
    failed = loop.run(output,None,parent,prior,[[95501],[95502]],cycles=2,
        mode="OFFLINE_FIXTURE",offline_responses=pairs)
    assert failed["status"] == "halted" and failed["next_cycle"] == 1 and failed["pending"] is None
    protected = {p:loop._sha(p) for p in output.rglob("*") if p.is_file()}
    successor = tmp_path/"repair"
    result = loop.continue_rejected(successor,None,output,[[95503]],mode="OFFLINE_FIXTURE",
        offline_responses=fixtures(policy)[1:])
    assert result["status"] == "complete" and len(result["results"]) == 1
    contract = read(successor/"contract.json")
    assert contract["parent_loop_binding"]["completed_parent_cycles"] == 1
    context = read(successor/"cycle-001/strategy-context.json")
    assert context["remaining_actions"] == ["baseline"]
    assert len(context["memory_event_ids"]) == 1
    assert context["previous_strategy_rejection"]["rejected_action"] == "move"
    assert {p:loop._sha(p) for p in protected} == protected
    assert loop.continue_rejected(successor,None,output,[[95503]],resume=True,
        mode="OFFLINE_FIXTURE",offline_responses=fixtures(policy)[1:]) == result
    with pytest.raises(ValueError, match="only_one_accounted"):
        loop._repair_parent(successor,None,"OFFLINE_FIXTURE")
