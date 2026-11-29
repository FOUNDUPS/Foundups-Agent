"""Fictional regional economy prototype, separate from the frozen RSI arena.

Phases, credits, cohesion and pressure are game quantities, without physical units.
Reuses arena's validation, distance and canonical digest helpers. No model I/O.
"""
from __future__ import annotations

import copy
import math
from . import arena

VERSION = 'layer-command-region-2'
TEAMS = arena.TEAMS
LANES = ('north', 'center', 'south')
FRONT = tuple(prefix+lane for prefix in ('west-','','east-') for lane in LANES)
AIR = ('scout','screen','protected_scout')
CREW_SLOTS = 2  # Synthetic game capacity, not an operator workload estimate.
INITIAL_ROSTER = ('squad','squad','squad','scout','armor','battery','drone_team')
HORIZON = 72
SUPPLY = 18
CATALOG = {
    'squad': dict(cost=10, phases=4, tier=1, hp=8, speed=.045, vision=.08, air_vision=.035),
    'scout': dict(cost=6, phases=3, tier=1, hp=3, speed=.10, vision=.13, air_vision=.13),
    'screen': dict(cost=8, phases=4, tier=1, hp=4, speed=.09, vision=.09, air_vision=.16),
    'armor': dict(cost=24, phases=9, tier=2, hp=12, speed=.035, vision=.07, air_vision=.04),
    'battery': dict(cost=18, phases=7, tier=2, hp=6, speed=.025, vision=.05, air_vision=.02),
    'protected_scout': dict(cost=22, phases=8, tier=2, hp=3, speed=.08, vision=.13, air_vision=.13),
    'drone_team': dict(cost=10, phases=4, tier=1, hp=8, speed=.035, vision=.05, air_vision=.04),
}


def _districts():
    """Authored connected polygons; continuous coordinates, no movement grid."""
    ys=(0,.32,.68,1);xs=(0,.12,.37,.63,.88,1)
    def vertex(c,r):
        return [xs[c]+((0,.012,-.01,0)[r] if c not in (0,5) else 0),ys[r]]
    result=[]
    for c,team in ((0,'A'),(4,'B')):
        result.append(dict(id='west' if team=='A' else 'east',name=('Blue' if team=='A' else 'Orange')+' works',center=[.06 if team=='A' else .94,.5],home=team,lane=None,
            polygon=[vertex(c,r) for r in range(4)]+[vertex(c+1,r) for r in reversed(range(4))]))
    for c,prefix in ((2,''),(1,'west-'),(3,'east-')):
        for row,lane in enumerate(LANES):
            result.append(dict(id=prefix+lane,name=(prefix+lane).replace('-',' ').title(),lane=lane,home=None,
                center=[(xs[c]+xs[c+1])/2,(ys[row]+ys[row+1])/2],
                polygon=[vertex(c,row),vertex(c+1,row),vertex(c+1,row+1),vertex(c,row+1)]))
    return result


SECTORS = _districts()
DEFAULT = dict(build_order=['scout','screen','squad','drone_team','battery','protected_scout'], upgrade_tick=6, reserve=8, sector_order=list(LANES))
require = arena._require
digest = arena._digest


def validate_policy(value):
    require(type(value) is dict and set(value)==set(DEFAULT), 'Invalid regional policy')
    require(type(value['build_order']) is list and 4<=len(value['build_order'])<=8 and
            all(type(k) is str and k in CATALOG for k in value['build_order']), 'Invalid build order')
    require(type(value['upgrade_tick']) is int and 3<=value['upgrade_tick']<=20, 'Invalid upgrade phase')
    require(type(value['reserve']) is int and 0<=value['reserve']<=30, 'Invalid credit reserve')
    require(type(value['sector_order']) is list and len(value['sector_order'])==3 and
            all(type(s) is str for s in value['sector_order']) and set(value['sector_order'])==set(LANES), 'Invalid sector order')
    return copy.deepcopy(value)


