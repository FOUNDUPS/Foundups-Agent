"""Independent invariants for the regional prototype, never physical calibration."""
import copy
import pytest
from modules.foundups.layer_command.src import region as r


def bundle(state,team,production=None,moves=None):
    obs=r.observe(state,team)
    return dict(version=r.VERSION,team=team,tick=state['tick'],observation_version=obs['observation_version'],moves=moves or [],production=production)


def advance(state,production=None):
    return r.step(state,{t:bundle(state,t,(production or {}).get(t)) for t in r.TEAMS})


def test_multiple_polygon_regions_partition_public_map_without_movement_grid():
    state=r.reset('map')
    assert len(state['sectors'])==11 and sum(s['home'] is None for s in state['sectors'])==9
    for x in range(101):
        for y in range(101):
            assert r.sector_of(dict(x=x/100,y=y/100),state) in {s['id'] for s in state['sectors']}
    assert r.reset('map')==state and r.reset('other')['units']!=state['units']


@pytest.mark.parametrize('kind',list(r.CATALOG))
def test_only_squads_occupy_districts_after_three_phases(kind):
    state=r.reset('occupation');state['units']=[state['units'][0]]
    state['units'][0].update(kind=kind,x=.5,y=.15)
    for phase in range(1,4):
        state=advance(state);north=next(s for s in state['sectors'] if s['id']=='north')
        assert north['owner']==('A' if kind=='squad' and phase==3 else None)


def test_contest_resets_occupation_and_armor_does_not_contest():
    state=r.reset('contest');a,b=state['units'][0],state['units'][len(r.INITIAL_ROSTER)]
    state['units']=[a,b];a.update(x=.5,y=.15);b.update(x=.5,y=.15)
    for _ in range(4):state=advance(state)
    n=next(s for s in state['sectors'] if s['id']=='north')
    assert n['owner'] is None and n['contested'] and n['progress']==0
    state['units'][1]['kind']='armor'
    for _ in range(3):state=advance(state)
    assert next(s for s in state['sectors'] if s['id']=='north')['owner']=='A'


def test_reservation_exact_deadline_and_no_duplicate_completion():
    s=r.reset('production');original=copy.deepcopy(s)
    s=advance(s,{'A':dict(action='build',kind='scout')});assert original==r.reset('production')
    assert s['economy']['A']==dict(initial=60,earned=2,available=56,reserved=6,spent=0)
    assert len(s['units'])==2*len(r.INITIAL_ROSTER) and s['factories']['A']['queue'][0]['ready_at']==3
    s=advance(s);assert len(s['units'])==2*len(r.INITIAL_ROSTER)
    s=advance(s);assert len(s['units'])==2*len(r.INITIAL_ROSTER)+1 and s['economy']['A']['reserved']==0 and s['economy']['A']['spent']==6
    for _ in range(3):s=advance(s)
    assert len(s['units'])==2*len(r.INITIAL_ROSTER)+1


def test_cancel_refunds_only_reserved_inputs_and_rejects_repeated_cancel():
    s=advance(r.reset('cancel'),{'A':dict(action='build',kind='scout')})
    jid=s['factories']['A']['queue'][0]['id'];s=advance(s,{'A':dict(action='cancel',job_id=jid)})
    assert s['economy']['A']==dict(initial=60,earned=4,available=64,reserved=0,spent=0)
    before=copy.deepcopy(s)
    with pytest.raises(ValueError):advance(s,{'A':dict(action='cancel',job_id=jid)})
    assert s==before


def test_upgrade_waits_for_six_phases_before_tier_and_capacity():
    s=r.reset('upgrade')
    with pytest.raises(ValueError):advance(s,{'A':dict(action='build',kind='armor')})
    s=advance(s,{'A':dict(action='upgrade')})
    with pytest.raises(ValueError):advance(s,{'A':dict(action='build',kind='squad')})
    for _ in range(4):s=advance(s)
    assert s['factories']['A']['level']==1
    s=advance(s);assert s['factories']['A']['level']==2 and s['economy']['A']['spent']==24
    s=advance(s,{'A':dict(action='build',kind='armor')})
    s=advance(s,{'A':dict(action='build',kind='scout')})
    assert len(s['factories']['A']['queue'])==2


def test_unknown_stale_nonfinite_and_unaffordable_bundles_are_atomic():
    s=r.reset('admission')
    for mutate in (lambda b:b.update(tick=True),lambda b:b.update(observation_version='stale'),lambda b:b.update(extra=1),lambda b:b.update(production=dict(action='build',kind='unknown')),
                   lambda b:b.update(moves=[dict(unit_id='A0',x=float('nan'),y=.5,mission='north')])):
        a=bundle(s,'A');mutate(a);before=copy.deepcopy(s)
        with pytest.raises(ValueError):r.step(s,{'A':a,'B':bundle(s,'B')})
        assert s==before
    s['economy']['A']['available']=0;s['economy']['A']['spent']=60
    with pytest.raises(ValueError):advance(s,{'A':dict(action='build',kind='squad')})


