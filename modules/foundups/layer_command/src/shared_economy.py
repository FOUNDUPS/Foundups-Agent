"""Production-only adapter over existing referees with one authoritative account.

Derived component projections are never summed as endowments. Auxiliary ready
slots are emitted as handoffs; they do not increase the base workshop's tier.
"""
from __future__ import annotations
import copy
import hashlib
from pathlib import Path
from . import region, construction

VERSION='layer-command-shared-production-1'


def contract():
    return dict(version=VERSION,construction=construction.contract(),
        adapter_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        admission='ALL_STARTS_FROM_PRE_PHASE_AVAILABLE;REFUNDS_AND_INCOME_NEXT_PHASE',
        auxiliary_capacity='READY_HANDOFF_ONLY_NO_BASE_TIER_CHANGE')


def reset(seed='shared-production-fixture'):
    regional=region.reset(seed);sites=construction.reset();money=regional.pop('economy');sites.pop('economy')
    return dict(version=VERSION,economy=money,regional=regional,construction=sites,ready_events=[])


def _sites(state):
    view=copy.deepcopy(state['construction']);view['economy']={}
    for team in region.TEAMS:
        own=[s for s in view['sites'] if s['team']==team]
        reserved=sum(s['cost'] for s in own if s['status']=='building')
        spent=sum(s['cost'] for s in own if s['status']=='ready')
        # Shape-only projection for the unchanged construction owner, not funds.
        view['economy'][team]=dict(initial=60,earned=0,available=60-reserved-spent,reserved=reserved,spent=spent)
    construction.validate(view);return view


def _region(state,sites):
    view=copy.deepcopy(state['regional']);view['economy']={}
    for team in region.TEAMS:
        money=state['economy'][team];site_money=sites['economy'][team]
        view['economy'][team]=dict(initial=money['initial']-site_money['reserved']-site_money['spent'],
            earned=money['earned'],available=money['available'],reserved=money['reserved']-site_money['reserved'],
            spent=money['spent']-site_money['spent'])
    return view


def validate(state):
    r=region.require
    r(type(state) is dict and set(state)=={'version','economy','regional','construction','ready_events'} and state['version']==VERSION,'Invalid shared production state')
    r('economy' not in state['regional'] and 'economy' not in state['construction'],'Component accounts are projections only')
    r(state['regional']['version']==region.VERSION and type(state['regional']['tick']) is int and
      state['regional']['tick']==state['construction']['tick'],'Shared phase mismatch')
    r(type(state['economy']) is dict and set(state['economy'])==set(region.TEAMS),'Invalid shared accounts')
    for money in state['economy'].values():
        r(type(money) is dict and set(money)=={'initial','earned','available','reserved','spent'} and
          all(type(v) is int and v>=0 for v in money.values()) and money['initial']==60 and
          money['initial']+money['earned']==money['available']+money['reserved']+money['spent'],'Shared credit conservation failed')
    sites=_sites(state);regional=_region(state,sites)
    for team in region.TEAMS:
        unit_ids={j['id'] for j in regional['factories'][team]['queue']}
        site_ids={j['id'] for j in sites['sites'] if j['team']==team}
        r(len(unit_ids)==len(regional['factories'][team]['queue']) and
          all(type(j['id']) is str and j['id'].startswith(f'{team}-job-') and type(j['cost']) is int and j['cost']>0
              for j in regional['factories'][team]['queue']) and not unit_ids.intersection(site_ids),'Reservation namespaces overlap')
        r(all(type(v) is int and v>=0 for v in regional['economy'][team].values()) and
          regional['economy'][team]['reserved']==sum(j['cost'] for j in regional['factories'][team]['queue']),'Unit reservation join failed')
    r(type(state['ready_events']) is list,'Invalid ready handoff')
    expected=[dict(team=s['team'],site_id=s['id'],slots=1,available_from=sites['tick']+1)
        for s in sites['sites'] if s['status']=='ready' and s['ready_at']==sites['tick']]
    r(region.digest(state['ready_events'])==region.digest(expected),'Ready handoff mismatch')
    return True


def observe(state,team):
    validate(state);region.require(team in region.TEAMS,'Invalid shared team')
    sites=_sites(state);regional=_region(state,sites);own=construction.observe(sites,team)
    return copy.deepcopy(dict(version=VERSION,tick=sites['tick'],team=team,economy=state['economy'][team],
        unit_queue=regional['factories'][team]['queue'],base_level=regional['factories'][team]['level'],
        sites=own['sites'],placements=own['sockets'],ready_slots=own['ready_slots'],
        ready_events=[e for e in state['ready_events'] if e['team']==team]))


def step(state,orders):
    validate(state)
    region.require(type(orders) is dict and set(orders)==set(region.TEAMS) and
        all(type(v) is dict and set(v)=={'unit','site'} for v in orders.values()),'Invalid joint orders')
    sites=_sites(state);regional=_region(state,sites)
    next_sites=construction.step(sites,{t:orders[t]['site'] for t in region.TEAMS})
    bundles={t:dict(version=region.VERSION,team=t,tick=regional['tick'],
        observation_version=region.observe(regional,t)['observation_version'],moves=[],production=orders[t]['unit']) for t in region.TEAMS}
    next_region=region.step(regional,bundles)
    for team in region.TEAMS:
        old_units={j['id'] for j in regional['factories'][team]['queue']}
        old_sites={j['id'] for j in sites['sites']}
        starts=sum(j['cost'] for j in next_region['factories'][team]['queue'] if j['id'] not in old_units)
        starts+=sum(j['cost'] for j in next_sites['sites'] if j['team']==team and j['id'] not in old_sites)
        region.require(starts<=state['economy'][team]['available'],'Joint starts exceed pre-phase available credits')
    result=copy.deepcopy(state);result['economy']={}
    for team in region.TEAMS:
        before=sites['economy'][team];after=next_sites['economy'][team];unit=next_region['economy'][team]
        delta=(after['reserved']+after['spent'])-(before['reserved']+before['spent'])
        result['economy'][team]=dict(initial=state['economy'][team]['initial'],earned=unit['earned'],
            available=unit['available']-delta,reserved=unit['reserved']+after['reserved'],spent=unit['spent']+after['spent'])
    next_region.pop('economy');next_sites.pop('economy');result['regional']=next_region;result['construction']=next_sites
    result['ready_events']=[dict(team=s['team'],site_id=s['id'],slots=1,available_from=next_sites['tick']+1)
        for s in next_sites['sites'] if s['status']=='ready' and s['ready_at']==next_sites['tick']]
    validate(result);return result


def trace(seed,orders):
    region.require(type(orders) is list and len(orders)<=region.HORIZON,'Invalid shared trace length')
    state=reset(seed);hashes=[region.digest(state)]
    for order in orders:state=step(state,order);hashes.append(region.digest(state))
    return dict(contract=contract(),seed=seed,orders=copy.deepcopy(orders),hashes=hashes,final=state)


def verify(record):
    region.require(type(record) is dict and set(record)=={'contract','seed','orders','hashes','final'} and
        region.digest(record['contract'])==region.digest(contract()),'Shared source/contract drift')
    region.require(region.digest(record)==region.digest(trace(record['seed'],record['orders'])),'Shared replay mismatch')
    return True