def contains(unit, sector):
    """Polygon membership; shared edges resolve by SECTORS order in sector_of."""
    x,y=unit['x'],unit['y']; points=sector['polygon']; inside=False
    for (ax,ay),(bx,by) in zip(points,points[1:]+points[:1]):
        cross=(x-ax)*(by-ay)-(y-ay)*(bx-ax)
        if abs(cross)<=1e-12 and min(ax,bx)-1e-12<=x<=max(ax,bx)+1e-12 and min(ay,by)-1e-12<=y<=max(ay,by)+1e-12:
            return True
        if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax: inside=not inside
    return inside


def sector_of(unit, state):
    return next(s['id'] for s in state['sectors'] if contains(unit,s))


def _spawn(state, team, kind):
    factory=state['factories'][team]; ordinal=factory['serial'];factory['serial']+=1
    spec=CATALOG[kind]
    jitter=(int(digest([state['seed'],ordinal])[:4],16)/65535-.5)*.02
    state['units'].append(dict(id=f'{team}{ordinal}',team=team,kind=kind,x=.10 if team=='A' else .90,
        y=round(.18+.32*(ordinal%3)+jitter,12),hp=spec['hp'],max_hp=spec['hp'],mission=LANES[ordinal%3],operator_id=None))


def reset(seed):
    require(type(seed) in (str,int) and len(str(seed))<=128,'Invalid regional seed')
    state=dict(version=VERSION,seed=seed,tick=0,horizon=HORIZON,ended=False,winner=None,units=[],
        sectors=copy.deepcopy(SECTORS),scores={t:0 for t in TEAMS},events=[],factories={},economy={})
    for sector in state['sectors']:
        sector.update(owner=sector['home'],claim=None,progress=0,contested=False,coverage={t:0 for t in TEAMS})
    for team in TEAMS:
        state['factories'][team]=dict(level=1,queue=[],serial=0,job_serial=0,builds_ordered=0)
        state['economy'][team]=dict(initial=60,earned=0,available=60,reserved=0,spent=0)
        for kind in INITIAL_ROSTER: _spawn(state,team,kind)
    _assign_crews(state)
    return state


def _assign_crews(state):
    """Preserve valid owned links first; transfer spare slots at phase boundaries."""
    for team in TEAMS:
        crews={u['id']:CREW_SLOTS for u in state['units'] if u['team']==team and u['kind']=='drone_team' and u['hp']>0}
        drones=sorted((u for u in state['units'] if u['team']==team and u['kind'] in AIR),key=lambda u:u['id'])
        pending=[]
        for drone in drones:
            key=drone.get('operator_id')
            if drone['hp']>0 and crews.get(key,0)>0: crews[key]-=1
            else: drone['operator_id']=None;pending.append(drone)
        for drone in pending:
            if drone['hp']<=0:continue
            key=next((k for k in sorted(crews) if crews[k]>0),None)
            if key is not None:drone['operator_id']=key;crews[key]-=1


def active(state,unit):
    if unit['hp']<=0:return False
    if unit['kind'] not in AIR:return True
    crew=next((u for u in state['units'] if u['id']==unit.get('operator_id')),None)
    if not crew or crew['team']!=unit['team'] or crew['kind']!='drone_team' or crew['hp']<=0:return False
    linked=sorted(u['id'] for u in state['units'] if u['team']==unit['team'] and u['hp']>0 and u['kind'] in AIR and u.get('operator_id')==crew['id'])
    return unit['id'] in linked[:CREW_SLOTS]


def capabilities(state,team):
    own=[u for u in state['units'] if u['team']==team and u['hp']>0]
    return dict(crews=sum(u['kind']=='drone_team' for u in own),control_slots=CREW_SLOTS*sum(u['kind']=='drone_team' for u in own),
        active={kind:sum(u['kind']==kind and active(state,u) for u in own) for kind in AIR},
        standby=sum(u['kind'] in AIR and not active(state,u) for u in own))


def detected(state,team,target):
    """Current contacts only. Territory/coverage never grants omniscience."""
    return target['hp']>0 and any(sensor['team']==team and active(state,sensor) and
        arena._distance(sensor,target)<=CATALOG[sensor['kind']]['air_vision' if target['kind'] in AIR else 'vision']+1e-12 for sensor in state['units'])


