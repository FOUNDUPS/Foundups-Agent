# Finite resources on an authored board

2026-11-10 JST. The existing nine-district regional map has a headless terrain
economy experiment. It uses the same referee, orders and credit accounts as
the regional prototype. Land cover is authored in normalized game space.

| Land cover | Starting stock | Credits per eligible phase |
| --- | ---: | ---: |
| Field | 24 | 1 |
| Woodlot | 18 | 1 |
| Hedgerow | 12 | 1 |
| Town | 32 | 2 |
| City | 40 | 2 |

Each eligible phase removes stock from an owned, uncontested district and
credits its owner after the referee resolves orders. Credits enter the same
account as ordinary regional income and can fund orders from the following
phase. Depletion follows the district through changes of ownership. Total
remaining stock and cumulative extraction always equal starting stock.

The representative 72-phase match paid 68 credits to each faction and
left 82 of the starting 218 credits on the board. Replaying the saved
orders reproduced all 73 state hashes.

Team terrain views show public land cover, starting capacity and yield rules.
Only the owner and referee receive a district's remaining stock. The headless
adapter runs through `reset(seed)`, `step(state, bundles)` and
`terrain_view(state, perspective)`. The coach preview still plays the
regional ruleset. Physical terrain damage is a separate state transition.

## Campaign atlas and scenario maps

[FoundUps Earth](EARTH_MAP_INTEGRATION.md) supplies the campaign atlas
boundary. Each match selects a versioned scenario. An atlas entry can
reference a coarse public-domain outline and open an authored game board.
The board owns its map features, game resources and construction state.
Scenarios can also stand on their own. Pin the scenario identity, rules
version and source provenance so that a replay can reconstruct the board.

The existing Atlas already uses [Natural Earth](../frontend/data/README.md)
country outlines. Google Maps restricts extraction and creating content
from its map data. Use independently licensed geography for atlas assets
and authored terrain for the fictional scenarios.
[Google Maps Platform terms](https://cloud.google.com/maps-platform/terms#3-license).

The construction ledger is the next join for fictional defensive pieces and
workshops. Build progress should spend the same account. A completed piece
has a location, an owner and persistent game integrity. The referee owns the
integrity transition, and team views expose only admitted information.
Surviving squads can carry an experience counter on the match clock.
Structure integrity, experience, road movement and day/night each need a
separate replay test before joining the game.
