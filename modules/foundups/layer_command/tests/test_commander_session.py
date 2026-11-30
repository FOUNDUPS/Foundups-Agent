"""Data fixtures exercise the complete consumer; never construct a native owner."""
import copy
import hashlib
import json
from pathlib import Path

import pytest

from modules.foundups.layer_command.src import commander_session as session
from modules.foundups.layer_command.src import commander_task as task
from modules.foundups.layer_command.src import commander_lab, experiment as lab


def staged_plan(folder):
    """Synthetic local binding fixture, not admission or live execution authority."""
    folder.mkdir()
    snapshot=folder/"source-snapshot";snapshot.mkdir()
    source=Path(session.__file__).parent
    hashes={name:hashlib.sha256((source/name).read_bytes()).hexdigest() for name in session.PLAN_SOURCES}
    prompt='Public staged fixture: return a commander JSON policy and reflection.'
    plan=dict(version=session.model_comparison_plan.VERSION,status="PLAN_ONLY",admission="NOT_ADMITTED",
        funding="UNFUNDED",actual_authorized_calls=0,provider_calls=0,source_hashes=hashes,
        shared_prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest())
    for name in hashes:(snapshot/name).write_bytes((source/name).read_bytes())
    commander_lab._write(folder/"plan.json",plan);commander_lab._write(snapshot/"plan.json",plan)
    commander_lab._write(folder/"receipt.json",dict(plan_digest=lab.digest(plan),synthetic_test=True))
    (folder/"prompt.txt").write_bytes(prompt.encode())
    commander_lab._write(folder/"public-context.json",dict(synthetic_test=True))
    commander_lab._write(folder/"private-retired-seeds.json",dict(seed_role="RETIRED_NEVER_REUSE",seeds=[90001]))
    names=("plan.json","receipt.json","prompt.txt","public-context.json","private-retired-seeds.json")
    commander_lab._write(folder/"independent-audit.json",dict(accepted=True,plan_digest=lab.digest(plan),
        synthetic_test=True,artifact_bindings={name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in names}))
    return folder


def runtime():
    fixtures=task.offline_fixtures()
    return session.CannedRuntime([fixtures['unchanged'],fixtures['novel']])


def test_complete_two_proposal_data_session_evaluates_fixed_legacy_control(tmp_path):
    plan=staged_plan(tmp_path/'plan');path=tmp_path/'session'
    result=session.run(path,runtime(),plan,[93001,93002])
    assert result['status']=='complete'
    assert result['calls_used']==result['parsed_proposals']==result['fixture_responses']==2
    assert result['model_calls']==result['provider_generations_observed']==0
    assert result['pending_call'] is None and result['usd_used']=='0'
    assert result['evaluation']['matches_completed']==48
    contract=json.loads((path/'evaluation'/'contract.json').read_text())
    assert contract['profiles'][0]==dict(id='legacy-initial',controller='legacy',policy=lab.INITIAL)
    assert [row['id'] for row in contract['profiles'][1:]]==['agent-a','agent-b']
    assert result['policy_selected'] is False and result['production_promotion'] is False
    assert len(list((path/'source-snapshot').glob('*.py')))==9
    assert result['wre_observation']['research_events']==1
    assert not (path/'native-budget.json').exists()
    assert json.loads((path/'session-origin.json').read_text())['mode']=='OFFLINE_FIXTURE'
    with pytest.raises(FileExistsError):session.run(path,runtime(),plan,[93001,93002])


def test_invalid_parse_preserves_pending_before_ask_and_evidence_before_stop(tmp_path,monkeypatch):
    plan=staged_plan(tmp_path/'plan');path=tmp_path/'session';owner=runtime();original=owner.ask
    def ask(prompt,role):
        before=json.loads((path/'report.json').read_text())
        assert before['calls_used']==1 and before['pending_call']['id']=='agent-a'
        response=original(prompt,role);response['content']='{invalid JSON'
        return response
    monkeypatch.setattr(owner,'ask',ask)
    result=session.run(path,owner,plan,[93001])
    assert result['status']=='halted' and result['reason']=='invalid_commander_proposal'
    assert result['calls_used']==1 and result['parsed_proposals']==0 and result['fixture_responses']==1
    assert len(result['provider_evidence'])==1 and result['pending_call'] is None
    assert (path/'proposals'/'agent-a.txt').read_text()=='{invalid JSON'
    assert not (path/'evaluation').exists()


def test_unknown_call_failure_retains_pending_and_never_retries(tmp_path,monkeypatch):
    plan=staged_plan(tmp_path/'plan');path=tmp_path/'session';owner=runtime();seen=[]
    def ask(*args):
        seen.append(args);raise TimeoutError('untrusted error text is not a receipt')
    monkeypatch.setattr(owner,'ask',ask)
    result=session.run(path,owner,plan,[93001])
    assert result['status']=='halted' and result['reason']=='session_effects_unknown'
    assert len(seen)==result['calls_used']==1 and result['pending_call'] is not None
    assert result['parsed_proposals']==0


def test_evidence_flags_and_content_free_boundaries_stop_before_second_ask(tmp_path,monkeypatch):
    for index,mutate in enumerate((lambda e:e.update(provider_accounting_complete=False),
            lambda e:e.update(prompt='must never be written'),lambda e:e.update(cost_usd='0.01'))):
        plan=staged_plan(tmp_path/f'plan{index}');path=tmp_path/f'run{index}';owner=runtime();original=owner.ask
        def ask(prompt,role):
            response=original(prompt,role);mutate(response['evidence']);return response
        monkeypatch.setattr(owner,'ask',ask)
        result=session.run(path,owner,plan,[93001])
        assert result['status']=='halted' and result['calls_used']==1
        assert result['pending_call'] is not None and not (path/'evaluation').exists()
        assert 'must never be written' not in (path/'report.json').read_text()


