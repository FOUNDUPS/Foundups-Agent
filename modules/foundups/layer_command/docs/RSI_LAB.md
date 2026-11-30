# Layer Command recursive policy laboratory

012 selected this game as an RSI experiment on 2026-11-02. The implemented
first layer is a headless fictional arena plus a bounded propose → play →
evaluate → reflect → test loop. This tests a recursive procedure without
requiring a complete RTS, campaign or shooter first.

Follow-up direction selects a persistent native-model campaign, documented in
[campaign runner](CAMPAIGN_RUNNER.md). It carries an incumbent between batches,
allocates fresh comparisons and preserves aggregate call/token/USD/time bounds.
The two-generation experiment below remains a separate earlier control; its
INITIAL-only behavior does not describe the newer campaign's retention.

The existing geographic PWA remains a separate observation demonstration.
The arena is headless and has no browser connection yet. Its normalized
geometry is independent of nation size, Earth rendering, real units and time.

## Roles and authority

| Role | Current implementation |
|---|---|
| Product objective | 012's game/RSI direction; frozen experiment contract |
| Higher-level proposer | Guarded OpenRouter advisory adapter, or explicitly labeled scripted control |
| Team commanders | Four small parameterized policy styles, evaluated on both sides |
| Unit controllers | Deterministic policies consume only their team's current observation |
| Referee | Pure arena module admits both batches against the same pre-turn state |
| Auditor | Fixed pairing, replay verification, privacy/resource tests, independent held-outs |
| Reflective critic | Separate advisory context; may veto, cannot approve a failed experiment |
| Research memory | Existing WRE PatternMemory in the new run directory only |
| Production admission | Existing signed WRE/OpenClaw/Hermes owners; no new authority here |

These policies are scripted programs. No model-weight training is implemented.
An external model proposes bounded policy data at generation boundaries, not
one paid request per unit per turn. A model's reflection is a hypothesis; the
evaluator supplies measured results. Code construction by native workers is a
later gate, distinct from tuning this fixed engine's policy parameters.

## Smallest engine and spatial contract

Arena version: layer-command-arena-1. Points use normalized x/y in [0,1].
Movement has an Euclidean budget and rounds destinations to 12 decimal places.
Paths may cross and point pieces may overlap. One circular objective controls
score. There is no movement grid, terrain engine or conversion to kilometres.

| Fictional piece | Draft cost | HP | Role |
|---|---:|---:|---|
| Armor | 8 | 14 | Expensive, slow capture/engagement piece |
| Rover | 4 | 8 | Faster capture/engagement piece |
| Scout | 3 | 4 | Unarmed sensing/temporary observation boost |
| Support | 4 | 6 | Unarmed repair using finite material |

Default draft costs 19 of 20 available points per side. Drafts can be configured
before freezing an experiment, with at most eight pieces per team. There is no
income, midmatch production or reinforcement yet. Costs/HP/speeds/accuracy are
authored toy hypotheses, not real procurement or weapon values.

One order per owned piece, at most three non-WAIT commands per team. Actions:
WAIT, MOVE, OBSERVE, ENGAGE, REPAIR. The referee admits against a common snapshot,
moves/observes, resolves simultaneous damage, repairs with surviving support,
then scores uncontested presence. Reach/visibility are rechecked after movement.
Eight points or the 60-turn cap ends a default match; equal scores draw.
Seeded hash draws determine toy hits. Six finite repair materials per side.

The older sentinel/recon/tractor, 50-turn full-game proposal remains a distinct
design hypothesis. This small arena does not silently qualify that acceptance
set or the planned air bands, reports, campaign and FPS. Its successful matches
establish a research kernel, not the complete product's PoC gate.

## Recursive evaluation

Before any proposal, contract.json freezes the referee/evaluator source hashes,
rules/configuration, objective, schedules and fitness. A proposal has exactly
policy and reflection. The policy has one style and four finite numbers [0,1]:
objective_weight, aggression, repair_threshold and scout_bias. Full parameters
override style defaults. Unknown fields, executable text, nonfinite numbers,
booleans-as-numbers and duplicate JSON keys are rejected.

1. Evaluate the initial policy against four fixed reference policies on two
   training seeds, playing both A and B for every opponent/seed.
2. Request one candidate. Repeat the identical training schedule. Require at
   least +0.025 mean win/draw fitness; ties retain the incumbent.
