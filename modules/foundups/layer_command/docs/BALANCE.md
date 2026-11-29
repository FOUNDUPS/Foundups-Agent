# Layer Command tuning hypotheses

Current2026-11-05 product values are the fictional credits/phases/cohesion in
[the regional contract](REGIONAL_PROTOTYPE.md). They pass scoped invariants, not
balance or physical-realism validation. The following earlier roster/draft is
historical and does not govern regional production or squad occupation.

Status: **full-game values untested; separate toy RSI arena simulated**,
2026-11-02 JST. 012 rejected the fixed-grid model. Spatial values from that
proposal are superseded; they are not reinterpreted as degrees or metres.

The implemented [RSI arena](RSI_LAB.md) has its own armor/rover/scout/support
rules, finite draft budget and measured match logs. Its cost/HP values are toy
hypotheses. Those results do not validate the older table below, real-world
performance, player enjoyment or automatic cost balancing. Policies compete
under frozen rules; rule/cost changes require a separate evaluated experiment.

## Retained nonspatial draft

The proposed first encounter retains one rover, sentinel, recon and tractor
per team. Nominal cost is a future roster valuation, not a purchase mechanic.

| Role | Band | Nominal cost | Max HP | Accuracy | Evasion | Damage | Candidate legal target bands |
|---|---|---:|---:|---:|---:|---:|---|
| Rover | GROUND | 4 | 8 | 0.75 | 0.10 | 3 | GROUND |
| Sentinel | GROUND | 5 | 10 | 0.75 | 0.00 | 3 | GROUND, HEAVY |
| Recon | HEAVY | 4 | 4 | 0.00 | 0.25 | 0 | Unarmed |
| Tractor | GROUND | 4 | 8 | 0.00 | 0.00 | 0 | Unarmed |

Draft totals remain 17 nominal cost and 30 HP. They are hypotheses, not
measured balance. Only rover/sentinel can score or contest. The local
geographic observation demo has no HP, attack, repair or objective score.

| Nonspatial proposal | Starting hypothesis |
|---|---|
| Command allowance | Three non-WAIT primary orders per team/turn |
| Repair material | Six finite units per team; no income in first encounter |
| Repair | Up to two HP for one material when HP is actually restored |
| Victory / cap | Eight uncontested objective points; score before turn-50 cap |
| Production/reinforcement | Absent from first combat proof |

## Spatial decisions still required

Movement speed, visible/attack/repair reach, unit footprint, path conflicts,
spawn positions and objective geometry must be chosen under
LAYER_COMMAND_SPATIAL_CONTRACT_PHASE1. They use an explicit continuous game
coordinate frame with deterministic precision. No cell, Manhattan-distance,
cardinal-step or one-unit-per-tile rule remains active.

Geographic bounds describe the region's extent. Screen pixels describe the
view. Neither supplies calibrated physical combat units. The observation
demo's normalized patrol/sensing values are illustrative and cannot establish
combat range, terrain performance or balance.

The former earliest-win-turn calculation depended on fixed integer starts
and moves and is withdrawn. A replacement pacing claim requires the new
geometry plus actual scenario tests.

## Chance and repair arithmetic proposals

For an admitted attack whose geometric availability is still valid:

    clamp(lo, hi, x) = min(hi, max(lo, x))
    p_hit = clamp(0.15, 0.95, accuracy - evasion - cover_penalty)
    hit iff u < p_hit, with u in [0,1)
    incoming damage = sum of valid simultaneous hit damage
    hp_after = max(0, hp_before - incoming damage)

Band legality and target availability are checked first; clamping never arms
an unarmed unit or makes a hidden target legal. Cover remains a separate
unimplemented game-content decision. Reject invalid, nonfinite and out-of-range
configuration values. Bind exact authoritative numeric representation before
claiming deterministic combat.

An illustrative sentinel/recon attempt has p_hit = 0.75 - 0.25 = 0.50.
A draw of 0.42 hits for three HP; 0.50 misses under the strict comparison.
This is arithmetic on fictional values, not drone effectiveness data.
Whether an attempt is in range remains unspecified until the spatial gate.

A surviving tractor restoring a surviving rover from seven to eight HP restores
one HP and spends one material; from five it restores two. Six material yields
at most twelve restored HP, with no resurrection or self-repair. This accounting
bound survives the map change; geometric eligibility does not.

## Later roster hypotheses

| Role | Band | Cost | HP | Accuracy | Evasion | Damage | Proposed purpose |
|---|---|---:|---:|---:|---:|---:|---|
| Interceptor | UPPER | 6 | 6 | 0.80 | 0.20 | 4 | Abstract air contest |
| Heavy drone | HEAVY | 7 | 8 | 0.65 | 0.05 | 5 | Expensive game effect piece |
| Disposable drone | LOW | 3 | 2 | 0.70 | 0.25 | 5 | One-use synthetic piece |
| Command relay | GROUND | 7 | 12 | 0.00 | 0.00 | 0 | Command-support experiment |

All movement, reach, effects and legal interactions require separate contracts.
No role becomes a capturer by default. Add one role at a time after the first
encounter; do not import real equipment performance or emplacement patterns.

## Evaluation plan

First freeze geometry and test continuous bounds, fractional positions,
crossing/overlap cases, observation footprints, private projections, command
limits, simultaneous destruction, repair accounting and objective membership.
Then prove replay equality before comparing policies.

Compare frozen objective, observation and preservation styles on paired sides,
seeds and held-out footprints. Record matchup results, score/length, contact
ages, fallback rates, resource use and compute budgets. Preserve paired trials
when estimating uncertainty. No matchup experiment has run for the full game.

The prior proposed four-policy schedule can still use 100 seeds per unordered
pair including self-pairs: ten pairs × 100 seeds × two assignments = 2,000
candidate matches. It is an unexecuted plan, not an acceptance result.
Pacing/draw/side-advantage targets must be re-frozen after spatial selection.

Game-theory matrices can reveal cycles; they do not prove enjoyment or a
universally superior policy. [Research](RESEARCH.md) and
[systems expansion](SYSTEMS_EXPANSION.md) explain those limits. The current
public conflict context supplies no numerical combat calibration.