def test_plan_source_prompt_and_retirement_rejected_before_output(tmp_path):
    for index,mutate in enumerate((lambda p:(p/'prompt.txt').write_text('tampered'),
            lambda p:(p/'source-snapshot'/'arena.py').write_text('tampered'))):
        plan=staged_plan(tmp_path/f'plan{index}');mutate(plan);path=tmp_path/f'run{index}'
        with pytest.raises(ValueError):session.run(path,runtime(),plan,[93001])
        assert not path.exists()
    plan=staged_plan(tmp_path/'retired')
    with pytest.raises(ValueError):session.run(tmp_path/'no-retired',runtime(),plan,[90001])
    with pytest.raises(ValueError):session.run(tmp_path/'no-auto',runtime(),plan,None)


def test_modes_closed_quote_and_insufficient_call_capacity_never_enter(tmp_path):
    plan=staged_plan(tmp_path/'plan')
    with pytest.raises(ValueError):session.run(tmp_path/'no-live',runtime(),plan,[93001],mode='LIVE_NATIVE')
    class ClosedOwner:
        def quote(self,*args):return dict(ok=False)
        def ask(self,*args):raise AssertionError('closed owner must not run')
    with pytest.raises(ValueError,match='runtime_quote_unavailable'):
        session._quote(ClosedOwner(),'prompt',2,'LIVE_NATIVE')
    one=session.CannedRuntime([task.offline_fixtures()['unchanged']])
    with pytest.raises(ValueError,match='runtime_capacity_insufficient'):
        session.run(tmp_path/'no-capacity',one,plan,[93001])
    assert not (tmp_path/'no-capacity').exists()


def test_live_accounting_requires_every_flag_and_matching_budget_identity():
    owner=type('Owner',(),{'model':'qwen/qwen3-coder'})()
    quote=dict(reservation_usd='0.03',max_input_tokens=49152,max_output_tokens=5400,budget_contract_digest='bound-budget')
    evidence=dict(accounting_complete=True,cost_accounting_complete=True,provider_accounting_complete=True,
        usage_verified=True,native_runtime_executed=True,made_network_call=True,provider_runtime='native_hermes_supervised',
        model=owner.model,budget_contract_digest='bound-budget',cost_usd='0.0253032',
        usage=dict(prompt_tokens=100,completion_tokens=10,total_tokens=110))
    assert session._account(evidence,quote,'LIVE_NATIVE',owner)[1]==110
    for key in ('accounting_complete','cost_accounting_complete','provider_accounting_complete','usage_verified','budget_contract_digest'):
        row=copy.deepcopy(evidence);row.pop(key)
        with pytest.raises(ValueError):session._account(row,quote,'LIVE_NATIVE',owner)


def test_source_drift_after_first_data_response_stops_without_retry(tmp_path,monkeypatch):
    plan=staged_plan(tmp_path/'plan');owner=runtime();original=owner.ask;source=session._sources;changed=False
    def sources():
        values=source()
        if changed:values['commander_session.py']='0'*64
        return values
    def ask(*args):
        nonlocal changed
        response=original(*args);changed=True;return response
    monkeypatch.setattr(session,'_sources',sources);monkeypatch.setattr(owner,'ask',ask)
    result=session.run(tmp_path/'run',owner,plan,[93001])
    assert result['status']=='halted' and result['calls_used']==1
    assert result['parsed_proposals']==1 and not (tmp_path/'run'/'evaluation').exists()


def test_accounted_failed_native_packet_settles_then_stops_without_retry(tmp_path,monkeypatch):
    # Pure receipt conversion only: no native constructor, ledger or transport.
    owner=object.__new__(session.NativeRuntime);owner._model='qwen/qwen3-coder'
    packet=dict(ok=False,configuration_verified=True,model=owner.model,content='',requests=[dict(
        index=1,status='complete',generation_id='gen-mock-known-failure',served_model=owner.model,
        provider='Venice',usage=dict(prompt_tokens=100,completion_tokens=10,total_tokens=110),cost_usd='0.00005')])
    content,evidence=owner._validate_packet(packet)
    evidence.update(provider_runtime='native_hermes_supervised',model=owner.model,budget_contract_digest='bound-budget')
    assert evidence['made_network_call'] is False
    assert all(evidence[key] is True for key in ('accounting_complete','cost_accounting_complete',
        'provider_accounting_complete','usage_verified'))
    quote=dict(ok=True,reservation_usd='0.02530320',max_input_tokens=49152,max_output_tokens=5400,
        remaining_calls=2,remaining_usd='1',timeout_seconds=1,budget_contract_digest='bound-budget')
    with pytest.raises(ValueError,match='native_execution_evidence_mismatch'):
        session._account(evidence,quote,'LIVE_NATIVE',owner,response_ok=True)
    plan=staged_plan(tmp_path/'plan');path=tmp_path/'session';calls=[]
    def ask(*args):
        calls.append(args)
        return dict(ok=False,content=content,evidence=evidence)
    monkeypatch.setattr(owner,'quote',lambda *args:copy.deepcopy(quote))
    monkeypatch.setattr(owner,'ask',ask)
    result=session.run(path,owner,plan,[93001],mode='LIVE_NATIVE')
    assert result['status']=='halted' and result['reason']=='runtime_call_failed'
    assert len(calls)==result['calls_used']==result['provider_generations_observed']==1
    assert result['model_calls']==result['parsed_proposals']==0
    assert result['usd_used']=='0.02530320' and result['tokens_used']==110
    assert result['pending_call'] is None and not (path/'evaluation').exists()
    recorded=json.loads((path/'report.json').read_text())
    assert recorded['provider_evidence'][0]['generation_ids']==['gen-mock-known-failure']
