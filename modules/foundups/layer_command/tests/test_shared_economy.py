"""Single-account construction/unit reservations with immutable owner projections."""
import copy
from unittest.mock import patch
import pytest
from modules.foundups.layer_command.src import shared_economy as s


IDLE={'A':{'unit':None,'site':None},'B':{'unit':None,'site':None}}
def orders(unit=None,site=None):return {'A':dict(unit=unit,site=site),'B':dict(unit=None,site=None)}
def site_start(placement='A-annex-1'):return dict(action='start',socket=placement)
def upgrade():return dict(action='upgrade')
def initial_commit():return s.step(s.reset(),orders(upgrade(),site_start()))


def test_reset_has_one_endowment_and_no_stored_component_accounts():
    state=s.reset();assert state['economy']['A']==dict(initial=60,earned=0,available=60,reserved=0,spent=0)
    assert 'economy' not in state['regional'] and 'economy' not in state['construction']
    assert s.validate(state)


def test_simultaneous_unit_and_site_reservations_share_cash_and_disjoint_ids():
    state=initial_commit();view=s.observe(state,'A')
    assert view['economy']==dict(initial=60,earned=2,available=14,reserved=48,spent=0)
    assert view['unit_queue'][0]['id']=='A-job-0' and view['sites'][0]['id']=='A-site-0'
    assert sum(j['cost'] for j in view['unit_queue']+view['sites'])==48


def test_individually_affordable_starts_fail_aggregate_budget_without_mutation():
    state=initial_commit()
    for _ in range(5):state=s.step(state,IDLE)
    assert state['economy']['A']['available']==24 and not state['regional']['factories']['A']['queue']
    saved=copy.deepcopy(state)
    with pytest.raises(ValueError,match='pre-phase'):
        s.step(state,orders(dict(action='build',kind='scout'),site_start('A-annex-2')))
    assert state==saved


def test_new_unit_refund_cannot_fund_same_phase_site_start():
    state=initial_commit();saved=copy.deepcopy(state)
    with pytest.raises(ValueError,match='pre-phase'):
        s.step(state,orders(dict(action='cancel',job_id='A-job-0'),site_start('A-annex-2')))
    assert state==saved


def test_new_income_cannot_fund_same_phase_start():
    state=initial_commit()
    for _ in range(4):state=s.step(state,IDLE)
    assert state['economy']['A']['available']==22
    with pytest.raises(ValueError,match='pre-phase'):s.step(state,orders(site=site_start('A-annex-2')))


def test_both_cancellations_refund_once_then_next_phase_can_reinvest():
    state=initial_commit()
    state=s.step(state,orders(dict(action='cancel',job_id='A-job-0'),dict(action='cancel',site_id='A-site-0')))
    assert state['economy']['A']==dict(initial=60,earned=4,available=64,reserved=0,spent=0)
    with pytest.raises(ValueError):s.step(state,orders(site=dict(action='cancel',site_id='A-site-0')))
    state=s.step(state,orders(upgrade(),site_start()))
    assert s.observe(state,'A')['sites'][0]['id']=='A-site-1'
    assert s.observe(state,'A')['unit_queue'][0]['id']=='A-job-1'


def test_completion_handoff_is_once_only_and_cannot_grant_base_tier_or_extra_units():
    state=s.step(s.reset(),orders(dict(action='build',kind='scout'),site_start()))
    for phase in range(2,9):
        state=s.step(state,IDLE);view=s.observe(state,'A')
        assert view['ready_slots']==int(phase>=6) and view['base_level']==1
        assert len(view['ready_events'])==int(phase==6)
        if phase==6:
            assert view['ready_events']==[dict(team='A',site_id='A-site-0',slots=1,available_from=7)]
            assert view['economy']==dict(initial=60,earned=12,available=42,reserved=0,spent=30)
        assert sum(u['team']=='A' for u in state['regional']['units'])==len(s.region.INITIAL_ROSTER)+int(phase>=3)


@pytest.mark.parametrize('bad',[
    {'unit':{'action':'build','kind':'missing'},'site':None},
    {'unit':None,'site':{'action':'start','socket':'A-annex-1'}},
    {'unit':None}, {'unit':None,'site':None,'free':True}])
def test_invalid_second_team_preserves_both_accounts(bad):
    state=s.reset();saved=copy.deepcopy(state)
    with pytest.raises(ValueError):s.step(state,{'A':dict(unit=upgrade(),site=site_start()),'B':bad})
    assert state==saved


@pytest.mark.parametrize('mutate',[
    lambda x:x['economy']['A'].update(initial=120,available=120),
    lambda x:x['economy']['A'].update(available=True),
    lambda x:x['construction'].update(economy={}),
    lambda x:x['regional'].update(tick=True),
    lambda x:x.update(ready_events=[dict(team='A',site_id='fake',slots=1,available_from=1)])])
def test_forged_account_or_handoff_is_rejected(mutate):
    state=s.reset();mutate(state)
    with pytest.raises(ValueError):s.validate(state)


def test_namespace_overlap_and_observation_aliases_are_rejected():
    state=initial_commit();view=s.observe(state,'A');view['economy']['available']=999;view['sites'].clear()
    assert state['economy']['A']['available']==14 and len(state['construction']['sites'])==1
    assert view['team']=='A' and all(j['team']=='A' for j in view['ready_events'])
    bad=copy.deepcopy(state);bad['regional']['factories']['A']['queue'][0]['id']='A-site-0'
    with pytest.raises(ValueError,match='namespaces'):s.validate(bad)


def test_source_bound_trace_and_final_reservations_survive_horizon():
    record=s.trace('shared-trace',[IDLE]*70+[orders(site=site_start()),IDLE])
    assert s.verify(record) and record['final']['economy']['A']['reserved']==24
    with pytest.raises(ValueError):s.step(record['final'],IDLE)
    with pytest.raises(ValueError):s.trace('too-long',[IDLE]*73)
    for field in ('contract','orders','hashes','final'):
        bad=copy.deepcopy(record)
        if field=='contract':bad[field]['admission']='free'
        elif field=='orders':bad[field][-2]=IDLE
        elif field=='hashes':bad[field][-1]='f'*64
        else:bad[field]['economy']['A']['reserved']=0
        with pytest.raises(ValueError):s.verify(bad)
    bad=copy.deepcopy(record);bad['contract']['admission']='free'
    with patch.object(s,'step',side_effect=AssertionError('reject contract before replay')):
        with pytest.raises(ValueError):s.verify(bad)
