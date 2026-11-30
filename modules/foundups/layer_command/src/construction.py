"""Isolated fictional construction ledger; no integration into the pinned game.

Reuses regional economy shape, simultaneous admission and reserve/settle timing.
Auxiliary workshop sockets are authored placements, never a movement lattice.
"""
from __future__ import annotations
import copy
import hashlib
from pathlib import Path
from . import region, arena

VERSION='layer-command-construction-1'
COST=24
PHASES=6
SOCKETS={f'{team}-annex-{i}':dict(team=team,region='west' if team=='A' else 'east',
    x=.1 if team=='A' else .9,y=y) for team in region.TEAMS for i,y in enumerate((.35,.65),1)}


def contract():
    return dict(version=VERSION,cost=COST,phases=PHASES,horizon=region.HORIZON,sockets=copy.deepcopy(SOCKETS),
        source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
            (Path(__file__),Path(region.__file__),Path(arena.__file__))})


def reset():
    return dict(version=VERSION,tick=0,economy=copy.deepcopy(region.reset('construction-template')['economy']),
        serial={t:0 for t in region.TEAMS},sites=[])


def validate(state):
    r=region.require
    r(type(state) is dict and set(state)=={'version','tick','economy','serial','sites'} and
      state['version']==VERSION and type(state['tick']) is int and 0<=state['tick']<=region.HORIZON,'Invalid construction state')
    r(type(state['sites']) is list and len(state['sites'])<=4 and type(state['economy']) is dict and
      set(state['economy'])==set(region.TEAMS) and type(state['serial']) is dict and set(state['serial'])==set(region.TEAMS),'Invalid construction ledger')
    r(all(type(state['serial'][t]) is int and 0<=state['serial'][t]<=state['tick'] for t in region.TEAMS),'Invalid site serial')
    seen=set();ids=set()
    for site in state['sites']:
        r(type(site) is dict and set(site)=={'id','team','socket','cost','started','ready_at','status'},'Invalid site')
        r(type(site['socket']) is str and site['socket'] in SOCKETS and type(site['team']) is str and
          site['team']==SOCKETS[site['socket']]['team'] and site['socket'] not in seen,'Invalid site placement')
        r(type(site['cost']) is int and site['cost']==COST and type(site['started']) is int and
          0<=site['started']<state['tick'] and type(site['ready_at']) is int and site['ready_at']==site['started']+PHASES,'Invalid site timing')
        r(site['status']==('ready' if state['tick']>=site['ready_at'] else 'building'),'Invalid site readiness')
        r(type(site['id']) is str and site['id'] not in ids and site['id'] in
          {f'{site["team"]}-site-{n}' for n in range(state['serial'][site['team']])},'Invalid site identity')
        seen.add(site['socket']);ids.add(site['id'])
    for team in region.TEAMS:
        economy=state['economy'][team]
        r(type(economy) is dict and set(economy)=={'initial','earned','available','reserved','spent'} and
          all(type(v) is int and v>=0 for v in economy.values()) and economy['initial']==60 and economy['earned']==0,'Invalid construction credits')
        owned=[s for s in state['sites'] if s['team']==team]
        r(economy['initial']==economy['available']+economy['reserved']+economy['spent'] and
          economy['reserved']==COST*sum(s['status']=='building' for s in owned) and
          economy['spent']==COST*sum(s['status']=='ready' for s in owned),'Construction credit conservation failed')
    return True


def observe(state,team):
    validate(state);region.require(team in region.TEAMS,'Invalid construction team')
    own=[s for s in state['sites'] if s['team']==team]
    return copy.deepcopy(dict(version=VERSION,tick=state['tick'],team=team,economy=state['economy'][team],
        sites=own,sockets={k:v for k,v in SOCKETS.items() if v['team']==team},
        ready_slots=sum(s['status']=='ready' for s in own)))


def step(state,orders):
    validate(state);region.require(state['tick']<region.HORIZON,'Construction horizon ended')
    region.require(type(orders) is dict and set(orders)==set(region.TEAMS),'Both teams must commit construction orders')
    # Admit both teams against the unchanged pre-phase ledger before any mutation.
    for team,order in orders.items():
        if order is None:continue
        region.require(type(order) is dict and type(order.get('action')) is str,'Invalid construction order')
        if order['action']=='start':
            region.require(set(order)=={'action','socket'} and type(order['socket']) is str and order['socket'] in SOCKETS and
                SOCKETS[order['socket']]['team']==team and not any(s['socket']==order['socket'] for s in state['sites']) and
                state['economy'][team]['available']>=COST,'Invalid or unaffordable construction start')
        else:
            region.require(order['action']=='cancel' and set(order)=={'action','site_id'} and type(order['site_id']) is str and
                any(s['id']==order['site_id'] and s['team']==team and s['status']=='building' for s in state['sites']),'Invalid construction cancellation')
    result=copy.deepcopy(state);result['tick']+=1
    for team,order in orders.items():
        if order is None:continue
        money=result['economy'][team]
        if order['action']=='start':
            result['sites'].append(dict(id=f'{team}-site-{result["serial"][team]}',team=team,socket=order['socket'],
                cost=COST,started=state['tick'],ready_at=state['tick']+PHASES,status='building'))
            result['serial'][team]+=1;money['available']-=COST;money['reserved']+=COST
        else:
            site=next(s for s in result['sites'] if s['id']==order['site_id'])
            result['sites'].remove(site);money['available']+=COST;money['reserved']-=COST
    for site in result['sites']:
        if site['status']=='building' and site['ready_at']<=result['tick']:
            site['status']='ready';money=result['economy'][site['team']]
            money['reserved']-=COST;money['spent']+=COST
    validate(result);return result


def trace(orders):
    region.require(type(orders) is list and len(orders)<=region.HORIZON,'Invalid construction trace length')
    state=reset();hashes=[region.digest(state)]
    for order in orders:
        state=step(state,order);hashes.append(region.digest(state))
    return dict(contract=contract(),orders=copy.deepcopy(orders),hashes=hashes,final=state)


def verify(record):
    region.require(type(record) is dict and set(record)=={'contract','orders','hashes','final'} and
        region.digest(record['contract'])==region.digest(contract()),'Construction source/contract drift')
    region.require(region.digest(record)==region.digest(trace(record['orders'])),'Construction replay mismatch')
    return True