3. Test a qualifying candidate against its incumbent on that generation's
   separate validation seeds. Require the same minimum gain. Each generation
   has a different validation batch.
4. Repeat at most twice, feeding only development outcomes to the next proposal.
5. A separate model context can challenge the development conclusion.
6. Stop proposing. Evaluate the final local candidate and original policy on
   four final seeds exactly once. A negative final gain rejects selection.
   A zero gain is nonregression, never evidence of positive generalization.

Fitness is win=1, draw=0.5, loss=0; scenarios/opponents/sides have equal weight.
Test seeds and referee state are withheld from model prompts, not protected by
an OS sandbox. This is a small fixed-suite experiment, without statistical
confidence or proof of broad strength. Fresh experiments need fresh test cases;
repeatedly optimizing this published suite would overfit it.

Every completed match retains orders, hashes and final state. Replay reconstructs
all turns. The balance audit records draw rate, match length and surviving
draft cost. Those metrics may inspire a later cost/rule proposal; they cannot
change the frozen fitness or current rules. Rule balancing needs its own
baseline, content version and acceptance tests.

## Running locally

No additional package/model download is required for the scripted control:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -B -m modules.foundups.layer_command.src.experiment --provider scripted --output C:/Temp/layer-command-run-001
```

The output must be a new directory; existing evidence is never overwritten.
Run from the repository root. Use its vetted interpreter for owner integration.
Read report.json, contract.json, replays/ and the isolated pattern_memory.db.
Default bounds are two generations, three model invocations of at most 1,024
output tokens, 60 seconds per bridge process, and a 300-second experiment cap.
The existing provider owner may make up to three HTTP attempts per invocation;
that is not a claim of three total network requests. Unknown accounting stops
further calls. There is no independently enforced dollar ceiling in this adapter.

The guarded provider entry point is explicit:

```powershell
python -B -m modules.foundups.layer_command.src.experiment --provider openrouter --model <admitted-principal-model> --output C:/Temp/layer-command-live-001
```

It consumes the existing advisory owner, including redaction and signed model
topology checks. A model name and a present key do not satisfy that owner.
See [runtime integration](RSI_RUNTIME_INTEGRATION.md) for the actual launch
diagnostic and the separate native OpenClaw/Hermes admission path. No fallback
transport, shared profile edit or dormant client activation is provided.

## WRE and WSP connection

The runner uses existing PatternMemory.record_learning_event with an explicit
run-local database, then closes it. It records an observation, not a successful
skill outcome or promoted variation. Shared skill memory remains untouched.
Each invocation starts from INITIAL. Stored research events are not consumed to
initialize later runs; reopening the database proves persistence, not retained
cross-run improvement. A later-use/control/rollback experiment remains required.
The existing held-out recursive gate still requires genuine verifier/ratchet/
runtime bindings and CURRENT Holo evidence. This checkout's UNKNOWN freshness
and index gap do not satisfy it. The root RSI roadmap's G1–G5/R15 gates remain
separate. No scheduler or unattended service is introduced.

WSP00/15/22/34/48/50/60/77/97/109 govern this bounded experiment. Manual engine
implementation was needed because no existing game referee matched the selected
continuous arena. Existing WRE memory and guarded provider owners are reused.

## Next measured layers

- Authenticate the current model/work/budget/verifier inputs through the existing
  native owner and run one confined proposal. Preserve rejected output as evidence.
- Freeze independent software tasks before allowing native agents to propose
  source patches; compare baseline/candidate tests without exposing the verifier.
- Add a replay viewer to the geographic PWA, then test one added unit or rule.
- Evaluate cost/rule changes separately from policies. Preserve a frozen league,
  original objectives, provenance, resource conservation and rollback.

Research automation is a means to test game mechanics. Claims about fun,
retention, realism or autonomous software improvement need separate evidence.

Primary runtime references checked on this date: [OpenRouter structured
outputs](https://openrouter.ai/docs/guides/features/structured-outputs),
[provider routing](https://openrouter.ai/docs/guides/routing/provider-selection),
[OpenClaw gateway](https://docs.openclaw.ai/gateway/openai-http-api) and
[Hermes upstream](https://github.com/NousResearch/hermes-agent). Their documented
capabilities do not establish this task's installed runtime or admission state.
