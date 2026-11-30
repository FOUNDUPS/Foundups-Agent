# Bounded runtime integration and observed admission boundary

Checked **2026-11-02 JST**. Layer Command is a fictional, free-position game
experiment. The proposed proving ground compares bounded policy proposals under
fixed evaluators; it does not supply a second scheduler, signing authority,
model promotion mechanism or permission to rewrite the repository autonomously.

## Superseding supervised qualification direction

012 subsequently instructed 0102 to resolve the configuration, build/generate/
test path and run many recursive batches without stopping at the first blocked
production owner. This authorizes a fresh, isolated native research trial using
the already installed runtimes and existing provider credentials. It does not
manufacture signed WRE capabilities or activate a production model binding.

[The persistent campaign](CAMPAIGN_RUNNER.md) is a game-policy executor using
the existing referee, replay and WRE research-event owners. It is separate from
the protected artifact-generation and advisory routes below, which stay intact.
The earlier statement that a native trial was only future work is superseded by
this explicitly selected qualification. Its configuration, budgets, actual model
calls and acceptance evidence must be evaluated on their own recorded merits.

The OpenClaw candidate's semantic/tool-call loops do not currently establish a
hard provider-request bound for this trial. The first selected native backend
is the existing Hermes candidate, with its public AIAgent entry, confined
runtime, iteration/retry limits and request accounting. This does not change the
installed Hermes API version gate. See the current native qualification receipt
when evaluating launch success; historical refusal below remains historical.

## Execution surfaces are distinct

| Surface | Existing owner | Boundary |
|---|---|---|
| Direct advisory provider | [advisory_model_once.py](../../../../scripts/advisory_model_once.py) | JSON stdin/stdout, redaction gate, exact signed runtime-topology check, then OpenRouter. This is not native OpenClaw or Hermes execution. |
| Native OpenClaw artifact generation | [OpenClawGatewayArtifactGenerationRunner](../../../../modules/communication/moltbot_bridge/src/reddog_openclaw_gateway_artifact_provider.py) | `generate_artifacts(prompt, context, binding, timeout_seconds)` consumes a genuine `ArtifactGenerationModelCapability`, checks bound prompt/model and exact gateway/session confinement, then invokes the existing CLI transport. |
| Native Hermes artifact generation | [HermesApiArtifactGenerationRunner](../../../../modules/communication/moltbot_bridge/src/reddog_hermes_api_artifact_provider.py) | Same capability-bound generation boundary; authenticated API, health/version, tool/skill confinement and run lifecycle checks remain required. |

Both native owners reject invalid timeouts outside their declared integer bounds
and require an admitted model/provider capability. Their default available-provider
roster is empty, not a theoretical list of models. A live listener, existing key,
successful CLI command or an operator's spending authorization does not synthesize
the signed capabilities these existing execution paths require.

The [current dispatch ledger](../../../../docs/operations/RSI_SWARM_DISPATCH.md)
separates earlier supervised native trials from signed production admission.
The November 1 OpenClaw trial ran actual local/paid models but accepted none of
its five author candidates. The separate Hermes candidate qualification did not
make model calls. These histories are not evidence of a successful game worker.
Protected native requester/lease composition and the existing R15 target retain
their own gates; this game does not replace them or declare them complete.

## Current read-only observations

- The [model-binding query](../../../../modules/communication/moltbot_bridge/src/reddog_model_runtime_binding_query.py)
  returned `MODEL_RUNTIME_BINDING_UNCONFIGURED`, `configured=false`,
  `accepted=false`, with no principal model or model call.
- Installed WSL OpenClaw CLI, RPC server and gateway reported **2026.7.1-2**;
  RPC was healthy, binding was loopback and its configuration was valid.
- Agents `main` and `reddog-artifact` were listed. A diagnostic artifact session
  passed the existing exact confinement checker: sandbox all, no workspace
  access, denied tools and no elevation. This is preflight, not author execution.
- Hermes loopback port **8642** was listening in WSL; the Windows owner transport
  received HTTP **401** for an unauthenticated detailed-health request. No current
  authenticated health, runtime version or model/profile readiness was established.
- The Hermes owner currently requires API version **0.20.4** and its declared
  confined surface. The ledger's **0.22.5** candidate mismatch is dated historical
  evidence, not proof of the identity of today's running listener.

