"""Conservation, admission timing and visibility for the authored resource lab."""

from copy import deepcopy

import pytest

from modules.foundups.layer_command.src import region, terrain_economy as terrain


def orders(state, production=None):
    match = state["match"]
    result = {}
    for team in region.TEAMS:
        observed = region.observe(match, team)
        result[team] = {
            "version": region.VERSION, "team": team, "tick": match["tick"],
            "observation_version": observed["observation_version"],
            "moves": [], "production": (production or {}).get(team),
        }
    return result


def city(state):
    return next(district for district in state["match"]["sectors"] if district["id"] == "center")


def test_owned_city_yields_finite_credits_and_transfer_keeps_depletion():
    state = terrain.reset("terrain-city")
    city(state)["owner"] = "A"
    before = deepcopy(state)
    state = terrain.step(state, orders(state))
    assert before["remaining"]["center"] == 40
    assert state["remaining"]["center"] == 38
    assert state["match"]["economy"]["A"]["earned"] == 5  # Base 2, ownership 1, terrain 2.
    assert state["match"]["economy"]["B"]["earned"] == 2
    city(state)["owner"] = "B"
    for _ in range(20):
        state = terrain.step(state, orders(state))
    assert state["remaining"]["center"] == 0
    assert state["harvested"] == {"A": 2, "B": 38}


def test_contested_and_unclaimed_districts_yield_nothing():
    state = terrain.reset("terrain-contest")
    city(state)["owner"] = "A"
    for team in region.TEAMS:
        unit = next(unit for unit in state["match"]["units"] if unit["team"] == team)
        unit.update(x=.5, y=.5)
    remaining = state["remaining"].copy()
    state = terrain.step(state, orders(state))
    assert city(state)["contested"]
    assert state["remaining"] == remaining
    assert state["harvested"] == {"A": 0, "B": 0}


def test_harvest_cannot_fund_an_order_before_admission():
    state = terrain.reset("terrain-admission")
    city(state)["owner"] = "A"
    state["match"]["economy"]["A"].update(available=5, spent=55)
    before = deepcopy(state)
    with pytest.raises(ValueError, match="Insufficient build credits"):
        terrain.step(state, orders(state, {"A": {"action": "build", "kind": "scout"}}))
    assert state == before
    state = terrain.step(state, orders(state))
    assert state["match"]["economy"]["A"]["available"] == 10
    state = terrain.step(state, orders(state, {"A": {"action": "build", "kind": "scout"}}))
    assert state["match"]["economy"]["A"]["reserved"] == 6


def test_terrain_views_are_detached_and_hide_opponent_stock():
    state = terrain.reset("terrain-view")
    city(state)["owner"] = "A"
    state = terrain.step(state, orders(state))
    for scope, expected in (("A", 38), ("B", None), ("regional_spectator", 38)):
        view = terrain.terrain_view(state, scope)
        center = next(row for row in view if row["district"] == "center")
        assert center.get("remaining") == expected
        assert center["kind"] == "city"
        center["remaining"] = 0
    assert state["remaining"]["center"] == 38
    state["remaining"]["center"] += 1
    with pytest.raises(ValueError, match="Terrain stock conservation"):
        terrain.step(state, orders(state))


def test_full_match_credits_equal_stock_consumed():
    state = terrain.reset("terrain-full-match")
    start_stock = sum(state["remaining"].values())
    ordinary_income = dict.fromkeys(region.TEAMS, 0)
    while not state["match"]["ended"]:
        match = state["match"]
        bundles = {
            team: region.controller(region.observe(match, team), region.DEFAULT)
            for team in region.TEAMS
        }
        state = terrain.step(state, bundles)
        for team in region.TEAMS:
            ordinary_income[team] += 2 + sum(
                district["owner"] == team and district["home"] is None and not district["contested"]
                for district in state["match"]["sectors"]
            )
            account = state["match"]["economy"][team]
            assert account["earned"] == ordinary_income[team] + state["harvested"][team]
            assert account["initial"] + account["earned"] == sum(
                account[key] for key in ("available", "reserved", "spent")
            )
    assert 0 < sum(state["harvested"].values()) <= start_stock
    assert sum(state["remaining"].values()) + sum(state["harvested"].values()) == start_stock