def _coverage(state, sector):
    units=[u for u in state['units'] if active(state,u) and sector_of(u,state)==sector['id']]
    return {team:min(2,max(0,sum(u['team']==team and u['kind']=='scout' for u in units)-
                     sum(u['team']!=team and u['kind']=='screen' for u in units))+
                     sum(u['team']==team and u['kind']=='protected_scout' for u in units)) for team in TEAMS}


def observe(state, team):
    require(state.get('version')==VERSION and team in TEAMS,'Invalid regional observation')
    own=[u for u in state['units'] if u['team']==team and u['hp']>0]
    contacts=[{k:u[k] for k in ('id','team','kind','x','y','hp','max_hp')} for u in state['units'] if u['team']!=team and detected(state,team,u)]
    sectors=[{k:copy.deepcopy(s[k]) for k in ('id','name','lane','center','polygon','home','owner','claim','progress','contested')}|
             dict(coverage=_coverage(state,s)[team]) for s in state['sectors']]
    result=dict(version=VERSION,team=team,tick=state['tick'],ended=state['ended'],horizon=state['horizon'],
        own_units=own,contacts=contacts,sectors=sectors,scores=state['scores'],
        factory=state['factories'][team],economy=state['economy'][team],capabilities=capabilities(state,team))
    result=copy.deepcopy(result);result['observation_version']=digest(result)
    return result


def _admit(state,team,bundle):
    obs=observe(state,team)
    require(type(bundle) is dict and set(bundle)=={'version','team','tick','observation_version','moves','production'},'Invalid regional bundle')
    require(bundle['version']==VERSION and bundle['team']==team and type(bundle['tick']) is int and
            bundle['tick']==state['tick'] and bundle['observation_version']==obs['observation_version'],'Stale regional bundle')
    moves=bundle['moves']; own={u['id']:u for u in obs['own_units']};seen=set()
    require(type(moves) is list and len(moves)<=SUPPLY,'Invalid regional moves')
    for move in moves:
        require(type(move) is dict and set(move)=={'unit_id','x','y','mission'} and type(move['unit_id']) is str and
                move['unit_id'] in own and move['unit_id'] not in seen,'Invalid regional move')
        require(arena._number(move['x']) and arena._number(move['y']) and type(move['mission']) is str and move['mission'] in FRONT,'Invalid destination')
        require(arena._distance(own[move['unit_id']],move)<=CATALOG[own[move['unit_id']]['kind']]['speed']+1e-12,'Move exceeds phase allowance')
        require(active(state,own[move['unit_id']]) or arena._distance(own[move['unit_id']],move)<=1e-12,'Drone has no living operator slot')
        seen.add(move['unit_id'])
    job=bundle['production']; factory=obs['factory']; economy=obs['economy']
    if job is not None:
        require(type(job) is dict and type(job.get('action')) is str,'Invalid production')
        action=job['action']
        if action=='cancel':
            require(set(job)=={'action','job_id'} and type(job['job_id']) is str and any(q['id']==job['job_id'] for q in factory['queue']),'Unknown job')
        else:
            require(len(factory['queue'])<factory['level'],'Workshop capacity reached')
            if action=='upgrade':
                require(set(job)=={'action'} and factory['level']<3 and not any(q['kind']=='upgrade' for q in factory['queue']),'Invalid upgrade')
                cost=24*factory['level']
            else:
                require(action=='build' and set(job)=={'action','kind'} and type(job['kind']) is str and job['kind'] in CATALOG,'Invalid build')
                kind=job['kind']; cost=CATALOG[kind]['cost']
                require(CATALOG[kind]['tier']<=factory['level'],'Workshop tier required')
                require(len(own)+sum(q['kind']!='upgrade' for q in factory['queue'])<SUPPLY and factory['serial']<48,'Supply cap reached')
                if kind=='protected_scout':
                    require(not any(u['kind']==kind for u in own.values()) and not any(q['kind']==kind for q in factory['queue']),'Rare-unit cap reached')
            require(economy['available']>=cost,'Insufficient build credits')
    return copy.deepcopy(bundle)


