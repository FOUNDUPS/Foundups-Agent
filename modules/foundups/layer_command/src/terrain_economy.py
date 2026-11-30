"""Finite resources for an authored board in the regional game lab."""

from dataclasses import dataclass

from . import region

VERSION = "layer-command-terrain-economy-1"


@dataclass(frozen=True)
class ResourceSpec:
    stock: int
    per_phase: int


RESOURCES = {
    "field": ResourceSpec(24, 1),
    "woodlot": ResourceSpec(18, 1),
    "hedgerow": ResourceSpec(12, 1),
    "town": ResourceSpec(32, 2),
    "city": ResourceSpec(40, 2),
}
LAND_COVER = {
    "west-north": "field", "north": "woodlot", "east-north": "field",
    "west-center": "town", "center": "city", "east-center": "town",
    "west-south": "hedgerow", "south": "field", "east-south": "hedgerow",
}


def reset(seed):
    """Start with the regional referee and a fresh fictional resource stock."""
    match = region.reset(seed)
    region.require(set(LAND_COVER) == set(region.FRONT), "Terrain layout mismatch")
    return {
        "version": VERSION,
        "match": match,
        "remaining": {key: RESOURCES[kind].stock for key, kind in LAND_COVER.items()},
        "harvested": dict.fromkeys(region.TEAMS, 0),
    }


def _validate_resources(state):
    region.require(state.get("version") == VERSION, "Invalid terrain economy version")
    remaining = state["remaining"]
    harvested = state["harvested"]
    region.require(set(remaining) == set(LAND_COVER), "Invalid terrain districts")
    region.require(
        all(type(remaining[key]) is int and 0 <= remaining[key] <= RESOURCES[kind].stock
            for key, kind in LAND_COVER.items()),
        "Invalid terrain stock",
    )
    region.require(
        set(harvested) == set(region.TEAMS)
        and all(type(amount) is int and amount >= 0 for amount in harvested.values()),
        "Invalid terrain earnings",
    )
    capacity = sum(RESOURCES[kind].stock for kind in LAND_COVER.values())
    region.require(
        sum(remaining.values()) + sum(harvested.values()) == capacity,
        "Terrain stock conservation failed",
    )


def step(state, bundles):
    """Resolve normal regional orders before settling this phase's terrain yield."""
    _validate_resources(state)
    match = region.step(state["match"], bundles)
    remaining = state["remaining"].copy()
    harvested = state["harvested"].copy()
    for district in match["sectors"]:
        key, owner = district["id"], district["owner"]
        if key not in LAND_COVER or owner is None or district["contested"]:
            continue
        amount = min(remaining[key], RESOURCES[LAND_COVER[key]].per_phase)
        remaining[key] -= amount
        harvested[owner] += amount
        account = match["economy"][owner]
        account["earned"] += amount
        account["available"] += amount
    result = {"version": VERSION, "match": match, "remaining": remaining, "harvested": harvested}
    _validate_resources(result)
    return result


def terrain_view(state, perspective):
    """Show public land cover and stock information for the admitted scope."""
    region.require(
        perspective in (*region.TEAMS, "regional_spectator"),
        "Explicit terrain perspective required",
    )
    _validate_resources(state)
    rows = []
    for district in state["match"]["sectors"]:
        key = district["id"]
        if key not in LAND_COVER:
            continue
        kind = LAND_COVER[key]
        spec = RESOURCES[kind]
        row = {"district": key, "kind": kind, "capacity": spec.stock, "yield": spec.per_phase}
        if perspective == "regional_spectator" or district["owner"] == perspective:
            row["remaining"] = state["remaining"][key]
        rows.append(row)
    return rows
