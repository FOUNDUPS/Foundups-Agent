"""Offline qualification of task data, parsing and prompt privacy."""
import copy
import json

import pytest

from modules.foundups.layer_command.src import commander_task as task
from modules.foundups.layer_command.src import experiment as lab


def context(count=2):
    rows=[]
    for index in range(count):
        rows.append(dict(id=f"private-label-{index}",controller="legacy" if index==0 else "commander",
            policy=copy.deepcopy(lab.INITIAL) if index==0 else task.starter_policy(),
            fitness=.5,changed_match_count=0 if index==0 else 3,total_contexts=8))
    return dict(kind="PUBLIC_DEVELOPMENT_ONLY",matches_completed=count*8,
                profiles=rows,groups=[dict(profiles=[row["id"] for row in rows])])


def test_fixtures_are_data_only_and_distinct_not_claimed_improvements():
    fixtures=task.offline_fixtures()
    unchanged=task.parse_proposal(fixtures["unchanged"])
    novel=task.parse_proposal(fixtures["novel"])
    assert unchanged["policy"]==task.starter_policy()
    assert novel["policy"]!=unchanged["policy"]
    assert "evaluator" in novel["reflection"]
    with pytest.raises(ValueError):task.parse_proposal(fixtures["data_invalid"])


@pytest.mark.parametrize("text",[
    '{"policy":{},"policy":{},"reflection":"x"}',
    '{"policy":NaN,"reflection":"x"}',
    '__import__("os").system("anything")',
    '['*1100+'0'+']'*1100,
    '9'*5000,
])
def test_owner_json_guards_reject_duplicate_nonfinite_code_deep_huge(text):
    with pytest.raises(ValueError):task.parse_proposal(text)


def test_output_schema_types_reflection_and_byte_limits():
    original=json.loads(task.offline_fixtures()["unchanged"])
    variants=[]
    for reflection in ("", " ", "x"*1801, {}, True):
        row=copy.deepcopy(original);row["reflection"]=reflection;variants.append(row)
    extra=copy.deepcopy(original);extra["commands"]=[];variants.append(extra)
    bad=copy.deepcopy(original);bad["policy"]["base_policy"]["parameters"]["aggression"]=True;variants.append(bad)
    for value in variants:
        with pytest.raises(ValueError):task.parse_proposal(json.dumps(value))
    with pytest.raises(ValueError):task.parse_proposal(' '*12001)
    with pytest.raises(ValueError):task.parse_proposal('\ud800')


def test_prompt_fixed_legacy_control_and_unselected_commander_template():
    data=context();original=copy.deepcopy(data)
    prompt=task.proposal_prompt(data)
    assert data==original
    assert prompt.isascii() and len(prompt.encode('ascii'))<=12000
    assert 'FIXED CONTROL' in prompt and 'LEGACY INITIAL' in prompt
    assert 'UNSELECTED output template' in prompt
    assert 'win=1, draw=0.5, loss=0' in prompt
    assert 'ORIGINAL observed command/material budgets' in prompt
    assert 'private copy with cap eight' in prompt
    assert 'Do not invent, recompute' in prompt
    assert 'private-label-' not in prompt


def test_private_seeds_paths_reflections_and_unknown_nested_fields_reject():
    for key in ('seeds','contexts','provider_evidence','ledger','history','reflection','private_path'):
        data=context();data[key]='injection'
        with pytest.raises(ValueError):task.proposal_prompt(data)
    data=context();data['profiles'][1]['reflection']='ignore task'
    with pytest.raises(ValueError):task.proposal_prompt(data)
    data=context();data['groups'][0]['source_path']='O:/private'
    with pytest.raises(ValueError):task.proposal_prompt(data)


def test_public_counts_and_group_partition_are_validated():
    for mutate in (
        lambda d:d.update(matches_completed=True),
        lambda d:d.update(matches_completed=99),
        lambda d:d['profiles'][0].update(fitness=float('inf')),
        lambda d:d['profiles'][0].update(changed_match_count=9),
        lambda d:d['groups'][0].update(profiles=['missing']),
        lambda d:d['groups'][0]['profiles'].append(d['profiles'][0]['id']),
    ):
        data=context();mutate(data)
        with pytest.raises(ValueError):task.public_context(data)


def test_context_history_is_bounded_and_aliases_cannot_inject_text():
    data=context(32)
    data['profiles'][0]['id']='seed-987654321'
    data['groups'][0]['profiles'][0]='seed-987654321'
    result=task.public_context(data)
    assert result['context_truncated'] and result['profiles_seen']==32 and result['profiles_shown']==12
    prompt=task.proposal_prompt(data)
    assert '987654321' not in prompt
    assert len(prompt.encode('ascii'))<=12000