def step(state,bundles):
    require(state.get('version')==VERSION and not state['ended'],'Regional match ended')
    require(type(bundles) is dict and set(bundles)==set(TEAMS),'Both regional teams must commit')
    admitted={team:_admit(state,team,bundles[team]) for team in TEAMS}
    result=copy.deepcopy(state);result['tick']+=1;result['events']=[]
    units={u['id']:u for u in result['units']}
    for team,bundle in admitted.items():
        for move in bundle['moves']:
            units[move['unit_id']].update(x=round(move['x'],12),y=round(move['y'],12),mission=move['mission'])
        order=bundle['production'];factory=result['factories'][team];economy=result['economy'][team]
        if order is None: continue
        if order['action']=='cancel':
            job=next(q for q in factory['queue'] if q['id']==order['job_id']);factory['queue'].remove(job)
            economy['reserved']-=job['cost'];economy['available']+=job['cost']
            result['events'].append(f'{team} cancelled {job["kind"]}')
        else:
            kind='upgrade' if order['action']=='upgrade' else order['kind']
            cost=24*factory['level'] if kind=='upgrade' else CATALOG[kind]['cost']
            phases=6*factory['level'] if kind=='upgrade' else CATALOG[kind]['phases']
            job=dict(id=f'{team}-job-{factory["job_serial"]}',kind=kind,cost=cost,started=state['tick'],ready_at=state['tick']+phases)
            factory['job_serial']+=1;factory['queue'].append(job)
            if kind!='upgrade': factory['builds_ordered']+=1
            economy['available']-=cost;economy['reserved']+=cost
            result['events'].append(f'{team} started {kind}')
    # Simultaneous abstract counter effects require actual detection, never hidden truth.
    losses={}
    if result['tick']%3==0:
        for screen in result['units']:
            if screen['kind']!='screen' or not active(result,screen):continue
            enemies=[u for u in result['units'] if u['team']!=screen['team'] and u['kind'] in AIR and u['hp']>0 and
                sector_of(u,result)==sector_of(screen,result) and detected(result,screen['team'],u)]
            if enemies:
                target=min(enemies,key=lambda u:(u['hp'],u['id']));losses[target['id']]=losses.get(target['id'],0)+1
    for key,loss in losses.items():units[key]['hp']=max(0,units[key]['hp']-min(2,loss))
    _assign_crews(result)
    # Sector pressure is a deliberately abstract contest; there is no targeting API.
    ground_losses=[]
    for sector in result['sectors']:
        sector['coverage']=_coverage(result,sector)
        if sector['home'] is not None: continue
        squads={t:[u for u in result['units'] if u['team']==t and u['kind']=='squad' and u['hp']>0 and sector_of(u,result)==sector['id']] for t in TEAMS}
        ground={t:[u for u in result['units'] if u['team']==t and u['kind'] in ('squad','drone_team') and u['hp']>0 and sector_of(u,result)==sector['id']] for t in TEAMS}
        if result['tick']%3==0:
            power={t:2*len(squads[t])+sector['coverage'][t]+min(2,sum(u['team']==t and u['kind'] in ('armor','battery') and u['hp']>0 and u['mission']==sector['id'] for u in result['units'])) for t in TEAMS}
            for team in TEAMS:
                other='B' if team=='A' else 'A'
                if ground[team] and squads[other]:
                    target=min(ground[team],key=lambda u:(u['hp'],u['id']))
                    ground_losses.append((target,1+int(power[other]>=power[team]+2)))
    for target,loss in ground_losses:target['hp']=max(0,target['hp']-loss)
    _assign_crews(result)
    for sector in result['sectors']:
        sector['coverage']=_coverage(result,sector)
        if sector['home'] is not None:continue
        squads={t:[u for u in result['units'] if u['team']==t and u['kind']=='squad' and u['hp']>0 and sector_of(u,result)==sector['id']] for t in TEAMS}
        present=[t for t in TEAMS if any(u['hp']>0 for u in squads[t])]
        sector['contested']=len(present)==2
        if len(present)==1 and present[0]!=sector['owner']:
            claimant=present[0]
            sector['progress']=sector['progress']+1 if sector['claim']==claimant else 1
            sector['claim']=claimant
            if sector['progress']>=3:
                sector.update(owner=claimant,claim=None,progress=0)
                result['events'].append(f'{claimant} established {sector["name"]}')
        else: sector.update(claim=None,progress=0)
        if sector['owner'] and not sector['contested']: result['scores'][sector['owner']]+=1
    for team in TEAMS:
        factory=result['factories'][team];economy=result['economy'][team]
        for job in list(factory['queue']):
            if job['ready_at']<=result['tick']:
                factory['queue'].remove(job);economy['reserved']-=job['cost'];economy['spent']+=job['cost']
                if job['kind']=='upgrade': factory['level']+=1
                else: _spawn(result,team,job['kind'])
                result['events'].append(f'{team} completed {job["kind"]}')
        income=2+sum(s['owner']==team and not s['contested'] and s['home'] is None for s in result['sectors'])
        economy['earned']+=income;economy['available']+=income
        # Restoring squad cohesion consumes match credits at the home workshop.
        for unit in result['units']:
            if (unit['team']==team and unit['kind']=='squad' and 0<unit['hp']<unit['max_hp'] and
                    sector_of(unit,result)==('west' if team=='A' else 'east') and economy['available']>0):
                unit['hp']+=1;economy['available']-=1;economy['spent']+=1
        require(economy['initial']+economy['earned']==sum(economy[k] for k in ('available','reserved','spent')),'Credit conservation failed')
        require(economy['reserved']==sum(q['cost'] for q in factory['queue']),'Reservation conservation failed')
    _assign_crews(result)
    for sector in result['sectors']:sector['coverage']=_coverage(result,sector)
    if result['tick']>=result['horizon']:
        result['ended']=True;a,b=(result['scores'][t] for t in TEAMS)
        result['winner']='draw' if a==b else 'A' if a>b else 'B'
    return result


