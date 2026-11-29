# Offline policy diagnostics

Status: **implemented offline development diagnostic; measured run independently
accepted**, 2026-11-03 JST.
[policy_diagnostics.py](../src/policy_diagnostics.py)
is a standalone, offline consumer of the existing research referee. It diagnoses
whether different policy data produce different accepted actions on one public
development suite. It does not generate, select or promote a policy.

The [native allocation is closed](AUTONOMOUS_CONTINUATION.md). This diagnostic
imports no native runtime, calls no provider, resumes no paid campaign and
changes no historical checkpoint, receipt or budget. All game values and spatial
rules remain fictional abstractions.

## What is compared

The current policy schema fully supplies `objective_weight`, `aggression`,
`repair_threshold` and `scout_bias`. The baseline merges those supplied values
over its style defaults, so changing only the style label does not change these
fully specified parameters. Distinct policy JSON digests therefore need not
mean distinct behavior.

Each policy plays the same context set: development seed × frozen reference
policy × candidate side A/B. References use each `arena.STYLES` parameter set.
The first supplied policy is the comparison baseline, rather than an inferred
winner. Every completed match must pass `experiment.verify_replay` before its
trajectory contributes evidence.

The signature uses the referee's **accepted joint orders**, from
`final_state.audit`, for both teams and every decision turn. Orders are sorted
by unit ID. It retains WAIT, action type, targets and destinations; MOVE numeric
spelling is normalized without changing coordinates. It excludes bundle
bindings, observation/version hashes, policy/style labels and the raw priority
list order. This removes serialization differences while preserving which
actions actually survived command admission. A changed priority that changes
the chosen actions remains observable.

`first_difference_turn` is zero-based and also detects different trajectory
lengths. Each context separately records `same_trajectory` and `matched_outcome`.
`matched_outcome` means **the same winner only**, including draw; it does not
compare final positions, hit points, scores or turn counts. Identical final
winners or mean fitness do not establish identical trajectories.
Matching trajectories on this finite suite do not establish global equivalence.
Groups are exact matches of the ordered context/signature suite, not policy
quality rankings or proof that an input parameter is universally inactive.

## API and default probes

```python
from modules.foundups.layer_command.src import policy_diagnostics

report = policy_diagnostics.run(
    new_outside_repository_directory,
    policies=None, development_seeds=None, wall_seconds=300, config=None,
)
```

`run` accepts 1–32 validated raw policies or named `{"id": ..., "policy": ...}`
rows with unique bounded IDs. `development_seeds` contains 1–16 distinct public
development integers; known laboratory validation/final seeds are rejected.
Callers must not relabel other sealed evaluation data as development data.
The wall limit is 1–300 seconds. Output must be a new directory outside the
repository. There is no resume, overwrite, model call or implicit campaign entry.

The default public probe set has 18 rows: `experiment.INITIAL`, a scripted
representative of an earlier native proposal, and 16 parameter corners. The
representative uses style aggressive and values `.55/.75/.3/.2` in parameter
order above; it is existing data, not a new model discovery. Default corners
use `.35/1` objective weight, `.1/1` aggression, `.25/.95` repair threshold and
`.05/1` scout bias. Default public seeds are **91001–91008**, with four reference
styles and both sides: 64 contexts per policy. These are development probes,
not fresh validation or withheld tests.

Additional exports are `default_probes()`, `canonical_trajectory(record)` and
`first_difference(left, right)`. The canonicalizer assumes the caller has first
verified the replay; `run` enforces that ordering.

```powershell
python -B -m modules.foundups.layer_command.src.policy_diagnostics --output C:/Temp/layer-command-diagnostic-001
```

Optional CLI arguments are `--policies <JSON-file>`, `--seeds <integers...>` and
`--wall-seconds <1..300>`. Policy input is limited to 64 KiB. A completed
development suite exits 0; an incomplete suite exits 2.

## Evidence, owner reuse and limits

`contract.json` freezes source hashes for the referee, experiment owner and
diagnostic, plus config, policy rows, public seeds, references, sides and wall
limit. Before the first match, `source-snapshot/` retains those three source files
and the matching contract; source bytes are checked against the frozen hashes.
A source change or replay failure makes the result incomplete. Replays are
retained separately. `report.json` includes status, completed match count,
policy/suite digests, mean fitness, per-context differences versus the first
policy, outcome agreement and complete-suite groups. Incomplete runs clear the
groups; a partial count is not a completed comparison. Provider calls and policy
selection/promotion remain zero/false.

