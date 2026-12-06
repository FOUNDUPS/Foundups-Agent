# Managed local agents and autonomous policy search

2026-11-05 product correction: this page records the preserved legacy arena
benchmark. The automation now targets [regional development](REGIONAL_PROTOTYPE.md)
and does not automatically run further old-arena epochs. Continuation at epoch013,
all histories, retired inputs and the retained incumbent remain intact.

The existing campaign engine now runs local proposer/critic loops without a
human between batches. It reuses the referee, model transport, LM Studio model
lifecycle, source-bound history, WRE observations and existing hourly timer.
It creates no second inference client, scheduler or production promotion path.

| Responsibility | Current owner and observed state |
|---|---|
| Game strategy and critic | Resident qwen3.5-4b, separate requests and state |
| Model loading | execute_lm_studio_model_transaction, shared node lease |
| LM Studio service | Existing llmster/llama-server; a GUI is not required |
| Other installed models | Gemma and Qwen Coder are installed, not claimed resident |
| Ollama | Existing service, no resident models at discovery; no implicit fallback |
| Developer panel | Existing Red Dog FoundUps Fusion provider; mock/nonexecuting preflight only here |
| Scratch software research | Existing WREAutoResearcher; its ROC evaluator is not replaced by game scores |

The game requests a model through infrastructure. MANAGED_LOAD borrows an exact
resident instance, or loads installed weights when the node is empty. It releases
only instances it loaded. It never evicts a preexisting model, starts a server,
downloads weights or falls back to a paid provider. Before a campaign starts,
the CLI waits if the required model cannot safely use the node. An uncertain
effect inside a call preserves its slot and stops instead of retrying it.
Actual execution borrowed the already-resident Qwen; real automatic loading was
unnecessary. The shared lifecycle tests cover the explicit load/release branch.
LM Studio's [headless documentation](https://lmstudio.ai/docs/developer/core/headless)
describes llmster; its [REST API](https://lmstudio.ai/docs/developer/rest) supplies
the inventory/load/unload operations reused by the existing manager. Ollama is a
separate server and needs its own qualified lifecycle route before game use.

## Actual results

| Qualified local epoch | Generations | Games | Retained candidates |
|---|---:|---:|---:|
| Initial managed campaign | 8 | 768 | 0 |
| Source-bound successor with public warmup and action-diversity feedback | 8 | 976 | 1 |
| Direct AI-policy matches, both sides | 0 additional | 16 | No additional selection |
| Scheduled local epoch003, 2026-11-03 03:51 UTC | 8 | 768 | 0; inherited incumbent preserved |
| Scheduled local epoch004, 2026-11-03 04:55 UTC | 8 | 768 | 0; inherited incumbent preserved |
| Scheduled local epoch005, 2026-11-03 05:57 UTC | 8 | 832 | 0; inherited incumbent preserved |
| Scheduled local epoch006, 2026-11-03 06:58 UTC | 8 | 768 | 0; inherited incumbent preserved |
| Scheduled local epoch007, 2026-11-04 23:43 UTC | 8 | 832 | 0; fresh-test regression rejected |
| Scheduled local epoch008, 2026-11-05 00:50 UTC | 8 | 768 | 0; inherited incumbent preserved |
| Scheduled local epoch009, 2026-11-05 01:46 UTC | 8 | 768 | 0; inherited incumbent preserved |
| Scheduled local epoch010, 2026-11-05 02:53 UTC | 8 | 768 | 0; inherited incumbent preserved |
| Scheduled local epoch011, 2026-11-05 03:53 UTC | 8 | 768 | 0; inherited incumbent preserved |
| Scheduled local epoch012, 2026-11-05 05:07 UTC | 8 | 768 | 0; inherited incumbent preserved |

The retained successor candidate gained 0.09375 in training, 0.125 in validation
and 0.0625 on its fresh test suite. It changed all 64 training trajectories.
Against an earlier local AI policy it won 9/16 direct games. These are small,
fictional research benchmarks, not general superiority or validated game balance.
The posthoc seed-cluster bootstrap is reported separately in the receipt; it
does not change the selection rule or convert four test seeds into strong evidence.
All 9,568 new games were independently replayed with recomputed own-view
controller orders, state hashes, scores, source bindings and measured accounting.
The campaign calls reported 221,003 local tokens and zero provider charges.
All four existing paid ledgers stayed byte-identical; the second allowance
remains 9/12 used, 3 remaining. A separate failed local code-schema probe is
retained and is not counted as a completed policy generation.

The first epoch exposed a missing archive-creation step. Its exact recorded
campaign source hash was recovered and verified before writing an archive;
its original checkpoint/report were not rewritten. WRE recording for that
epoch is explicitly BACKFILL. Creation now writes source snapshots, and the
successor records LIVE_CHECKPOINT observations through the existing WRE owner.
The source-bound successor inherited the incumbent, development history and
retired inputs under a new local-only runtime identity. That is not a reset of
any provider allocation. Completed resume preserved 1,042 files with no model
calls, new games or WRE writes.

Scheduled epoch003 completed four further batches with 18,980 local tokens.
All four candidates changed the 64 training trajectories, but training gains
were negative and validation was nonpositive. None reached a fresh-test gate;
the inherited incumbent stayed unchanged. Completed resume preserved 831 files.
After independent replay/accounting/WRE verification, worker-state advanced to
epoch004 with all 450 retired inputs. The bounded [opponent-archive experiment](OPPONENT_ARCHIVE_EXPERIMENT.md)
is staged for later review; it has not changed the running league.

Scheduled epoch004 added 768 independently checked games and 18,739 local
tokens. All four candidates changed actions; training tied twice and lost twice,
and validation was nonpositive. None reached fresh test or retention. Completed
resume preserved 831 files without effects; continuation now points to epoch005
with 514 retired inputs. The existing incumbent and paid ledgers are unchanged.

Scheduled epoch005 completed 832 games and 18,519 local tokens. All training
comparisons lost; two validation comparisons gained 0.0625. The final critic
approved despite negative training gain, triggering a fresh test that lost
0.1875. Fixed numeric gates rejected the candidate. No new policy was retained.
Completed resume preserved 897 files; continuation advances to epoch006 with
578 retired inputs. Fresh-test numbers and IDs remain outside proposal feedback.

Scheduled epoch006 added 768 verified games and 18,610 local tokens. Training
lost three times and tied once; validation was nonpositive. No fresh test or
new retention. Completed resume preserved 831 files without effects. Continuation
advances to epoch007 with 642 retired inputs and the unchanged incumbent.

Epoch007 added 832 verified games and 18,738 local tokens. Its final candidate
passed training/validation thresholds but lost the fresh test by 0.125 and was
rejected. Completed resume preserved 897 files. Continuation points to epoch008
with 706 retired inputs and the same incumbent. Queued earlier heartbeats are
not represented as additional executed runs. The [local PWA](LOCAL_WEB_APP.md)
now displays this research status and separate public showcase matches.

Epoch008 added 768 verified games and 18,785 local tokens. Training tied twice
and lost twice; one positive validation comparison accompanied a training loss.
No fresh test or new retention. Completed resume preserved 831 files; continuation
advances to epoch009 with 770 retired inputs and the same incumbent.

Epoch009 added 768 verified games and 18,788 local tokens. Training and validation
each lost once and tied three times, despite changed action trajectories. No
fresh test or new retention. Completed resume preserved 831 files; continuation
advances to epoch010 with 834 retired inputs and the same incumbent.

Epoch010 added 768 verified games and 18,811 local tokens. Training tied twice
and lost twice; positive validation accompanied a training loss. No fresh test
or new retention. Completed resume preserved 831 files; continuation advances
to epoch011 with 898 retired inputs and the unchanged incumbent.

Epoch011 added 768 verified games and 19,064 local tokens. Training lost three
times/tied once; validation lost twice/tied twice. Changed training contexts were
64,64,64,9, independently joined from the verified trajectories. No fresh test
or retention. Completed resume preserved 831 files; continuation advances to
epoch012 with 962 retired inputs and the same incumbent.

Epoch012 added 768 verified games and 18,787 local tokens. All four training
comparisons lost; validation tied twice and gained twice. Every candidate
changed64 training trajectories. No fresh test or retention. Independent
controller/replay/accounting/WRE checks and no-effect completed resume passed.
Continuation advances to epoch013 with1,026 retired inputs and the same incumbent.

## Running and continuing

Use modules.foundups.layer_command.src.run_local_campaign from the repository
with the vetted owner interpreter. --output must be a new outside-repository
directory; --runtime-root is its local trace directory. --history and
--history-runtime-root bind a completed parent. --retired-inputs supplies the
additional retirement packet, --warmup accepts an already verified public
training table, and --export-history prepares a later local successor.
Use --resume for the same source-qualified epoch. --status does not enter a model.
Each epoch has explicit batch, call, token, match and wall caps.

The existing automation reads the live worker-state.json under
O:/AgentData/RSI/scratch/layer-command-autonomous-local-20261103 and invokes this
CLI. The frozen worker-state-at-close.json records this checkpoint. It must use
the parent history and the latest retirement packet, never overwrite an old
lane or retry unknown effects. No permanent unbounded daemon was introduced.

This is measured strategy/configuration search using fixed model weights.
It retains a small policy genome and opponent archive, then supplies verified
development feedback to the next proposal. Neural weight training, broad
software self-modification, full factory gameplay and the Earth campaign remain
separate work. The next structural improvement is carrying a bounded opponent
archive across local epochs; history preserves prior archives as evidence today.

[Execution receipt](AUTONOMOUS_LOCAL_RECEIPT_20261103.json) binds sources, model
traces, lifecycle receipts, exact recovery, replays, resume and paid-ledger checks.
[Scheduled epoch003 receipt](SCHEDULED_LOCAL_EPOCH003_20261103.json) records the
later negative results, unchanged incumbent, no-effect resume and continuation.
[Scheduled epoch004 receipt](SCHEDULED_LOCAL_EPOCH004_20261103.json) records the
next verified negative epoch and saved continuation.
[Epoch007 receipt](SCHEDULED_LOCAL_EPOCH007_20261105.json) records the later
verified fresh-test regression and preserved continuation.
[Scheduled epoch005 receipt](SCHEDULED_LOCAL_EPOCH005_20261103.json) records the
critic-approved losing candidate, numeric rejection and preserved continuation.
[Scheduled epoch006 receipt](SCHEDULED_LOCAL_EPOCH006_20261103.json) records the
next verified negative epoch and saved continuation.
[Epoch008 receipt](SCHEDULED_LOCAL_EPOCH008_20261105.json) binds the latest verified
negative results and saved continuation.
[Epoch009 receipt](SCHEDULED_LOCAL_EPOCH009_20261105.json) records the next verified
negative epoch and preserved continuation.
[Epoch010 receipt](SCHEDULED_LOCAL_EPOCH010_20261105.json) binds the next verified
negative epoch and preserved continuation.
[Epoch011 receipt](SCHEDULED_LOCAL_EPOCH011_20261105.json) records the latest
verified negative results and preserved continuation.

[Epoch012 receipt](SCHEDULED_LOCAL_EPOCH012_20261105.json) binds the latest verified
negative training results, preserved incumbent and local continuation.