def controller(observation,policy):
    """Execute a data-only build/sector plan using this team's observation only."""
    policy=validate_policy(policy);team=observation['team'];factory=observation['factory'];money=observation['economy']['available']
    moves=[]
    for unit in observation['own_units']:
        ordinal=int(unit['id'][1:]);lane=policy['sector_order'][ordinal%3]
        districts=sorted((s for s in observation['sectors'] if s['lane']==lane),key=lambda s:s['center'][0],reverse=team=='B')
        sector=next((s for s in districts if s['owner']!=team),districts[-1]);mission=sector['id']
        sector=next(s for s in observation['sectors'] if s['id']==mission);x,y=sector['center']
        if unit['kind']=='squad' and unit['hp']<=2: x=.10 if team=='A' else .90
        elif unit['kind']=='drone_team':x=.08 if team=='A' else .92
        elif unit['kind'] in ('armor','battery'):
            x=(.14 if unit['kind']=='armor' else .08) if team=='A' else (.86 if unit['kind']=='armor' else .92)
            if unit['kind']=='armor':x+=(.025 if team=='A' else -.025)*(observation['tick']%8<4)
        else:x+=(-.06 if team=='A' else .06)
        if unit['kind'] in AIR and unit.get('operator_id') is None:x,y=unit['x'],unit['y']
        dx,dy=x-unit['x'],y-unit['y'];length=math.hypot(dx,dy);fraction=min(1,CATALOG[unit['kind']]['speed']/max(length,1e-12))
        moves.append(dict(unit_id=unit['id'],x=unit['x']+dx*fraction,y=unit['y']+dy*fraction,mission=mission))
    job=None
    if len(factory['queue'])<factory['level']:
        if observation['tick']>=policy['upgrade_tick']*factory['level'] and factory['level']<3 and money>=24*factory['level']+policy['reserve'] and not any(q['kind']=='upgrade' for q in factory['queue']):
            job=dict(action='upgrade')
        else:
            kind=policy['build_order'][factory['builds_ordered']%len(policy['build_order'])]
            demand=sum(u['kind'] in AIR for u in observation['own_units'])+sum(q['kind'] in AIR for q in factory['queue'])+int(kind in AIR)
            slots=CREW_SLOTS*(sum(u['kind']=='drone_team' for u in observation['own_units'])+sum(q['kind']=='drone_team' for q in factory['queue']))
            if demand>slots:kind='drone_team'
            rare=kind=='protected_scout' and (any(u['kind']==kind for u in observation['own_units']) or any(q['kind']==kind for q in factory['queue']))
            if CATALOG[kind]['tier']>factory['level'] or rare:kind='squad'
            if money>=CATALOG[kind]['cost']+policy['reserve'] and len(observation['own_units'])+sum(q['kind']!='upgrade' for q in factory['queue'])<SUPPLY and factory['serial']<48:
                job=dict(action='build',kind=kind)
    return dict(version=VERSION,team=team,tick=observation['tick'],observation_version=observation['observation_version'],moves=moves,production=job)