The diagnostic reuses `experiment._record_wre`, which calls the existing
`PatternMemory.record_learning_event` owner with an explicit run-local
`pattern_memory.db`. It records a research observation and closes the connection.
It creates no shared memory write, skill outcome, variation, promotion, second
scheduler or authority. This is separate from historical native-campaign
backfill, whose source/checkpoint/report joins remain owned by `campaign_memory`.

The bounded local Codex implementation was selected because the new diagnostic
and evidence semantics require independent code review. The existing autonomous
refactoring orchestrator was inspected rather than instantiated: its constructor
can eagerly acquire Qwen/Gemma models and initializes daemon/shared logging and
pattern storage. That lifecycle is unsuitable for this isolated, closed paid
allocation. No additional Qwen/Gemma or paid runtime was started for this slice.

Retrieval preserved `HOLOINDEX_AUTHORITY_ROOT_HEAD_MISMATCH`: workspace
`d8018175fdddc71c7fbfa0ecf3af8322604d4f42` differed from owner authority
`de6917e59c68cc2036622741455737366242bde7`. Narrowing to the diagnostic's exact
module/path removed campaign and unrelated trajectory noise. The lexical bundle
was OK, with **UNKNOWN freshness / index gap true**; this is local grounding,
not accepted semantic freshness. No required memory artifacts were missing.
The optional module `memory/README.md` was absent. Canonical source and contracts
were read directly, with contracts before new diagnostic semantics and duplicate
broad hits replaced by exact owner reads. No reindex or owner-state reset was
performed.

## Observed public development result

The coordinator completed **1408 replay-verified matches** for 22 policies:
INITIAL, five unique archived native policies and 16 scripted corners. This
run's corners differ from the defaults: `.05/1` for objective weight and
aggression, `.25/.95` for repair and `.05/1` for scout bias. It used public seeds
91001–91008 and all four references/both sides: 64 contexts per policy.

| Policy rows | Mean fitness | Changed trajectories versus INITIAL | Same winner versus INITIAL |
|---|---:|---:|---:|
| INITIAL | 0.453125 | 0 / 64 | 64 / 64 |
| native-01, native-03, native-04 | 0.453125 each | 4 / 64 each | 64 / 64 each |
| native-02, native-05 | 0.5 each | 12 / 64 each | 61 / 64 each |

The full 22-policy suite formed **six trajectory groups**. The five native
policies occupied two of those groups: three together and two together. The
best scripted corner scored 0.546875 on this same development suite; it is
scripted probe evidence, not model credit or a selected policy.

This corrects the overly broad inference that every archived native profile
reproduced INITIAL's behavior: equal fitness concealed different trajectories.
The original frozen native zero-gain trials and their outcomes remain unchanged.
These post hoc public development scores are not held-out qualification,
promotion, global equivalence or demonstrated native improvement.
Seeds 91001–91008 are now publicly exposed development inputs: any future fresh
private evaluation must retire them from its held-out pool and preserve this
record. Existing frozen campaign checkpoints and their retired-seed lists were
not mutated.

Artifacts are retained at
`O:/AgentData/RSI/scratch/layer-command-policy-diagnostics-20261103`.
The source-snapshot binds diagnostic SHA-256
`7bce501db1966ba3c853cc6ade8162d6e861e29d8cbe3831d10a32d84d7d3850`;
the contract includes the separate referee and experiment hashes. The local
coordinator receipt reports **2400 historical files byte-unchanged**, including
paid ledgers, checkpoints, archived sources, replays and databases. Its 216 prior
used seed IDs were disjoint from this suite. The run-local WRE database was
reopened read-only and contained one learning event, zero skill outcomes and
zero variations. Provider calls were zero; the closed paid allocation remains
unchanged.

See the [machine receipt](POLICY_DIAGNOSTIC_RECEIPT_20261103.json) for exact joins,
counts and validation bindings. The independent audit accepted all 1408 replay
and context/trajectory/winner/fitness/group joins, five archived native origins,
three source snapshots and the historical-preservation/WRE checks above.
The combined validation passed **204 Python/registry checks and 57 subtests**.
Node and browser checks were not freshly rerun in this slice.

The next development question is how to evaluate behavior novelty or expand
the policy grammar; a future paid comparison requires a separate allocation.
