# Layer Command game design

Current direction,2026-11-05: a regional RTS with simultaneous turn resolution,
production and a pixel spectator view. The single-circle fixture is superseded
as the product target. [Regional prototype](REGIONAL_PROTOTYPE.md) owns implemented
rules; its [receipt](REGIONAL_RECEIPT_20261105.json) owns evidence and limits.

## Product loop

Two commanders develop a force and establish control across several districts.
Credits, workshop slots, upgrades, production delays and replacements compete
with commitments. Squads occupy territory, drones provide information and
bounded game coverage, while armor and support batteries have separate roles.
Neither aerial observation nor rear support substitutes for ground occupation.

The first regional layer implements three contested districts, two fixed home
workshops, six unit categories, a conserved economy and72 shared phases. Finite
initial reserves are reinforced through timed builds. Controllers act from their
own observations while the spectator sees both teams. The requested protected-
link category is rare and expensive as a fictional game tradeoff.

## Region, information and clock

Movement uses continuous coordinates, not a fixed movement lattice. Polygon
districts represent territory. The current synthetic map is not an Earth combat
simulation. The existing [Earth integration](EARTH_MAP_INTEGRATION.md) eventually
supplies a pinned geographic scenario. Public geography is separate from force
dispositions and ownership. Total War informs campaign/encounter separation;
RTS production games inform investment, queues, capacity and reinforcements.

Both teams commit before one shared phase resolves. Rendering and playback
speed cannot change game time, unit availability, credits, observations or
outcomes. Phases are not assigned real manufacturing or combat durations.
Ground movement stays possible under contested coverage. No universal clearing
sequence or success formula is inferred from current warfare.

## Next validated layers

First freeze regional policy evaluation with paired sides, source snapshots,
fixed controls, privacy and independent replays. Then implement one construction-
site ledger, followed separately by component inventory/logistics, report delay,
authored terrain and a saved Earth scenario. Physical combat, extra altitude
bands, asymmetric modes and an embodied shooter need separate design and tests.

## Preserved research

The [old RSI arena](RSI_LAB.md) remains a frozen four-role, one-objective benchmark.
Its campaigns, retained policy and numerical values remain evidence only for that
fixture. The [observation map](MAP_DEMO.md) remains a separate coverage/report
experiment. Neither establishes regional balance, physical realism or enjoyment.
