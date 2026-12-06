"""Fixed-development evaluator oracle; no generation or retention authority."""
import copy
import json
from unittest.mock import patch
import pytest
from modules.foundups.layer_command.src import regional_evaluation as e,region


def test_contract_is_detached_bounded_and_development_only():
    for value in (None,True,'','../escape','A'*65):
        with pytest.raises(ValueError):e.contract(value)
    c=e.contract('fixture');e.assert_contract(c)
    assert c['max_games']==16 and c['games_per_policy']==8 and c['policy_retention'] is False
    assert c['validation_test_status']=='NOT_ADMITTED' and len(set(c['seeds']))==2
    c['references'][0]['policy']['reserve']=30
    assert e.references()[0]['policy']==region.DEFAULT
    with pytest.raises(ValueError):e.assert_contract(c)


@pytest.mark.parametrize('change',[
    lambda c:c.update(extra='authority'),lambda c:c.update(policy_retention=True),
    lambda c:c['seeds'].append('sealed:test'),lambda c:c['source_hashes'].update({'region.py':'0'*64}),
    lambda c:c.update(fitness='maximize construction'),lambda c:c.update(validation_test_status='ADMITTED'),
    lambda c:c.update(policy_retention=0),lambda c:c.update(max_games=16.0)])
def test_tampered_contract_refuses_before_games_or_output(tmp_path,change):
    c=e.contract('refusal');change(c);out=tmp_path/'out'
    with patch.object(e,'_evaluate') as evaluator:
        with pytest.raises(ValueError):e.compare(out,region.DEFAULT,c)
        evaluator.assert_not_called()
    assert not out.exists()


def test_metrics_have_hand_derived_territory_capacity_and_survival():
    f=region.reset('metric');f.pop('seed');frames=[copy.deepcopy(f) for _ in range(73)]
    for frame in frames:
        next(s for s in frame['sectors'] if s['id']=='north').update(owner='A',contested=False)
        next(s for s in frame['sectors'] if s['id']=='center').update(owner='A',contested=True)
        frame['factories']['A'].update(level=2,queue=[{}])
    frames[-1].update(winner='A',ended=True,scores={'A':7,'B':2})
    orders=[{t:dict(production=None) for t in region.TEAMS} for _ in range(72)]
    measured=e.metrics(frames,'A',orders)
    assert measured['fitness']==1 and measured['influence_margin']==5
    assert measured['held_district_phases']==72
    assert measured['occupied_slot_phases']==72 and measured['available_slot_phases']==144
    assert measured['produced_units']==0 and measured['surviving_units']==len(region.INITIAL_ROSTER)


def test_real_identical_policy_ties_without_retention_and_cannot_overwrite(tmp_path):
    c=e.contract('identity');out=tmp_path/'identity'
    report=e.compare(out,region.DEFAULT,c)
    assert report['matches']==16 and report['gain']==0 and report['policy_retained'] is False
    assert report['control']['rows']==report['candidate']['rows']
    assert not report['validation_test_executed'] and report['model_calls']==0
    assert json.loads((out/'receipt.json').read_text())['status']=='complete'
    with patch.object(e,'_evaluate') as evaluator:
        with pytest.raises(FileExistsError):e.compare(out,region.DEFAULT,c)
        evaluator.assert_not_called()


def test_invalid_candidate_and_repository_output_refuse_before_games(tmp_path):
    c=e.contract('scope')
    with patch.object(e,'_evaluate') as evaluator:
        for path,policy in [(tmp_path/'invalid',{**region.DEFAULT,'reserve':float('nan')}),(e.REPO/'forbidden',region.DEFAULT)]:
            with pytest.raises(ValueError):e.compare(path,policy,c)
        evaluator.assert_not_called()


def production_trace(kind,cancel_tick=None):
    state=region.reset('interval-oracle');frames=[copy.deepcopy(state)];orders=[]
    for tick in range(region.HORIZON):
        bundles={}
        for team in region.TEAMS:
            production=None
            if team=='A' and tick==0:production=dict(action='upgrade') if kind=='upgrade' else dict(action='build',kind=kind)
            if team=='A' and tick==cancel_tick:production=dict(action='cancel',job_id='A-job-0')
            bundles[team]=dict(version=region.VERSION,team=team,tick=tick,
                observation_version=region.observe(state,team)['observation_version'],moves=[],production=production)
        state=region.step(state,bundles);orders.append(bundles);frames.append(copy.deepcopy(state))
    return frames,orders


@pytest.mark.parametrize('kind,cancel_tick,occupied,capacity',[
    ('scout',None,3,72),('upgrade',None,6,138),('scout',1,1,72),('scout',2,2,72)])
def test_production_metrics_count_processing_intervals(kind,cancel_tick,occupied,capacity):
    frames,orders=production_trace(kind,cancel_tick)
    measured=e.metrics(frames,'A',orders)
    assert measured['occupied_slot_phases']==occupied
    assert measured['available_slot_phases']==capacity
