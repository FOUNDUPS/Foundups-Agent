# Local PC workers

The current [managed campaign](AUTONOMOUS_LOCAL_RUN.md) adds automatic lifecycle
requests and eight executed autonomous batches. This page preserves the earlier
resident-only cutover. Latest permission allows the RSI worker to request an
installed model through the existing manager; manual GUI loading is not required.

Current 012 direction: use the AI systems already on the PC for routine work.
The game strategy and commander roles now use the resident qwen3.5-4b instance
through LM Studio on localhost:1234. Local inference remains the default.
012 subsequently permitted Hermes/OpenClaw for supervised research; the
[internal worker probe](INTERNAL_WORKER_PROBE.md) records one optional Hermes
review within the existing allowance. There is no automatic cloud fallback.

`LocalRuntime` reuses the existing LMStudioBackend. It verifies exact residency,
requests schema-constrained JSON with zero SDK retries, records bounded local
requests/responses/usage and uses the existing game verifier and WRE memory.
That original resident-only profile does not launch a server, load/unload a model, install dependencies, download
weights or fall back to a cloud provider. Gemma files are present but Gemma is
not claimed active; the already-resident Qwen model serves both current roles.

The first unconstrained local request returned malformed JSON. That negative
trace remains. The qualified profile uses the existing structured-output seam;
the additive include_metadata option preserves measured local usage while
default shared-backend callers retain their old return shape.

Actual qualified run: two local cycles, four local worker generations and 64
verified games. The second strategy read the first local WRE observation.
Both candidates lost against their controls; execution is established, positive
policy improvement is not. Cloud calls: 0. The paid ledger is byte-identical to
the cutover checkpoint (7/12 previously used; the remaining 5 are not permission
to override the local-only direction at that recorded checkpoint). This is a
historical cutover receipt; the later explicitly permitted Hermes review brings
the same ledger to 8/12 used and 4 remaining, without resetting any debit.

The recorded run used:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
& 'O:/Foundups-Agent/.venv/Scripts/python.exe' -B -m modules.foundups.layer_command.src.recursive_microcycle `
  --output O:/AgentData/RSI/scratch/layer-command-local-loop-v2-20261103 `
  --local-runtime-root O:/AgentData/RSI/scratch/layer-command-local-runtime-v2-20261103 `
  --parent-plan O:/AgentData/RSI/scratch/layer-command-recursive-live-repair-20261103/cycle-001/plan `
  --prior-session O:/AgentData/RSI/scratch/layer-command-recursive-live-repair-20261103/cycle-001/session `
  --seed-base 99201 --cycles 2 --wall-seconds 900
```

That output already exists. Add --resume to inspect/reuse its completed state;
do not repurchase or relabel the same scout experiment. The next small skill
must be proposed by the local worker, narrowly reviewed and tested against the
existing fixed control. Keep the coordinator small; no cloud subagent is needed
for ordinary worker generation. The existing thread schedule remains the sole
timer; no parallel daemon or memory store is introduced.

[Local receipt](LOCAL_WORKER_RECEIPT_20261103.json) records exact sources,
request/usage traces, replay checks, resume and unchanged paid-ledger evidence.