Observed read-only OpenClaw commands were `openclaw --version`,
`openclaw agents list --json`, `openclaw sandbox explain --session <diagnostic>
--json` and `openclaw gateway status --require-rpc --json`, through the existing
Ubuntu-24.04 installation. No unguarded `openclaw agent` call or profile mutation
was performed. Credentials were never displayed; inherited OpenRouter key
presence was checked as a boolean only.

## Implemented advisory consumer

[src/runtime_adapter.py](../src/runtime_adapter.py) exports
`AdvisoryRuntime(model, max_calls=3).ask(prompt, role)`, where role is `proposer`
or `reviewer`. It returns `ok`, `reason`, `content` and content-free `evidence`.
The model must be explicit; there is no default, Fusion panel, fallback provider
or adapter retry. The owner reads inherited credentials and revalidates its
signed topology. The adapter never calls private transport helpers directly.

Each instance allows at most **three** explicit invocations, **1024** requested
completion tokens each, empty conversation history, bounded prompt/response
lengths and a **60-second child-process deadline**. It uses an argv list with
`shell=false` and JSON stdin. The payload uses the owner's `system` field.
Kimi K3 is rejected because its existing owner output floor exceeds this cap.

The existing owner may retry selected HTTP errors up to twice: a logical
invocation is not necessarily one HTTP attempt. The adapter discloses a maximum
of three owner attempts per invocation; it adds none. A timeout can leave remote
effects/accounting unknown and closes the instance. This is a call/output/deadline
bound, **not an enforced USD ceiling**, a global campaign ledger or OS sandbox.

The consumer validates the owner's existing content-free progress/usage receipt,
model/budget agreement and response redaction. Unknown effects, malformed
evidence, failure or incomplete accounting stop further invocations. Numeric
usage and cost are provider-reported, not invoice-reconciled; missing usage is
not zero cost. An unclassified failure with empty accounting is not labeled as
zero network activity. Content remains an untrusted proposal for a separate
deterministic game evaluator, not authority to apply it.

## Actual owner attempt and result

The coordinator invoked this adapter once with the prior candidate route
`qwen/qwen3-coder`. This name is not an accepted current binding, price quote or
availability claim. The actual owner returned:

- `ok=false`, `reason=model_runtime_topology_not_ready`;
- `made_network_call=false`, `halted=true`, `calls_used=1`, `max_calls=3`;
- requested `max_tokens=1024`, child deadline `timeout_seconds=60`;
- progress receipt `sha256:53a2d48daf69e5d3ad91cfa01efa3f4fecb5cf99fd99a954f0f2e45d13b8ed37`;
- generation ID absent, usage empty, usage verification and cost completeness false.

This is an actual subprocess/owner refusal before provider egress. It proves no
model computation, native worker execution, accepted improvement or RSI benefit.
The absent accounting is not presented as an independently reconciled bill.
No exact currently accepted cheap route could be selected from an unconfigured
binding. The adapter preserves that blocker rather than bypassing it.

## Qualification, validation and next boundary

[Offline adapter tests](../tests/test_runtime_adapter.py) cover call caps,
shell-free owner invocation, payload fields, no fallback, receipt/model tampering,
partial accounting, timeout uncertainty and preserving topology refusal. The
initial receipt fixture omitted the required progress-start event and was
corrected using the existing receipt producer; no receipt validator was relaxed.
The final scoped execution result belongs to the task's validation receipt.

A supervised isolated native qualifier could be a separate prerequisite after
its exact current confinement, route, input, verifier and budget are requalified.
Prior Vote profiles, receipts and budgets are not transferable authority for a
new game task. Do not copy a historical paid harness around the current owners'
gates, change production profiles, weaken version pins or forge capability data.

Once genuine admission is available, use a frozen scenario/evaluator to compare
two data-only policy proposals and a separate-context review. Hold evaluation
inputs apart from proposal inputs, record paired-side/held-out outcomes, latency,
retries and complete accounting, and reject unsupported changes. Deterministic
verification remains the acceptance owner. A useful local result would still
need retained later-use evidence before claiming recursive improvement.

WSP00/gate passed. Scoped owner retrieval used the existing lexical bridge:
`bundle_ok=true`, `freshness=UNKNOWN`, `index_gap_detected=true`, `workspace_head`
at `4557503565b731b7567eab7ed7cc7568f57590b5`. Broad runtime searches were narrowed
to these exact contracts and current dispatch sections; local/source and dated
historical evidence were kept separate from present authenticated readiness.