def play(seed,policies=None):
    policies={t:validate_policy((policies or {}).get(t,DEFAULT)) for t in TEAMS}
    state=reset(seed);frames=[copy.deepcopy(state)];orders=[];hashes=[digest(state)]
    while not state['ended']:
        bundles={t:controller(observe(state,t),policies[t]) for t in TEAMS}
        state=step(state,bundles);orders.append(bundles);hashes.append(digest(state));frames.append(copy.deepcopy(state))
    source=dict(version=VERSION,seed=seed,policies=policies,orders=orders,hashes=hashes,final=state)
    # Only the explicit spectator receives both economies/teams; no seed is sent.
    for frame in frames: frame.pop('seed')
    return source,dict(version=VERSION,perspective='regional_spectator',frames=frames,catalog=copy.deepcopy(CATALOG),policy_source='LOCAL_SCRIPTED_REFERENCE')


def _verified_frames(source):
    require(type(source) is dict and set(source)=={'version','seed','policies','orders','hashes','final'} and source['version']==VERSION,'Invalid regional replay')
    require(type(source['orders']) is list and len(source['orders'])==HORIZON and len(source['hashes'])==HORIZON+1,'Invalid regional replay horizon')
    policies={t:validate_policy(source['policies'][t]) for t in TEAMS};state=reset(source['seed'])
    require(digest(state)==source['hashes'][0],'Regional initial hash mismatch');frames=[copy.deepcopy(state)]
    for index,bundle in enumerate(source['orders']):
        expected={t:controller(observe(state,t),policies[t]) for t in TEAMS}
        require(expected==bundle,'Regional controller mismatch')
        state=step(state,bundle);require(digest(state)==source['hashes'][index+1],'Regional replay mismatch');frames.append(copy.deepcopy(state))
    require(state==source['final'] and state['ended'],'Regional terminal mismatch')
    return frames


def verify(source):
    _verified_frames(source)
    return True


def project(source, perspective):
    """Portable current-contact replay. Explicit referee view is separate authority."""
    require(perspective in (*TEAMS,'regional_spectator'),'Explicit regional perspective required')
    return _projections(source,(perspective,))[perspective]


def _projections(source,perspectives):
    """One verified replay supplies all explicitly requested projections, no cache."""
    require(all(p in (*TEAMS,'regional_spectator') for p in perspectives),'Invalid regional perspectives')
    result={p:dict(version=VERSION,perspective=p,frames=[],catalog=copy.deepcopy(CATALOG),policy_source='SCRIPTED_REFERENCE') for p in perspectives}
    for state in _verified_frames(source):
        for perspective in perspectives:
            if perspective=='regional_spectator':
                frame=copy.deepcopy(state);frame.pop('seed')
                frame['capabilities']={t:capabilities(state,t) for t in TEAMS}
            else:
                obs=observe(state,perspective)
                frame=dict(version=VERSION,tick=state['tick'],horizon=HORIZON,ended=state['ended'],winner=state['winner'],
                    units=obs['own_units']+obs['contacts'],scores=obs['scores'],
                    sectors=[{**s,'coverage':{perspective:s['coverage']}} for s in obs['sectors']],
                    factories={perspective:obs['factory']},economy={perspective:obs['economy']},
                    capabilities={perspective:obs['capabilities']},events=[e for e in state['events'] if e.startswith(perspective+' ')])
            result[perspective]['frames'].append(frame)
    return result