def test_rare_unit_counts_both_queue_and_living_roster():
    s=r.reset('rare');s['factories']['A']['level']=2
    s=advance(s,{'A':dict(action='build',kind='protected_scout')})
    with pytest.raises(ValueError):advance(s,{'A':dict(action='build',kind='protected_scout')})
    for _ in range(7):s=advance(s)
    with pytest.raises(ValueError):advance(s,{'A':dict(action='build',kind='protected_scout')})


def test_observation_hides_seed_other_factory_and_unseen_contacts():
    s=r.reset('privacy');obs=r.observe(s,'A')
    assert 'seed' not in obs and 'factories' not in obs and 'economy' in obs and not obs['contacts']
    changed=copy.deepcopy(s);changed['economy']['B']['available']=999
    changed['units'][-1]['x']=.99
    assert r.observe(changed,'A')==obs
    obs['factory']['queue'].append('detached');assert not s['factories']['A']['queue']


def test_drone_coverage_and_screen_are_bounded_game_traits():
    s=r.reset('coverage');s['units']=[]
    for team,kind in [('A','drone_team'),('B','drone_team'),('A','scout'),('B','screen')]:
        r._spawn(s,team,kind);s['units'][-1].update(x=.5,y=.15)
    r._assign_crews(s)
    sector=next(x for x in s['sectors'] if x['id']=='north')
    assert r._coverage(s,sector)['A']==0
    s['units'][2]['kind']='protected_scout';assert r._coverage(s,sector)['A']==1
    assert next(x for x in advance(s)['sectors'] if x['id']=='north')['owner'] is None


def test_controller_keeps_support_back_and_uses_valid_complete_plans():
    s=r.reset('roles');b=r.controller(r.observe(s,'A'),r.DEFAULT)
    for move in b['moves']:
        if next(u for u in s['units'] if u['id']==move['unit_id'])['kind'] in ('armor','battery'): assert move['x']<.2
    for change in (dict(reserve=True),dict(sector_order=['north']*3),dict(build_order=['squad']),dict(upgrade_tick=0)):
        with pytest.raises(ValueError):r.validate_policy({**r.DEFAULT,**change})


def test_full_match_conserves_economy_and_replay_rejects_tampering():
    source,view=r.play('replay')
    assert r.verify(source) and len(view['frames'])==73 and 'seed' not in view['frames'][0]
    for frame in view['frames']:
        for team in r.TEAMS:
            e=frame['economy'][team];f=frame['factories'][team]
            assert e['initial']+e['earned']==e['available']+e['reserved']+e['spent']
            assert e['reserved']==sum(q['cost'] for q in f['queue']) and len(f['queue'])<=f['level']
            assert len([u for u in frame['units'] if u['team']==team and u['hp']>0])+sum(q['kind']!='upgrade' for q in f['queue'])<=r.SUPPLY
    source['hashes'][-1]='0'*64
    with pytest.raises(ValueError):r.verify(source)


def test_losing_crew_disables_its_drones_without_destroying_hardware_or_minting_replacements():
    s=r.reset('crew-loss');drone=next(u for u in s['units'] if u['team']=='A' and u['kind']=='scout')
    crew=next(u for u in s['units'] if u['id']==drone['operator_id']);crew['hp']=0
    assert drone['hp']>0 and not r.active(s,drone) and r.capabilities(s,'A')['standby']==1
    b=bundle(s,'A',moves=[dict(unit_id=drone['id'],x=drone['x']+.01,y=drone['y'],mission='north')])
    before=copy.deepcopy(s)
    with pytest.raises(ValueError,match='operator'):r.step(s,{'A':b,'B':bundle(s,'B')})
    assert s==before
    for phase in range(1,5):
        s=advance(s,{'A':dict(action='build',kind='drone_team')} if phase==1 else {})
        assert r.capabilities(s,'A')['active']['scout']==int(phase==4)
    assert next(u for u in s['units'] if u['id']==crew['id'])['hp']==0
    assert s['economy']['A']==dict(initial=60,earned=8,available=58,reserved=0,spent=10)


