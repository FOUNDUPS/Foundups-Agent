"""Small, headless, fictional arena. Geometry and combat numbers are toy values.

Coordinates are normalized floats, rounded to 12 decimals after movement. Pieces
are points: paths may cross and positions may overlap. No terrain/physical model.
Agents receive observe() output, never the referee state or replay seed.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math

VERSION = "layer-command-arena-1"
TEAMS = ("A", "B")
UNIT_STATS = {
    "armor": dict(cost=8, hp=14, speed=.05, vision=.23, reach=.15, damage=4,
                  accuracy=.70, evasion=.05, repair=0, repair_reach=0., scan_bonus=.05, captures=True),
    "rover": dict(cost=4, hp=8, speed=.08, vision=.24, reach=.12, damage=3,
                  accuracy=.75, evasion=.10, repair=0, repair_reach=0., scan_bonus=.05, captures=True),
    "scout": dict(cost=3, hp=4, speed=.12, vision=.35, reach=0., damage=0,
                  accuracy=0., evasion=.25, repair=0, repair_reach=0., scan_bonus=.12, captures=False),
    "support": dict(cost=4, hp=6, speed=.06, vision=.20, reach=0., damage=0,
                    accuracy=0., evasion=0., repair=2, repair_reach=.10, scan_bonus=.05, captures=False),
}
PARAMETERS = dict(objective_weight=.8, aggression=.6, repair_threshold=.65, scout_bias=.4)
STYLES = {
    "objective": PARAMETERS,
    "aggressive": dict(objective_weight=.7, aggression=1., repair_threshold=.4, scout_bias=.2),
    "support": dict(objective_weight=.6, aggression=.6, repair_threshold=.9, scout_bias=.3),
    "recon": dict(objective_weight=.7, aggression=.5, repair_threshold=.6, scout_bias=1.),
}


def _require(condition, message="Invalid arena input"):
    if not condition:
        raise ValueError(message)


def _number(value, low=0., high=1.):
    return type(value) in (int, float) and low <= value <= high and math.isfinite(value)


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def validate_config(config=None):
    """Return a detached normalized config; reject unknown fields and nonfinite data."""
    config = {} if config is None else config
    _require(type(config) is dict, "Invalid config")
    defaults = dict(recruitment_budget=20, rosters={t: list(UNIT_STATS) for t in TEAMS},
                    command_points=3, horizon=60, score_target=8, repair_material=6,
                    objective=dict(x=.5, y=.5, radius=.12), region="synthetic encounter",
                    unit_stats=copy.deepcopy(UNIT_STATS))
    _require(not (config.keys() - defaults.keys()), "Unknown config field")
    result = copy.deepcopy(defaults)
    for key, value in config.items():
        if key != "unit_stats":
            result[key] = copy.deepcopy(value)
    overrides = config.get("unit_stats", {})
    _require(type(overrides) is dict and not (overrides.keys() - UNIT_STATS.keys()), "Invalid unit stats")
    for kind, changes in overrides.items():
        _require(type(changes) is dict and not (changes.keys() - UNIT_STATS[kind].keys()), "Invalid unit stats")
        result["unit_stats"][kind].update(copy.deepcopy(changes))
    for key, low, high in [("recruitment_budget", 1, 100), ("command_points", 1, 8),
                           ("horizon", 1, 60), ("score_target", 1, 60), ("repair_material", 0, 100)]:
        _require(_integer(result[key], low, high), "Invalid config bounds")
    _require(type(result["region"]) is str and 0 < len(result["region"]) <= 120, "Invalid region context")
    objective = result["objective"]
    _require(type(objective) is dict and set(objective) == {"x", "y", "radius"}, "Invalid objective")
    _require(_number(objective["x"]) and _number(objective["y"]) and _number(objective["radius"], .01, .5), "Invalid objective")
    for stats in result["unit_stats"].values():
        for key, low, high in [("cost", 1, 50), ("hp", 1, 100), ("damage", 0, 25), ("repair", 0, 10)]:
            _require(_integer(stats[key], low, high), "Invalid unit stats")
        for key in ("speed", "vision", "reach", "accuracy", "evasion", "repair_reach", "scan_bonus"):
            _require(_number(stats[key]), "Invalid unit stats")
        _require(type(stats["captures"]) is bool, "Invalid capture flag")
    rosters = result["rosters"]
    _require(type(rosters) is dict and set(rosters) == set(TEAMS), "Invalid rosters")
    for roster in rosters.values():
        _require(type(roster) is list and 1 <= len(roster) <= 8 and
                 all(type(kind) is str and kind in UNIT_STATS for kind in roster), "Invalid roster")
        _require(sum(result["unit_stats"][kind]["cost"] for kind in roster) <= result["recruitment_budget"], "Draft exceeds budget")
    return result


def config_hash(config=None):
    return _digest(validate_config(config))


def validate_parameters(parameters=None):
    parameters = {} if parameters is None else parameters
    _require(type(parameters) is dict and not (parameters.keys() - PARAMETERS.keys()), "Invalid policy parameters")
    _require(all(_number(v) for v in parameters.values()), "Invalid policy parameters")
    return {**PARAMETERS, **parameters}


def _state(state):
    _require(type(state) is dict and state.get("version") == VERSION, "Unsupported arena state")


def audit_hash(state):
    _state(state)
    payload = {key: value for key, value in state.items() if key not in {"audit", "initial_hash"}}
    return _digest(dict(state=payload, accepted_orders=[tick["orders"] for tick in state["audit"]]))


def reset(seed, config=None):
    _require(type(seed) in (str, int) and len(str(seed)) <= 128, "Invalid seed")
    cfg = validate_config(config)
    state = dict(version=VERSION, seed=str(seed), config=cfg, config_hash=_digest(cfg), turn=0,
                 units=[], scores={t: 0 for t in TEAMS}, materials={t: cfg["repair_material"] for t in TEAMS},
                 spent={}, ended=False, winner=None, last_events={t: [] for t in TEAMS}, audit=[])
    for team in TEAMS:
        roster = cfg["rosters"][team]
        state["spent"][team] = sum(cfg["unit_stats"][kind]["cost"] for kind in roster)
        for index, kind in enumerate(roster):
            y = .25 + .5 * index / max(1, len(roster) - 1)
            state["units"].append(dict(id=f"{team}{index}", team=team, kind=kind,
                                       x=.15 if team == "A" else .85, y=y if team == "A" else 1-y,
                                       hp=cfg["unit_stats"][kind]["hp"], scan_until=-1))
    state["initial_hash"] = audit_hash(state)
    return state


def _stats(state, unit):
    return state["config"]["unit_stats"][unit["kind"]]


def _distance(a, b):
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


def _visible(state, team, target):
    return any(u["hp"] > 0 and u["team"] == team and _distance(u, target) <=
               _stats(state, u)["vision"] + (_stats(state, u)["scan_bonus"] if u["scan_until"] >= state["turn"] else 0.) + 1e-12
               for u in state["units"])


def observe(state, team):
    _state(state)
    _require(type(team) is str and team in TEAMS, "Invalid team")
    own, enemies = [], []
    for unit in state["units"]:
        if unit["hp"] <= 0:
            continue
        if unit["team"] == team or _visible(state, team, unit):
            public = {key: unit[key] for key in ("id", "team", "kind", "x", "y", "hp")}
            public["max_hp"] = _stats(state, unit)["hp"]
            (own if unit["team"] == team else enemies).append(public)
    result = dict(version=VERSION, team=team, turn=state["turn"], horizon=state["config"]["horizon"],
                  config_hash=_digest({k: v for k, v in state["config"].items() if k != "rosters"}), ended=state["ended"], winner=state["winner"],
                  own_units=own, enemies=enemies, scores=state["scores"], objective=state["config"]["objective"],
                  unit_stats=state["config"]["unit_stats"], command_points=state["config"]["command_points"],
                  material=state["materials"][team], spent=state["spent"][team],
                  recruitment_budget=state["config"]["recruitment_budget"], region=state["config"]["region"],
                  events=state["last_events"][team])
    result["observation_version"] = _digest(result)
    return copy.deepcopy(result)


def _admit(state, team, bundle):
    observation = observe(state, team)
    _require(type(bundle) is dict and set(bundle) == {"version", "team", "turn", "observation_version", "orders"}, "Invalid bundle")
    _require(bundle["version"] == VERSION and type(bundle["team"]) is str and bundle["team"] == team and
             type(bundle["turn"]) is int and bundle["turn"] == state["turn"] and
             type(bundle["observation_version"]) is str and bundle["observation_version"] == observation["observation_version"], "Invalid bundle binding")
    orders = bundle["orders"]
    _require(type(orders) is list and len(orders) <= 8, "Invalid orders")
    own = {u["id"]: u for u in observation["own_units"]}
    visible = {u["id"]: u for u in observation["enemies"]}
    seen, normalized = set(), []
    fields = {"WAIT": set(), "OBSERVE": set(), "MOVE": {"x", "y"}, "ENGAGE": {"target_id"}, "REPAIR": {"target_id"}}
    for order in orders:
        _require(type(order) is dict and type(order.get("unit_id")) is str and type(order.get("action")) is str, "Invalid order")
        uid, action = order["unit_id"], order["action"]
        _require(uid in own and uid not in seen and action in fields and set(order) == {"unit_id", "action"} | fields.get(action, set()), "Invalid order")
        seen.add(uid)
        unit, stats = own[uid], state["config"]["unit_stats"][own[uid]["kind"]]
        if action == "MOVE":
            _require(_number(order["x"]) and _number(order["y"]) and _distance(unit, order) <= stats["speed"] + 1e-12, "Invalid order")
        if action in {"ENGAGE", "REPAIR"}:
            _require(type(order["target_id"]) is str, "Invalid order")
            targets = visible if action == "ENGAGE" else own
            target = targets.get(order["target_id"])
            _require(target is not None, "Invalid order")
            if action == "ENGAGE":
                _require(stats["damage"] > 0 and _distance(unit, target) <= stats["reach"] + 1e-12, "Invalid order")
            else:
                _require(stats["repair"] > 0 and target["id"] != uid and target["hp"] < target["max_hp"] and
                         _distance(unit, target) <= stats["repair_reach"] + 1e-12 and observation["material"] > 0, "Invalid order")
        normalized.append(copy.deepcopy(order))
    _require(sum(o["action"] != "WAIT" for o in normalized) <= state["config"]["command_points"], "Command budget exceeded")
    _require(sum(o["action"] == "REPAIR" for o in normalized) <= observation["material"], "Material budget exceeded")
    return {**bundle, "orders": sorted(normalized, key=lambda o: o["unit_id"])}


def step(state, orders_by_team):
    _state(state)
    _require(not state["ended"], "Match already ended")
    _require(type(orders_by_team) is dict and set(orders_by_team) == set(TEAMS), "Both teams must commit")
    accepted = {team: _admit(state, team, orders_by_team[team]) for team in TEAMS}
    result = copy.deepcopy(state)
    result["turn"] += 1
    result["last_events"] = {t: [] for t in TEAMS}
    units = {u["id"]: u for u in result["units"]}
    orders = [o for team in TEAMS for o in accepted[team]["orders"]]
    for order in orders:
        unit = units[order["unit_id"]]
        if order["action"] == "MOVE":
            unit["x"], unit["y"] = round(order["x"], 12), round(order["y"], 12)
        elif order["action"] == "OBSERVE":
            unit["scan_until"] = result["turn"]
    incoming = {}
    for order in orders:
        if order["action"] != "ENGAGE":
            continue
        unit, target = units[order["unit_id"]], units[order["target_id"]]
        stats = _stats(result, unit)
        if not _visible(result, unit["team"], target) or _distance(unit, target) > stats["reach"] + 1e-12:
            result["last_events"][unit["team"]].append(dict(unit_id=unit["id"], action="ENGAGE", available=False))
            continue
        probability = min(.95, max(.15, stats["accuracy"] - _stats(result, target)["evasion"]))
        key = [state["seed"], result["turn"], unit["id"], target["id"]]
        draw = int(_digest(key)[:13], 16) / 16**13
        damage = stats["damage"] if draw < probability else 0
        incoming[target["id"]] = incoming.get(target["id"], 0) + damage
        result["last_events"][unit["team"]].append(dict(unit_id=unit["id"], action="ENGAGE", available=True, damage=damage))
    for uid, damage in incoming.items():
        units[uid]["hp"] = max(0, units[uid]["hp"] - damage)
    # Aggregate repairs by team+target before spending, avoiding unit-order preference.
    repairs = {}
    for order in orders:
        if order["action"] == "REPAIR":
            unit, target = units[order["unit_id"]], units[order["target_id"]]
            if unit["hp"] > 0 and target["hp"] > 0 and _distance(unit, target) <= _stats(result, unit)["repair_reach"] + 1e-12:
                repairs.setdefault((unit["team"], target["id"]), []).append(_stats(result, unit)["repair"])
    for (team, uid), amounts in sorted(repairs.items()):
        missing = _stats(result, units[uid])["hp"] - units[uid]["hp"]
        for amount in sorted(amounts, reverse=True):
            restored = min(amount, missing)
            if restored > 0:
                units[uid]["hp"] += restored
                missing -= restored
                result["materials"][team] -= 1
    present = {u["team"] for u in units.values() if u["hp"] > 0 and _stats(result, u)["captures"] and
               _distance(u, result["config"]["objective"]) <= result["config"]["objective"]["radius"] + 1e-12}
    if len(present) == 1:
        result["scores"][present.pop()] += 1
    if max(result["scores"].values()) >= result["config"]["score_target"] or result["turn"] >= result["config"]["horizon"]:
        result["ended"] = True
        a, b = result["scores"]["A"], result["scores"]["B"]
        result["winner"] = "draw" if a == b else "A" if a > b else "B"
    result["audit"].append(dict(orders=accepted))
    result["audit"][-1]["audit_hash"] = audit_hash(result)
    return result


def export_replay(state):
    _state(state)
    return copy.deepcopy(dict(version=VERSION, seed=state["seed"], config=state["config"],
                              initial_hash=state["initial_hash"], turns=state["audit"]))


def replay(record):
    _require(type(record) is dict and set(record) == {"version", "seed", "config", "initial_hash", "turns"} and record["version"] == VERSION, "Invalid replay")
    _require(type(record["turns"]) is list and len(record["turns"]) <= 60, "Invalid replay length")
    state = reset(record["seed"], record["config"])
    _require(state["initial_hash"] == record["initial_hash"], "Replay initial hash mismatch")
    for tick in record["turns"]:
        _require(type(tick) is dict and set(tick) == {"orders", "audit_hash"}, "Invalid replay turn")
        state = step(state, tick["orders"])
        _require(audit_hash(state) == tick["audit_hash"], "Replay audit mismatch")
    return state


def baseline_policy(observation, style="objective", parameters=None):
    """Deterministic greedy toy policy. Its only game input is its own projection."""
    _require(type(style) is str and style in STYLES, "Invalid policy style")
    supplied = {} if parameters is None else parameters
    validate_parameters(supplied)
    params = {**STYLES[style], **supplied}
    candidates = []
    for unit in observation["own_units"]:
        stats = observation["unit_stats"][unit["kind"]]
        allies = [u for u in observation["own_units"] if u["id"] != unit["id"] and
                  u["hp"] / u["max_hp"] <= params["repair_threshold"] and u["hp"] < u["max_hp"] and _distance(unit, u) <= stats["repair_reach"] + 1e-12]
        enemies = [u for u in observation["enemies"] if _distance(unit, u) <= stats["reach"] + 1e-12]
        order = dict(unit_id=unit["id"])
        if stats["repair"] and allies and observation["material"] > 0:
            target = min(allies, key=lambda u: (u["hp"] / u["max_hp"], u["id"]))
            order.update(action="REPAIR", target_id=target["id"])
            priority = 1 + params["repair_threshold"]
        elif stats["damage"] and enemies:
            target = min(enemies, key=lambda u: (u["hp"], u["id"]))
            order.update(action="ENGAGE", target_id=target["id"])
            priority = 1 + params["aggression"]
        elif unit["kind"] == "scout" and observation["turn"] % 3 == 0:
            order.update(action="OBSERVE")
            priority = params["scout_bias"]
        else:
            objective = observation["objective"]
            distance = _distance(unit, objective)
            if distance <= objective["radius"] * .5:
                continue
            scale = min(stats["speed"], distance) / distance
            order.update(action="MOVE", x=unit["x"] + (objective["x"] - unit["x"]) * scale,
                         y=unit["y"] + (objective["y"] - unit["y"]) * scale)
            priority = params["objective_weight"] + (.2 if stats["captures"] else 0.)
        candidates.append((priority, unit["id"], order))
    selected, repairs = [], 0
    for _, _, order in sorted(candidates, key=lambda item: (-item[0], item[1])):
        if order["action"] == "REPAIR":
            if repairs >= observation["material"]:
                continue
            repairs += 1
        selected.append(order)
        if len(selected) >= observation["command_points"]:
            break
    return dict(version=VERSION, team=observation["team"], turn=observation["turn"],
                observation_version=observation["observation_version"], orders=selected)
