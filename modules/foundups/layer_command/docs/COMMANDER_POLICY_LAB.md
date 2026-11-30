# Offline commander policy experiment

The first policy schema exposed four weights while keeping movement and target
choice fixed. The action diagnostic showed that distinct weight profiles often
produced the same playing pattern. This slice adds a small, data-only commander
grammar for explicit role ordering and scout behavior, then measures its effects
offline. The referee, resources, victory condition and prior policies are frozen.

`commander_policy.orders(observation, policy)` consumes only the owning faction's
projection. Its grammar contains a version, an existing complete base policy,
one permutation of armor/rover/scout/support, and a scout mode: baseline,
observe or move. It supplies no executable code, model call or hidden-state
access. These remain fictional toy-game pieces and normalized coordinates.

The wrapper reuses `arena.baseline_policy` to enumerate candidate orders. A
private copy raises the enumeration cap to eight, the maximum possible roster;
the actual observation, referee and command budget remain unchanged. Scout
overrides apply only to owned living scouts. Final role ordering and selection
obey the **original** command/material limits and observation binding. The
referee still admits or rejects every batch atomically.

The separate `commander_lab.run` compares declared profiles against the four
existing reference presets on both candidate sides. Its first profile is the
legacy INITIAL control. Defaults add twelve scripted commander profiles: four
role permutations crossed with three scout modes. All profiles use the same
explicit public development seeds. They are scripted research probes, not new
native-model discoveries or policies selected for promotion.

## Evidence and compatibility

The exact profile wrapper is `{"id": "...", "controller": "legacy" |
"commander", "policy": {...}}`. IDs are unique/bounded. A legacy policy uses
the existing schema; a commander policy uses the four-field grammar above.
The evaluator accepts 1–32 profiles, 1–16 distinct public development integer
seeds and a 1–300-second wall cap. Known laboratory held-out seeds are refused.
Invalid inputs are rejected before artifact creation; existing outputs cannot
be overwritten or resumed.

```powershell
python -B -m modules.foundups.layer_command.src.commander_lab --output C:/Temp/new-commander-run
```

Optional flags are `--profiles <bounded JSON file>`, `--seeds <integers...>` and
`--wall-seconds <1..300>`. Complete runs exit 0; incomplete runs exit 2 and
cannot establish complete-suite groups. No profile is selected in either case.

Each match is exported and verified through the existing `arena.export_replay`
and `arena.replay` owners. These are the policy-independent **five-field arena
replays**, with controller/profile bindings in the experiment contract and rows.
They are not relabeled as legacy six-field experiment records. The current
legacy viewer exporter accepts that older experiment format. The new explicit
[arena adapter](ARENA_REPLAY_ADAPTER.md) now projects five-key records to the
same portable viewer format, without changing the legacy exporter's contract.
The arena normalizes replay seeds to strings; suite contexts retain declared
integers. Audits join `record.seed` against the string form of the context seed.

Action signatures reuse the existing canonical accepted-joint-action diagnostic.
Winner/fitness agreement is reported separately. Exact trajectory grouping
applies only to the recorded development suite. The evaluator selects no winner
for deployment, changes no incumbent and emits no skill outcome or variation.
It records one run-local research observation using the existing WRE owner.

The new run directory binds source snapshots, config, profiles, references,
public seed schedule, replays and counters. No completed native or diagnostic
history is edited. The original paid allocation remains closed at 24 invocation
slots; this experiment uses zero provider calls. New public development inputs
must remain exposed/retired from later fresh held-out qualification.

## Observed public development result

The bounded run completed **832 replay-verified games**: thirteen profiles,
eight public seeds 92001–92008, four references and both sides. The thirteen
profiles formed seven exact trajectory groups; the twelve commander profiles
occupied six groups. Every commander profile changed accepted actions in all
64 of its contexts versus the legacy INITIAL control.

The control's mean fitness was **0.4921875**. The best scripted profiles scored
**0.5234375**, a paired public-development gain of **0.03125**. Three distinct
role orders shared that same trajectory group with baseline scout behavior.
Always-observe scouts scored 0.0625 in this suite. These are measurements of
this particular grammar/league, not universal strategy rankings, held-out
generalization, native improvement or a policy selected for retention.

The coordinator preserved all **3,849 historical files** byte-for-byte, including
native ledgers, prior development replays and export/QA evidence. The new seeds
were disjoint from 224 prior exposed IDs. The new WRE DB reopened read-only with
one research event and zero skill outcomes/variations. The original incumbent
and closed paid allocation remain unchanged. Observed trial games now total
**6,592**, excluding test fixtures and replay-verification executions.

Exact source/results and independent acceptance are bound in the
[commander receipt](COMMANDER_POLICY_RECEIPT_20261103.json). Frontend code is
unchanged during that experiment; its receipt does not claim browser/Node QA.
The later adapter integration has its own source and browser evidence, before
any separately allocated model comparison is considered.

The final suite passed **232 Python/registry tests**, zero skips and 71 subtests,
with two existing unused asyncio configuration warnings. Independent acceptance
replayed all 832 games and recomputed 40,442 public-observation controller/team
decisions, including original budgets and immutable input views. All 64 legacy
contexts exactly matched the existing experiment owner. Context/profile/source
hashes, winners, first differences, groups, historical hashes and read-only WRE
contents were independently checked. No new source defect was found.

Retrieval retained `HOLOINDEX_AUTHORITY_ROOT_HEAD_MISMATCH` at workspace
770814e43f434ecf9784f56c7ef9704effc67153 versus authority
de6917e59c68cc2036622741455737366242bde7. The lexical bundle was OK with UNKNOWN
freshness/index gap true. Its noisy prior-lab hits were narrowed by direct
baseline/referee/observation/replay/WRE reads; no required artifacts were missing.
New implementation was delegated to local Codex workers with independent tests;
no Qwen/Gemma runtime acquisition, reindex, model call or shared skill write ran.
