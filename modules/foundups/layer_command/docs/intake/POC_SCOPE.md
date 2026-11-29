# Layer Command PoC scope

2026-11-05 supersession: the first product layer now follows [regional control
and production](../REGIONAL_PROTOTYPE.md), with multiple districts and squads.
The old fixed-roster/single-zone/no-economy proposal below is preserved as earlier
design history, not current acceptance. The current gate is a conserved regional
kernel and independently qualified evaluation, followed by construction sites.

Status: **full-game proof specified; smaller RSI arena implemented**. The latest spatial direction is a
selected geographic region with continuous positions and declared geometric
objectives. The earlier fixed-board proposal is superseded.

## Before the combat proof

LAYER_COMMAND_SPATIAL_CONTRACT_PHASE1 must freeze coordinate/precision rules,
movement and path conflicts, unit footprints, observation/attack/repair reach,
spawn placement and objective membership. No old tile-distance value is an
implicit default. [Game design](../GAME_DESIGN.md) and
[Balance](../BALANCE.md) separate retained hypotheses from open spatial choices.

## Proposed minimum combat proof

- Two teams, one versioned geographic footprint and one geometric control zone.
- Fixed matching rover/sentinel/recon/tractor rosters; GROUND and HEAVY roles.
- Continuous movement without a visible or hidden movement lattice.
- Per-team observations, dated contacts and no referee/seed access.
- One primary order per unit, three non-WAIT orders per team per turn.
- Finite six-unit repair material, no production/reinforcement/economy.
- Simultaneous orders, deterministic resolution and a complete replay.
- Proposed eight objective points wins; score before comparing the turn-50 cap.

## Separate implemented component

The [RSI arena and bounded policy laboratory](../RSI_LAB.md) now run complete
60-turn-capped fictional matches using armor/rover/scout/support, a frozen
continuous spatial contract and budget-limited drafts. They record paired
development/final evaluations and replay evidence. This is a separate research
contract from the 50-turn roster/design above, not an automatic pass of it.
Live OpenRouter/native model execution and autonomous source improvement have
not been demonstrated by the scripted control experiment.

The [local geographic map demo](../MAP_DEMO.md) tests source-backed geography,
seeded regional selection, freely positioned scripted scouts, footprint coverage,
dated delivery and finite replacements. It has no combat, capture or victory.
Its 60-turn observation run does not pass this 50-turn encounter gate.

## Excluded

Upper/heavy attack/disposable pieces, additional air bands, hazards, terrain
combat effects, harvesting, production, campaign persistence, squad aggregation,
training runs, hosted models, public multiplayer, live data, RTS scheduling
and FPS controls. Coarse static geographic context is now included; real force
data and physical weapon models remain excluded.

## Proposed acceptance oracles

| Observable | Method | Oracle | Pass condition |
|---|---|---|---|
| Spatial consistency | Frozen fractional/boundary/path fixtures | Chosen continuous geometry contract | No snapping, undefined overlap or camera-dependent outcomes |
| Complete match | Run the admitted scenario and scripted baselines | Terminal rules and score log | Valid winner/draw by turn 50; invariants preserved |
| Reproducibility | Replay pinned inputs/orders | Canonical per-step digests | Every step and result matches |
| Private information | Same visible history with hidden-state variations | Observation and admission responses | No hidden-state leak or false contact refresh |
| Simultaneous effects | Path crossing, reciprocal attack, destroyed support | Independently frozen phase rules | Enumeration/submission order supplies no advantage |
| Resources | Invalid/order/repair edge cases | Integer command/material invariants | No unauthorized mutation, negative balance or free repeat effect |

Freeze meaningful tests before the kernel and independently evaluate held-outs.
The trust wedge remains a freely inspectable seeded encounter and causal replay;
a geographic viewer alone does not establish game quality.