def test_owned_links_are_bounded_stable_and_transfer_only_to_living_friendly_crews():
    s=r.reset('links');original=next(u for u in s['units'] if u['team']=='A' and u['kind']=='scout')
    for _ in range(3):r._spawn(s,'A','scout')
    r._assign_crews(s);c=r.capabilities(s,'A')
    assert c['active']['scout']==2 and c['standby']==2
    valid=original['operator_id'];r._assign_crews(s);assert original['operator_id']==valid
    original['operator_id']=next(u['id'] for u in s['units'] if u['team']=='B' and u['kind']=='drone_team')
    assert not r.active(s,original)
    r._assign_crews(s);assert r.active(s,original) and original['operator_id']==valid
    r._spawn(s,'A','drone_team');r._assign_crews(s)
    assert r.capabilities(s,'A')['active']['scout']==4


def test_detection_boundary_is_sensor_local_and_not_district_ownership_or_coverage():
    s=r.reset('sensor');sensor=next(u for u in s['units'] if u['team']=='A' and u['kind']=='scout')
    crew=next(u for u in s['units'] if u['id']==sensor['operator_id'])
    enemy=next(u for u in s['units'] if u['team']=='B' and u['kind']=='scout')
    s['units']=[sensor,crew,enemy];sensor.update(x=.4,y=.16);crew.update(x=.1,y=.8)
    enemy.update(x=.53,y=.16);assert r.detected(s,'A',enemy)
    obs=r.observe(s,'A');contact=obs['contacts'][0]
    assert set(contact)=={'id','team','kind','x','y','hp','max_hp'}
    enemy['x']=.530001;assert not r.detected(s,'A',enemy)
    district=next(x for x in s['sectors'] if x['id']=='north');district.update(owner='A',coverage={'A':2,'B':0})
    assert r.observe(s,'A')['contacts']==[]
    before=r.observe(s,'A');changed=copy.deepcopy(s)
    hidden=changed['units'][-1];hidden.update(x=.60,operator_id='SECRET',mission='east-north')
    changed['economy']['B']['available']=999;changed['factories']['B']['queue']=['hidden']
    assert r.observe(changed,'A')==before
    crew['hp']=0;enemy['x']=.4
    assert not r.detected(s,'A',enemy) and r._coverage(s,district)['A']==0


def test_counter_effects_require_detection_and_resolve_mutual_losses_simultaneously():
    s=r.reset('counter');s['units']=[]
    for team in r.TEAMS:
        r._spawn(s,team,'drone_team');r._spawn(s,team,'screen')
        s['units'][-1].update(x=.5,y=.16,hp=1)
    r._assign_crews(s);s['tick']=2
    result=advance(s)
    assert all(u['hp']==0 for u in result['units'] if u['kind']=='screen')
    assert all(r.capabilities(result,t)['active']['screen']==0 for t in r.TEAMS)
    assert all(not any(sec['coverage'][t] for sec in result['sectors']) for t in r.TEAMS)
    far=copy.deepcopy(s);next(u for u in far['units'] if u['team']=='B' and u['kind']=='screen')['x']=.82
    assert all(u['hp']==1 for u in advance(far)['units'] if u['kind']=='screen')


def test_exposed_operator_crew_can_be_lost_but_never_occupies_or_recovers_from_zero():
    s=r.reset('crew-exposed');crew=next(u for u in s['units'] if u['team']=='A' and u['kind']=='drone_team')
    enemy=next(u for u in s['units'] if u['team']=='B' and u['kind']=='squad')
    drone=next(u for u in s['units'] if u['team']=='A' and u['kind']=='scout')
    s['units']=[crew,enemy,drone];crew.update(x=.5,y=.16,hp=1);enemy.update(x=.5,y=.16);s['tick']=2
    s=advance(s);assert next(u for u in s['units'] if u['id']==crew['id'])['hp']==0
    assert r.capabilities(s,'A')['active']['scout']==0
    assert next(x for x in s['sectors'] if x['id']=='north')['owner'] is None


def test_explicit_faction_projection_excludes_hidden_truth_and_preserves_current_contacts():
    record,_=r.play('public-own-view');a=r.project(record,'A');b=r.project(record,'B');ref=r.project(record,'regional_spectator')
    state=r.reset(record['seed'])
    for index in range(73):
        for team,view in [('A',a),('B',b)]:
            f=view['frames'][index];obs=r.observe(state,team)
            assert f['units']==obs['own_units']+obs['contacts']
            assert set(f['economy'])==set(f['factories'])==set(f['capabilities'])=={team}
            assert all(set(s['coverage'])=={team} for s in f['sectors'])
            assert all(e.startswith(team+' ') for e in f['events']) and 'seed' not in f
        assert len(ref['frames'][index]['units'])==len(state['units'])
        if index<72:state=r.step(state,record['orders'][index])
    with pytest.raises(ValueError):r.project(record,None)
