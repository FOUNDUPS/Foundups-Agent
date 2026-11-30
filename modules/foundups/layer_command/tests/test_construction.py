"""Isolated timed construction conservation, admission and replay invariants."""
import copy
from unittest.mock import patch
import pytest
from modules.foundups.layer_command.src import construction as c,region


IDLE={'A':None,'B':None}
def start(team='A',placement=None):return dict(action='start',socket=placement or f'{team}-annex-1')
def cancel(site='A-site-0'):return dict(action='cancel',site_id=site)
def advance(state,a=None,b=None):return c.step(state,{'A':a,'B':b})


def test_authored_sockets_are_in_own_home_polygons():
    for placement in c.SOCKETS.values():
        sector=next(s for s in region.SECTORS if s['id']==placement['region'])
        assert sector['home']==placement['team'] and region.contains(placement,sector)


def test_completion_is_exactly_six_processing_intervals_and_never_duplicated():
    state=c.reset();original=copy.deepcopy(state)
    for phase in range(1,9):
        before=copy.deepcopy(state);state=advance(state,start() if phase==1 else None)
        assert before!=state
        assert c.observe(state,'A')['ready_slots']==int(phase>=6)
        assert state['economy']['A']==dict(initial=60,earned=0,available=36,reserved=24 if phase<6 else 0,spent=0 if phase<6 else 24)
        assert len(state['sites'])==1
    assert original==c.reset()


@pytest.mark.parametrize('cancel_phase',[2,5,6])
def test_cancellation_before_processing_refunds_once_and_rebuild_uses_new_id(cancel_phase):
    state=advance(c.reset(),start())
    for _ in range(2,cancel_phase):state=advance(state)
    state=advance(state,cancel());assert state['economy']['A']['available']==60 and not state['sites']
    saved=copy.deepcopy(state)
    with pytest.raises(ValueError):advance(state,cancel())
    assert state==saved
    state=advance(state,start());assert state['sites'][0]['id']=='A-site-1'
    assert state['sites'][0]['ready_at']==cancel_phase+6


def test_ready_site_cannot_be_canceled_or_restarted_in_occupied_socket():
    state=advance(c.reset(),start())
    for _ in range(5):state=advance(state)
    for order in (cancel(),start()):
        with pytest.raises(ValueError):advance(state,order)
    state=advance(state,start(placement='A-annex-2'))
    assert state['economy']['A']['available']==12
    for _ in range(5):state=advance(state)
    assert c.observe(state,'A')['ready_slots']==2 and state['economy']['A']['spent']==48


@pytest.mark.parametrize('bad',[{'action':'start','socket':'A-annex-1'},{'action':'start','socket':'missing'},{'action':'start','socket':True},
    {'action':'start','socket':'B-annex-1','free':True},{'action':'cancel','site_id':'A-site-0'}, {'action':'finish'},{'action':False}])
def test_invalid_second_team_order_is_atomic_for_both_teams(bad):
    state=c.reset();saved=copy.deepcopy(state)
    # Legal first-team order cannot spend credits when the second team is invalid.
    with pytest.raises(ValueError):advance(state,start('A'),bad)
    assert state==saved


def test_observation_is_detached_and_excludes_other_team_finances_and_queue():
    state=advance(c.reset(),start(),start('B'));obs=c.observe(state,'A')
    assert {s['team'] for s in obs['sites']}=={'A'} and all(s['team']=='A' for s in obs['sockets'].values())
    obs['economy']['available']=999;obs['sites'].clear()
    assert state['economy']['A']['available']==36 and len(state['sites'])==2


@pytest.mark.parametrize('mutate',[lambda s:s['economy']['A'].update(available=61),
    lambda s:s['economy']['A'].update(available=True),lambda s:s['serial'].update(A=True),
    lambda s:s.update(tick=True),lambda s:s['economy']['A'].update(earned=1)])
def test_forged_numeric_state_is_rejected(mutate):
    state=c.reset();mutate(state)
    with pytest.raises(ValueError):c.validate(state)


def test_trace_is_source_bound_and_detects_admission_hash_or_final_tampering():
    record=c.trace([{'A':start(),'B':start('B')}]+[IDLE]*7)
    assert c.verify(record)
    for field in ('contract','hashes','final','orders'):
        bad=copy.deepcopy(record)
        if field=='contract':bad[field]['cost']=0
        elif field=='hashes':bad[field][-1]='f'*64
        elif field=='final':bad[field]['economy']['A']['spent']=0
        else:bad[field][0]['A']=None
        with pytest.raises(ValueError):c.verify(bad)
    bad=copy.deepcopy(record);bad['contract']['cost']=0
    with patch.object(c,'step',side_effect=AssertionError('must reject before replay')):
        with pytest.raises(ValueError):c.verify(bad)


def test_finite_horizon_and_strict_two_team_admission():
    record=c.trace([IDLE]*72);assert c.verify(record)
    with pytest.raises(ValueError):advance(record['final'])
    with pytest.raises(ValueError):c.trace([IDLE]*73)
    for orders in ({'A':None},{'A':None,'B':None,'C':None},[]):
        with pytest.raises(ValueError):c.step(c.reset(),orders)
