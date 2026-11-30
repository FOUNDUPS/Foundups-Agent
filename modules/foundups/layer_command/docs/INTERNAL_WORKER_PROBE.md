# Internal AI generation and measured review

012 asked to test with internal AI and explicitly permitted Hermes/OpenClaw.
This supervised slice uses resident Qwen3.5-4B for generation and local review,
the existing referee for measurement, and one actual Hermes/Qwen/OpenRouter
invocation for advisory review. It introduces no model client or scheduler.
Gemma is not claimed resident or qualified. OpenClaw was not invoked live here;
the executed agent framework is public Hermes through the existing native owner.

The new prototype WRE skill, layer-command-role-priority-probe, was loaded by
WRESkillsLoader. Qwen selected one adjacent role_order swap: armor, rover,
support, scout. Base policy and scout action remained fixed. The existing
commander laboratory ran three profiles: legacy INITIAL, unchanged parent and
the local candidate, against four fixed references on both sides.

| Public development suite | Games | Candidate minus parent | Candidate minus fixed control | Changed parent/candidate trajectories |
|---|---:|---:|---:|---:|
| 99301, 99302 | 48 | 0 | 0 | 16/16 |
| Predeclared fresh check: 99303, 99304 | 48 | -0.28125 | -0.15625 | 16/16 |

The independently authored game/controller verifier checked all 96 games.
The policy changed behavior but showed no reliable improvement; no candidate
was retained. These are public development trials, not sealed hold-outs.
The kernel report's scripted-controller attribution describes execution of
supplied profiles; the outer receipt binds genuine local model generation.

Hermes incorrectly inferred no behavioral divergence from tied scores. The
first local critique identified the trajectory contradiction but then invented
a positive gain. Both raw narratives remain unaccepted evidence. No paid retry
was made. The new review_metrics helper accepts only exact numeric fields:
context count, changed count, two gains and outcome. It derives expectations
from already verified profile metrics, rejects contradictory/extra claims and
does not authenticate replays or grant retention authority.

A real local review using this contract correctly returned UNCHANGED for the
first suite and WORSE for the fresh suite. All three local worker generations
reported 2,476 tokens; Hermes reported 1,345 tokens and USD0.00056505 provider
cost. Its separate conservative debit was USD0.02530320. The original second
ledger now records 8/12 invocations used, 4 remaining, USD0.20242560 conservative
cumulative debit, no pending effect/halt. Every prior invocation is preserved;
the original 24-call allowance remains closed.

Four root research observations, plus each game run's own observation, use
existing WRE PatternMemory. The second local task consumed the first actual
WRE event. Source snapshots, scripts, requests, responses, model usage,
negative reviews, replay checks and ledger copies are bound by the
[receipt](INTERNAL_WORKER_RECEIPT_20261103.json).

The role-priority recipe and numeric review helper are implemented and exercised
as a supervised probe. The existing recursive CLI still runs the scout skill
and defaults local; it does not yet dispatch this second skill automatically.
Next small layer: connect the registered priority skill and numeric acceptance
to that same bounded runner, preserving fixed controls and source lineage.
The first isolated prerequisite is now complete:
[pure adjacent-swap admission](PRIORITY_ADMISSION.md), locally generated and
repaired against an independent exhaustive oracle. Runner integration remains next.
