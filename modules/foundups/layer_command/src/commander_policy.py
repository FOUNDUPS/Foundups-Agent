"""Small offline commander grammar over existing baseline wishes.

No referee, runtime, policy-generation or hidden-state capability lives here.
The temporary eight-command view enumerates wishes; original budgets always win.
"""
from __future__ import annotations

import copy
import math

from . import arena, experiment as lab

VERSION="layer-command-commander-policy-1"
ROLES=("armor","rover","scout","support")


def validate_policy(policy):
    if type(policy) is not dict or set(policy)!={"version","base_policy","role_order","scout_action"}:
        raise ValueError("commander policy requires exactly four fields")
    if type(policy["version"]) is not str or policy["version"]!=VERSION:
        raise ValueError("unsupported commander policy version")
    roles=policy["role_order"]
    if (type(roles) is not list or len(roles)!=4 or any(type(r) is not str for r in roles)
            or set(roles)!=set(ROLES)):
        raise ValueError("role_order must permute armor, rover, scout, support")
    if type(policy["scout_action"]) is not str or policy["scout_action"] not in {"baseline","observe","move"}:
        raise ValueError("invalid commander scout action")
    return dict(version=VERSION,base_policy=lab.validate_policy(policy["base_policy"]),
                role_order=copy.deepcopy(roles),scout_action=policy["scout_action"])


def _view(observation):
    """Check the public fields consumed here; unrelated extra fields are ignored."""
    if type(observation) is not dict:
        raise ValueError("projected observation required")
    required={"version","team","turn","observation_version","ended","own_units","enemies",
              "unit_stats","objective","command_points","material"}
    if not required<=observation.keys():
        raise ValueError("incomplete projected observation")
    if (observation["version"]!=arena.VERSION or type(observation["team"]) is not str
            or observation["team"] not in arena.TEAMS or type(observation["turn"]) is not int
            or not 0<=observation["turn"]<=60 or observation["ended"] is not False
            or type(observation["observation_version"]) is not str
            or not 1<=len(observation["observation_version"])<=128):
        raise ValueError("invalid or terminal projected observation")
    for key,low,high in (("command_points",1,8),("material",0,100)):
        if type(observation[key]) is not int or not low<=observation[key]<=high:
            raise ValueError("invalid original command/material budget")
    # Reuse the owner's numeric/stat validation with a harmless one-piece draft.
    validated=arena.validate_config(dict(unit_stats=observation["unit_stats"],objective=observation["objective"],
        recruitment_budget=100,rosters={t:["scout"] for t in arena.TEAMS}))
    if validated["unit_stats"]!=observation["unit_stats"]:
        raise ValueError("normalized public unit stats required")
    seen=set()
    for key in ("own_units","enemies"):
        units=observation[key]
        if type(units) is not list or len(units)>8:
            raise ValueError("invalid projected units")
        for unit in units:
            if (type(unit) is not dict or not {"id","team","kind","x","y","hp","max_hp"}<=unit.keys()
                    or type(unit["id"]) is not str or not 1<=len(unit["id"])<=48 or unit["id"] in seen
                    or type(unit["kind"]) is not str or unit["kind"] not in ROLES
                    or unit["team"] not in arena.TEAMS
                    or (unit["team"]==observation["team"])!=(key=="own_units")
                    or any(type(unit[p]) not in (int,float) or not math.isfinite(unit[p]) or not 0<=unit[p]<=1 for p in ("x","y"))
                    or type(unit["hp"]) is not int or type(unit["max_hp"]) is not int
                    or not 1<=unit["hp"]<=unit["max_hp"]
                    or unit["max_hp"]!=observation["unit_stats"][unit["kind"]]["hp"]):
                raise ValueError("invalid projected unit")
            seen.add(unit["id"])
    return copy.deepcopy(observation)


def orders(observation,policy):
    """Pure own-view orders; role ties preserve the existing baseline wish order."""
    policy=validate_policy(policy)  # Grammar validation precedes enumeration.
    view=_view(observation)
    original_cap,material=view["command_points"],view["material"]
    view["command_points"]=8  # Enumeration only; never returned or passed to referee.
    base=policy["base_policy"]
    wishes=arena.baseline_policy(view,style=base["style"],parameters=base["parameters"])["orders"]
    own={u["id"]:u for u in view["own_units"]}
    if policy["scout_action"]!="baseline":
        for scout in view["own_units"]:
            if scout["kind"]!="scout":
                continue
            wish=None
            if policy["scout_action"]=="observe":
                wish=dict(unit_id=scout["id"],action="OBSERVE")
            else:
                objective=view["objective"]
                distance=math.hypot(objective["x"]-scout["x"],objective["y"]-scout["y"])
                if distance>objective["radius"]*.5:
                    scale=min(view["unit_stats"]["scout"]["speed"],distance)/distance
                    wish=dict(unit_id=scout["id"],action="MOVE",
                        x=scout["x"]+(objective["x"]-scout["x"])*scale,
                        y=scout["y"]+(objective["y"]-scout["y"])*scale)
            index=next((i for i,o in enumerate(wishes) if o["unit_id"]==scout["id"]),None)
            if index is not None:
                if wish is None:
                    wishes.pop(index)
                else:
                    wishes[index]=wish
            elif wish is not None:
                wishes.append(wish)
    rank={role:i for i,role in enumerate(policy["role_order"])}
    wishes.sort(key=lambda o:rank[own[o["unit_id"]]["kind"]])  # Python sort is stable.
    selected,repairs=[],0
    for wish in wishes:
        if wish["action"]=="REPAIR":
            if repairs>=material:
                continue
            repairs+=1
        selected.append(wish)
        if len(selected)>=original_cap:
            break
    return {**{key:observation[key] for key in ("version","team","turn","observation_version")},
            "orders":copy.deepcopy(selected)}
