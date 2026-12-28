## Native OpenClaw Vote qualification — 2026-11-01

Source `d65a7257f10ab25d604cb965a69f89cf25da01ad`; WSP00/15/48/50/97/99.
Continue the existing provider-qualification prerequisite **15/P1
(C3/I4/D4/Impact4)** under protected native19/P0. This is supervised resident
runtime qualification, not signed WRE author admission. R15 remains the first
admitted improvement target. No new scheduler, router or memory owner was added.

**Observed execution:** isolated OpenClaw2026.10.9/Node24.22.2 executed three
local `qwen3.5-4b` author jobs through LM Studio and two OpenRouter
`qwen/qwen3-coder` author jobs plus one separate-context advisory review.
These are actual native CLI/model runs, not Codex subagents or simulated workers.
Installed gateway2026.7.1-2 and its production profile remain unchanged; the
candidate runtime is not promoted. The historical Hermes checkpoint below had
zero model calls; this later checkpoint must not rewrite that history.

The task was the existing Vote `_validate_request` cycle-year check: allow None
or an exact integer1900–2100, reject bool/other types without conversion, preserve
query/state/office behavior and existing error text. The Git-blob (LF) source SHA256 was
`27fd06b5c5143cf125bb1c30d54a9906c108bfc4832542d173ff54053ddfd79f`.
The author received only the bounded function/specification. The existing WSP99
encoder/decoder and artifact-map validator were reused. No repository write or
hidden-test mount was available to the author.

| Invocation | Observed result | Reported input/output tokens |
| --- | --- | --- |
| Local1 | Non-JSON output; seven assistant turns and six attempted tool calls | 25,136 / 2,794 |
| Local2 | Tool discovery disabled; one turn, still invalid output format | 2,319 / 1,296 |
| Local3 | Canonical M2M; JSON/Python parse, frozen AST scope gate rejects; two turns including an output-limit retry | 4,719 / 2,444 |
| OpenRouter author | One turn; original25 checks pass, supplemental exact-type check fails | 2,229 / 339 |
| OpenRouter repair | One turn; identical candidate bytes, same rejection | 2,638 / 339 |
| OpenRouter reviewer | One turn; advisory rejection without a concrete counterexample, misses the exact-type defect; review not accepted | 2,512 / 162 |

The frozen25-case checker SHA256 is
`0ced70b3e9a08f82c033ff9d216ddc756fd0959c21241ca84917fc05be496c38`.
Baseline16 pass/9 fail; paid candidate25 pass/0 fail. Source review then exposed
an omitted case: an `int` subclass with value2024 is accepted despite the original
exact-int requirement. A separate no-network process reproduced that failure.
The original25 cases were not altered or relabeled as sufficient. Both decoded paid author
UTF-8 payloads (LF) have SHA256
`29a4f5829b33b4674d01455a7ffd9124b5c082eb3493a03bb26efc241d4e98a0`.
**Zero of five author jobs produced an accepted improvement.** The paid repair
was not silently corrected by the coordinator. Vote production source is unchanged.

The author container used the pinned existing image
`sha256:c42aca9d0efd20283ccd61e798d6ec557acf1c0238e017c5b39184a030d891c2`,
UID1000, read-only root/input/runtime mounts, dropped capabilities, NoNewPrivs,
96 PIDs,2GiB,two CPUs and temporary writable storage. It had bridge networking:
this is filesystem/process confinement, **not OS-enforced egress isolation**.
The paid container received only the selected provider key by environment name;
inspection receipts omit Config.Env. No repository, Docker socket or verification
suite was mounted. Separate deterministic verification ran with network disabled,
read-only candidate/checker mounts,32 PIDs,256MiB,one CPU and a15-second limit.
This is separate execution feedback, not independently controlled signing or
promotion authority. The model reviewer was the same family and had no authority.

**Budget and request accounting:**012 superseded local-only with permission to
spend; the coordinator imposed $0.10 total and three paid invocations. The complete
reservation was $0.076152 using16,384 context/1,800 output and provider price caps.
The configured OpenRouter route allowed only Venice, disabled fallback and
required parameters/data-collection denial. Native output reported provider-billed
costs $0.00128865 + $0.00143180 + $0.00112220 = **$0.00384265**. This is provider
usage reported by OpenClaw, not an independently reconciled invoice. Paid outputs
report one assistant turn each; no retry appeared. Catalog/endpoint discovery was
unauthenticated read-only. Local electricity/hardware and coordinator compute cost
were not measured. Accepted-result cost is undefined with zero accepted artifacts;
there is no demonstrated savings claim or model promotion.

**Reusable findings, not retained RSI:** tool denial alone left discovery overhead
in the first candidate run; disabling toolSearch/codeMode removed that observed
loop in the next invocation. OpenClaw provider retries live in session
`.openclaw/settings.json`, under `retry.provider.maxRetries`, not openclaw.json.
With maxRetries0, actual native CLI probes against a fake provider made exactly
one HTTP request for both503 and output-limit responses. The latter still exited0,
so CLI success is not artifact acceptance. The generic test URL did not forward
OpenRouter provider controls. Exact-URL interception failed at the DNS guard;
production request fields were source/doc-reviewed, not packet-capture verified.
No guard was weakened. See [retry settings](https://docs.openclaw.ai/concepts/retry)
and [provider routing](https://openrouter.ai/docs/guides/routing/provider-selection).

**Audit corrections:** initial manifest call_limit1 described a native invocation,
not an enforced model-request cap; it did not prevent seven local turns. Apparent
backslash escaping in displayed output initially caused an incorrect syntax
assessment. Actual JSON decoding/AST parsing corrected it before a repair call:
local3 fails the AST scope gate; paid source fails exact-type behavior. Raw outputs
and the corrected checkpoint are preserved. Never inspect serialized display text
as a substitute for executing the existing artifact decoder and verifier.
A receipt check also caught Windows CRLF materialization: compare decoded payloads
and pinned Git blobs for the hashes above; do not equate host-file byte hashes.
The second local staging file has CRLF; both returned source payloads are identical.

Private replay inputs, rejected artifacts, frozen and supplemental checkers,
container states, config hashes and accounting remain under
`O:/AgentData/RSI/scratch/openclaw-vote-native-20261101/` (`checkpoint.json`).
No application code, provider route, skill, version pin or runtime authority was
promoted. No autonomous next-task selection, retained benefit, G1/G2 or RSI is
claimed. Separate native source review proved inadequate for acceptance; the
coordinator and deterministic counterexample prevented a false positive.

**Next eligible action:** preserve the exact-int counterexample in the next
qualification suite; reject this task/model/prompt combination until a materially
different qualified route or instruction treatment succeeds. Do not repeat the
unchanged repair or expand to a FoundUp build. Continue the existing protected
requester/lease-consumption composition and authenticate the current task, model,
verifier and budget inputs. Runtime execution now has evidence; accepted worker
improvement and the protected production admission chain remain distinct gaps.

## Native Hermes API qualification — 2026-11-01

Source baseline `430f9ef90ad126b76f3d90e03d1086d2e2237267`. WSP00/15/48/50/97.
This **15/P1 (C3/I4/D4/Impact4)** provider-qualification prerequisite advances
the existing native19/P0 dependency. Vote remains the micro fixture; R15 remains
the first admitted improvement target. StoryTime and other active lanes are separate.

The installed candidate matches upstream Hermes0.22.5 release
`bf0203a794a07aac3ff764972ab9087baa4e4f4e`. Real authenticated HTTP calls to its
existing handlers exposed a defect hidden by the earlier mocked API tests:
`GET /v1/skills` returns500 because `APIServerAdapter._handle_skills` passes
`include_editorial=True` to `find_all_skills`, which accepts only `skip_disabled`.
The release source and current upstream source independently contain that mismatch;
there is no verified upstream fix in this checkpoint. The official release remains
[v0.22.5](https://github.com/NousResearch/hermes-agent/releases/tag/v0.22.5).

A coordinator-authored **candidate overlay**, not an installed runtime promotion,
removes only that unsupported keyword. It preserves the real discovery function,
sorting, disabled-skill filtering, authentication and error handling. With an empty
temporary home it returns200 and an empty list; with one harmless skill fixture it
returns200 and that actual skill. It does not replace failed discovery with `[]`.
The original candidate checkout remains clean and unchanged. The one-line patch,
source hashes, native responses and replay commands are retained privately under
`O:/AgentData/RSI/scratch/hermes-api-qualification/20261101-1806/`.

Three disposable containers executed the baseline, repaired-empty and repaired-skill
cases using the existing pinned `openclaw-sandbox:bookworm-slim` image. Actual
Hermes handlers and discovery ran, but no full gateway, model, delegated worker or
author ticket ran. Kernel/process observations: UID1000, zero effective capabilities,
NoNewPrivs1, loopback-only interface. Docker enforced read-only root/input mounts,
no external network,64 PIDs,768MiB,two CPUs; only the owned result directory was
host-writable, with96MiB temporary home storage. Each HTTP listener closed and each
container was automatically removed. No Docker socket or production credentials
were mounted. **34 deterministic assertions passed, zero failed** across these
three runs; this is not34 author jobs or an independent actor's outcome acceptance.

Subsequent independent source/evidence review approved the exact one-line patch
and documentation, rehashed the original/overlay, reran34 assertions and confirmed
container absence. `independent-source-evidence-review.json` is in the same private
evidence directory. This is source/evidence review, not native independent outcome
verification. Failure cleanup between container creation and startup is unqualified;
the checker imported the main checkout, whose confinement bytes matched this lane.

Qualification failures are retained: the first host probe used an invalid aiohttp
cleanup property; the corrected probe explicitly checked closed session/refused
listener. The WSL `docker` name resolved to a legacy Windows executable and could
not bind Linux source paths. Explicit `/usr/bin/docker -H unix:///var/run/docker.sock`
fixed this invocation without changing shared contexts or symlinks. UID65534 could
not traverse the candidate's private Python directories; the non-root owning UID1000
ran with the same read-only mounts/capability/network limits. No host permissions
were broadened. These harness corrections do not qualify general host recovery.

Existing FoundUps gates remain unchanged: admitted API version0.20.4; the candidate
reports0.22.5 and degraded health for unconfigured model/gateway. Real responses
remain rejected with `FAIL_HERMES_RUNTIME_IDENTITY`. The existing tool-surface gate
accepts the empty delegation-only profile and rejects the visible skill fixture.
Browser control was disabled in the test profile; its advertised expanded API still
needs full qualification. HTTP200 is not service health or execution authority.

No matching native system service/running container was observed in the inspected
Ubuntu24.04 service scope. This process had no authenticated-principal, authorized-
FoundUp, resident-root or work-state bindings. An OpenRouter key was present, but no
numeric campaign reservation was established, so **zero paid calls** were made.
These observations do not prove authority artifacts are absent elsewhere.

**Next eligible action:** qualify the reviewed candidate with the configured full
gateway/model, API/tool/skill surface and existing
provider event/cleanup contract before promoting a version. In parallel sequencing,
finish the protected requester/lease-consumption connection below and resolve genuine
current work/model/verifier/budget inputs. Do not weaken the version pin, fabricate
authority, or count this component repair as G1/G2, activation, retention or RSI.

## Vote aggregate-to-display trial — 2026-11-01

Base `4c96d6b17429226248c3a82de5544262e773c41e`; owned lane
`fix/rsi-vote-aggregate-trial-20261101`. Apply existing Vote follow-up11/P2
(C2/I3/D3/Impact3); native19/P0 and R15 remain blocked by protected composition
and authentic inputs. This eligible local proposal trial is not native dispatch.
Holo's corrected voteballots bundle supplies current-workspace paths, but semantic
freshness is UNKNOWN/index-gap true. Initial wrong module_hint returned unrelated
hits; direct module docs and source resolved that retrieval error. No reindex.

Independent tests were frozen before each repair. One existing WRE native-chat
Qwen2.5-Coder7B Q4_K_M attempt used the previously qualified0.3.20 runtime/template,
CPU4/context2048/output512,180s child deadline and no model tools. It returned the
supplied block unchanged inside markdown fences: reject for both format and no
repair. No model patch was materialized or normalized into acceptance. Runtime
37.33s; SDK usage595 input/72 output tokens. One call, no retry, paid calls0;
full coordinator/energy cost UNKNOWN. Different tasks and prompts prevent a
comparative efficiency or learning claim against the prior source-item attempt.

| Evidence scope | Before | After | Attribution |
| --- | --- | --- | --- |
| Frozen29 aggregate scorer cases |25 pass/4 fail|29 pass|Coordinator shared-policy repair|
| Frozen47 answer/shell cases, added after review found the consumer gap |3 pass/44 fail|47 pass|Coordinator display/metadata repair|
| Full module after two legacy fixture corrections |4 fixture failures/394 pass|398 pass|Independent final replay1.71s; overlapping scope|

The existing source policy now handles both funding-source and aggregate inputs.
It caps unsupported VERIFIED totals, preserves weaker labels/references and uses
`aggregate_from_summary` instead of invented FEC provenance. Independent review
caught the old display consumer reusing overall confidence after scorer tests had
passed. Quick-answer now uses the unique typed total claim or UNKNOWN; answer and
shell metadata cannot exceed that label or existing overall confidence. The two
older positive-total fixtures now include explicit claims for their stated cases;
the new acceptance assertions were not relaxed. Original frozen files/hashes and
failed comparisons remain retained outside Git under the existing local micro
evidence directory's `aggregate/` child. TestModLog records exact hash bindings.

Worker acceptance0/1, rejected proposals1/1, native acceptances0. The independent
reviewer ran tests and reviewed source; it did not independently instrument the
model's reported usage. No OS-held-out isolation, native OpenClaw/Hermes execution,
promotion, learned retention or G1–G5 completion. Private services/accounts and
other product lanes were untouched. The documented local proposal route is useful
for rejection evidence but has not earned autonomous repair qualification.

Next system action remains exact-candidate provider/confinement qualification and
protected admitted requester/consumer composition, followed by R15. Do not keep
repeating this model configuration or expand FoundUp scope to avoid those gates.

## Micro verification and protected native composition — 2026-11-01

**Source:** main `43b3b66cce8a01f28fb08577a9db84f731e50455`; dedicated
`fix/rsi-micro-verification-20261101` lane. WSP00/15/48/50/97. Recovery, StoryTime,
blockchain/PF Mall, YUMORI and AutoPost lanes remain separate. This is a bounded
RSI ownership/fixture/runtime audit, not a line-by-line audit of every module.
Holo rejected authority `21ac8928` versus query `43b3b66c`; lexical fallback
retains UNKNOWN freshness/index-gap labels and source-bound workspace evidence.
No authority reset or reindex occurred. Exact module docs/tests were read;
optional missing bridge artifacts do not become semantic evidence.

### Close prior publication and repair planning drift

[PR2276](https://github.com/FOUNDUPS/Foundups-Agent/pull/2276) is merged at
`c9ac9059ed29073e885159747144071a3d310aff`, tree
`52e12a57cff3ccaf971ca88492b9760f870683ab`. Exact-main
[CI41004992711](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/41004992711)
and CodeQL succeeded. Resident composition: 847 passed / one platform skip;
provider selection: 135 passed. These distinct scopes still use controlled
collaborators. Older "close publication" and October5 "current selection"
instructions are historical. Drift arose because append-only checkpoints left
an earlier actionable pointer current; root/WRE/backlog now point here.

### Native connection: custody is the missing boundary

The **19/P0 (C4/I5/D5/Impact5)** umbrella remains selected. Existing bridge owners:

- `reddog_grant_authority_high_service.py` already constructs protected parent
  and effect consensus. `reddog_main_resident_queue_runtime_dependency_bundle.py`
  and `main.py` do not compose peer-grant, parent-consensus and lease-issuer inputs.
- `reddog_authoritative_use_lease.py` requires an exact durable replay store;
  `reddog_signer_secret_grant_durable_nonce_store.py` constructs that store with
  an integrity secret. Ordinary-main construction would violate custody.
- `reddog_signer_initial_handshake_grant_backend.py` admits the bounded initial
  LOW handshake only. `reddog_signer_owner_e0_policy_v7.py` binds noninitial
  HIGH grants to `worktree_create`; it does not authorize a new LOW peer handshake.
- `reddog_signer_resolve_per_sign_backend.py` rejects requests without a supplied grant.
  Public proof alone is not an in-process lease capability. Preserve the
  post-valve issuance/revalidation ordering in `reddog_resident_queue_execution_valve_handler.py`.

Independent source review rejected the initial "just wire a factory" hypothesis.
**Next native slice:** compose authenticated request/transport and lease consumption
inside existing protected target/requester owners, or place the effect consumer in
an admitted protected process. First identify the exact owner/interface; do not
create a second scheduler or move secrets into main. Acceptance requires an actual
valid authorized effect and terminal cleanup, plus expired/revoked/replayed/cancelled
refusal. Current owner/E0, exact work/runtime/model, distinct verifier and budget
inputs must also be established. Do not fabricate them or broaden LOW authority.

### Eligible micro qualification and retained failed attempt

Native admission is blocked; a supervised proposal-only local trial remains
eligible. WSP15 priority does not measure correctness. The existing Vote funding-
source scorer kept VERIFIED_FACT for an indirect reference. Its older missing-
reference test and legacy rubric stub did not cover that production branch.

A separate reviewer froze 20 production/consumer cases before model inference.
The existing WRE `execute_local_skill_inference` native-chat adapter ran one
Qwen2.5-Coder7B Q4_K_M proposal (llama-cpp-python0.3.20, CPU four threads,
context2048, output cap512, 180s child deadline). No tools or filesystem writes
were delegated to the model. Worker input contained the function and invariants,
not tests; those tests remained accessible on the same PC, so this is not OS
held-out isolation. One call, no retry, 73.75s, SDK usage874 input +84 output tokens.
Paid provider calls0; coordinator cost, hardware energy and total compute cost
unknown. No savings or cost-per-accepted-result comparison is justified.

| Variant under the same frozen 20 cases | Passed | Failed | Disposition |
|---|---:|---:|---|
| Unchanged production baseline | 16 | 4 | Indirect verified facts escape to consumer |
| Qwen proposal in disposable copy | 13 | 7 | REJECT: leaves original defect and downgrades three valid direct types |
| Coordinator repair | 20 | 0 | Bounded source-item repair independently reviewed |

The fenced `old_string/new_string` envelope also violated requested plain `old/new`.
Diagnostic normalization did not authorize materialization. Its exact old text
matched the direct branch; a comment prevented matching the intended indirect one.
Keep this failure in the existing backlog observation. Worker acceptance0/1;
defective candidate rejected1/1; independent native outcome acceptances0.
The coordinator's repair must not count as worker success. Full Vote replay322
passed, including two historical rubric/adversarial stub suites; the production
oracle and downstream consumers were also exercised directly. A later test
strengthening asserts the previously declared exact HIGH cap and explanatory
factor; it does not alter the recorded frozen comparison. See Vote TestModLog.

A candidate lesson is to anchor edits to branch context and check positive
controls as well as the failing case. This has not yet improved a later worker
invocation and is not accepted RSI learning. The independently discovered aggregate
`total_raised` provenance gap remains a separately scored Vote follow-up; do not
claim all claim types are fixed. No public Vote activation or external data calls.

### Micro → system → FoundUp → concurrent workers

| Candidate | WSP15 C/I/D/Impact | Priority | Eligibility / next action |
|---|---|---|---|
| Protected native requester/consumer composition | 4/5/5/5 =19 | P0 | Missing protected interface and current authentic inputs; first G1+G2 proof |
| Existing R15 test-registry workflow | 3/4/4/3 =14 | P1 | Keep fixed correctness, later-use control and rollback; depends on admitted author/verifier |
| Vote source-item verification micro | 2/4/3/4 =13 | P1 | Selected local qualification; rejected worker, independently reviewed coordinator repair |
| StoryTime/EDUIT tile validation | 2/3/3/4 =12 | P2 | Reserve active product lane; review records alone do not prove independent education/visual quality |
| Trade synthetic normalization/bar fixtures | 2/3/3/3 =11 | P2 | Existing no-network/no-wallet simulation owner; never use profitability as this oracle |
| AmIBot/detect_ai locked-verdict scoring | 2/2/2/3 =9 | P3 | Planning package has13 non-dispatchable orders; no chat/matching runtime established |

One admitted worker and an independently controlled verifier precede parallelism.
Then prove activation/rollback and a later controlled benefit; only then test two
disjoint tickets, collisions, cancellation and recovery. Keep tickets as the
scope/authority/accounting unit; bounded teams can execute inside them. A new
FoundUp or swarm framework is not required to prove the smallest loop.

### PC, upstream and cloud decision

Observed PC: i5-10400 (6 cores/12 threads),79.9GiB RAM, RTX2060/6GiB. Earlier LM
Studio Gemma occupied about3.46GB; do not evict shared models. Serial CPU inference
plus deterministic tests is feasible (the trial above ran); concurrent model
capacity is not benchmarked. Start with one author and separate verification.

The earlier micro trial used Windows OpenClaw2026.5.2, WSL OpenClaw2026.7.1-2
and Hermes0.20.4. It did not upgrade them or use Ollama. Its unavailable Ollama
server and Docker engine observations are superseded by the host repair below.

#### Host repair and isolated upgrade qualification — 2026-11-01

012 authorized local startup, repair and stable-version updates. This host
maintenance does not supply native work-order, model, evaluator or promotion
authority. Release observations are dated, not an automatic update policy.

| Runtime | Observed result | Remaining boundary |
| --- | --- | --- |
| [Ollama0.40.13](https://github.com/ollama/ollama/releases/tag/v0.40.13) | Latest stable; normal app starts server11434; two bounded CPU inference checks returned `OK`, including after restart | Health checks, not worker-quality or RSI evidence |
| [WSL3.0.3](https://github.com/microsoft/WSL/releases/tag/3.0.3) | Latest stable; kernel6.18.54.1; Ubuntu-24.04 reaches Docker Engine29.9.2 | WSL alone is not a worker sandbox |
| [Docker Desktop4.97.0](https://docs.docker.com/desktop/release-notes/#4970) | Upgraded from4.76.0; official checksum and publisher signature checked; Linux engine responds from Windows and Ubuntu-24.04 | Existing sandbox image is the August21 build, not a newly qualified/latest image |
| [llmster0.0.27-1](https://lmstudio.ai/install.ps1) | Upgraded from0.0.21-2 while no models/clients were active; API1234 responds; direct hidden launch avoids observed detached-launch console windows | Observe later startup; do not claim automatic recovery or model-quality qualification |
| [OpenClaw2026.10.9](https://github.com/openclaw/openclaw/releases/tag/v2026.10.9) | Isolated CLI starts with checksum-verified Node24.22.2; sandbox command is available | Existing routed installation unchanged; matched Gateway/profile and actual governed adapter execution remain unqualified |
| [Hermes0.22.5](https://github.com/NousResearch/hermes-agent/releases/tag/v0.22.5) | Isolated source `bf0203a794a07aac3ff764972ab9087baa4e4f4e`, PM-managed Python3.14.9; API version import and13 selected upstream API tests pass | FoundUps health gate still requires0.20.4 and rejects0.22.5; do not loosen the pin without adapter/confinement qualification |

Ollama's profile-directory junction caused Windows untrusted-mount-point errors.
Preserve the original junction as a recovery reference; use a normal profile
configuration directory with byte-identical existing identity files. Model data
and the existing external `OLLAMA_MODELS` setting remain in place. No replacement
identity was generated. Its app, rather than a temporary `serve` process, now owns
the server.

Docker4.76 failed while initializing its stale inference socket. The verified
update restored startup without a factory reset. Correct the existing WSL
integration list to include the actual `Ubuntu-24.04` distribution; the prior
`Ubuntu` entry did not make Docker available there. Account sign-in was confirmed
separately and does not confer WRE execution authority.

One disposable container per caller (Windows, then WSL) used the existing image
`sha256:c42aca9d0efd20283ccd61e798d6ec557acf1c0238e017c5b39184a030d891c2`.
Both checks verified UID65534, loopback-only networking, zero effective
capabilities, `NoNewPrivs=1`, rejected writes under `/tmp`, and automatic removal.
Launch limits were read-only root, no network, no host mounts,32 PIDs,128MiB and
one CPU. The two pre-existing stopped containers remained. This is a host
sandbox smoke test, not OpenClaw/Hermes dispatch, independent outcome acceptance
or a general isolation/security certification.

The old llmster updater stalled. Its owned process was stopped; the official,
checksum/signature-verified bootstrap installed the candidate. Detached CLI
startup then exposed Node/LM Link console windows. Stopping that owned daemon
removed the windows; direct `Start-Process -WindowStyle Hidden` of the installed
daemon (using its existing launch record) restored the API without the detached
CLI wake-up. Do not close unrelated terminals or change global terminal settings.

Hermes qualification first rejected an undeclared `api` extra and an incorrect
test interpreter/missing optional dependencies. Preserve those failures. The
corrected upstream PM environment used `web,messaging`, its separate test Python,
and `scripts/run_tests.sh tests/gateway/test_api_server.py -k 'health or capabilities or auth or toolsets or skills' -q`
with file retries disabled:13 passed,0 failed. No provider job or credentials
were used. Candidate installs are retained under the host's
`~/.local/share/foundups/runtime-candidates/20261101`; local maintenance logs and
recovery state are in `C:/tmp/rsi-runtime-repair-20261101/`, outside Git.

Independent read-only review at11:23 JST confirmed both Docker callers, current
Ollama/LM Studio responses, the13-test log, and zero WindowsTerminal/OpenConsole
processes after direct hidden launch. It did not replay the earlier repairs or
authenticate their historical measurements. Source/evidence review is separate
from independent acceptance of a worker-produced improvement.

Next: qualify the existing provider adapters against these exact candidate
versions and the intended sandbox image before changing routed deployments.
Keep the protected installed runtime, signed admission and R15/G1-G4 gates intact.
No paid model calls, independent retained improvement or native author success
are established by this maintenance.

[Grok Bot](https://x.ai/bot) documents persistent cloud computing and parallel bots,
but its bots share a user's machine; this is not proof of one server per bot or
of FoundUps cost/quality. Adopt durable ticket state and restartability, not a new
hosting layer. [OpenClaw sandboxing](https://docs.openclaw.ai/gateway/sandboxing)
and [Hermes security](https://hermes-agent.nousresearch.com/docs/user-guide/security)
provide relevant isolation options; neither a worktree nor separate prompt proves
process/filesystem/network/credential confinement. Qualify the actual adapter.
[Karpathy AutoResearch](https://github.com/karpathy/autoresearch) supplies a fixed-
evaluator, bounded-experiment pattern. Existing WRE AutoResearch/evaluator owners
already cover configuration experiments; live commit/promotion remains unproved.

Cloud becomes justified by measured queue latency, required uptime, stronger
per-tenant isolation or capacity beyond this PC. First record local accepted
throughput, retries, false acceptance, verification cost and recovery. No cloud
purchase, 24/7 service or thousand-worker scaling claim is warranted by this run.

## Resident assurance connection — 2026-10-30

WSP97 source reconciliation at `7d6a292bcb28e5cbadd1dffdac1a795d3da7e31e`:
Challenge/Build/Verify/Accept/Improve maps to existing R06/R14, R07–R08/R18,
R09–R10/R19, R11–R13 and R15/R17/R23 owners. Do not create replacement queues,
state machines, evaluation stores or roadmaps. Native G1+G2 precedes parallelism.

The eligible **14/P1 (C2/I4/D4/Impact4)** slice connects main's resident startup
to AgentDB's existing independent-assurance store. The signed OpenClaw binding
already did this. The socket integration test injected the absent dependency,
masking main's omission; it now requires the production binding and checks the
durable reservation at completion. AgentDB initialization belongs only in enabled
runtime composition; it is not a read-only readiness probe or new authority.

Local Windows caller regression: baseline **2 failed / 2 passed / 1 skipped**;
repair **4 passed / 1 skipped**. Connected admission, reservation, recovery and
verifier-finalization suites: **62 passed / 1 skipped** (overlaps those four).
The AF_UNIX composition requires Linux and is explicitly selected in hosted CI.
Its signer, workers, model, authority and execution collaborators remain fixtures;
passing it cannot establish native OpenClaw/Hermes operation or G1+G2 closure.

Follow-on integration exposed a real receipt seam: the held-out producer hashed
v2 identity/evidence fields but omitted them from serialization. Preserve its
existing ID seed and the exact historical wire shape while carrying current
fields through Memex reconstruction. The inherited socket fixture also falsely
assumed G3 activation readiness. Its revised contract uses the real sink,
requires completed verification/assurance and proves activation refusal with
no outcome signing or retained-memory write. R11-B's accepted-memory transaction
remains unimplemented; this checkpoint does not manufacture that capability.

After exact-source review and publication, next remains the **19/P0** native
admission umbrella: authenticated peer-grant, parent-consensus and external
lease-issuer caller composition plus current owner/work/model/budget inputs.
Keep the existing selection/replay/generation refusals and post-valve issuance
ordering. G3 activation/rollback, G4 later controlled benefit and G5 bounded
continuation still require operational evidence. No paid model calls, new
credentials, runtime grants, live deployments or compute-saving claim in this slice.
The October25 scoped input observations below remain historical, not a new host scan.

## Risk-based verification integration handoff — 2026-10-28

See [WRE verification ownership, evidence boundaries and Prometheus M2M execution packet](WRE_RISK_BASED_VERIFICATION_HANDOFF_20261028.md). Existing test-impact projection and differential execution are separate from authenticated worker completion and RSI promotion. This cross-reference does not activate a new worker or claim end-to-end integration.

## Current owner input handoff — 2026-10-25

[#2181 closure](https://github.com/FOUNDUPS/Foundups-Agent/pull/2181#issuecomment-6357450863)
verified merge `cfa632775f2b13034320d45559cdc77d46e3ead6`, tree
`228b4f0091a40f7f6363d9abf48c0a1844aa68ed`, and successful exact-main
[CI39899710212](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/39899710212) /
[CodeQL39899710236](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/39899710236).
Hosted startup passed 1,003 cases / one Windows-only skip across 47 selectors;
independent local process controls are separate; earlier failures remain historical.

Today's guarded [artifact validator](../../modules/communication/moltbot_bridge/src/reddog_resident_runtime_artifact_readiness.py)
exited zero with `accepted=false` and seven `artifact_missing_or_symlink` rejections.
Empty queue ID meant diagnosis only; eighth-file `authority_profile_source.json`
absence was separate known-path metadata, not a validator result/global absence proof.
Role directories and legacy/public metadata do not prove usable keys or HIGH authority.
The receipt retains parsed result/stdout hash, not raw stdout. No denied-attempt
counter exists: zero attempted effects and OS confinement are not proved.

**Input gate:** existing enrollment/installation identifies or assembles authentic
protected owner/E0 selection and custody, handing off its protected path and public
IDs, source/runtime/generation/expiry bindings, scoped work/order/source, distinct
author/reviewer model selections, budget and verifier reservation. Parent models
require v13. Retain the [bridge interface](../../modules/communication/moltbot_bridge/INTERFACE.md).
**Separate caller connection gate:** even otherwise valid artifacts retain three
missing authenticated-selection/replay/generation reasons, blocking the current
[canary](../../modules/communication/moltbot_bridge/src/reddog_resident_live_canary.py).
The existing [serial bootstrap](../../modules/communication/moltbot_bridge/src/reddog_main_resident_queue_serial_loop_bootstrap.py) and main callsite need verified peer-grant,
parent consensus and external lease-issuer wiring; HIGH service composition alone does not
connect the author loop. Preserve refusals and the [post-valve issuer/revalidation order](../../modules/communication/moltbot_bridge/src/reddog_resident_queue_execution_valve_handler.py):
resolver `lease=None` is intentional before the final accepted valve. Connect and
exercise existing owners, without a new orchestrator or fabricated authority.
Keep #2178 memory/scheduler ownership protected; this lane reconciles it read-only.

Compatible pinned `174955143d` may be selected if source/descriptor/root bindings,
current generation/lease, signatures, expiry, revocation, scope and installed inventory
pass the existing [verifier](../../modules/communication/moltbot_bridge/src/reddog_grant_authority_service_manifest_verifier.py) / [runtime guard](../../modules/communication/moltbot_bridge/src/reddog_grant_authority_installed_runtime_guard.py).
Unrelated merges alone do not require reinstalling. Preserve frozen LOW `294195cdb`.
The [dependency loader](../../modules/communication/moltbot_bridge/src/reddog_grant_authority_runtime_dependencies.py) is not effect-free; the full canary is not qualified offline.
No invocation is authorized here. Native admission/evaluation, activation/rollback
and retained improvement remain unproved. Umbrella **19/P0 (C4/I5/D5/Impact5)**;
this reconciliation **13/P1 (C2/I4/D4/Impact3)**; [packets](../roadmaps/rsi_swarm_backlog.json) remain planning.
Evidence in existing `pr-reconciliation-20261021/refresh/`:
`pr2181-merged-main-closure-20261023.json`, `rsi-independent-spawn-main-acceptance-20261023.json`,
`rsi-post2181-native-input-gate-20261025.json` (proposal, pinned-runtime and source-seam reviews),
`rsi-resident-artifact-diagnostic-20261025.json` (executed result and receipt review).
This is internal Codex documentation, not OpenClaw/Hermes execution.

## Installed HIGH source integration — 2026-10-23

**Historical checkpoint:** the current handoff above supersedes pending
publication and installation-next-step wording below; preserve its evidence.

PR #2181 reconciles preserved `0088b9a3` with main `99dc200869d49ab911134a11768c0d9a05472cb2`.
The prior `beb46b3` local checkpoint passed 400 cases with six platform skips,
plus separate manifest (8), Node (3 commands) and independent (12) checks. Hosted CI then found an oversized selection
module and malformed-schema exception; its Linux startup step did not run.
The repair extracts the existing private lease into one 95-line owner, retains
canonical aliases and 200/50-line caps, rejects non-string schemas, and updates the
unknown-version test while preserving v10 LOW/v11 HIGH scope separation.
Repaired source passes 410 cases with four Windows platform skips across 15
non-overlapping suites; independent review passes 21 separate held-out/boundary
checks. Manifest (8) and Node compatibility (3 commands) also pass. Fresh hosted
Linux and publication gates remain required; earlier source counts are historical.
Native author admission, activation and retained improvement remain unproved.

Candidate `174955143d` subsequently passed two isolated credential-free installed
profiles. Independent review rehashed all 2,701 installed files (1,264 source /
1,437 runtime), confirmed 18 imports and four absent-owner entrypoint rejections,
and observed both temporary units absent after cleanup. This validates bounded
runtime closure and confinement; it does not authenticate a HIGH job or execute
a native author. The first incomplete export was rejected and remains preserved.

Both hosted runs at `174955143d` reached the POSIX fence tests: 1,001 passed,
two failed and one skipped. Children could not import the pytest-assigned module
name; neither failed run proved lock behavior. The repair moves the unchanged
probe into existing test support and uses its canonical import, retaining spawn,
the same-inode oracle and all timeout/cleanup limits. The full 47-suite Linux
selection now passes 1,003 cases with one Windows-only skip; both actual process
cases pass. Independent Linux review passes the two originals and two effective
lock-removal controls. These overlapping scopes are not added. The documented
local DrvFS collection boundary differs from CI; fresh exact-head hosted gates
remain required. Production/runtime bytes and the manifest are unchanged, so
the installed result remains explicitly bound to `174955143d`, not relabeled
as authenticated execution or a final-main installation.

Historical #2181 repaired binding: 1,467 members, canonical digest
`92384847a635da3c7d0f5446f001519ead96eebf297159b9ea0b753657e73d57`,
331,870 LF / 334,877 CRLF bytes under the measured 328 KiB ceiling.
The boundary accepts 1,467 members and rejects 1,468; 2 MiB per-file and
32 MiB total limits are unchanged. Manifest and consumer checks pass.

Historical `beb46b3` / `4a401410b` binding before the CI repair: the closure has
1,466 members, adding 13 to main with no removals. Pretty JSON measures LF
331,626 / CRLF 334,631 bytes. The smallest qualified whole-KiB ceiling is 327 KiB
(334,848 bytes; 217 above CRLF); main's 324 KiB contract cannot contain it.
Candidate digest: `88b4b6c91a89bd0849a4d2107b8bfa33d7bd513f50fdcdf88d32fd733d957f16`.
The paired boundary accepts 1,466 members and rejects 1,467. Per-file 2 MiB,
total 32 MiB, exact digest/path/hash checks and authority gates remain unchanged.
Eight Python manifest cases and three Node commands passed, including LF/CRLF,
exact-byte/+1 and member/+1 controls. This is not installed-runtime qualification.

Historical `beb46b3` frozen-source qualification: clock/custody/structure128pass/2skip and
core/LOW/installed compatibility272pass/4skip; together400pass/6skip across406
cases in18 distinct suites. All22 bound hashes remain stable. The six Windows
skips cover symlink/Unix descriptor and actual POSIX process-fence conditions;
Linux acceptance remains required. No installed/native execution follows.


The service entrypoint was already included as a generator root in the preserved
candidate. Reconcile its live-lease and installed HIGH implementation with newer
main's nonce/startup protections; do not recreate that solved entrypoint work.
Use the existing installed-work/HIGH, live-lease, LOW/startup and parent/model
regressions, then verify generated closure and consumer boundaries against the
actual combined source. Linux process controls remain separate from Windows
skips. Local binding checks and independent source acceptance pass; hosted gates remain required.

PR1478's exact-head20 checks, merged-tree readback and exact-main CI39889900717/
CodeQL39889900055 passed. This source integration still requires its own publication gates.
Known-path missing-file and expired-draft observations below retain their original
dates; authentic current policy/manifest, model/parent/effect, custody, budget and
reviewer inputs must be established through their existing owners.

The existing selection remains **19/P0 (C4/I5/D5/Impact5)**: qualify this
installed HIGH/live-lease composition through existing owners, then establish
current authenticated admission inputs. Native author admission, independent
evaluation, activation/rollback, retained use and G1–G5 remain unproved. Preserve
the frozen LOW runtime `294195cdb` and its checkout-dependent evidence; source
reconciliation does not authorize replacing that installed runtime.

The following entries preserve historical source, tests and publication states.
Their then-current counts, pending gates and connectivity observations are dated
evidence, not the status of the 2026-10-23 integration.

## Installed HIGH source closure candidate — 2026-10-22

WSP00/5/6/10/15/22/50/97. Existing 19/P0 prerequisite; integrate the already
implemented service and live lease before another native author attempt. Owned
base `482238effcc2cb948928f94972ab6673125cde98`; all 17 unfinished paths were
preserved externally before editing. Service code matches the historical frozen
153-pass/1-skip fixture evidence. The entrypoint was already a generator root.

The remaining source-closure defect was stale consumer/index bindings: 1,462
required members, canonical digest
`759ee0caf65899b1baddc4329b085246e2fe4fcad53c2d273a29f257eaf833bb`,
pretty LF 330,756 / CRLF 333,753 bytes. Independent AST traversal justifies all
11 additions. Consumer/test count is now 1,462 and byte limit 326 KiB (333,824);
exact digest, member+1 and byte+1 rejection remain required. Independent manifest8
and three JS commands pass; registry1,745/270 is current. Fresh connected service
suite passes153/1 Windows skip in128.67s on final byte-bound production source. The first
run's Windows261-character fixture failure is retained and independently diagnosed;
shorter external basetemp resolves that harness boundary. Counts overlap.
Independent review, XML and source bindings are in existing external
`pr-reconciliation-20261021/refresh/rsi-installed-high-*20261022*` evidence.
Historical checks below retain their exact sources and limits.

Publication remains blocked by intermittent GitHub connectivity. A successful
read observed main `87aa241b2c27649a3b23177236fafd610cb77b9e`, but its object
could not be fetched. Fifty open PR heads match the preceding audit; their
classification is not revalidated against that unfetched main. PR1759 and1638
have reviewed local candidates; unrelated or protected PRs are not prerequisites.

Next: verify this coherent source/index and independent review, then reconcile
fresh main and complete gated publication. Afterwards qualify the actual installed
service and supply current authenticated task/model/principal/budget/verifier
inputs through existing owners. G1–G5 remain unproved. Source tests neither mint
admission nor demonstrate a native author, activation/rollback, later retained
benefit or autonomous continuation.

## Live authenticated generation scope — 2026-10-20

WSP00/5/6/10/11/15/22/48/50/62/71/77/97; current selection 19/P0.
Source base 5820daf8; nine existing production owners and eight test/support files.
Integration base 6dd48a5a inherits the independently reviewed legacy-owner
tuple repair, complete v13 signed-model regression and 324 KiB byte contract.
All 17 live source/test canonical Git-LF blobs remain exact. The 390/9,
Linux 2/0 and independent 16 counts below retain source base 5820 evidence;
Combined-source checks now pass: both generators, 36 binding tests with no
skips/failures/errors in 96.046s, and all three Node commands. Inventory
remains 1,451, registry 1,742/270; only the inherited runtime-binding repair
changes a member hash relative to the prior live manifest. Current digest:
`fd0969d46a01870d8bfaeaf5f78299be2f66467d32a11035f19936f92921b318`. Rebase binding receipt:
`high-live-lease-author-review/nonce-base-integration/bindings/review.json`,
SHA256 `1870bb658dbb15e13959deee41ecca63caae6414a551003169918b873c0d7ed4`. No core runtime suite was rerun.
The bounded same-inode red proves nested public leasing blocks while the outer
fence is held and succeeds after release. The private live-scope connection reuses
the existing permission and manifest-selection owners without nested locking.

The existing permission, generation, parent/effect, signer and nonce owners now
share one private authenticated generation scope. Every authorization use retains
fresh protected-owner, signed proof/model and current-generation checks; public
self-leasing APIs and the installed LOW service remain unchanged. Scope is bound
to thread/process, exact owner/repo, policy and generation, and expires on exit.
Failed checks or lease exit withhold the result; they cannot undo callback effects
or an already consumed durable nonce.

Connected Windows validation: 390 passed, 9 platform skips, zero failures/errors
across 25 suites in 389.797s. Separate Linux process controls: 2 passed without
skips in 29.394s, using the actual same-inode generation lock and signed files
with synthetic admission/installation seams. Independent core review: 16 unique
held-outs passed. Counts overlap and are not additive. Original fixture failures
and the bounded nested-lock red control remain in external evidence.

Final production bytes equal the connected tested freeze. Only the Linux test
gained a bounded watchdog before its two passing final controls. The independent
core review binds those production bytes; no independent publication or hosted
CI acceptance is claimed here. Evidence paths are relative to existing
`native-installation-inputs/current-time-independent-review/`:

| Receipt | SHA256 | Scope |
| --- | --- | --- |
| `high-live-lease-author-review/source-freeze-final.json` | `f5853a3d39461c1ee4ac5859883580765693dbfeccccc4422887a1e51e1cf20e` | Exact 17-file final freeze |
| `high-live-lease-author-review/author-review-final.json` | `3d7e49d5c139aa9720d463f6636e06f57c463ed73989ba8bbb3d48bf7356aa76` | Commands, preserved failures and truth limits |
| `high-live-lease-author-review/connected-review.json` | `e057d20e8e3dcec3511bf3aae383781bc1a5d76d57736221dd7b943400ebbdf2` | 25 suites, 390 passed and 9 platform skips |
| `high-live-lease-author-review/process-final.json` | `04935721e4a43dae2965453bdb9be8d1b7dd6ebf66930af110336cdef5e9f2ea` | Two actual Linux lock/process controls; synthetic admission |
| `high-live-lease-author-review/nested-lock-red.json` | `3c110e3e56b7a4577774b65588fc3918cee6dc87e911d799eb44016f588e2f57` | Bounded same-inode nested-lock red and released control |
| `high-live-lease-independent-review/independent-core-review.json` | `9f465821601dcf58689d16c89b15ff851281d576a44486c5ccc8ec8399824bbe` | 16 unique independent core held-outs |

Before rebase, generated closure contained 1,451 files, adding the nonce authority
and current-owner modules through existing imports. This is source closure,
not installed qualification. Registry 1,742/270 adds exactly five suites and
35 shard-only moves; existing classifications/quarantines remain unchanged.
The original binding checks passed 36 manifest/registry tests without skips in
80.266s, including staged-index binding. Node contract/preflight/async
each exit 0. Exact inventory bounds and cap+1 checks follow this inventory;
structural ceilings are unchanged. All 17 frozen source/test hashes remain exact.
The serialized-manifest byte contract explicitly evolves from 320 to 324 KiB
(+4,096 bytes/1.25%): pretty LF 327,910 and CRLF 330,885 fit 331,776,
leaving 891 bytes above CRLF. The original 35-pass/1-failure receipt is
retained; formatting stays indent=2. Actual LF/CRLF, exact-max acceptance
and max+1 rejection are tested; independent 4 MiB readers are unchanged.
This is a post-read, pre-parse accepted-input bound, not a preallocation
memory guarantee.
Binding receipt: `high-live-lease-author-review/publication-bindings/review.json`,
SHA256 `e6ab727aa667a1dc134b6748feeff87f2799ff1a9566209f27f928bb5cd81d29`.

Next 19/P0 (C4/I5/D5/Impact5): connect protected non-initial installed policy/source
admission, authenticated author/reviewer model-artifact loading and the existing
HIGH issuer factory path. This core does not select or install HIGH service.
Genuine work/model/reviewer/budget inputs, native qualification and author
admission remain required. Frozen runtime 294195cdb is unchanged; native author
tickets 0, paid model calls 0, no retained RSI gain.

The following nonce and parent checkpoints are historical source-bound evidence.

## Windows manifest byte contract — 2026-10-20

Actual readManifest independently accepts the current 1,449-member LF
manifest (327,430 bytes) but rejects its fresh Windows CRLF representation
(330,401 bytes) at the prior 320 KiB/327,680-byte boundary. Generated LF
checks alone missed this. The paired Node consumer/Python contract now
accepts at most 324 KiB/331,776 bytes, an explicit 4,096-byte/1.25% change.
This is the smallest whole-KiB bound also covering the independently
measured pending live-scope 1,451-member CRLF closure (330,885 bytes),
with 891 bytes remaining; 323 KiB would be 133 bytes short.

JSON retains two-space formatting. The current canonical digest and 1,449
member bound remain unchanged; this does not import the pending live-scope
runtime. Existing digest, shape, path and member checks, 2 MiB per-file,
32 MiB total, independent 4 MiB readers and WSP62 source limits remain.
The byte check follows readFileSync and precedes parsing; it is not a
preallocation memory guarantee.

Current-source validation: 36 binding tests pass, zero failures/errors/
skips; three Node compatibility commands exit zero. The actual reader
accepts LF, CRLF and exact-maximum valid JSON and rejects maximum+1.
Original failed byte evidence remains; no JSON packing or exemption.
Runtime Python files and manifest bytes are unchanged from the 901/5
startup run. Those startup counts are retained, not represented as rerun.
No native worker or installed HIGH authority is claimed.

Evidence in the existing next-startup artifact root:
`consensus-nonce-publication-20261020/compatibility-repair/`.

| Receipt | SHA256 |
| --- | --- |
| `independent/byte-contract-red/receipt.json` | `1903e132b50300774f8d0135eb09e2b5283ad2e3652ceb653784f1803d592945` |
| `byte-contract/receipt.json` | `9f4fdfa440b4068efd77726082a5199985c5ecac126cfacef125ae5a4e501d37` |

WSP00/5/6/10/11/15/22/50/62/97. Corrected-head CI and independent
publication review remain required; older 6d0686c41 CI is historical.

## Consensus nonce publication compatibility repair — 2026-10-20

Hosted PR2165 CI39289991059 found a real regression: a trailing comma made
the modern-owner version predicate an always-truthy tuple. Legacy owners
entered per-selection validation. The unchanged 10-case model-pair family
reproduces seven failures; removing the tuple tail makes all 10 pass.
The existing signed-model gate now covers both v12 and complete v13 owners.
The full hosted-startup selection runs locally: 901 passed, 5 platform skips, zero failures/errors.
Source hashes remain stable.
Independent review passes three legacy/v12/v13 behavior controls and
verifies the one-source-digest change with unchanged pins policy.
Regenerated digest pins retain the 1,449-file inventory and unchanged limits.
Both generators check current, 36 binding tests pass without skips, and
the three backend compatibility Node checks exit zero.
These synthetic fixture checks
do not establish installed HIGH authority or native worker execution.
WSP00/5/6/10/15/22/50/62/71/97. Exact receipts and commands are in dispatch.

Evidence: existing next-startup artifact root,
`consensus-nonce-publication-20261020/compatibility-repair/`.

| Receipt | SHA256 |
| --- | --- |
| `targeted-red/receipt.json` | `272ba282fda0cbf56462fc26f6d7758e424672b2860e6bef94478a06f7db0683` |
| `targeted-green/receipt.json` | `0d72763235a3af8e89e0f071e9558101b36792869b31d79c8eaa52838f745fcc` |
| `connected-green/receipt.json` | `9621d574d78e362599564050f41db8dd1c7bad64acbbb092ff5620de09e763a7` |
| `bindings/receipt.json` | `44bec7603d4cde9bace8899cad13346b915731d34c519ce8ca1a02acb063a3f3` |
| `independent/independent-repair-review.json` | `1ef5fda92ec2c97a29d434b8cfb7265b5fc6ef469280a5c706ccc9fb522a3e3b` |
| `independent/independent-integrity-review.json` | `70c6fc70052cc4ce4964a7a5b776930d36d824b13aade9ebe731c739730b2aec` |

The failed hosted run reported 894 passed/7 failed/1 skipped; it remains
failed evidence. Previous publication acceptance was withdrawn. Earlier
437/3 and 21-control results below remain historical component coverage,
not coverage of the missed legacy branch. New-head CI and independent
publication review must pass before merge. No threshold was weakened.

## Protected consensus nonce checkpoint — 2026-10-20

WSP00/5/6/10/11/15/22/48/50/62/71/77/97; selected 19/P0 (C4/I5/D5/Impact5).
Opt-in owner v13 adds a separately bound consensus nonce store and integrity
credential. Canonical owner, signed E0/current generation, custody and existing
MAC/SQLite state are checked; startup never provisions missing authority. V1–v12
and the LOW service remain unchanged. Instance-owned reservation handles prevent
cross-instance rollback; withdrawal still permits confined owned cleanup. The
existing authenticated one-step high-water recovery may write durable state.

Connected Windows evidence: 437 passed, 3 platform skips, no failures/errors in
351.02s, with 26 source hashes unchanged. Independent 21 controls pass on that
freeze; counts overlap and are not added as unique tests. Actual signed files,
MAC/SQLite transactions, restart/replay and concurrency are exercised with
explicit synthetic OS/installation/credential seams, not genuine admission.

The reviewed helper extraction moves only root-separation validation into the
existing owner-input module and re-exports it. Function and remaining module ASTs
match; the other 24 frozen files are unchanged. Loader 658 and owner inputs 263
lines satisfy the unchanged 675 limit; both cold import orders pass. Seven
consensus structure tests pass. Two additional atomic-provisioning size checks
still fail on the byte-identical baseline startup test file (712 lines; one
89-line test). These inherited debts are retained, not exempted or repaired here.

Evidence under `native-installation-inputs/current-time-independent-review/`
within the existing next-startup artifact root:

| Receipt | SHA256 | Scope |
| --- | --- | --- |
| `high-consensus-author-review/connected-review.json` | `0bb2d10d1b7b6f5d8c518210dd5f0db808ec2ab7ccb6103be032de5d9c695edc` | Exact command, JUnit and three platform skips |
| `high-consensus-independent-review/independent-review.json` | `faea322408e64d4981a1e049c3a27c4483003e17a148c5cb41ed87c20de5e15b` | Independent synthetic component held-outs |
| `high-consensus-author-review/loader-extraction/source-freeze-final.json` | `fabad5e075c8884f18e0379de927c0bd2621f5b93e1df5495144f4210aec7f6f` | 26-file post-extraction freeze |
| `high-consensus-author-review/loader-extraction/final-review.json` | `8c8cd177e8112bc385a8866b084bf6d2604419f5bf128da6754e2c0d38ec0da4` | Two-file AST proof, imports and preserved baseline size failures |
| `high-consensus-independent-review/loader-extraction-independent-review.json` | `f1b63914f1ac457af764b9e3efd433134ad5e8dc2352b4f5ee394f2de528468b` | Independent exact extraction; prior 21 held-outs retained |
| `high-consensus-author-review/publication-bindings/review.json` | `dc7f47d22af1f90c5b871bf5a1da08eefbafe72f4af5aef629eb0551b5a3b063` | Exact generator, 36-test and three Node results |

Generated runtime inventory is 1,449 files: only the new imported custody leaf is
included. The public nonce authority and current-owner leaves are source/test
validated, but are not imported or qualified installed runtime until the HIGH
join. Exact digest/cap bindings and registry 1,737/270 retain existing validation;
no quarantine or structural ceiling changes. Both generator checks pass; 36
manifest/registry tests pass without skips in 90.295s. Node contract, preflight
and async commands each exit 0; final 26 source hashes remain stable.

Next 19/P0: reuse one live authenticated WSP71/generation lease across current
parent/effect verification, nonce reserve, pre-sign checks, commit and rollback;
prove the existing same-inode lock path with bounded processes before installed
HIGH composition. Public self-leasing methods must not nest under that fence.
The existing installed LOW service remains LOW-only. Protected HIGH policy and
service composition, genuine work/reviewer/model/budget inputs, qualification and
native admission remain required. Frozen runtime 294195cdb is unchanged; native
author tickets 0, paid model calls 0, no retained RSI gain. PR2164 publication
closure is tracked separately; no pending remote check is counted as passing.

## Parent-consensus publication gate repair — 2026-10-20

PR2164 head51f9edce failed the hosted signing regression:1,467 passed/1 failed/
3 skipped,119.95s. Loader682 exceeded the unchanged675-line WSP62 guard; the
subsequent startup step did not run. Local single-case red reproduces it.
The exact existing root-separation helper now lives in the owner-input module,
re-exported at its original import path. Helper and remaining module ASTs are
unchanged; loader652/owner263. Independent57 differential cases and two cold
import orders pass. This adds no module and changes no runtime authority or cap.

Evidence under `O:/RedDog-Builder-Artifacts/rsi-initial-manifest-20261015/next-startup/parent-consensus-publication-20261020/`:
`loader-size-red.xml`/`.log` preserve the reproduced failure;
`loader-size-review/independent-review.json` SHA256
`8b2ec137e42131fdb03b8e4e11f1eeafd231153ac2c3fb05eadc42d6da5e560e`
binds the accepted extraction. Runtime manifest inventory remains1,448; source
hashes and two exact digest pins are regenerated. Validation/publication receipts
remain separate from native execution. No worker admission or retained gain.

## Parent-consensus connection — 2026-10-20

WSP00/5/6/10/11/15/22/48/50/62/71/77/97; selected19/P0 (C4/I5/D5/Impact5).
Source base5862eea0; publication base main824d0f71 differs only in the previously
reviewed security ledger. Retrieve exact owners after the recorded Holo authority
HEAD mismatch; freshness UNKNOWN/gap true, no unchanged retry or reindex.
Historical checkpoints below are evidence, not current runtime authority.

The candidate extends existing parent/effect, principal, model, signer and valve
owners. Owner v12 separates reviewer designation domains; principal v3 admits one
per domain. Exact model-selection ID/digest entries retain protected signed input
verification, with1–9 entries and shared54-read/8-MiB bounds per verification pass.
Repeated passes consume that budget again; this is not a total request budget.
Model membership does not prove actual author execution. No model promotion occurs.
Parent/effect proof v2 preserves policy without legacy projection and removes only
a duplicated parent to remain within the unchanged16,384-byte limit. Parent-v2
RPC releases/reacquires the existing generation fence and revalidates; legacy HIGH
and LOW are preserved. Grant expiry cannot exceed approval. Reservation failure
attempts rollback; durable restart recovery is not established by synthetic tests.

Independent review reproduced generation expiry and clock rollback during parent
verification. Final current-use checks enforce nondecreasing time and recheck
both generation and shorter peer expiry after verification at collection and use.
No evidence boolean or serialization substitutes for current verification.
Both independent lanes accepted the same44 frozen Python files:20 signed-model/
current-use cases and17 Linux RPC/nonce cases, no failures/errors/skips. The Linux
control uses a real second process and same-inode lock; owner/model/nonce admission
seams remain synthetic. Final59-suite Windows run passes1,545/22 platform skips,
zero failures/errors in533.14s with all45 tested hashes stable. Preserve the initial
1,539/6/22 result: one stale schema-negative fixture and five startup failures from
pytest fixture-boundary collapse under -c NUL. The same collection/five selected
tests passes with explicit repository root; CI also pins its root. Production
guards remain intact. Post-run EOF cleanup removes four bytes, AST unchanged.
Final45-file freeze separately binds that formatting and test-only correction.
The existing startup CI selects the six new suites; installed proof is still absent.

Evidence root: `O:/RedDog-Builder-Artifacts/rsi-initial-manifest-20261015/next-startup/`.
Under `native-installation-inputs/current-time-independent-review/`:

| Receipt | SHA256 | Scope |
| --- | --- | --- |
| `parent-consensus-author-review/connected-review.json` | `03f1b8f78e4613a9e12ffbda9c71bb85611480dc872fa7416e4951c56573267e` |exact argv/JUnit/skips;1,545 pass/22 skip;45 tested hashes |
| `parent-consensus-author-review/source-freeze-post-format.json` | `e4cbec996e46ae1c23c306146c4577572f223aed27d13fc071ea54ae52117a06` |45 publication source files |
| `parent-consensus-author-review/eof-format-equivalence.json` | `91a1ec6135114f7315141ed0ca506d7bf1384ce7f6513a8d969ba31cedf83737` |only four EOF bytes removed; identical AST |
| `parent-consensus-author-review/source-freeze.json` | `06c5f13ece9925dc8051a097d7a4919b3e4066889504951144a7c93fe06fd721` |44 frozen Python paths |
| `parent-model-independent/independent-final-review.json` | `ae86f0e5439a609cdca50d68aff1f30902a37b951723e610393b77ff33487f92` |20 held-outs; original red controls retained |
| `parent-consensus-independent-review/independent-rpc-nonce-review.json` | `4fe9917bcead45b5125276225eea3cb5491984c0776b74616ec2a682d146a04f` |17 Linux controls; original harness failures retained |
| `high-installed-composition-readonly-5862-parent-candidate.json` | `2fa859b4a8c9a2b762ce254aa1f628721b3c02376262d3460275a56124599992` |next connection audit, not runtime readiness |

Publication binding evidence is under `parent-consensus-publication-20261020/`:
`publication-source-binding.json` (SHA256 `db24db50a2b8af797c5b6402bc471aac7e03089d99a9e394eb45edbd55eb3b1d`)
binds all45 reviewed sources to staged canonical bytes; normalization is CRLF to LF
only. `incremental-independent-review.json` checks manifest/CI/registry scope;
`independent-harness-review.json` independently verifies the pytest root mechanism.
Final manifest has1,448 files, exact cap/cap+1 checks and regenerated digest; all8
manifest tests and three JS compatibility commands pass. Registry1,731/270 remains
current; existing quarantine policy is unchanged. Security/remote publication
receipts remain separate from component execution and native readiness.

Current component evidence does not install HIGH custody, prove durable recovery,
or admit a real author. Native author tickets0; paid model calls0; coordinator
cost unknown. Frozen qualified294195cdb is unchanged. The installed LOW service
continues rejecting HIGH. Next after exact-source closure: supply a separately
bound durable consensus nonce and protected HIGH composition through existing
startup, signer factory and bounded socket owners. Authentic work, reviewer/model
and budget inputs, then native qualification/admission, independent evaluation,
authorized activation/rollback and later retained benefit remain required.

## Policy-bound parent-consent prerequisite — 2026-10-19

Publication closure (2026-10-20 JST): PR2163 merged824d0f71dade7dabc25afa1b778f8e3eb099a1e1.
Its tree096306cdbff713be600c7986d0abfc04aa4c6af0 equals reviewed
f9ed1661833566121af1cd4c9fc32460192e9280. All12 latest PR checks passed;
superseded draft CI39269955484 was deliberately cancelled, not passed.
Final CI39270617128 reports775 passed/1 skipped in the connected startup step.
The separate reviewer artifact verifies14 cases and4,793 exact Git source hashes.
Merged-main CI39272664400 and CodeQL39272667724 passed; all11 main checks passed.
Independent merge receipt SHA256 `86367416016eda1c30de2bcc2cc965d3494dd745719ce6257a5ef4a6890e9362`
and main-validation receipt `119d75095a4288901344e0477b80595943e9973f6bf35f4f1b17c4a441ec072c`
are under the evidence root below at
`descriptor-path-publication-review/native-handshake-20261019/admission-closure-20261019/response-slice/v36-publication/parent-consent-publication/main-824d0f71-independent/`.
The clean publication worktree was archived; pinned runtime294195cdb is retained.

Source base58f4599d3f89620b0c12178a027a4bfbb8795ca1. PR2162 is merged; its tree
matches reviewed f461210dc1f53aaed16cc86cb5a1c11388fdd853. All12 final PR checks
and merged-main CI39264967497/CodeQL39264966452 passed. Independent artifact
review validates14 cases and4,787 exact Git source hashes. This closes source
publication/collection coverage, not real work admission.

WSP15 selects18/P0 (complexity4, importance5, deferability5, impact4). After
accepted synthetic v36, the smallest reusable missing connection is distinct
parent consent. Registered identity, later effect consent and downstream work
authority cannot approve their own parent. Source lookup used exact files after
the existing governed Holo query rejected authority-root HEAD mismatch; freshness
is UNKNOWN with a coverage gap. No reindex or fabricated retrieval receipt.

Opt-in owner v11 now supplies a narrow parent registration. Its detached signature
binds the exact HIGH/worktree_create parent, canonical policy digest, beneficiary,
consenting issuer, RedDog, owner and current generation. Existing principal,
lease, crypto and artifact owners perform verification. V1-v10 remain compatible.
Independent review found and repaired policy loss through the old sovereign result:
the final distinct `ParentConsentEvidence` retains policy and is rejected by
legacy execution consumers. It is data requiring deliberate trusted current-use
composition, not a grant. Policy validity alone does not attest policy provenance,
reviewer/model independence or budget. Withdrawal/rotation uses existing owner and
generation replacement; no new per-assertion revocation store or continuous
immutability claim is introduced.

Connected18-suite validation passes512/2 existing Windows skips, no failures or
errors. Focused96 is included, not additive. Independent37 passes without skips;
all18 frozen source hashes agree. Real signatures/artifact IO are exercised with
synthetic OS owner/lease seams. Native author tickets0, paid model calls0;
coordinator cost unknown. No native execution, runtime deployment or admission
is established by this slice. Frozen runtime294195cdb is unchanged.

Evidence root: `O:/RedDog-Builder-Artifacts/rsi-initial-manifest-20261015/next-startup/`.
Receipts are immutable; SHA256 identifies exact bytes, not authority by itself.

| Receipt relative to evidence root | SHA256 | Result |
| --- | --- | --- |
| `native-installation-inputs/current-time-independent-review/parent-consent-author-review/connected-review.json` | `a28fb90487e56c1113aa7f8c8ca8ba80130168b8cd35e6653bb74b8fd1416e66` | exact command,512 pass/2 skip,18 hashes |
| `native-installation-inputs/current-time-independent-review/parent-consent-independent-heldouts/independent-review.json` | `fbcf763b983943a7304d5747c04e32205b504e7f8ea9c85ffcc78725fabeb99c` | independent37 pass,source unchanged |
| `descriptor-path-publication-review/native-handshake-20261019/admission-closure-20261019/response-slice/v36-publication/pr2162-merged-independent-closure.json` | `fa8b32b95ae56e5b50203a9bfb6f8937bf5b6ac92e5c03657709b6d389c8d843` | reviewed/merged tree equality |
| `descriptor-path-publication-review/native-handshake-20261019/admission-closure-20261019/response-slice/v36-publication/pr2162-main-validation.json` | `c9063baaee7e7367e77f3b0880f011cf61608d479e05c74891ac997fae829143` | exact merged-main CI/CodeQL success |

Re-observed after publication. Next eligible19/P0 (C4/I5/D5/Impact5): reuse the trusted parent-policy
and consensus owners to consume policy-bound consent with current reviewer/model
and budget inputs. Keep the two unresolved canonical verifier gates closed until
that composition is independently demonstrated. Then one admitted author ticket,
independent verification, authorized activation/rollback, later retained benefit
and bounded next selection remain the root roadmap acceptance sequence.

## Qualified runtime and v29 handshake — 2026-10-19

PR2160 merged `358fb2e34e34bb01342bd92ff80d3ceda413334c`; reviewed head
`ec7a0e438ae18ef5d1088cd890d126a19b8b95f1` and merged main share tree
`afeadba93021def81ba576626d2dfa3cc90d2f53`. Exact-head CI39238676964 and
CodeQL39238674221 passed; merged-main CI39240425401 and CodeQL39240425222 also
passed. The clean source checkout is retained because active
native preparation imports its pinned source. Publication closure is verified;
passing CI is not evidence that the handshake succeeded.

The new runtime independently qualifies 2,683 files/358 directories, including
1,246 exact Git sources and 1,437 runtime files. Both deny/Unix profiles pass;
four absent-owner entrypoints reject. Descriptor SHA256
`fe195a4f4dace47b4f6f3236dbee2848fb11711fe88f8b54c3a2278a296c2640`.
Optional deferred imports remain outside the selected qualification scope.

One same-boot, unprofiled ABBA block measured full guard means 2.957392s baseline
and 2.196585s candidate, descriptively 25.73% lower. Each build has two process
invocations with two guards each. Profile-total means were 8.316657s and
6.301675s. Cache/warmup/order effects and within-invocation dependence remain;
these samples do not prove causal gain, request latency or retained RSI benefit.
All four observation units were independently absent afterward.

Fresh v28 preserves authority, deadlines and no-observer configuration.
Installation passed in 37.496s, revocation in 1.988s; handshake exited2 in
120.255s. Root/issuer/target reached readiness. Requester rejected after5.741641s;
target handled1/exited0, issuer handled0/exited2 with the generic resident error,
and root handled6/exited2. Issuer elapsed/CPU60.728467s/56.832826s; root
elapsed/CPU91.701923s/1.900514s. Compared with v27, different boots and one pair
do not establish causal performance improvement. No inner exception is observed.
Observation completion remains false, cleanup-loop completion true. Preserve the
historical target reset-failed_exit_1; all seven units are independently absent.
Independent review binds25 sources,12 refreshed outputs,9 pins and4 invocations.

Micro reconciliation: resident `requests_handled` changes only when the complete
serving function returns. Zero therefore does not mean no backend processing.
A rejected backend response alone does not produce the resident runtime-error
code. Source shows two full runtime guards per completed root LOAD proof, plus
startup/current-input checks; no request-time count was measured in v28.

Fresh v29 preserves exact ec7a source/runtime and existing bounds. Installation
and revocation pass; handshake rejects, with no outer stage timeout. The local
observer records30 callbacks without exhausting its cap. Exact `SigningResponse`
public status is `accepted=false`, `grant_service_not_admitted`; subsequently
resident `_serve_requests` line239 emits C_RAISE at `connection.sendall`.
This connects the generic resident error to the send operation, but does not
identify exception type/errno or the earlier backend rejection branch. The sign
return record has no timestamp: the protocol-dispatch region is bounded by
160.823410063s and179.236623857s; it is not an exact backend-return measurement.
Requester exit is165.868243s and send C_RAISE is179.236663079s. No causal clock,
client-disconnect or observer-overhead claim follows. Observation completion is
false, cleanup-loop completion true; all seven units are independently absent.
The historical `reset-failed_exit_1` remains evidence. Review binds25 sources,
12 helper outputs,9 pins and4 invocations.

A separate harmless native control proves a launcher lifecycle defect:
`Type=oneshot` with `RemainAfterExit=yes` leaves a successful process
`active/exited`, while `systemd-run --wait` waits for deactivation. The pre-v30
launcher waits for that parent process before its owned stop. In two confined
`/usr/bin/true` cases, yes stayed pending until owned stop, then returned0;
no returned0 without a stop. Both units are independently absent. This proves
a harness wait cycle, not the issuer's backend rejection.

At the v30 checkpoint, WSP15 retained dependency19/P0 and executable slice18/P0 (C3/I5/D5/Impact5):
localize the actual backend rejection branch through the existing bounded
observer, then repair the demonstrated cause. The lifecycle slice is now evidenced. The accepted v30 package changes only
`RemainAfterExit=no`, exact already-absent cleanup recognition, identity/absence
recheck before reset and separate post-cleanup launcher status, plus fresh fixture
names/pins. It preserves the v29 observer, source/runtime, authority, deadlines
and handshake/closure acceptance. Independent offline review passes41 grouped
checks (14 package/rebased lifecycle,5 held-out lifecycle,1 context proof,
21 unchanged-observer CPython checks); these are reruns, not additive unique
coverage. Root applied the exact package. Fresh v30 installation passes in39.353s
and revocation in2.447s; handshake exits2 in98.031s, full139.941s. Observation
completion and cleanup-loop completion are both true, with no nested timeout or
cleanup errors. The target launcher exits0 before and after cleanup and its unit
is already absent; its ready InvocationID and exact attempt description match
independent journal metadata. All seven units are independently absent afterward.
Root/issuer/requester exits remain2 and clean_service_closure remains false.
Thus the wait-cycle correction is evidenced without converting rejection to success.

The unchanged v30 local observer again records30 callbacks, exact rejected backend
status and sendall line239/offset266 C_RAISE. Backend branch/exception type remain
unobserved. Issuer elapsed/CPU66.403149s/61.799752s, root97.680435s/2.248435s;
requester5.794445s. These are descriptive unit timings, not causal gain. Review
verifies25 exact sources,12 outputs,9 pins,6 refreshed files and4 invocations.
No author/provider admission or retained RSI benefit is established.

V31 local PY_START/PY_RETURN observations identify the normal rejected return
at `_CurrentLowGrantBackend._sign_current` line192/offset486: the factory did
not produce an accepted backend. Its internal rejection code was not observed.
The fixed30-second-profile hypothesis is false: issuer custody derives its
profile from the current credential/policy expiry. Actual clock samples inside
the factory remain unobserved.

Independent source and exact-decoder controls find a concrete fixture defect:
the preparer writes plain hex for target/issuer audit credentials, while the
canonical decoder requires `AUDIT_KEY_PREFIX` and validated base64. Assembly,
credential mounting and UTF-8 resolution do not transform those bytes. V32
changes only those two fixture roles to the canonical codec with a decoder
self-check; integrity-role bytes/modes remain unchanged. Nine codec controls,
12 final-byte author package controls and six independent package controls pass;
these overlapping runs must not be summed as unique coverage. The independent
pin-set test correction is preserved; candidate bytes were unchanged. Six managed
files/five changed include fresh identities/pins; launcher/observer/lifecycle,
source/runtime, authority, lifetimes and deadlines are unchanged.

Fresh v32 installs in39.025s, revocation passes in2.132s, and handshake exits2
after94.009s; full post-readiness execution135.281s. Inner signing now returns
accepted at line193/offset542 (168.647847016s), and outer authorization returns
accepted at line175/offset348 (175.709961977s). Later `sendall` line239 raises
at175.710145756s. Requester exit162.009262s precedes that send by13.700883756s.
Inner entry-to-return is3.189762773s; entry-to-outer-return10.251877734s excludes
unobserved earlier work and is not full sign duration. Dispatch-to-response is
18.750249198s. The target has no active observer in this trial: its only exposed
failure is invalid signer response. Timeout/errno remain unobserved; v25 does
not supply v32's cause. All seven units are independently absent, observation
and cleanup complete, original rejection preserved. Review binds25 exact sources,
12 helper outputs,9 pins and4 invocations. This validates the fixture repair's
advance to accepted signing, not a completed handshake or author ticket.

V33 install38.391s/revocation2.063s pass; handshake exits2 after93.383s and full
execution takes133.943s. Inner/outer signing again returns accepted before a
later send failure. Target monitoring is `setup_failed`, zero callbacks: its
exact built-in metaclass check incorrectly rejects the canonical Protocol class.
Original component fixtures omitted that inheritance and missed the setup defect.
All seven units are independently absent, observation/cleanup complete. No current
target timeout or errno is established. The candidate observer repair retains
exact source/code/base checks, local masks and cleanup, with24 author controls,
four independent held-outs and an actual installed-module import/setup probe.
The independent metaclass control initially failed while constructing its fixture;
that record is retained, then corrected without changing the candidate.

A separate exact-source regression proves authenticated config30 reached the
nested client without its timeout keyword, using the existing default5. The
two-owner repair forwards `config.timeout_s` through the existing supply loader
and socket builder. The public keyword retains default5, requires exact finite
non-Boolean int/float in(0,30], and does not change signed request/grant expiry,
generation/revocation checks or acceptance. This is a per-operation wait, not an
end-to-end deadline. Windows connected validation:166 passed,2 Linux-dependent
skips. Independent Linux validation73 passes with no skips, including real
temporary AF_UNIX/process-lock and symlink controls. Both changed suites are in
the existing signing-composition CI step. Those source tests alone do not prove
native benefit; the later qualification and trial are recorded below.

Exact source `294195cdb96e1ef70d146bb3e6b3fa16ea71e37e` independently qualifies
2,683 files/358 directories under descriptor
`6ab8c14fb905666d1f5d04252dec0234747c2a9b1529657d95ffaba8fc70d950`.
Both confined profiles pass, four absent-owner entrypoints reject, and all nine
qualification units are absent. Optional deferred imports remain unqualified.
The runtime/source delta contains only the two timeout-forwarding owners.

Fresh v34 install37.769s/revocation2.046s pass; handshake exits2 after93.705s,
full133.632s. Issuer inner/outer signing returns accepted at monotonic194.301334642
and201.218207854. The target client returns accepted at201.218680125. Issuer and
target exit0; requester exits2 with `REJECT_SIGNER_SOCKET_RESPONSE_INVALID`.
Target observer is enabled28callbacks and issuer41; neither cap is exhausted and
neither records C_RAISE. These local observations do not prove every downstream
operation succeeded. Independent review verifies25 source bindings,12 refreshed
outputs/9 pins and four invocation identities; all seven units are absent,
observation/cleanup complete and no cleanup errors. Root handled10 counts returned
connection handlers, including rejected/error responses, not successful LOADs.
Its later generic error is not a demonstrated cause of the target rejection.

V35 install38.965s/revocation2.093s pass; handshake exits2 after94.125s,
full135.297s. Local target observations identify `_resolve_and_sign_current`
line152/offset126 returning `REJECT_SIGNER_SECRET_RESOLUTION_FAILED`, propagated
through all four observed backend returns. The exact branch is the returned
object type/`ok` gate at151, not the exception catch at150; an early reviewer
interpretation was corrected against exact source. Inner client returns accepted;
the requester still receives sanitized RESPONSE_INVALID. All seven units are
independently absent, observation/cleanup complete, no cleanup errors. Review
binds26 sources, six refreshed outputs/nine pins, unchanged inputs and four
invocations. The32 target callbacks include newly observed returns and are not
comparable with v34's28 as a performance measure.

An offline public-input probe reproduces a separate configuration mismatch:
actual v35 target profile60 versus credential window300. Exact resolver lifetime
calculation at synthetic elapsed1/100/239 returns299/200/61; the existing factory
rejects all three with FAIL_PROVIDER_TTL_EXPIRED before secret value access.
Remaining59/60 passes the TTL predicate;61 rejects. This does not observe the
v35 factory's actual rejection code or clock. The existing issuer instead derives
its profile from authenticated remaining custody/policy lifetime.

V36 install0/39.146s, revocation0/2.076s and handshake0/94.111s; total135.444s,
without timeout or retry. Independent archival verification checks both Ed25519
signatures and exact request/response binding against the live accepted record.
The target factory now returns ok=true/NONE and all observed backend returns
accept. The fixture explicitly changes target profile ceiling60 to validated
`args.ttl` (300); absolute credential/policy expiry and signed request/grant30
remain unchanged. This does not establish the actual v35 provider rejection code.
Target, issuer and requester exit0; root exits2 with its generic runtime error.
Therefore `clean_service_closure=false` remains a failed criterion even though
all seven units are absent, four invocations bind and cleanup reports no errors.
Root handled10 counts returned handlers, not successful LOADs; an idle-timeout
cause remains unobserved. This proves a synthetic LOW prerequisite, not real
author admission, paid provider execution or retained RSI benefit.

Current WSP15 next18/P0 (C4/I5/D5/Impact4): resolve the existing parent/work/model/
verifier/budget admission path from authentic inputs. Do not repeat the accepted
handshake or widen LOW authority. PR2161 merged122fec8c6 after exact-head
checks and independent review; merge tree equals reviewed8b473f. Exact merged-main
CI39249090093 passes7/7 and CodeQL39249089610 passes4/4.

Macro reconciliation: no installed trusted parent policy/sovereign provider was
found in the scoped source search or92 open PR titles; nearest candidate PRs do
not own that composition. Existing callable supplier injection is not an
authenticated provider. Final-effect consent cannot substitute for parent
approval. The post-valve lease issuer is already wired and must not be duplicated.
The October16 public provider receipt names OpenRouter-backed OpenClaw/Hermes
routes, with no zero-paid local route established; it is historical configuration,
not current health or admission. AgentDB assurance reservation exists, but no
current public distinct-verifier reservation was found. Its getter can expire
leases and was not used as a passive read probe. Actual parent/work/model evidence,
budget, independent verifier and qualified effect-capable composition remain gates
for that current effectful integrated path; this is not a universal requirement
for every no-effect provider proposal.

Additional reconciliation separates LOW proposals from effectful writing. The
existing `signed_0102_readonly_review:*` / `AUDIT_NO_EFFECT` / dry-run-valve path
uses authenticated AgentDB admission, but selects 0102/Fusion review. No existing
upstream OpenClaw/Hermes author binding was found there. LOW is not a permission
bypass: current snapshots still require write/admin permission. The separate
`attest_architect_proposal` operation requires HIGH/ULTRA. Reuse these owners if
an upstream no-effect binding is admitted; do not invoke a private capability
issuer or import elevated writing prerequisites solely from the current pipeline.

October19 read-only Windows probes supersede old reachability only: LM Studio
lists nine models with zero resident instances; Ollama lists/loads none. No
inference, loading or configuration change occurred. The prior eight-call Qwen
experiment remains NOT_QUALIFIED_AS_APPROVAL_VERIFIER: baseline2/4 verdicts
correct and0/4 accepted; candidate2/4 correct and1/4 accepted. Do not repeat the
unchanged trial or promote from catalog presence. The existing owned model
lifecycle supports a future fresh bounded transport canary; occupancy/context
limits are not a hard RAM/VRAM reservation, and such a canary would not establish
quality or admitted author execution.

All paths below are relative to the existing evidence root
`O:/RedDog-Builder-Artifacts/rsi-initial-manifest-20261015/next-startup/`:

| Evidence | SHA256 |
| --- | --- |
| `native-installation-inputs/current-time-independent-review/v36-independent-review.json` | `36615a9c5d3f64734321b2fbabeb66f18a95709d1443c5abb2f1b9bd8c56dd3c` |
| `native-installation-inputs/current-time-independent-review/v36-target-local-transport.json` | `36cb7ec4334b3d396c0a220d4a68fd7c2ad674ea96532b85fdd2d3fc06dfe12f` |
| `native-installation-inputs/unified-independent-review/v36-target-provider-ttl/independent-review.json` | `db85183d6487bdea7748b6f33b09dd4d55d641a148f848cadd6ce4d242a02fb5` |
| `native-installation-inputs/unified-independent-review/v36-candidate/independent-package-review.json` | `6fd90d56fec9ec1603857460e465b90fa343da13dc93400bb56ca0a7fbe9d901` |
| `native-installation-inputs/current-time-independent-review/v35-independent-review.json` | `9683122c7f1ae4e99f05a4e06311ae6428e2b0e6cda393e8a321fca35a0f212d` |
| `native-installation-inputs/current-time-independent-review/v35-target-local-transport.json` | `3af4c65d46f3105d2f508c9df7f3b575933e5a50ded085ee64af0e4de002b692` |
| `native-installation-inputs/current-time-independent-review/v35-target-provider-ttl-probe.json` | `2b5c79bfd8ac66e77aa54d34d6d27ef2286517c14705cbbfc8bf22c905e6edcc` |
| `installed-execution-qualification/all-role-294195cdb-v1/independent-readonly-review/independent-review.json` | `101f45f8997a14698bdd921b1463c3345d94b8214d2404a6137eeb40311d2116` |
| `native-installation-inputs/current-time-independent-review/v34-independent-review.json` | `7ebf08818f885e867d9d0a7db38423eae587372fc3180fca630327132f22efc4` |
| `native-installation-inputs/current-time-independent-review/v34-target-local-transport.json` | `542d0df516c4e871effd02acc25b4ed5d483d6104e27cade07f65261058cd628` |
| `native-installation-inputs/current-time-independent-review/v34-root-service-interpretation.json` | `94bf193fc7580306332ac3aefa2fdfbc27b69f00927fe1555209c7490a971f68` |
| `installed-execution-qualification/all-role-ec7a0e438-v1/independent-readonly-review/independent-review.json` | `6a6dee7cded7f5b3c46f2a5b127d231d0151b6535c7e0072e717dc530bded3aa` |
| `installed-execution-qualification/guard-cost-abba-ec7a0e438-20261019/independent-measurement-review.json` | `a15c0bea40ec0a945bc6b83a21fb28e944e05732322d0332ab91a6c122bd7abe` |
| `native-installation-inputs/current-time-independent-review/v28-independent-review.json` | `837c89b528fc9a46d348b2d2908869472d4700ddcc1a6e1fe8a6036d4371c10d` |
| `native-installation-inputs/current-time-independent-review/v29-independent-review.json` | `042b39cdd206afcf741c1a7d2c7f82d09b80552fee8b62625b3befb0b513eb79` |
| `native-installation-inputs/current-time-independent-review/v29-local-transport.json` | `e1285c0476c675e37879e8f10349b4129f12da04809a32be4ae9e19b5c20bab1` |
| `native-installation-inputs/current-time-independent-review/oneshot-wait-observation-5dcbda0a32ed421cbc5194a0d3592c71/independent-review.json` | `66404fb7aba6c41fc8c1ccf7bf53761f259b484c75d9d8639d4a707d8fd94333` |
| `native-installation-inputs/unified-independent-review/v30-candidate/independent-review.json` | `c7fcea4286cefbf6f56877b22597b34c0556019810ec2e941171f788233e9efb` |
| `native-installation-inputs/current-time-independent-review/v30-independent-review.json` | `d9c28e065098fc55447b18f739249fb75c8d96bc3a0abe4c5fd99281f672b710` |
| `r15-admission-prerequisites-ec7a0e438-readonly.json` | `45d7cdf94f7e50916373571c012bc8dc85eda4b6d3c5455dad15ffe7a59fb546` |
| `native-installation-inputs/current-time-independent-review/authentic-admission-owner-pr-audit-ec7a0e438.json` | `96eab2cac69e7ca28f3bd0a93471e7b25712f4144cdd02648aa9a8a3f9998681` |
| `native-installation-inputs/local-provider-readiness-20261016.json` | `21a01e3ff8e793e2c875055dc3e69926858ecb384486afccc9ccb8b3456e5719` |
| `native-installation-inputs/current-time-independent-review/v31-independent-review.json` | `7bff0fc62152681d2ad9c09dc5ce67282edda7d65533894c98035861936f6734` |
| `native-installation-inputs/current-time-independent-review/v31-audit-key-format-independent-probe.json` | `230117351d1f8731298e8b5306839db51e9e8350e4628a7d3bf7486b7d4de1a2` |
| `native-installation-inputs/unified-independent-review/v32-audit-codec/independent-codec-review.json` | `0cbd2605bd8946a74e331361167bed8dbadd9469612f380664fca1b5252fe40b` |
| `native-installation-inputs/unified-independent-review/v32-candidate/independent-package-review.json` | `257d3f5ae5e10b4ef69bfd40e2d0f425f64ea3b86617368aeb7c7708eb6e3b7a` |
| `native-installation-inputs/current-time-independent-review/v32-independent-review.json` | `327d9a8f69d2d724167c8e7d50848939ff5357631eed1335c78109df08efbb48` |
| `native-installation-inputs/current-time-independent-review/v32-temporal-outcome-review.json` | `c6d1d4917700c621e8f5207b8d8b4bb6ab90708259ab2005af13aa627c2f8075` |
| `native-installation-inputs/current-time-independent-review/low-readonly-provider-authority-audit-20261019.json` | `437aab39758573249b1ede2e7bde46a936ab02306e209695897117a8d655bbe9` |
| `native-installation-inputs/local-provider-readiness-20261019.json` | `9e850d75ae4481ea8a3dac6671cc898642a777f8992b6acebf1e3c978641487d` |
| `native-installation-inputs/local-provider-qualification-history-20261019.json` | `5c63b0fe7336d1e4ff5f497655ea8f0e45d6badfb9b1fe9a3360a7998d53b0d0` |
| `native-installation-inputs/current-time-independent-review/v33-independent-review.json` | `81931278a0755550d3b14d40e200235f589fcf12c8d5e09a89effaf95271fc10` |
| `native-installation-inputs/unified-independent-review/v33-protocol-repair/frozen-author-review.json` | `ae3fa21848af6c7c8f51d15404177a8da2a0fdf4568e0d9852869112386207b4` |
| `native-installation-inputs/unified-independent-review/v33-protocol-repair/root-independent-review-corrected.json` | `9555d19638e7f3ff157e39962992ff30e9629e98ffbae62bd91258ca145cfeea` |
| `native-installation-inputs/unified-independent-review/v33-protocol-repair/installed-setup-probe.json` | `f81faa3ffae4c9b6740e620e2bf1b5a367ece2bd019239d8dd702e738a3c80af` |
| `native-installation-inputs/current-time-independent-review/timeout-propagation-author-review.json` | `c7fb46581782bae4fdb130d5f1eaf670c4f66b303be695c1329da9b956d0275e` |
| `native-installation-inputs/current-time-independent-review/timeout-propagation-independent-review.json` | `0c29a5f54fb1502eee93fbe6492cedf2cd9ef189b14ac319d53fb280c2d049c8` |
| `descriptor-path-publication-review/native-handshake-20261019/admission-closure-20261019/pr2161-merged-main-closure.json` | `8812f8f1ef40409461783fea3499c0c3c9357efc89d5b1015f434d42f6274512` |

Synthetic authority only; native author tickets0, paid model calls0, coordinator
cost unknown. Codex review is independent source review, not resident worker
provenance. No completion gate advances. Historical checkpoints below retain
what was known then; this section supersedes their pending-qualification status.

## Native requester rejection and source publication — 2026-10-19

PR2159 head `1e203d5de9bb8c6ee17f2f5e0d52bffb2317272d` merged as
`bb9d3f802fc3f9283c5f7b611f444dce0e56470e`. All 19 recorded exact-head check
runs passed (12 distinct check names); main CI39222572582/CodeQL39222573026
also succeeded. Both trees are
`c7045432ea7a2e065e6de5ca0f9d711e947354e5`. The owned source checkout is clean
and retained because the active native preparation still references it.

The independently checked fresh runtime has2683 files/358 directories:1246 exact
Git sources and1437 pinned runtime files. Both confined profiles pass; all four
absent-owner entrypoints return2. This is negative qualification, not authenticated
startup. Deferred optional imports are not qualified by these selected paths.
Descriptor SHA256 `86472215f3ddea3eca8cd4625d321e65372d9b3ef0526606777b9746dd829d4a`.

V21 uses synthetic authority only. Installation and revocation pass. Root, issuer
and target reach socket readiness; target serves one request and exits0. Requester
exits2, preserving backend/runtime `REJECT_SIGNER_RESPONSE_INVALID`; the outer
handshake-verifier reason is `signer_peer_handshake_response_rejected`. Client
transport/JSON failures have distinct SOCKET codes. The target's caught exception
is unobserved: do not assert which backend check failed from this generic code.
Root start-timeout follows requester exit by3.58855s and is not established as
the cause. The launcher reports TimeoutExpired during closure and target
reset-failed_exit_1; all7 owned units are independently not-found/inactive/dead
afterward. Preserve both the historical cleanup error and later absence.

V22 reproduced installation/revocation acceptance and requester rejection in
101.628s after readiness. Its target diagnostic exhausted4096 RAISE callbacks;
the only retained location was `runtime_artifact_safety._is_relative_to:525`,
where the ValueError is handled and returns False. This is diagnostic noise,
not evidence of the request's cause. All7 units are independently absent; exact
source/descriptor bindings, helper pins and attempt/InvocationIDs match. The
next diagnostic must survive that handled-exception flood while preserving
same-frame and propagated failures, source confinement and original outcomes.
V22 review SHA256 `687b2dd511ca7ab2bc4f22f0a153033a9992cb5bf36feda78a9c1d3fd5e906be`,
at `native-installation-inputs/current-time-independent-review/v22-independent-review.json`.

V23's revised observer passed actual CPython noise/late-failure controls and
captured the native chain without exhausting its cap:7 scoped/185787 total
callbacks. `require_secret_grant_signer_response:103` rejected the inner response,
propagating through `_sign_grant:120`, `issue_grant:76` and initial `sign:54`.
That check establishes wrong response type or accepted-not-true; it does not
identify the inner rejection code. Target signing was not reached. Installation
and revocation pass; handshake rejects after101.313s post-readiness. All7 units
are independently absent. No issuer final outcome was emitted. The client has
a5s default, but timing alone does not prove a timeout. Observe only its fixed
public status code before selecting a repair; preserve unknown source locations.
V23 review SHA256 `b026ea50d752e959bfa38897f15721011bf50a4d5ec61463766d67efdce50812`,
at `native-installation-inputs/current-time-independent-review/v23-independent-review.json`.

V24 closes the diagnostic coverage gap: actual CPython tests retain unlined
context-manager unwinds and observe only the exact client's fixed public return
codes. Author53 checks and independent7 actual-event held-outs pass, with shared
fixture and overlapping prior coverage disclosed. Independent package review
binds six changed helpers, nine pins and31 source-defined public enum literals.
No production source, authority, timeout, TTL or isolation setting changed.

The fresh native trial passes readiness30.067556s, installation and revocation;
handshake rejects after100.683s post-readiness. The inner exact SigningResponse
has accepted=false and `REJECT_SIGNER_SOCKET_CONNECT_FAILED`; socket-client
`_unix_socket_roundtrip` unwinds with TimeoutError at offset628/line null.
That cleanup offset does not identify connect versus send/receive. The issuer
emits no final handled/outcome record. Monitor7 scoped/185771 total events; cap
not exhausted. Root timeout occurs3.453879s after requester exit. All7 units
are independently absent; historical closure errors remain. Review SHA256
`cda26be63361110c3fe7ad9ae722f46cb698eb17a4de27f0017ee13698886446`, at
`native-installation-inputs/current-time-independent-review/v24-independent-review.json`.

A separate credential-free observation reuses the existing qualification runner
and exact runtime: two full inventory guards pass in3.768633s and2.705737s; its
unit is absent afterward. No target observer, issuer request or authority was
used. These are component samples, not a causal request-latency experiment or
RSI gain. Evidence: `installed-execution-qualification/all-role-1e203d5de-v1/guard-cost-observation-20261019/observation.json`.

V25 localizes the timeout to `_unix_socket_roundtrip:304`, offset434:
`handle.recv(4096)`. The unlined cleanup unwind628 follows. The exact response
type is valid, accepted=false with `REJECT_SIGNER_SOCKET_CONNECT_FAILED`;
8 scoped/185771 total monitor callbacks do not exhaust the cap. Installation
and revocation pass; requester rejects and post-readiness elapsed is101.505s.
Whether prior receive chunks arrived is unknown. The issuer emits accepted=false,
requests_handled0 and an OSError at
`foundup_verified_outcome_root_authority_client.py:412`; this check rejects zero
OR over-limit bytes. Neither branch nor timing is observed. Root timeout follows
requester exit by3.198823s; causal attribution remains unproved. All7 owned units
are independently absent. Independent review binds23 exact sources,8 target
offsets,13 issuer frames,9 pins,6 applied/archived files and4 invocation pairs.
Receipt `native-installation-inputs/current-time-independent-review/v25-independent-review.json`,
SHA256 `68b4c15bdc092af9f0c697eb8b06a097bfedd4c789f227bcf88d8983cf4b6ad1`.

V26 changes the external diagnostic lifetime/drain120s, runner handshake150s
and minimum remaining175s; signed30s lifetimes, original launch/readiness/
requester60s deadline, overall300s and all production bytes remain unchanged.
Independent review caught the first candidate's90s outer cap and rejected it
before execution. Revised9 author/11 independent focused controls pass; these
are harness checks, not native admission. The30s nominal setup/cleanup allowance
does not guarantee the88s worst-case cleanup path. TERM invokes the child error/
finally handling, but the20s grace can still truncate cleanup before KILL.

Actual install0/40.147s, revocation0/2.110s, handshake2/120.253s; total after
readiness162.623s. Runner did not time out. Nested observation_completed=false,
cleanup_loop_completed=true, with original TimeoutExpired/reset error retained.
Issuer exits2 after75.128049s (71.12831 CPU s),17.340820s after requester
rejection; final public code `FAIL_SIGNER_SERVICE_RUNTIME_ERROR` maps the broad
resident socket catch180-186. That owner is outside the issuer monitor's prefix
coverage, so its failing operation is unknown. Root handles6 requests, exits2
after106.122652s with a generic runtime error. Both exit before the120s service
limit; no systemd lifetime timeout occurs. Idle root timeout is compatible with
these observations, not proved. All7 units are independently absent. Review
binds25 exact sources,9 pins,6 applied/archive files and4 invocation pairs.
Receipt `native-installation-inputs/current-time-independent-review/v26-independent-review.json`,
SHA256 `3d5fd75f364413d951353bce0f68a0063f49d3a546e71cc2edcd4b7b797010cd`.

V27 disables issuer RAISE/SIGPROF and target observers, preserving v26 budgets,
source/runtime, authority and raw outcomes. Five author and 12 independent offline
controls pass. Actual installation/revocation pass; requester still rejects.
Issuer exits2 after70.046140s (66.242630 CPU s), versus v26 75.128049s
(71.128310 CPU s); root exits2 after101.027161s. Different boots and this single
pair do not establish observer overhead, causal gain or retained benefit. No
inner socket operation is observed in v27; do not inherit v26 recv attribution.
Observation completion is false, cleanup-loop completion true, and the original
TimeoutExpired remains; no outer-stage timeout. All seven units are independently
absent. Review binds25 exact sources,9 pins,6 helpers and4 invocation identities.
Receipt `native-installation-inputs/current-time-independent-review/v27-independent-review.json`,
SHA256 `acf51eaba54b984a8cc07833b75b6e156b64566d2b642ce02de35dc6f9fe5f3a`;
source/helper binding SHA256 `fa8d5e2d067ce4109b6ff7fef5554e5d7bd7f03b685428c08fb65e502340044b`.

A separate credential-free profiled guard pair finds33,628 `Path.relative_to`
calls among523,262 path constructions. Profiled guard times7.934643s/5.925629s
include instrumentation overhead and must not be compared as latency gains to
the unprofiled pair. Reuse the existing lexical predicate for a narrow cost
repair; preserve all surrounding descriptor, filesystem and authority checks.
Independent differential review rejected a raw path-parts candidate: six of
12,717 Windows cases changed Unicode case behavior. Linux's12,717 cases matched.
That rejected candidate is preserved and not promoted. Windows must retain
`pathlib` case semantics. This is coordinator-authored optimization research,
not evidence of autonomous repair or retained RSI benefit.

The corrected shared predicate preserves Windows `Path.is_relative_to` and uses
anchor/component comparison on POSIX. Both platforms match all12,717 differential
cases. Alternating4x18,000-call samples give median baseline/candidate ratios
1.61 Windows/5.44 Linux; these are pure predicate ratios, not whole-runtime gains.
Existing manifest paths remain1439; only this owner's source digest changes.
Independent manifest/pin review confirms canonical digest
`c038d2427999deb925872fcce6967065b4ddb1b1ed31ed1a94877563649d0e21`.
Windows49pass/1symlink-permission skip; Linux shared suite38pass/8Windows skips;
final connected selection111pass/8Windows skips. Candidate native runtime remains
unqualified; full native cost is unmeasured. Manifest8pass; three existing Node entrypoints pass, including expected negative
bootstrap rejection traces. Five historical expiry tests fail identically on
baseline/current source; canonical WSP62 treats unchanged expiry debt as advisory
and this host shrinks704 to703 lines. No exemption or ceiling was changed.

The reversible clock experiment collected1800 guest samples/180 host pairs and
restored the service. Its fixed final60s host-interval criterion failed:
minimum54.391405ms variation exceeds50ms even after round-trip uncertainty.
Later service restarts have unknown initiator. No synchronization setting,
readiness policy, production clock guard or threshold was changed. V21 separately
passed the existing NTP/readiness gate for30.099512s; neither observation predicts
future stability or establishes the v20 clock-regression cause.

Current source reconciliation: `GovernedValveUseTimeAuthorityResolver` deliberately
returns no lease. `ResidentQueueExecutionValveStageHandler` already calls the
injected `ExternalSignerAuthoritativeUseLeaseIssuer` after accepted valve checks
and rechecks current inputs. Do not duplicate this connection. Parent consensus
and sovereign-verifier reasons remain unresolved by the current collector; the
native grant service deliberately permits only LOW handshake scope while effect
leases require HIGH/ULTRA. Generic elevated hooks exist, but no installed native
effect composition was found in the scoped audit. Trusted parent evidence and
qualified effect service composition remain later gates; LOW must not be widened.
The parent consensus verifier currently has test callers only. Its sovereign and
policy resolvers are protocols without an installed authenticated provider in
the inspected scope. Matching supplied digests is not authenticating approval.
Initial-signing capabilities are consumed, and final-effect consent cannot serve
as pre-valve parent approval. A consumer hook alone would not close this gap.

WSP15 selects the existing handshake dependency19/P0; its next bounded diagnostic
slice is18/P0(C3/I5/D5/Impact5): qualify the independently reviewed containment
candidate at its exact source, then measure full native cost. Preserve production
timeouts, signed grant/handshake30s lifetimes and all authority checks. V27 does
not establish a causal observer cost or successful handshake; do not loosen
timeouts from these observations. Diagnostic progress is not worker admission.
R15 author/verifier, activation/rollback, retained use and autonomous selection
remain open. Paid provider calls0; coordinator cost unknown. Codex independent
review is not OpenClaw/Hermes worker provenance.

Evidence root remains `O:/RedDog-Builder-Artifacts/rsi-initial-manifest-20261015/next-startup/`:

| Existing evidence | SHA256 |
| --- | --- |
| `installed-execution-qualification/all-role-1e203d5de-v1/independent-readonly-review/independent-review.json` | `4b046d603ee420d790e891aa7beb0654883c690bf422b8c18a82acabe7846efc` |
| `native-installation-inputs/current-time-independent-review/v21-independent-review.json` | `2374d38884615ea2a77383a171ddfa7d19e3dfbbf24cdb19d79419b4961f9460` |
| `native-installation-inputs/full-fixture-review/host-sync-experiment-2026101901/independent-experiment-verdict.json` | `eb407c0bf840a7afd4449d8641f7072f3c83d01274a90032fbe3ee70949934d0` |
| `r15-post-handshake-dependency-audit.json` (historical audit preserved; current-source and authenticated-provider corrections appended) | `52b0e3848760d7b4545c9ccc9d58b0e428e436fbeb4f85570465aecf58244741` |

Publication receipt: `descriptor-path-publication-review/pr2159-main-ci-closure.json`.
Exact-head rollup: `descriptor-path-publication-review/pr2159-exact-head-checks.json`,
SHA256 `6dd11eb2fb2dbebb579ae4c6454d0c987e21f0801cdc73d4ac36efa3c0b61a26`.
Holo owner query remains rejected with HOLOINDEX_AUTHORITY_ROOT_HEAD_MISMATCH;
freshness UNKNOWN/index gap true. Direct exact-source retrieval supplies this
scope; no authority reindex or shared checkout mutation was performed.

## First LOW control identity and native preparation — 2026-10-16

Latest closure: PR2147 head `88690a4f5180e7224096d40afcc95a7efeac9b6d`
merged as `6fb93580cab7bff034970f5fdf02cd29a6653027`; all11 exact-head checks
and main CI38822943270/push38822942278 succeeded. Reviewed/main tree is
`f69d83f24236a95ad4bbf140a32df3632bf4ad29`. Existing evidence root below contains
`native-startup-publication-review/pr2147-merged-main-closure.json`
(SHA256 `50eec303a003d874a484834263d0daf2a5f5904f1277e3bf75b491389ef27473`).

Runtime `all-role-88690a4f5-v1` independently qualifies2691 installed files,
1254 exact-source files and362 directories. Descriptor SHA256
`d5fa191de7059cd3b0c3935eecc9442fff45e90a8c99c6db28812d29ecca28d9`;
independent review receipt SHA256
`1f3f71bada17733630a7b2fbd35955001057c2a906f4c461b6fc8fbf9ad490a9`.
It supersedes34eed qualification, not its preserved failure evidence.

Fresh disposable v19 accepted installation/revocation, then failed issuer
readiness within the existing60-second process bound. V20 added bounded external
CPU-stack diagnostics only: six samples, no local values or private data.
It rejected before action at permission `_current_permission_epoch:96` via
`guarded_action:75`, after44.970364 monotonic/40.980371 wall seconds. Root stayed
alive; no timeout expansion. Independent review SHA256
`583e0fedee59e74da26b2de1a1767d851e675fa8116fe19ca117ef41436ed1c7`
is in `native-installation-inputs/current-time-independent-review/v20-independent-review.json`.
The3.989993-second divergence supports rollback; exact guard-local values and
causal clock mechanism remain unobserved. All16 sampled/exception source files match the
pinned commit. All7 owned units were independently absent/inactive/dead afterward.
Synthetic authority only; authentic admission, native author execution and retained
benefit remain unproved. No paid provider calls occurred; coordinator cost unknown.

WSP15 selects the existing native-handshake dependency19/P0(C4/I5/D5/Impact5).
Measured pure descriptor overhead can be reduced independently of investigating
clock-source conflict. Keep current filesystem observations, expiry/revocation
and explicit caller-time checks. A diagnostic source-switch proposal is not an
executed experiment or authority to relax readiness. Historical checkpoints follow.

Current implementation fixes the initial empty-grant bootstrap cycle in existing
root initialization and target control clients. A real first LOW/gen1 identity
has no outcome consensus: exact v2 empty grants may carry explicit null through
identity validation only. Full outcome validation still requires a real digest
and independently signed grants. E0 v10, current owner/source, distinct control
key, authenticated peer, signed revocation and witnessed state remain gates.
Target ADVANCE is preserved for initial anchor establishment; issuer remains
LOAD-only. Source inventory binds five existing owners and one focused suite.

Independent review188 passed, one inherited INTERFACE3305>1511 failure;
connected377 passed, one same failure, one root-only skip; separate root socket
case passed. The existing documentation gate is not represented as green.
Earlier structural failures and external spawn-runner failures are preserved;
their repairs do not weaken production admission or file-size limits.

Actual protected machine inputs now contain distinct audit/replay/control
credentials and separate target999, issuer997 and requester995 identities with
transport GID988. No private material appears in receipts. Independently checked
earlier native runtime9bee5ede bound2677 files,1240 exact Git Python sources and1437 runtime
files. Actual isolated Unix echo, IP denial, two runtime checks and CLI rejection
of absent owner passed; this credential-free qualification is not admission and
is superseded by the qualified 34eed runtime below. Fifteen fresh private storage roots passed
eight-process fsync/reopen and independent metadata/hash re-open. Four canonical
generation qualification records were installed, with no authority stores yet
initialized. These observations do not prove power-loss or physical rollback
independence.

Evidence under the existing `next-startup/` root: PR2143 merged at
`372d03de59352887928b7afd0204cce483e2c6c6`; PR2144 merged at
`7772c011b4c92e357839cf27ba900b7304358028`. Both reviewed/main trees match and
all 10 exact-merge checks passed. Closure receipts are
`consumer-publication-review/pr2143-merged-main-closure.json` and
`initial-control-final-publication-review/pr2144-merged-main-closure.json`.
Paid calls 0; local/coordinator cost unknown. Native worker admission=false
and retained RSI gain=false.

Disposable installation then rejected a 182,859-byte approval, 685,781-byte
installed descriptor and 26 source files above the ordinary 64 KiB owner bound.
The scoped repair uses the existing 1 MiB artifact limit explicitly for these
reads, preserving owner defaults and protected-file/source checks. Author 131
and independent 87 Linux cases passed; connected 19-suite CI selection passed
689 with 3 skips and no failures/errors (157.88s); source hashes remained stable.
Receipts: `enrollment-artifact-bounds/connected-linux.xml` and
`enrollment-artifact-bounds/connected-source-binding.json`. Counts overlap.
See `enrollment-artifact-bounds/author-review.json` and
`native-installation-inputs/artifact-bounds-independent-review/continuation-review-receipt.json`.
The unified runtime is now pinned to `34eed594e18f5df5cb77ca85b825ed9fd77ea7f0`:
2,691 files (1,254 exact Git Python sources and 1,437 runtime files), 362
directories; descriptor SHA256
`9be4e61349d301784c2792c61d82205949cd2f7bb88a3c496755bafe48743902`.
Independent qualification reopened every file/directory and checked actual
confined Unix transport, IP denial, runtime guards and four CLI rejections of
absent authority. Evidence: `installed-execution-qualification/all-role-34eed594e-v1/`
and its `independent-readonly-review/independent-review.json`. Qualification uses
no credentials and proves no native admission. Later test/doc-only commits do
not silently change this installed-source binding.

Disposable v18 passed installation and initial revocation provision after the
existing installer materialized the assembler's policy-bound permission receipt
and corrected its canonical source/import path. LOW handshake still failed:
the actual durable revocation oracle rejected at `_checked_now` line 141, through
root-protected use and WSP71 permission rehydration (89.688 seconds total).
The repair adds `authorize_current_key_epoch_use` to the two existing oracles and
uses it in WSP71 rehydration:
time is sampled inside the durable fence, then refreshed after snapshot/root LOAD
and permission verification before action/result release. Explicit caller epochs
still require an exact current-time match; observed rollback, expiry or authority
drift rejects. Post-action rejection withholds the result without undoing arbitrary
callback effects. Independent final review passed 17 native held-outs using real
SQLite/flock/source and synthetic root/signing/clock fixtures. Final author connected
validation passed 207, with no failures/errors/skips, in 87.89 seconds; before/after
source hashes match. Counts overlap and are not additive. Author receipt under
`native-installation-inputs/current-time-authorization-review/author-review-receipt.json`,
SHA256 `2aaac4e0cba6604ae81c435840ec105b0718353268a4e112471cd931935b41dd`.
Earlier fixture/runner failures remain evidence; the live-clock ordering test failed
root-grant window validation before the changed path, and its clock cause is unproved.
Independent receipt: `native-installation-inputs/current-time-independent-review/independent-review-receipt.json`,
SHA256 `1d8eaffb4a69d216e448320184f333dd032c98f8f295c12b3062ec3c502452db`.
Installed runtime remains frozen at 34eed. Root observed all three administrative and four
resident units absent/inactive/dead after v18. Synthetic authority only: successful
LOW handshake, authentic enrollment, native admission, author execution and retained
benefit remain unproved; paid model calls and real-credential use are zero.

The preceding corrections remain evidence: v13 separated receipt kinds and passed
eight installation invocations plus revocation; v14 selected supported 30-second
root/issuer socket timeouts; v15 supplied the exact writable revocation lock.
V16 diagnosed the missing installed WSP71 receipt; v17 rejected the publisher's
source identity before receipt write/root provision. Its 14 isolated controls had
not exercised the actual verifier. V18 closes those two installer dependencies
without weakening permission/source guards. Earlier v3-v17 failures are retained.

Installed source remains `34eed594e18f5df5cb77ca85b825ed9fd77ea7f0`. Evidence under
`native-installation-inputs/`: `disposable-installer-v13/installer-rehearsal.json`
SHA256 `75703d7de50f6be9fe4c9a84bc190e98a485228edb5eb6518f56960cfd65d224`,
`disposable-installer-v13/full-fixture-receipt.json` SHA256
`7266f744326e4f685bf7479ee357263325b195c4044b5aa8621cbb2f00b9a860`,
and `disposable-installer-v16/issuer-exception-evidence.json` SHA256
`1e5533bf6718cfaaa4208796b19e900acc9f5fd7f2a012a58bffce8f3d8b297a`.
Exact helper pins and validation are in `full-fixture-review/v14-refresh-receipt.json`,
`v15-refresh-receipt.json` and `v16-refresh-receipt.json`; failed trials are retained.
V17 rejection trace: `disposable-installer-v17/installation-failure-evidence.json`,
SHA256 `bc2407b0990e71fbd50f4060e63f26a1ffd5186186378f48176899bc40f1b69d`;
it binds the exact installer receipt, five accepted stages and synthetic scope.
V18 `issuer-exception-evidence.json` SHA256
`b96dd64ea74e30a30f82612052ebbca0d90a42509336dbe253f50e80f39789b5`
and `full-fixture-receipt.json` SHA256
`d341223065d2bce7f2d48583cde8cf6efab3ad3e53d0661f978b3a8686296220`
are under `disposable-installer-v18/`.

Separately, v15 wall/monotonic elapsed time differed by 1.933766 seconds. Read-only
host inspection found Hyper-V implicit sync enabled alongside Ubuntu timesyncd
reporting a -1.960623-second correction; Windows NTP probes measured about -1.74
seconds. This supports competing clock sources; it does not establish the cause
of the v18 epoch mismatch or replace its observed oracle rejection.
No clock service/configuration change was applied. The existing readiness record
`local-provider-readiness-20261016.json` preserves observations and official references;
30 quiet seconds cannot certify future clock stability or UTC accuracy.

PR2145 merged at `7a9fe860298398b86398fbb3f6dad79eca52a075`; reviewed and main
trees match. Exact-main CI38804752870 and CodeQL38804751742 passed. Receipt:
`artifact-bounds-publication-review/pr2145-merged-main-closure.json`, SHA256
`afc8d1822bfe1e25e19fca97f77afeb91cc366c948474fd166fd22149cc747b0`.
The clock fixture repair retains 41 focused and six independent boundary passes;
that test-only repair changed neither production clock checks nor installed runtime.

The bounds publication and installer receipt/source-path dependencies are closed.
Next qualify the validated new source separately before a fresh bounded LOW handshake.
Authenticated native enrollment and existing R15 author/evaluator, rollback and
retained-use gates remain separate. Holo owner queries rejected authority/head
binding; no semantic freshness or query-time reindex claim is added. WSP00/15/22/50/97.

## Protected issuer custody and runtime qualification — 2026-10-16

Current integration update: PR2142 merged308d235a29fc9dfc694f075de552fff285981279;
main CI38770382389 and CodeQL38770380737 passed. Its tree matches tested head
671684f3d. This supersedes the PR2141 clock-test failure as an open blocker;
original failure evidence remains. Custody, installed-contract, policy and
clock-test lanes were archived with verified recovery bundles and retired.

The installed consumer authenticates the E0-pinned manifest, fixed owner-selected
`initial-approval.json`, signature, artifact bytes, current owner and source
policy. Independent review209 cases caught and repaired a legacy missing-archive
field regression. Installed runtime evidence uses its own explicit binding;
it never masquerades as an archive digest. Generic consumers do not claim the
caller is running inside the issuer sandbox.

Issuer-only guard review passed62 tests; independent live inspection reopened
1,665 files/157 directories then successfully called the guard twice inside the
qualified RootDirectory. Seven author native negative controls rejected. This is
sampled integrity of static files/process/mounts, trusting host root/kernel;
Seccomp2 does not authenticate filter contents. Credential directory name
allowance does not validate its value. No service, credentials or grant were used.

The fixed startup composes protected materialization with the existing one-request
service. Guard checks precede replay credential resolution and runtime service
custody. Independent review reproduced a missing guard at root-LOAD proof use;
the repair checks runtime and permission expiry immediately before resolution
and after signing. Eighteen held-outs pass. Four connected suites passed174;
an earlier root-run rejected18 synthetic rate fixtures because they selected
UID0; nonroot rerun passed, production positive-UID checks were preserved.

Rate-store separation passed255 independent cases, including actual two-UID
process tests. They use disposable synthetic admission/keys; actual ownership,
signing, consumption and duplicate rejection do not establish installed authority.
The socket-layout repair passed159 independent cases, including12 adversarial
cases and5 two-UID cases. Explicit owner v10 requires a separate socket parent;
legacy colocation and the protected artifact authority binding are preserved.
Both source inventories are frozen. Next install authenticated protected inputs
and exercise the fixed startup in the source-pinned native runtime.

Evidence under the root below: `installed-consumer-independent-review/`,
`installed-runtime-guard/root-review/`, `installed-wiring-review/`,
`grant-rate-store/`, `consumer-wiring-linux.xml`, and `retired-*` recovery records.
Current native worker admission=false; retained RSI gain=false. Paid calls0;
coordinator/local compute cost unknown. Historical checkpoints below remain
historical, not current runtime receipts.


WSP00/5/6/10/11/15/22/48/50/62/71/84/97. PR2139 merged1b299b54f,
PR2140 merged a519f0ad7, PR2141 merged e2a280b38. All exact PR checks passed;
main checks passed2139/2140. For2141, main CodeQL38764836954 passed; CI38764834966
failed the old-order generation-lock regression with a clock-sampling mismatch
(1 failed,1,040 passed,3 skipped). This candidate freezes the lock-order fixture's
wall clock while preserving real monotonic/socket timeouts and all12 original
assertions. Controlled rollover reproduced the failure before repair;37 Linux
cases passed after repair, including strict stale/future rejection. Production
freshness checks are unchanged. Hosted replacement closure is not claimed. Closed
2139/2140 lanes were archived and retired. Alert288 was independently traced to
public test verification keys and dismissed as a false positive; no scanner or
filesystem test was disabled. Custody validation remains328 connected and63
independent cases, with synthetic installation seams explicitly retained.

Evidence root: `O:/RedDog-Builder-Artifacts/rsi-initial-manifest-20261015/next-startup/`.
Under `installed-source-qualification/runtime-tree-20261016/`, persistent G and F
runtime trees passed independent read-only inspection. F binds1,664 files,
225 exact source modules/six real initializers,1,437 runtime files and23 observed
native mappings; six controls reject, including same-size native tampering.
UID/GID65534, zero capabilities, NoNewPrivileges/seccomp and denied socket/source
writes were observed. Finite environment names and separate-process reopen
matched. These are import-only checks: no materializer, credential, service call
or grant. Host root/kernel and API mounts remain outside the static file proof.
The original transient-tree and stale-exporter failures remain preserved.

The inert installed-source contract binds complete declared file/directory/source
maps, exact Python launch/import paths and fixed service/dependency callables.
Config v3 and run-packet v2 bind the grant config digest and installed descriptor;
legacy archive consumers reject them. E0 v10 replaces the archive descriptor
field with a stable installed descriptor digest, requires generation1/LOW
handshake-only scope, and keeps future permission/artifact fields in the final
signed policy. It cannot enter the legacy manifest reader or credential path.
No shape, label or self-signature substitutes for protected enrollment.

Independent artifact review verified250 cases (one reviewer Git-path harness
error was preserved then repaired); policy review passed161 Linux cases including
30 held-outs. Source inventories and receipts: `installed-issuer-contract-source-inventory.json`,
`installed-issuer-independent-review/independent-review.json`,
`installed-policy-independent-review/independent-review.json`. Root integration
adds the recorded v9 golden vector and bundle-to-policy dependency-order test;
the combined eight-suite Linux run passed413 cases with no failures or skips.
Internal Codex author/reviewer work is not native OpenClaw/Hermes execution.

WSP15 remains19/P0. Next connect root-approved installed manifest enrollment,
current descriptor/approval/E0 consumption, and target-internal grant acquisition.
A reproduced bare target handshake currently returns grant-required; reuse its
existing authenticated client/provider rather than widening UID/socket authority.
Actual service confinement must permit only designated Unix RPC sockets; the
import probe's deny-all network filter does not qualify that transport.
Then prove the LOW grant/handshake and existing R15 author/verifier/retained-use
loop. Paid provider calls0; local/coordinator cost unknown. No native worker,
activation or retained RSI benefit is claimed.

## Bounded grant issuer and root LOAD — 2026-10-15

WSP00/5/6/10/11/15/22/48/50/62/71/84/97; source base
`3d81fee277b8fc1c4ba6f22bd117a0b4772b1128`, tree-identical to main merge
`57d5cd8e8c9db2179e2761ae59f74a2912b8d168`. PR2138 main CI38747627946
and CodeQL38747627089 succeeded; both owned worktrees were archived and retired.
Current changes are isolated in `agent/rsi-grant-issuer-20261015`.

The existing issuer/permission/custody/rate/socket owners now compose one LOW
handshake-grant service. Root LOAD v2 carries the issuer role/principal/epoch;
current owner, kernel peer, E0 and target descriptor checks precede reading.
Legacy target v1 remains byte-compatible. Issuer requests cannot mutate revocation
state or acquire target protected-use authority. Permission execution releases
the generation lease across root RPC, then revalidates authority and receipt
around the action under the reacquired fence. No synthetic callback is installed
as production authorization.

Evidence root: `O:/RedDog-Builder-Artifacts/rsi-initial-manifest-20261015/next-startup/`.
Before integration, issuer connected Linux passed 230 cases, independent shared
transport review passed 17, and root LOAD selected Linux suites passed 98.
The final process suite passed five cases including an old-order timeout control.
Exact source inventories and commands accompany the XML receipts. Installation,
custody and some permission captures remain explicit test seams. One earlier
issuer socket rejection has unknown cause; its failed receipt is preserved,
and the test now reports its safe rejection code if it recurs. Passing later
runs do not erase that observation. The combined 29-suite Linux signing selection
passed 990 cases with three inherited skips in293.98s (`issuer-ci-selection.xml`).
Independent root LOAD review passed30 cases, including25 held-outs and five real
two-process cases, on all14 source/test hashes (`root-load-review/independent-root-load-review.json`).
Legacy wire comparison uses exact parent source. The first reviewer run's WSL
Git-path harness failure is retained; only external source retrieval changed.
The coherent startup-dependency extraction preserves the public import and all
ten function bodies except the lazy oracle import. Its seven-suite Linux check
passed141 and failed one unchanged documentation assertion: INTERFACE3305>1511,
already3310 at the exact base. All code/function caps passed; original materializer
is197 versus296 base, new startup owner119. README remains at its1306-line base;
active contracts moved verbatim to the existing key-provider contract.
Canonical WSP62 differential attribution and the mirrored violations log retain
this inherited debt. No threshold or exemption changed and the broad legacy gate
is not claimed to pass. Registry check:1707 entries,270 quarantined. Publication
remains subject to generated bindings, security and exact-head CI.

The governed postmerge maintenance refreshed HoloIndex at57d5cd8e8; its query
receipt is `ok=true`, `freshness=CURRENT`, `index_gap_detected=false`.
Retrieval evaluation records one tangential hit and missing module docs/candidate
overlays, supplied through direct source reads. This maintenance run is not
native author execution. Use the clean control checkout's own query script;
its file location binds source authority, regardless of the calling directory.

Next WSP15 score remains 19/P0 (C4/I5/D5/Impact5): extend existing protected
custody/materializer owners for the issuer. The signing binding must contain
only signing/audit IDs; a separate loader binding covers issuer-key LOAD proof
and replay integrity. Do not reuse target identity or infer references from
public digests. Qualify the existing protected installed-source runtime and
explicit initial deployment before a real grant/handshake. Then execute R15's
author, independent evaluator, authorized retention/rollback and later-use
comparison. No paid provider calls, runtime credentials, native admission or
retained improvement were created by this source integration.

## Grant bootstrap and LOW RPC — 2026-10-15

WSP00/5/6/10/11/15/22/48/50/62/71/84/97; isolated
`agent/rsi-grant-bootstrap-20261015`, prepared on PR2137 source385de3a06.
PR2137 subsequently merged at `dcd622557480a953e5ec3a0676d53410769700a0`
after exact-head CI38742773877 and CodeQL38742765283 succeeded. Merge tree
equals tested head771b91a0f; main-branch validation and owned retirement are
tracked separately from that PR proof.
Existing owners now close two reproduced blockers, without changing the queue:

- LOW issuer calls release the current-generation fence during RPC, then acquire
  a fresh fence, compare complete owner policy and stable selection identity,
  recheck binding/expiry, and retain that fence during caller use. Only freshly
  validated selection observation timestamps are excluded from identity equality.
  Elevated paths retain their existing fence behavior.
- Explicit E0 v9 excludes future permission receipt ID/digest from pre-config
  binding, breaking target manifest → permission → config → manifest recursion.
  Full signed E0 still requires/authenticates those fields; current permission
  and exact-Git consumers still check them. V5–v8 golden hashes are unchanged.

Evidence in `O:/RedDog-Builder-Artifacts/rsi-initial-manifest-20261015`:
`next-startup/grant-combined-integration.json` binds copied/preserved source;
`next-startup/grant-combined-linux.xml` records275 passed/zero skips across nine suites.
Independent `next-startup/rpc-review/independent-rpc-review.json` covers19 Linux cases,
including real separate-process socket/lock behavior; `review/e0-v9-independent-review.json`
records85 held-out policy checks. Native tests use synthetic policy/key fixtures:
they prove transport/fencing, not deployed issuer authority or worker admission.

Re-observed next dependency remains19/P0 (C4/I5/D5/Impact5): qualify and compose
the independent LOW grant issuer. `next-startup/probe_grant_enrollment_gates.json`
binds nine inspected sources. Initial enrollment rejects grant runtime profiles;
existing grant consumers require v3 target signature plus audit attestation.
The current zipapp rejects stdlib `from` imports used by existing owners and
cannot carry their native cryptography dependency. Do not strip those checks or
relabel initial approval as v3. Reuse the protected installed-source/interpreter
deployment demonstrated by historical component qualification, requalify current
imports, and add an explicit administrative deployment contract in existing owners.
Then complete real permission/custody/E0, prove grant → LOW handshake, and run R15.
Root installation, runtime authorization and independent verification remain
separate. No new credentials, runtime grants, paid calls or RSI gain are claimed.

## Initial handshake composition — 2026-10-15

Base `1d847ad1f83022f3ace0d4be5f4098ffdb9806e7`, isolated lane
`agent/rsi-initial-service-20261015`; WSP00/5/6/10/11/15/22/48/50/62/71/84/97.
PR2136 merged at that base; main CI38733808172 and CodeQL38733807786 passed.
Its clean owned worktree/branches were retired after preserving nine ignored
evidence files and verifying archive hashes. Shared work was untouched.

The existing composer now emits a distinct initial-handshake schema, accepted
only at generation1 with one permissioned RedDog profile and one LOW handshake.
Its socket has a separate writable parent. Existing E0 current-selection and
per-request lease gates remain mandatory; non-handshake requests reject before
grant consumption/key access and under the leased instance. Initial manifest
authenticity is not E0 or work authorization. Coherent extraction into existing
policy owners reduces runtime wiring; no new orchestrator or policy store.

Independent74 held-out cases passed with before/after source hashes: malformed
types, mixed policies, root overlap, generation, scope, instance, expiry and
HIGH/ULTRA consensus preservation. Existing connected tests exercise real
disposable signatures, grant consumption and verification with explicit synthetic
owner-packet/OS seams. These are contract tests, not native handshake receipts.
Frozen validated E0 policies use tuples; the connected path exposed and repaired
a list/tuple mismatch while the JSON codec retains strict list validation.

Evidence remains under `O:/RedDog-Builder-Artifacts/rsi-initial-manifest-20261015`:
`closure-receipt.json`, `review/initial-service-independent-review.json`,
`review/initial-service-heldout-source-bound.xml`, and
`next-startup/grant-authority-composition-review.json`. Further source changes
require rebinding review. Current slice publication is pending exact-head gates.

Retrieval: stationary merged-base maintenance completed through existing
OpenClaw/WRE and stopped its owned runtimes. Query CURRENT/no-gap at the exact
base; lower-ranked hits are noisy and omit specific E0/config owners, so direct
must-include reads supplement retrieval. This maintenance is not native author
execution. Two bounded local Qwen attempts produced no usable structured output
(instruction echo, then timeout); no paid calls or automatic retries followed.
The public CLI import/parser qualified under isolated nonroot/no-network/no-write
conditions with actual package initializers; service startup was not invoked.

Re-observation selects independent grant issuer composition19/P0
(C4/I5/D5/Impact5). Existing client, policy validator, signing backend, durable
rate controls and archive owners are present, but no production server composes
them. It needs authentic issuer policy, separate signing/audit-MAC custody,
replay/revocation controls and a real grant-response test. Existing role-key files
do not establish those authorities; missing MAC custody cannot be replaced by
reusing signing bytes. Do not bootstrap the issuer through the target's
grant-required backend. Then connect actual handshake, native author/verifier,
authorized retention/rollback and controlled later-use benefit under R15.

Executable-seam review also finds the LOW client holds the current-generation
lock during grant RPC while the server needs that same lock. Reuse the existing
effect path's release-for-RPC/reacquire-and-revalidate pattern before serving the
issuer; prove it with two processes on the same lock and reject changed/expired
authority after RPC. See `next-startup/low-grant-executable-seam-review.json`.
Do not claim a cancellation hook that the current issue_grant API does not expose.

## Initial manifest activation — 2026-10-15

Source: base `1774d1e8fe6c8270ebe62be1206d2f5cbacb7d3b`, owned lane
`agent/rsi-initial-manifest-20261015`; WSP00/5/6/10/11/15/22/48/50/62/71/84/97.
WSP15 remains18/P0 (complexity4, importance5, deferability5, impact4).

Reuse audit first disproved a proposed new activation interface: six disposable
checks show existing same-nonce publication/recovery works across separate times
and rejects expired manifests. Legacy work-manifest signing requires committed
architect work/publication and consensus authority; root key custody is not that
evidence. Initial enrollment therefore uses an explicit administrative signature
domain over an approved source/artifact inventory, rather than fabricated legacy
receipts. It reuses existing publication, generation CAS, high-water/witness,
custody and credential-free reader owners. This grants no work/publication right.

Independent review reproduced and repaired acceptance of an initial manifest at
generation2 and publication after approval expired waiting for a lock. A Linux
lease FIFO race could hang admission; pre-open ancestry and nonblocking open now
reject it. Held-out14 initial cases and23 Linux lease cases are retained in the
existing test owners. Final independent40pass/1Windows platform skip includes
those controls and source hashes. Root-installed immutable files reject writes,
unlink/replacement and retained writable descriptors; a real preexisting writable
mmap received SIGBUS without changing bytes. OS-mocked tests remain labeled as such.

Actual component experiment: separate systemd processes UID999 published,
provisioned generation1 via existing recovery, and selected/consumed the same
manifest without credential environment or credential mounts. Four seconds of a
240-second approval window were used. An independent later reader agreed with
the same manifest and unchanged anchor/high-water/witness hashes. Two initial
independent-reader attempts used overly restrictive read-only mounts and failed
on existing lock-file opens; correct bounded writable lock/store roots resolved
that setup error. Failed attempts remain evidence, not silent successes.

Evidence directory: `O:/RedDog-Builder-Artifacts/rsi-initial-manifest-20261015`.
Key records: `initial-native-component-result.json`,
`initial-native-component-evidence.json`, `independent-native-reader3.stdout`,
`writer-filesystem-review.json`, `linux-lease-native-source2.json`,
`review/final-review-receipt.json`, `review/linux-immutable-mmap.json`.
The sealed220-module component bundle has explicit candidate overlays and omitted
package initializers. Seven disabled/empty artifacts are genuinely signed bytes,
but are not runnable service configuration. Fsync/distinct-process reopen does
not prove power-loss durability. No worker/provider service, paid call, promotion,
retained improvement or production RSI is claimed. Native evidence is bound to
its recorded source inventory; later refactors require requalification.

After moving layout validation into the existing `owner_inputs` module, fresh
`final-native` roots repeated the full component experiment and independent
selection. `final-native/parent-independent-review.json` checks all220 current
source bytes and identical persisted state; the final manifest is
`sha256:96e06cdc65dae8486a020803100642114456c2cc075116f63e95ea5bd4ec7ead`.
All owned transient units exited. Source2 remains historical, not silently rebound.
Changed Python files meet675-line/60-function/200-class limits. Broader WSP62 tests
also expose unchanged baseline startup-test712-line/89-line-function and runtime
materializer296-line-class debt; no exemption or weakened threshold was added.

Retrieval: maintenance in the actively edited candidate rejected
`workspace_changed_during_transaction`. A stationary clean1774 checkout then
reported OWNER_READY. Its governed query is CURRENT/no-gap; invoking the shared
checkout's script instead binds the query host to shared0c81418f and correctly
rejects authority mismatch. Preserve that distinction. Ranking remains noisy
(unrelated lifecycle/PF Mall hits), so direct canonical owners are mandatory;
bridge memory/README and requirements.txt are absent. No query reindexed.

Next: publish/close the qualified source, then use existing v7+ startup,
principal/grant/replay dependencies and canonical provider admission for one
native author and independent verifier. Empty component artifacts cannot stand
in for these inputs. The existing R15 later-use/control experiment, governed
rollback and bounded autonomous selection remain required before RSI completion.

Next-gate execution refined the blocker: the actual config materializer rejects
missing authentic architect publication and authority-profile consensus/source
evidence. That requirement also exists in permissioned control/proposal policy,
not merely its public wrapper. E0 LOW-only policy permits no consensus, but first
loads that configuration, so it is not an initial configuration issuer. Reconcile
an explicit protected administrative initial-service policy through existing
owners before supplying runnable service inputs; do not fabricate earlier work.
`next-startup/prep-result.json` preserves the genuine no-effect rejection.
Local Qwen GGUF and a matching llama-cpp interpreter are present, but no queried
model endpoint responded and no production provider route was qualified by that
inventory. Local proposal inference and authenticated worker execution remain
separate milestones; no paid fallback is authorized by this planning record.

Actual local diagnosis trial used the existing proposal-only inference owner,
installed Qwen2.5 Coder7B GGUF and matching Python3.12.10/llama-cpp0.3.20. Raw
mode returned an instruction echo after51.437s; a single repair using the actual
embedded chat-template digest timed out at60.031s. Neither produced an accepted
diagnosis. No paid calls, downloads, model eviction or repository edits occurred;
tokens are unknown. `next-startup/evidence-index.json` retains both attempts.
These failures motivate bounded model/task qualification, not claiming that
installed weights are an admitted or effective worker.

## Verifier-guided loop audit — 2026-10-15

Scope: source `a6a63b8e9098c5b35629fd76629b96d3089af566`, WSP00/15/48/97,
root roadmap, R15/R24, WRE registry skill/projection/verifier/retention owners,
current manifest authority and FoundUp onboarding/FAM contracts. This is a
targeted architecture audit, not an exhaustive audit of every repository file.
No external tool installation, native author dispatch or paid model trial ran.

### External evidence and its limits

- [Nigel](https://github.com/cdlewis/nigel) supplies candidates, bounded attempts,
  verification and resolution rechecks. Its
  [runner](https://github.com/cdlewis/nigel/blob/30cd0c9823a0e6657d77cbdecb4f8522be96f34a/src/runner.go)
  permits a missing verifier and optional best-effort retention; its example
  reset command is unsuitable for a shared checkout. Reuse the loop pattern,
  not those defaults or a second scheduler. Hash sharding is not a durable lease.
- The author's [long-tail report](https://blog.chrislewis.au/the-long-tail-of-llm-assisted-decompilation/)
  describes retrieval of similar solved functions and a failure in which an
  agent changed the expected ROM hash. Prompt hooks helped but were bypassable.
  Our judge, candidate enumerator and reference data must be outside author scope.
- The [84-day report](https://blog.chrislewis.au/decompiling-a-nintendo-64-game-in-84-days/index.html)
  reports matching machine code, reusable compiler lessons and indispensable
  human expertise. It is not a controlled demonstration of autonomous RSI.
- [REA](https://github.com/morluto/rea) connects agents to inspection tools via
  MCP. It supplies analysis capability, not FoundUps admission, trusted evaluation
  or autonomous learning. No binary inspection dependency is needed for R15.
- [ArtCraft's own app list](https://getartcraft.com/apps) describes new Rust
  implementations; PhotoCraft is early alpha and others remain in development.
  This does not substantiate the claim that Photoshop was completely recovered.

Exact rebuild comparison is strong execution feedback for artifact equivalence
under the pinned toolchain/input. It is not a proof of all behavior, product
quality, safety or useful improvement. FoundUps usually wants a changed artifact
with preserved required behavior, so use fixed behavioral/differential checks.
An admitted native task with independently verified artifacts supplies bounded
execution evidence; RSI additionally requires retained benefit on later tasks.
A separate model's opinion alone supplies neither.

### Existing owners, not another system

| Loop step | Current owner and next boundary |
|---|---|
| Select unfinished work | WSP15/backlog and existing AgentDB claim/lease owner; re-observe after each terminal result. Do not turn Nigel ignore lists into closed tasks. |
| Bounded attempt | Existing OpenClaw/Hermes dispatch and admitted artifact writer; one author ticket, fixed source/scope/budget, independent verifier capacity. |
| Enumerate and compare | `wre_core/skillz/auto_test_registry_audit` and `wre_core/src/wre_test_registry_differential_plan_runtime.py`; current executor projects scope only, explicitly not pytest execution. |
| Accept or reject | `wre_core/src/wre_autonomous_slice_verifier_runtime.py` and `wre_core/src/reddog_held_out_recursive_improvement_regression_gate.py` consume receipts. Their validation does not itself execute tests or authenticate every upstream assertion. |
| Activate, recover, retain | Existing promotion/rollback, outcome ratchet and PatternMemory owners; preserve rejected evidence and demonstrate a later invocation reads the accepted version. R11–R15 remain the composition path. |
| Expand to FoundUps | WSP109/onboarding, existing registry/genesis and FAM Task/Proof/Verification/Payout, via R20/R24. Business records do not substitute for runtime or payment authority. |

Paths beginning `wre_core/` above are relative to `modules/infrastructure/`.
The current `modules/communication/moltbot_bridge/src/reddog_runtime_artifact_manifest_authority.py`
unconditionally requires committed publication
evidence in `_verified_values()` → `_verified_publication()`. Initial enrollment
must have an explicit authenticated path; do not substitute a Git merge receipt
or fabricate legacy publication fields. The protected initial writer is already
merged, so recreating it would duplicate completed work.

### R15 acceptance refinement

Keep the selected registry-workflow target. First qualify real initial-manifest
inputs and the existing isolated runner; then admit one native author ticket.
Use the existing measured candidate: reduce redundant registry classification
work while preserving canonical registry bytes, classifications/quarantine and
complete required plans. Freeze the original generator, classifier, dependencies
and reference inputs separately; comparing two trees through one mutable
classifier is self-consistency, not an independent oracle.

1. Before authoring, fix candidate identity, source/runtime, objective, required
   cases, separate verifier, numeric resource limits and acceptance threshold.
   Determine the improvement threshold/sample size from baseline variance, then
   freeze them. Queue removal alone cannot establish completion.
2. Execute one attempt and at most the repair count admitted by existing policy.
   Rejected, invalid, crashed, timed-out and unfinished attempts remain distinct.
   Re-observe and rescore; retry only with a changed premise and remaining budget.
3. Independently compare fixed outputs and held-out cases. Include an unchanged
   candidate control, deliberately wrong candidate, oracle mutation, skipped
   required test, stale receipt and duplicate delivery. No best-effort promotion.
4. Activate exact accepted bytes through the existing owner, force a regression,
   and verify recovery. In a fresh invocation compare retained versus disabled
   improvement on later unseen inputs at equivalent resources. An AB/BA ordering
   can reduce order bias; keep warm/cold and profiled/unprofiled runs separate.
5. Record attempted/eligible/accepted counts with denominators, failures/retries,
   verified output equality, held-out failures, elapsed time, tokens/cost where
   measured, coordinator interventions, rollback and later-use evidence. Unknown
   cost stays unknown; zero accepted results has no finite cost-per-acceptance.
   Success is lower resource use at unchanged correctness, or better correctness
   at a fixed budget under the frozen rule, not simply more completed loops.

R15 remains18/P0 (4/5/4/5), gated by authentic enrollment18/P0 (4/5/5/4).
Game expansion remains downstream of that internal proof; R24's existing score
and dependencies still apply. These are planning priorities, not new grants.

An original or appropriately authorized game can use one existing FoundUp ID,
onboarding/intake and bounded build tickets. AmIBot already has a registry entry;
do not register it again. Independent delivery evidence can feed FAM contribution
and simulated reward accounting, then a separately authorized settlement adapter.
Recorded verification/payout initiation is not an independent audit or delivered
tokens. The first game test should use disposable state and fixed rules/simulation
checks; a new game does not need to reproduce a proprietary ROM. Product/asset
provenance must be resolved before public distribution or commercial admission.

Source checks: AmIBot is registry ID `detect_ai`, currently `NO_RUNTIME` and
`TOKEN_DEFERRED`. `ai_overseer/skillz/foundup_genesis_intake/SKILLz.md` remains a
prototype; `foundup_genesis/intake_packet_builder.py` prepares a dry-run envelope,
not registry mutation or dispatch. Existing `gamification/games/src/game_manager.py`
owns chess/checkers mechanics but has no FAM bridge. FAM's
`modules/foundups/agent_market/src/persistence/verification.py` records supplied decisions, and
`modules/foundups/agent_market/src/persistence/sqlite_adapter.py` initiates payouts without settlement authority.
R24 already identifies the missing authorized `proof.verify` issuer. The default
`modules/foundups/agent_market/src/token_factory.py` backend is mock. Preserve these boundaries when adapting
a game; simulation must never be relabeled as payment or independently verified work.

### Audit validation and retrieval quality

Existing held-out gate suite plus three manifest-authority negative controls:
63passed, zero failures/skips, 2.88s; two pytest configuration warnings because the
asyncio plugin was not loaded. These use synthetic receipts and demonstrate
contract checks only, not native-worker or cryptographic independence end to end.
Command: qualified Python `-S -B -m pytest --noconftest --import-mode=importlib
-p no:cacheprovider -q`, selecting the complete
`test_reddog_held_out_recursive_improvement_regression_gate.py` and manifest tests
`test_prepared_publication_cannot_issue_authority`,
`test_attacker_self_signed_authority_is_rejected`,
`test_manifest_signing_requires_boundary_and_nonce_store`.
XML: `O:/RedDog-Builder-Artifacts/rsi-enrollment-20261014/writer2/nigel-audit-contract-tests.xml`.
Interpreter: `O:/RedDog-Builder-Artifacts/cpython-3.12.10-amd64/runtime/python.exe`.
Working directory: isolated audit checkout at the pinned source. Environment:
`PYTHONDONTWRITEBYTECODE=1`, `PYTHON_DOTENV_DISABLED=1`, `PYTHONUTF8=1`,
`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`; `PYTHONPATH` contains
`O:/Foundups-Agent/.venv/Lib/site-packages` and the audit checkout root.
The held-out suite is under `modules/infrastructure/wre_core/tests/`; the
three selected tests are under `modules/communication/moltbot_bridge/tests/`
in `test_reddog_signed_runtime_artifact_manifest.py`. No candidate source changed.

Governed query returned ok/CURRENT/no-gap at the audited source on October15.
Ranking still returned unrelated security tests and historical MCP/WRE audits;
the current skill, roadmap and manifest source were mandatory direct reads.
Freshness is not ranking quality or complete retrieval. No query-side reindex ran.
Receipt: same evidence directory, `holo-nigel-audit.json`.

## Protected initial writer — 2026-10-14

Base `5dd7b7b9f569ddaf966a21e9cc95e5a764d29588`; WSP00/5/6/10/11/15/22/48/50/62/71/84/97.
WSP97 found existing persistence/readers but no protected writable issuer. One
small sibling adapter composes those owners; no new scheduler, store or roadmap.
It accepts protected configuration paths, not caller-built stores or approval
Booleans. Owner, bootstrap, receipt, identity, filesystem and witness bindings
must agree. The existing v2 signer derives the approved initial revision.

Each writer operation rechecks current policy and lifetime; witness advancement
requires the authenticated pending transaction. Commit requires matching witness;
abort after witness advancement rejects. Exact scalar types reject equality
spoofing. The existing SQLite store has compatible optional `require_existing`
and `mutation_guard` arguments: non-creating opening on every connection, identity
and required-column checks, guard after acquiring the transaction/current state
and before INSERT/COMMIT, explicit rollback on failure. Other callers keep defaults.
This does not validate all SQLite schema objects or defend compromised same-UID
code/root administration. Checks are sampled transaction boundaries, not a claim
of immutable execution or hard real-time expiry during the storage engine commit.

Validation: connected294passed/1existingWindows symlink skip in168.43s; independent
115passed in106.20s. CI now selects the writer and SQLite suites alongside the
existing signer/anchor/isolation tests. Registry1702tests/270quarantined; backend
manifest1426files, with only the existing SQLite source digest changed; generated
manifest and browser/test pins were synchronized.

Review exposed scope-equality spoofing, expiry after pending reads, database
recreation and private loader callback exposure. Equality was repaired before the
first native positive probe; that probe did not close the subsequent expiry and
recreation failures. Fixes and later SQLite write-boundary expiry tests passed.
Preserve initial receipts as history; do not promote their acceptance.

Corrected native trial: independent filesystem review precedes root installation
of receipts for the actual separate store directories. Four isolated processes
initialize, reopen, exercise the bounded writer and publicly verify persisted state.
Six wrong-authority/order/revision calls reject. State hash is
`b511814e39706133461326df7ede047d45097ea1af9eb206915f36da2c0ff05f`.
Receipts establish observed fsync/process-reopen behavior under trusted installation;
both directories share a device, and power-loss safety is not established. Manifest
digests are fixtures, source package initializers are omitted in this component
probe, and no complete service startup or native author admission is claimed.

Evidence root: `O:/RedDog-Builder-Artifacts/rsi-enrollment-20261014/`.
`writer-authority-builder-receipt.json` and `writer-authority-connected-final.xml`
bind local testing. `writer2/` contains source manifest, installed qualification,
native probe, independent review and persisted-state evidence. The first trial and
failed tests remain outside that subdirectory. Internal Codex builder/reviewer
participation is not resident OpenClaw/Hermes authorship. Paid provider calls0;
coordinator/local-compute cost unknown. No savings claim.

Prior closure: PR2133 head d4fa9f54f merged5dd7b7b9f with identical tree; PR
CI38491271685/CodeQL38491269838 and mainCI38492205671/CodeQL38492205277 passed.
Owned lane retired with verified bundle. Current publication follows its own checks.
Next18/P0: existing authenticated manifest provisioning, then one native author
ticket; retained later-use benefit and autonomous next-task selection remain open.
Closure reconciled2026-10-15: PR2134 merged as `a6a63b8e9`; its PR/main CI and
CodeQL passed. Governed postmerge maintenance completed, stopped its OpenClaw and
supervisor, archived its isolated AgentDB and retired its clean owned worktree.
Fresh-process query was CURRENT/no-gap at the merge; the October15 audit query
confirms that source. Evidence: `writer2/closure.json`, `postmerge-main-a6.json`,
`holo-independent-query.json`. Earlier timeout/STALE receipts remain historical.

## Initial high-water signing — 2026-10-14

Base `1af66972ce90636ac224663d5343bba5d7dbbf50`; WSP00/5/6/10/15/22/48/71/84/97.
WSP97 reuse review found no concrete protected generation-writer issuer. Existing
reader factories and transaction/witness stores remain their respective owners.
This slice extends the existing bootstrap signer only. Its separate v2 loader
requires protected high-water header bindings and the existing isolated custody
gate; v1 cannot acquire v2 scope. Approved revisions are derived from the verified
signature of the exact protected anchor, including its authentication tag.

Local focused76pass; connected five suites256pass/1Windows skip in20.84s.
Eight coordinator-held-out cases passed before incorporation into regression
coverage. The existing CI bootstrap step already selects these tests. A separate
Codex worker implemented the source; this is not native OpenClaw/Hermes authorship.

Live component probe: real root-installed policy and systemd credential delivery,
prepare/abort/prepare/witness/commit, stale CAS and work-order rejection. A later
process with no credential directory used existing public-only readers to verify
persisted state and matching witness. Store receipt IDs and manifest digests were
explicit fixtures. No writer capability, generation activation, worker admission,
retained improvement, power-loss guarantee or complete service startup is claimed.
The first probe failed before signing because the external namespace-source
packager missed an import alias; corrected sealing includes214 source files.
The failed probe and corrected result are both retained.

Evidence: `O:/RedDog-Builder-Artifacts/rsi-enrollment-20261014/` contains
`high-water-connected.xml`, `high-water-independent.xml`,
`high-water-probe-result2.json`, `high-water-source-manifest2.json` and
`high-water-review.json`. The sealed source uses namespace shells, omitting package
initializers. Actual local compute/coordination cost is unknown; no paid provider
calls were made for these deterministic component checks.

Prior slice closure: PR2132 head3f8c2129b merged as1af66972c with identical tree;
PR CI38488239405/CodeQL38488212491 and main CI38489173741/CodeQL38489173144 passed.
Owned lane retired; full recovery bundle and GitHub receipts are retained.
Three-process disposable SQLite qualification and independent persisted-state
review also passed; they prove fsync/reopen/CAS observations, not power-loss safety.

Holo maintenance failure is preserved in `postmerge-holo-main.json`: completion
timeout and owned stop timeouts. Subsequent process inspection found no Python
processes; a source-matched query reports STALE. Resume was rejected because the
persisted task remains executing. Its existing7500s assignment lease began at
2026-10-14T00:17:53.432636Z. No manual claim/state reset occurred. Use the existing
coordinator's expired-lease recovery, then resume the original incident; a resume
pointer alone does not grant authority. Current work uses exact-source lexical
reads with missing semantic coverage explicitly recorded.

Next18/P0: root-protected factory constructs the existing concrete writer/witness,
verifies actual paths and protected store evidence, and binds an opaque writable
capability. Preserve the atomic provisioner's manifest validation, activation
lease and commit guards. Header signing authorizes contents, not transition order.

## Isolated enrollment bootstrap — 2026-10-14

Base `a3f656700c3d4398cfd67ea0ab113613ec4ad25a`; WSP00/15/22/48/50/71/84/97.
012 explicitly superseded the earlier blanket prohibition on new isolated
enrollment. Root-controlled installation is the initial trust step; it must not
circularly demand an already-enrolled runtime. Runtime execution still requires
the existing authenticated work-order, grant, reviewer and budget boundaries.

Observed locally, outside the repository:

- Real systemd credential custody passed delivery and wrong-requester, unlisted
  credential, wrong-UID and expiry rejection checks under a non-root process.
- The real signer isolation gate passed; same-UID consumer and wrong signer UID
  rejected. Probe packaging initially omitted relative and non-module imports;
  the failed attempts are preserved, followed by a successful exact-source probe.
- Six unique Ed25519 roles were installed in root-owned mode-0600 files below
  `/var/lib/foundups-rsi-enrollment/20261014/roles`. No private material entered
  Git, model prompts or receipts. Keys alone are not grants. The dedicated
  `rsi-enroll-20261014` Linux account has no login shell.
- The new initial-anchor adapter uses a root-owned, duplicate-rejecting bootstrap
  policy with an exact record, credential identity, permission and <=300s custody
  window. It rechecks policy/expiry around resolution and signing, matches the
  resolved public key and uses the existing Ed25519 public verifier.
- A real systemd signing probe passed after independent review repairs. Its
  artifact binding was explicitly disposable: no manifest, high-water store,
  activation or native worker is claimed. Namespace package shells were used
  for component isolation; full package/service startup was not qualified.

Independent source review caught mutable signer scope and expiry during policy
reads. Both were repaired and regression-tested. Connected local command:
`python -S -B -m pytest --noconftest --import-mode=importlib -p pytest_asyncio.plugin
-p no:cacheprovider -q` with the five suites listed in the module tests README:
217 passed, one Windows platform skip. CI now selects the same suites explicitly.
Hosted checks/publication remain pending. No model or paid-provider calls occurred.

Evidence root: `O:/RedDog-Builder-Artifacts/rsi-enrollment-20261014/`;
`custody-probe-run.json`, `isolation-probe-run-attempt3.json`,
`role-enrollment-receipt.json`, `signing-source-manifest-final.json`,
`initial-anchor-probe-run-final.json`, `initial-anchor-probe-final.stdout`,
`connected-tests.xml`. Source manifests distinguish exact base files from the
uncommitted adapter bytes. Native results are component evidence, not a measured
RSI improvement or a production receipt. Store receipt hashes are identity
bindings, not proof of crash or power-loss durability.

WSP97 reconciliation / next18/P0: the native admission dependency is implementable,
not awaiting another permission answer. Still missing: scoped high-water signer,
protected writable-store capability and genuine durable initialization, complete
principal/reviewer/work manifest composition, and the admitted native author.
Reuse the current anchor/CAS/witness/provisioning path; no replacement scheduler.
Only after independent verification, authorized retention/rollback and later-use
benefit may the minimum RSI loop be claimed.

## R15 registry component baseline — 2026-10-14

Source `57670f536`; base `6c7405988`. Existing
`auto_test_registry_audit` v2.3 executor and `dispatch_registered_skill_executor`
were measured directly, without replacing the producer, constructing grants or
running the WRE master/scanner/native worker. The 18 expected paths equal the
actual Git diff. Input digests bind the recorded local allocation, interpreter,
environment and lineage; these are unsigned planning records, not authority.
SYSTEMIC scope and dependency freshness=false avoid claiming reduced coverage.

| Observation | Measured result |
|---|---|
| Initial, cProfile enabled | 140.443s; valid plan |
| Repeat, profiling disabled | 77.843s; complete result identical |
| Per-source scope | 155 shards, five batches; 1,429 baseline/1,430 candidate paths |
| Changed-path substitution | Rejected; 0.331s; `FAIL_TEST_REGISTRY_PLAN_CHANGED_PATHS` |
| Boolean max_files | Rejected; 0.002s; `FAIL_TEST_REGISTRY_PROJECTION_INPUT` |
| Models/native tickets/paid calls | 0/0/0; coordinator cost and host energy unknown |

Both projected results preserve success=false, effect evidence=false and all
execution/authority/isolation/capability flags false. No candidate tests were
imported or executed. The negative controls reject before materialization.
Independent source/evidence review confirmed request bindings, result equality
and truth flags; the reviewer did not rerun the measurement.

The timings differ in profiling overhead, cache state and order: do not claim
speedup. Caller-thread profile attributes 94.381s cumulatively to registry
verification, including 91.076s generation and 90.398s across 3,399 classifications;
these nested values must not be added. Blob-copy worker internals were not
profiled. Materialization 32.886s includes waits, not a diagnosis of its internals.

Next candidate: reduce redundant static classification work only if an admitted
author can preserve meaning. Keep the original generator, classifier and
recognized dependencies at `57670f536` outside candidate control as the oracle.
The current producer imports its active checkout classifier for both historical
trees; internal consistency is insufficient. Independently compare canonical
registry bytes, every classification/quarantine decision and complete projection,
including fixed negative/held-out cases. Freeze matched unprofiled baseline and
candidate conditions and a variance-informed stopping rule before performance
claims; retain failures. Activation/rollback and a later-use gain remain separate.

WSP00/15/48/50/84/97: preparation 14/P1 complete; native enrollment 18/P0 remains
blocked on explicit isolated enrollment authorization or existing owner references.
No new initial-enrollment implementation gap was established: v7/v8 supply exists,
and the installer consumes authenticated owner configuration. October 13 presence
observations are dated, location-bounded evidence; this baseline did not rescan
authentication state. No keys, grants, model calls or account effects occurred.

Holo: the existing exact-main controller completed and stopped its owned
OpenClaw/supervisor on October 13. Separate October 14 retrieval is CURRENT/no-gap
at `57670f536`; intended skill ranks first, general code/docs are noisy, and direct
source supplied exact owner coverage. No redundant maintenance was run.
Evidence: `O:/RedDog-Builder-Artifacts/rsi-registry-baseline-20261014/` contains
frozen allocation/environment/lineage/request, Holo receipt, initial/repeat/control
results, profile and decision. Prior maintenance/admission evidence remains in
`O:/RedDog-Builder-Artifacts/rsi-minimal-loop-20261013/`. No RSI gain is claimed.

## Paired local reviewer qualification — 2026-10-13

Source `4848d9ca022df826dbcb50e1258216df65558fd0`; PR2115 open/ready for
review, exact-head CI38323381660 and all reported checks successful. No merge.
WSP00/15/48/50/84/97: selected executable14/P1 qualification while native18/P0
remains blocked. Holo owner retrieval still rejects authority/query-head mismatch
(freshness UNKNOWN/gap true); exact source is the scoped fallback, not CURRENT Holo.

Reused existing LM Studio lifecycle/transport with installed `qwen-coder-7b`.
Baseline and quotation-explicit candidate prompts were frozen before a separate
Codex reviewer prepared four fresh pure-function variants of the existing canary
environment behavior. The reviewer executed reference outcomes independently.
Both prompts received identical cases; eight calls were counterbalanced with
temperature0,512 output-token cap,90s request timeout, no retries/paid fallback.
The worker received no oracle. Later adjudication was blind to prompt arm.

| Measurement | Baseline /4 | Candidate /4 |
|---|---:|---:|
| Valid JSON | 4 | 4 |
| Correct verdict | 2 | 2 |
| Exact executable quotation | 2 | 4 |
| Correct explanation | 2 | 1 |
| Fully accepted | 0 | 1 |

Decision: NOT QUALIFIED as an approval verifier. The candidate misread setdefault
and value rebinding despite quoting executable code. The25percentage-point accepted
fraction difference is only this four-case sample; relative gain is undefined from
zero baseline. No retained benefit or generalization is demonstrated. Keep model
output advisory and existing execution checks authoritative for their tested properties.

Model verdicts are learned judgment; executed reference outcomes are execution
feedback. Exact substring checks do not prove semantics. Independent Codex review
is unsigned source/execution review, not an authenticated native verifier receipt.
Usage:3010input/624output tokens,24.624s total request time,0paid calls. Local
compute/coordinator cost unknown. Owned load/unload confirmed; final inventory0.
No native author, promotion, production memory write, account effect or deployment.

Evidence: `O:/RedDog-Builder-Artifacts/rsi-review-qualification-20261013/`:
`contract.json`, `cases.json`, executed `oracle.json`, `execution-plan.json`, raw
requests/responses, `independent-adjudication.json`, `measured-result.json` and
lifecycle/inventory. Contract SHA256 `c6534dbdbcab6182b16b43bfe9fbd726d655c9b06ec429ef1ab9935da291b4db`;
adjudication SHA256 `65653619fc181add5f60cfeb2cefea023acfd382bb9d40ada03a40f54b468406`.

Next18/P0: resolve authentic owner enrollment before one admitted native author
ticket. The current root-state installer requires an existing authenticated owner
configuration; it does not establish initial trust. Additional inspected WSL
`/etc/foundups`, `/var/lib/foundups`, `/var/lib/reddog` roots are absent. These are
bounded observations, not proof of absence everywhere. No keys/grants fabricated.

## Local review and admission checkpoint — 2026-10-12

Remote main rechecked at `4095ad9ee6042f4e9b5668bf4f6bf50c493c5964`.
PR #2111 is OPEN/draft at `cc32547b9677f2d2a5adf09bb924e52edbe9a4de` with
successful reported checks; issue #1522 remains OPEN. These are current GitHub
observations, not claims that native RSI or this new repair passed CI.

The local repair from checkpoint `144bcebfe` is isolated here against main:
explicit `reasoning=None` omits that native API field for callers selecting a
model without the capability. Default `off`, identity checks and byte limits
remain. No model routing, authority, skill, service or scheduler is added.
The original regression and actual local Coder transport retest are preserved
at `O:/RedDog-Builder-Artifacts/rsi-local-audit-20261011/`. Four completed native
reviews were rejected; one additional request failed with HTTP 400 before repair.

Fresh-main local qualification: 132 tests passed, one skipped across the seven
documented LM Studio release suites plus manifest tests; all 15 extension
fast-tier members passed. Independent source review found no blocking issue.
Runtime manifest regeneration changed only the adapter member hash. Remote CI,
merge and native author execution require separate evidence.

Follow-up bounded diagnostic at source `144bcebfe`, using existing lifecycle and
bounded loopback transport: two Qwen Coder 7B requests to `/v1/chat/completions`
with the existing supported JSON-schema control. Original prompts/case digests
are unchanged; these are known controls, not held-out generalization evidence.
Both responses have valid JSON and correct verdicts. Neither provides the
required exact relevant source quotation: accepted reviews remain 0/2.
Schema conformance is not factual verification. Native and compatibility
endpoints differ, so this is not a schema-only causal comparison.

Measured follow-up usage: 3,846 input and 174 output tokens; request time
4.078s + 6.125s. No retries, paid calls or provider fallback. Existing lifecycle
records owned load/unload; inventory afterward has no residents. Compatibility
responses are not the native signed provider receipt path. No native author,
promotion, retained benefit, hardware-cost or coordinator-cost claim is made.
Raw contract, prompts, responses and inventory remain at
`O:/RedDog-Builder-Artifacts/rsi-review-contract-20261012/`.

Independent admission source audit found v7/v8 supplier composition already
present. The inspected resident roots/services lacked authoritative work
state, principal/permission records, execution valve, signer configuration and
run packet, signer socket and declared provider identity. This does not prove
that enrollment exists nowhere; locate the real owner deployment inputs before
invoking existing suppliers. Test fixtures, GitHub login or this roadmap cannot
manufacture principal key custody or an execution grant. Fresh presence-only
inspection on 2026-10-12 confirms all eight files absent at the resident root
and `/etc/foundups/reddog-signer-owner.json` absent. Both gateway services are
running but expose none of the six inspected principal/signer/provider bindings.
No secret values were printed or service settings changed. The bounded result
is saved as `admission-presence-current.json` in the follow-up evidence directory.

Holo retrieval rejected authority/query-head mismatch: freshness UNKNOWN,
gap=true. Exact source/adjacent contracts were the fallback; no query reindex.
WSP00/15/48/50/84/97/99: retain frozen failures, repair demonstrated defects,
and keep admission, verifier qualification, promotion and learning distinct.

## Historical isolated runtime qualification — 2026-10-11

Preserved from owned checkpoint `29bd97d44` (base `4095ad9ee`), not current
service state or upgrade approval. PR2129 publishes the provider-selection
repair separately; October13 enrollment selection remains authoritative.
OpenClaw2026.10.1 was installed with checksum-verified Node24.21.0. Hermes0.21.6
at `818c13be1dc4fd28987e1e881a9408224afd4535` used locked messaging dependencies;
its skills API initially returned500 because `_find_all_skills` rejected
`include_editorial`. A candidate-only one-call patch restored that API.
The patched gateway ran in bubblewrap with private network/PID/mount namespaces,
read-only candidate, no shared repository/credentials and no-new-privileges.
External/shared-service probes were blocked; unauthorized request401 and
health/capabilities/toolsets/skills200 were observed. This is bounded evidence,
not a universal sandbox proof. Essential `hermes-agent` remained visible despite
skills disabling; existing zero-skill and version0.20.4 checks rejected promotion.
No guard was loosened or shared runtime upgraded. Owned gateway ended exit1;
no graceful-shutdown claim. Driver model calls/native tickets were zero, health
counters zero, but total runtime inference and coordinator cost were unmeasured.
Presence/readiness checks found missing/malformed authority artifacts and an
unavailable signer socket at the inspected resident root;
GitHub login did not replace principal enrollment. The WSL readiness-only retry
used existing login PATH and mapped Git metadata without changing the checkout.
No keys/grants were minted. Historical canary tests133pass/2skip and CURRENT/no-gap
Holo evidence at the immutable base do not qualify today's source or runtime.
Evidence remains at `O:/RedDog-Builder-Artifacts/rsi-runtime-qualification-20261011/`:
`isolated-probe.json`, `probe-launch-receipt.json`, candidate patch/provenance,
`native-readiness-qualified-host.json`, `service-authority-presence.json` and
`canary-tests.xml`. Candidate installs remain separately retained under
`/home/user/rsi-runtime-qualification-20261011`; they are not disposable Git trees.
The complete historical planning record is preserved in the verified owned Git
recovery bundle. Do not replay its superseded current-selection fields.

## Layered-worker qualification — 2026-10-08

Historical record reconciled from PR2111, commit
`cc32547b9677f2d2a5adf09bb924e52edbe9a4de`, against experiment source
`0bcae38f3e701d9c13be6cfc749bbb27da7ffe40`. These observations and proposed
limits belong to October8; the October13 checkpoint and machine current_selection
remain authoritative. PR2111 closure follows verified integration, not this edit.

The saved production-runner probe used two injected calls: both received the
original prompt and the second received no prior result. It establishes panel
dataflow, not real model behavior. Separate Fusion lead/critic/synthesis text
handoffs already existed; critic quorum did not establish accepted code layers.
One actual Qwen Coder7B source audit matched three of four independently reviewed
oracle facts but falsely claimed the panel test proved forwarding: 0/1 accepted,
24.438s including lifecycle, no retry or paid call, owned load/unload confirmed.
Usage and finish metadata were unavailable through the then-used compatibility
projection; unknown is not zero. This denominator is separate from October13's
four paired cases. Worker source excerpts had no tools or repository write access;
that does not establish an OS sandbox or autonomous WRE execution.

The public catalog observation returned HTTP200, 368 accepted and 99
record_invalid rejections from 778,366 bytes. Individual rejection causes were
not diagnosed. This is dated discovery metadata, not coding quality, license
approval or execution admission. At that source, configured campaigns were
declared HALTED; the separate advisory route's retries and unbounded response
read did not qualify it as benchmark transport. No current provider-state claim
or paid comparison follows. The prototype roadmap skill's needs_validation and
empty evals were not used to certify completion.

The unexecuted experiment contract proposed preserving measured SDK usage/finish
metadata with injected fixtures before a metered comparison: A one worker;
B two fresh, dependency-ordered contexts receiving only an independently accepted
artifact; C an exact pinned routed challenger only after configured admission,
privacy/license checks and a numeric spend reservation. Proposed local aggregate
caps were 4,096 output tokens, 16,384 input tokens, 300s, zero retries and zero paid
inference per arm. Unknown usage prevents a budget-matched claim. Rejected,
crashed, truncated or timed-out layers remain in denominators and stop their arm;
architect-written replacements cannot count as worker output. Compare acceptance,
false acceptance, regressions, scope violations, time, measured tokens/spend and
intervention costs on separate development/held-out cases; require benefit on a
later invocation before retention. These historical proposals are not selected
work, validated capacity or grants. WSP15 scores then were local qualification
14/P1, routed-gate reconciliation15/P1 and default-off scheduling10/P2; native
retained RSI18/P0 remained blocked.

Evidence remains at `O:/RedDog-Builder-Artifacts/rsi-layered-workers-20261008/`:
`local-audit-input.json`, `local-audit-oracle.json`, `local-audit-evaluation.json`,
`local-audit-result.json`, `panel-dataflow-probe.json`, `openrouter-attempt.json`,
`openrouter-candidate.json` and `roadmap-validation.json`. Preserve the failed
pre-execution indentation probe and first maintenance dependency failure there.
The later source-bound owner query was CURRENT/no-gap after governed maintenance;
that historical result does not clear today's Holo mismatch. PR2111 also recorded
PR2101 merged at0bcae38f3, owned paths matching reviewed038307295 and passing
main CI37738302526/CodeQL37738302661; this is its historical publication record.

## Startup custody lifetime qualification — 2026-10-05

Source4241b10; existing WSP71/97 owners, no replacement orchestrator or vault.
The public entrypoint still selects an unavailable resolver and supplies no E0
grant admission. Root LOAD uses work identity; ACQUIRE/FINISH may use the v2
control identity. Existing materializers accept a request signer but the inspected
production path does not supply a qualified one. The work backend cannot simply
sign LOAD: it depends on that revocation check and does not admit its domain.

Executed two bounded systemd255 public-canary cases on the local WSL host:

- Expired before launch: service command returned243, with no child result.
- Valid at launch: nonroot child started before expiry, then successfully read
  the same manager-delivered canary after expiry. Encryption-envelope expiry
  therefore does not establish per-request credential lifetime enforcement.
- Both unique test units ended `not-found`/`inactive`; owned encrypted input was
  removed. No real keys, principal enrollment, native tickets or grants created.

Evidence: `outputs/rsi-startup-custody-20261005/credential-expiry-result.json`
and its driver. This is mechanism qualification, not a completed RSI iteration.
The result is local to this installed runtime and does not prove secure erasure,
unswappable memory, permission admission or behavior on another host.

Implemented prerequisite: `SystemdCredentialSecretResolver` under the existing
secrets owner, plus explicit selection in the existing signer resolver factory
and homogeneous reference validation in the lower key provider. The first real
class invocation failed because mode bits concealed named-user ACL delivery:
systemd uses root:root ownership, not the service GID. A separately observed ACLv2
shape was encoded strictly (one named bound UID; no group/other access or extra
principals). The corrected invocation passed initial read, wrong-requester
rejection, expiry rejection without a value and cleanup, while raw storage stayed
readable. Failed and successful invocations and exact source bindings are preserved.
No reference-possession authority or native ticket was manufactured.

Validation: focused206 cases (204pass/2skip), connected152 (151pass/1skip),
manifest8/8, extension fast15 members. Existing CI now runs new provider and op
regressions; it does not execute the privileged host experiment. Generated runtime
closure adds exactly one provider file (1418 total), digest
`4cb178329f62d04f1259835394ee6bd43dc125e9f84a4d2f2b1d01a53e9803c9`.
Independent source/saved-result review approves this mechanism, not end-to-end
RSI. Public entrypoint and configuration admission remain inactive for the new
provider until versioned authenticated supply is composed. Publication pending.

Next selected work18/P0 (C4/I5/D5/Impact4): authenticated deferred startup supply.
Extend the existing versioned owner loader, resolver-supply and public entrypoint.
Capture only authenticated nonsecret metadata before isolation; construct custody,
replay and revocation dependencies afterward. Bind credential identity, owner,
generation and lifetime; check expiry for each request. A separately permissioned
LOAD-only signer must reject ADVANCE, control proofs and ordinary work signing,
and must not retain a generation lease across root RPC. Preserve v1-v6 behavior.
The positive test must enter the real public route without an injected startup
loader; bad selection/isolation must cause zero custody reads. Native admission
remains incomplete until this connected path and its independent negative controls
pass. Routine machine setup does not require012 to assemble these dependencies.

## Bootstrap grant-admission forwarding — 2026-10-05

WSP15 selects14/P1 (C2/I4/D5/Impact3) at main4d03a0f1. The existing runtime
bootstrap now forwards optional `secret_grant_admission` unchanged to the
existing grant-aware runtime after selection and isolation. Default `None`
preserves legacy behavior. Two frozen integration cases previously rejected the
keyword; both now pass. Two gate-order cases also pass; connected479:472pass/7skip.
The positive fixture substitutes outer selection/peer attachment, while executing
actual lower grant validation, protected use, signature verification and replay
rejection. Independent source/log review is distinct from independent execution.

One bounded local Qwen3.5 proposal was rejected unchanged (incorrect plumbing);
the four-line repair is coordinator-authored. No criteria were relaxed. Actual
public startup still lacks authenticated dependency supply and credential custody.
Evidence: `outputs/rsi-local-custody-20261005`; canonical backlog
`bootstrap_grant_forwarding_20261005`. PR2072 merged at4241b10; main CI37264074040
and CodeQL37264073915 passed. Later merged-source4/4 passed. Governed maintenance
completed while preserving8tasks/24events and adding one task/three events.
Retrieval is CURRENT/no-gap. Two failed query-host invocations were preserved;
using the source-pinned script and qualified interpreter resolved them without
reindex or guard bypass. Independent review released cleanup; the owned worktree
was retired with verified runtime archive and recovery bundle. Native RSI remains
incomplete. Closure: `outputs/rsi-local-custody-20261005/publication-receipt.json`.

Host qualification reused installed systemd255: public-input encryption roundtrip,
wrong-name/tamper/unprivileged rejection, and one nonroot DynamicUser delivery
passed. The read-only credential mount is tmpfs, not proven unswappable. The
standard root-only0400 host wrapping key was created and retained; the transient
unit and owned encrypted canary input were removed. No principal keys were
generated or native job admitted. This is feasibility evidence, not signer setup.

WSP97 reuses existing owners: no new vault/orchestrator is added. The v1-v6 owner
loader lacks authenticated supply for the E0 policy, replay integrity key and
revocation/protected-use clients. LOAD requires a work-identity request signer;
the v2 control key is not a substitute. A separately permissioned per-LOAD signer
can be designed under WSP71; recursively using the same grant-protected backend
would create a dependency cycle. Do not bypass these gates or ask012 to manually
assemble routine machine dependencies.

Previous slice closure: PR2071 merged at4d03a0f1; hosted472pass/3skip, exact-main
CI/CodeQL passed, later frozen fault discrimination retained, governed retrieval
CURRENT/no-gap and owned lane retired. Its earlier pending text below is historical.

## Retain the direct revocation proof regression — 2026-10-05

WSP00/15/50/62/97 selects13/P1 (C2/I4/D4/Impact3) at main724bb684.
Reuse the existing composition test owner; append one team-authored regression
for a work-signed LOAD positive control and control-signed LOAD rejection, with
unchanged durable state. All57 earlier top-level AST nodes are unchanged; the
new behavioral body matches the independently frozen oracle. File811 lines is
within the WSP62 cohesion-review range; the new function spans17 lines (19 added lines). No runtime,
interface, manifest, skill, store or scheduler is added or changed.

Correct source:48/48; the identical process-local fault:47pass/1expected failure
at the new rejection assertion, no errors/skips. The original47 passed with and
without that fault. This is measured coverage gain on one seeded fault, not a
production vulnerability or model fitness result. Connected475:468pass/7platform
skips, no failures/errors; source stable. Publication remains pending. Evidence: `outputs/rsi-control-regression-20261005`.

Two preceding local Qwen2.5-Coder7B proposals were rejected unchanged:0/2 accepted,
first dict-attribute misuse, second duplicate fixture setup. SDK totals1838 input
and622 output tokens;206.843s summed parent duration;0 paid inference API calls.
Coordination cost is unknown. One packet revision exposed the real typed helper;
no acceptance criterion was relaxed. Neither proposal is retained in source.
Next: qualify an installed alternative on the same frozen task through the
existing adapter before selecting a model; do not infer native admission from a
local callable. Native18/P0 remains blocked by authentic runtime/custody inputs.


A separate matched Qwen3.5-4B crossover subsequently ran once through the same
adapter, task/context and fixed budget. Actual template/load and context fit
succeeded (1108 input +512 output tokens), but output ended at the token limit
with an unclosed fence/incomplete string: rejected before test execution. Parent
109.547s;0/1 accepted, no retry, repair or promotion. This neither establishes
model superiority nor changes the earlier Qwen7B0/2 or test authorship. Evidence:
`local-model-crossover/result-review.json` under the current evidence root.
Next inspect actual configured OpenClaw/Hermes runtime and authenticated input
availability through existing owners, distinguishing configuration from source
blocks before another native canary. Further model/task qualification is separate.

## Separate protected-use control proof — 2026-10-05

**Closure verified:** PR2068 merged at `724bb684e5e46302a6e7cd2cf9473e1db661650b`.
Hosted474:471pass/3skip; exact-main CI37254048948 and CodeQL37254048507 succeeded.
Later merged-source19/19 passed. Governed OpenClaw/WRE refresh completed442.5s;
CURRENT/no-gap query took44.615s, one attempt/no retry. Historical6task/18event
rows are unchanged, now7/21. Independent maintenance review and normal owned-lane
retirement are complete; branch, bundle and ignored-file archive are preserved.
This closes source/retrieval retention, not native worker admission or key custody.

Earlier source-qualification record (historical):

At975fe7c, WSP15 selects13/P1 (C3/I4/D3/Impact3) source qualification as the
next executable prerequisite to blocked native admission18/P0. Legacy root proof
needs the work key before guarded resolution. Versioned control proof is confined
to ACQUIRE/FINISH in two existing owners; work/revocation proof and public startup
remain unchanged. Two dependency controls and17 synthetic candidate cases pass;
connected474:467pass/7platform skips,0fail/errors, source review approved;
publication pending. The injected callback supplies no
credential custody or enrollment. Next authenticate the real control supplier,
then compose the existing startup; do not add another service or scheduler.

PR2067 is merged at975fe7c with hosted281/281, exact-main checks, retained24/24,
527.453s governed maintenance, CURRENT/no-gap retrieval, independently preserved
history and normal owned-lane retirement. See existing backlog observations
`signer_lazy_owner_composition_20261005` and
`protected_use_control_authentication_20261005` for exact source and receipts.

## Owner-bound lazy signer composition — 2026-10-05

WSP15 selects15/P1 (C3/I4/D4/Impact4) at main904ae72e. Extend the existing
runtime, factory, grant and root-use owners: one explicit admission composes a
lazy backend; legacy/default startup remains unchanged. Verify owner/oracle/store
provenance before serving, consume the grant before root ACQUIRE, then hold a
fresh generation lease only across resolution, exact-request signing and response
verification. Release it before root FINISH. A post-resolution lifetime/local
revocation check rejects before signing. No new module, skill or scheduler.

Independent review refuted the initial service-wide lease: a real two-process
generation-lock probe reproduced blocking until release. Tests also exposed
foreign replay-store acceptance and signing after expiry/local revocation. Repairs
retain those rejection oracles. Final connected281 cases:277pass/4 Windows skips,
0fail/errors; CI selects the same14 suites. Synthetic owner/keys/transport prove
source composition, not authentic enrollment or an operating system service.
Whole-file AST-identical reflow closes two inherited WSP62 bounds failures;
no threshold or exemption expiry was relaxed. Generated closure grows1408→1417
through nine existing lazy-path dependencies; exact digest/count consumers are
updated and reject1418. The old manifest test forbidding the newly connected
backend is explicitly migrated to required inclusion, not silently discarded.

Earlier fixture, observer and harness failures remain in the evidence history.
In particular the original service-wide lock criteria were corrected only after
the independent two-process result. FINISH retry failure means cleanup unknown;
bounded service completion never establishes successful signing or zeroization.
Independent semantic review passed; exact-head publication remains a separate gate.
PC evidence: `outputs/rsi-admission-unblock-20261005`; canonical observation:
`current_observation.signer_lazy_owner_composition_20261005` in the RSI backlog.

GitHub admin permission was actually observed; that expired snapshot is not a
principal-key designation. Existing suppliers already serialize configuration.
The public system-service entrypoint still needs authentic owner/admission
composition, principal-key enrollment and role-specific model evidence before
the first native canary. Native RSI18/P0 remains incomplete. No provider call,
live key, deployment or unattended improvement occurred in this source slice.
WSP00/5/6/11/15/22/48/50/62/71/84/97/99.

## Factory peer-instance propagation — 2026-10-05

At merged main `fc6f6e021033af21556be3cca64f8e9c9e43fca3`, WSP15 selects
C2/I4/D4/Impact3=13/P1. The existing factory could resolve valid keys but had
no input for the peer-instance binding required by its backend's handshake
validator. Append one optional typed field and forward it through the existing
backend replacement. Preserve positional compatibility, default `None`, original
provider checks and per-call resolution. No new module, skill or orchestrator.

A separate worker froze six new cases alongside the original eight. Actual
baseline:10pass/4 missing-keyword failures; unchanged candidate:14pass. The valid
direct handshake control and default-unbound rejection passed before repair.
The candidate verifies real signatures for successive fresh backends and rejects
session, generation and profile substitutions. Independent source review preserved
all20 original test nodes and all frozen test bytes.

The first wider run exposed the focused harness's file-URI and subprocess limits:
119pass/8fail/4skip, preserved as `test-connected*`. The previously qualified
conventional pytest path, with private database roots and a credential-free
environment, passes127/131 with4 Windows platform skips. It uses normal package
imports; no source/test changes were made to resolve the harness limitation.
CI selects all nine suites. Publication and hosted checks remain separate gates.

This is coordinator-authored source wiring, independently tested/reviewed in the
Codex repository lane. Synthetic keys and peer fixtures do not authenticate a
production instance. Current-generation lease, target/store binding, protected
use, routing/startup and native principal/model admission remain separate work.
No generative local-provider call, live vault operation or native grant occurred.
Re-observe and rescore the existing one-target/one-request composition after
publication; do not expand to multi-profile routing or service activation here.

Exact commands, hashes and original failures:
`current_observation.signer_factory_peer_binding_20261005` in the canonical backlog;
PC evidence `outputs/rsi-holo-grounding-20261005/signer-peer-binding`.

## WSP71 factory composition — 2026-10-05

Selected15/P1 (C2/I4/D5/Impact4) at `1cee9a957290a8053eef263e587e3b4ac43d40a3`.
Reuse the existing ephemeral factory and canonical E0 reference-digest helper.
The real vault audit helper emits a shortened hash; a valid grant binds full
digests. A frozen test through the actual factory/backend/socket-v2 path failed
after both resolutions. The factory now validates returned reference metadata
before normalization and checks original resolver mode before wrapping.

Baseline1pass/1fail; unchanged candidate2pass; six added rejection controls pass.
Initial connected110 cases:107pass/3 platform skips. Hosted CI37235749458
then exposed11 legacy path-fixture failures/99passes. Per-test native roots and
derived socket/anchor defaults preserve all92 assertions and explicit negative
overrides. Final111 cases:108pass/3 platform skips, including the focused8;
repeated runs are not additional independent cases. Separate review verified exact frozen ASTs and evidence.
CI selects eight suites, including the fixture importer. PR2065 merged at
`fc6f6e021033af21556be3cca64f8e9c9e43fca3`: replacement hosted CI37236688783
passed111/111; main CI37237231628 and CodeQL37237231590 succeeded. A separate
merged-source factory invocation passed8/8. Legacy provider/audit formats remain unchanged.

Synthetic keys/resolver, principal mapping, peer and clock qualify source
composition only. No service startup, live vault resolution, model generation,
native grant, or retained autonomous benefit occurred. The coordinator authored
the repair; separate agents authored tests and reviewed the result. Production
provider/backend composition, lifecycle and authentic principal input remain
prerequisites. The clean owned worktree was normally retired after a verified
recovery bundle and preservation of its eight ignored artifacts; its local
recovery branch remains. This is a completed source layer, not native RSI.

The existing governed postmerge controller completed once at exact merged main
in435.453s, with both owned runtimes stopped. Independent review verified all
three historical tasks/nine events unchanged in an immutable snapshot; exactly
one completed task and three valid-digest events were added. Event resolution
statuses remain as stored, including pending incident-bound/completion records.
The clean next-worktree owner query returnedCURRENT/no-gap without an overlay.
Evidence: `outputs/rsi-holo-grounding-20261005/maintenance-merged-factory/result-review.json`
(SHA256 `6622b5e0df28430cc385a90630f458b4aa3a5c43297996c975cb1dc251405058`).
This is regular new-head maintenance, not live-resume qualification, model learning
or evidence that native runtime credentials are configured.

Exact commands, hashes and preserved attempts:
`current_observation.signer_factory_composition_20261005` in the canonical
backlog; PC evidence `outputs/rsi-holo-grounding-20261005/signer-factory-composition`.

## Existing Holo grounding — P16 checkpoint

P16 grounding is complete at captured main `2eaa6de745046c3e17f1ecf8f078b20228b5808b`.
The subsequent **10/P2** closure merged as PR2064 at `1cee9a95`, with exact-main
CI37232142107 and CodeQL37232141992 successful. A later maintenance invocation
completed in431.297s; the same private database has3 tasks/9 events, preserving
the old2 tasks/6 events. Clean-checkout query returned CURRENT/no-gap at generation
`651cb82a…`. Owned runtimes stopped, and the worktree/branches were retired after
verified recovery-bundle and ignored-artifact preservation. No speed or learning
gain is inferred from the two different-head runs. The earlier16/P0 resume repair
followed a 14/P1 owner qualification. Native admission 18/P0 and genuine input
handoff 15/P1 remain blocked/unresolved; P15 closure remains preserved.

Four actual controller attempts are preserved:

1. 6.844s: resident startup failed because the external output sink lacked
   `isatty`; the controller reported start/stop failures and the parent Job closed.
2. 19.297s: the real task failed with
   `HOLOINDEX_FINAL_COLLECTION_SNAPSHOT_PROBE_FAILED`; authority advanced to the
   selected HEAD, while the old freshness receipt remained unchanged.
3. 13.719s: the same task entered built-in `RETRY_WAIT`, with retry count 1 and
   not-before `2026-10-04T18:44:58.431915Z`. This was scheduling, not maintenance completion.
4. 51.188s: the eligible task failed with
   `HOLOINDEX_MAINTENANCE_SEMANTIC_BACKEND_REQUIRED` after canonical invalidation.
   That saved receipt named the old HEAD and `cli_maintenance_in_progress`;
   the failure remains preserved, without manual restoration. Attempts 2–4 reported both owned runtimes
   stopped in reverse order, and every parent reported normal Job closure.

Three exact environment controls were qualified without global configuration
changes: supported `PYDANTIC_DISABLE_PLUGINS=__all__`; process-only replay of the
already trusted `safe.directory=O:/Foundups-Agent`; and
`TORCHINDUCTOR_CACHE_DIR=O:/rsi-p16-temp-20261005/maintenance/torchinductor`.
The Git control preserved private HOME and passed main/thread runtime preparation.
The actual `-S -B`/`PYTHONPATH` import path then exposed TorchInductor's username
fallback to unavailable Windows `pwd`. Paired imports retained the failure at
6.750s and succeeded at 8.000s with only the cache setting changed. Both had no
recorded denials and a source-matched, closed IPv6 loopback capability probe.
No `.pth` repair or username disclosure was needed.

A subsequent 8.047s parent / 7.250s child observation loaded the pinned cached
MiniLM snapshot once and encoded one fixed input once: 384 finite nonzero
`float32` values on CPU, no recorded denials or exceptions, stable pins and normal
Job close. This qualifies that local encoder operation, not retrieval quality,
index completion or a generative worker. Full failure history remains.

The old task remains `failed`, retry count 1; its full row and all three events
are unchanged. Generic `STALE_INDEX` alone still cannot admit work. The existing
incident/controller repair validates durable binding and preserves retry/lifecycle
gates. Its 181 local cases include unchanged 29 frozen cases (baseline 28 missing-API
failures/one control pass) and six candidate-only lifecycle controls. The first
152-case run retained two failures; the private tuple test was migrated and
unchanged cleanup helpers moved to preserve the 675-line ceiling.

One actual local Qwen proposal passed formatting but failed semantics: it compared
the full incident digest with the stripped suffix, and omitted type/error guards.
It was rejected without application or retry. SDK telemetry:903 input/304 output,
1207 total tokens;112.016s parent/98.907s child;0 paid calls. This is a failed
worker attempt; the coordinator authored the repair. Initial PR2063 CI37228621136
failed the stale test registry; regeneration added only two test files (1687 total,
270 quarantined), and that failure remains recorded. PR2063 merged as `2eaa6de7`,
tree `e7b4d1bc…`, with all 11 PR checks and main CI37229568265/CodeQL37229568105
successful; hosted recovery coverage passed 181 cases.

One actual normal new-head admission then completed in 500.797s, exit 0, with
OpenClaw and supervisor stopped in reverse order. The new task completed at retry
count 0 in the same private database. This did not exercise the pointer-resume
branch; no causal runtime benefit is attributed to that API. Paid calls and model
generation calls were zero; semantic indexing used the qualified local encoder.
A separate clean-checkout query returned `ok=true`, `CURRENT`, no gap at exact
`2eaa6de7`, generation `b90d637c…`. The shared-checkout `0c81418f…` query failed
with root/HEAD mismatch and remains preserved; no shared checkout was moved.
Current CLAUDE source-selection guidance was already correct; the coordinator
used an old pasted command, so no guidance repair was needed. Optional work-ledger
and vocabulary collections remain unverified, and native RSI is incomplete.
The existing model-binding query returned `MODEL_RUNTIME_BINDING_UNCONFIGURED`.
Ten named input paths were absent in observed process/user/machine scopes; this
is not global artifact absence. Genuine first-trust handoff remains unresolved.

Evidence: `outputs/rsi-holo-grounding-20261005`; exact hashes and the prior
current-process model-binding limitation are retained in backlog
`current_observation.holo_grounding_20261005`. Qualified configuration is not an
operating grant or a model-learning/generalized RSI result.

## Measured-zero fidelity — P15 checkpoint

Selected 14/P1 (C2/I4/D4/Impact4) at main `0b3f6cbc37ef27eadb63ff979c847b7932745d61`:
reuse `PatternMemory.get_skill_fidelity_stats` and the actual `SkillSelector`.
The valid frozen baseline has 4 expected failures/5 passes (3.625s parent).
After SQLite close/reopen, the selector chose `zero_skill`, misreported as 0.5,
over `positive_skill` measured 0.4. Two earlier pretest harness failures and a
prelaunch pin omission remain preserved; they are not product-baseline cases.

One supervised native-chat Qwen call returned a rejected proposal: wrong
JSON top-level shape, unmatched literal replacement and an unrelated cutoff
refactor that leaves the defect intact and would exceed the 58-line limit.
No application or retry occurred. One SDK event reports 971 input/99 output,
1070 total tokens; parent 68.719s/child 58.250s, zero paid calls, cost unknown.
The coordinator separately implemented explicit `None` fallbacks for three
means and clarified the docstring, reducing the method 58 → 50 lines. SQL/time
windows, ranking, rate threshold, schema and other methods remain unchanged.

Unchanged frozen criteria now pass 9/9 (3.266s); 42 connected controls pass
(7.109s). These are 51 disjoint cases, not a fitness score. Both runs have zero
errors/skips/guard denials and stable 17 source pins. Separate manifest 8/8 and
RedDog fast 15 checks pass; runtime closure remains 1408 members with only the
PatternMemory runtime digest changed and both existing compatibility pins
synchronized. Counts/thresholds are unchanged. Saved actual consumer
returns now select `positive_skill` 0.4 over `zero_skill` 0.0. Independent source/
result review is `cb359e6fb9efdbb5905c758074ebebb5a079d3bf4010bb94903dcca418c6f19b`.
PR2062 head `937172882b544ad237a768fddae766d5db27373e` merged as
`6efbc3ac19beb4191608e1bce18f6b56b4f2605b`, with exact reviewed-tree equality.
All 11 PR checks and exact-main CI 37220878232/CodeQL 37220878018 passed.
Hosted selections report 340 WRE and 675 effect cases; they are not summed.
The three fresh-process retained/control/recovery phases passed in
0.218s/0.219s/0.219s parent time, selecting positive → zero control → positive.
Merged and recovered source preserve zero as 0.0; baseline source reproduces
its incorrect 0.5 fallback. All rows, timestamps, source pins and original/private
SQLite hashes remained unchanged; closes returned with no errors or denials.
The preserved snapshot is
`b552a862630ebbb5c5e9aacebc85003a94a1ef477770d99eb6a6c2f6ed023541`.
The owned P15 root and branches are retired, with recovery bundle and evidence
preserved and shared state unchanged. Closure receipt SHA256 is
`d1f48bc564386d1c31131f134b4444429de8705114b1c3d5c86b0742a806d5e9`;
independent retained review is
`825c3d3d8868f7f1aead138027b3ad42f58de0d92b2cd63121a6a4c14690ccc3`.
Synthetic structural fidelity is not model fitness, training or effect success.

P14 PR2061 is closed: 11 PR checks plus exact-main CI 37217454010 and
CodeQL 37217453672 passed. Owned root/branches retired; recovery receipt
`6c33a34ec6abdd96c37bd54e4d7c82107439c234d7f9c56da711eb893e480361`
preserves bundle/ignored evidence and unchanged shared state. Its short TEMP
remains preserved because cleanup was blocked by tool policy.

With P15 closure/retention verified, re-observe the existing production DECISION skill
`reddog_operations` as a conditional 14/P1 admitted proposal candidate. The
proposed new registry-audit operation is withdrawn under WSP97; prototype
skills are not promoted. Actual scanner verdict, full-skill context capacity
and the existing possible evolution call remain unresolved. Preserve proposal
quarantine, false effect success and disposable persistence; no authority is
fabricated. This is not dispatch approval or native unattended 18/P0 closure.
Evidence: `outputs/rsi-zero-fidelity-20261005`; canonical backlog
`current_observation.zero_fidelity_20261005`.

## Named registry-scope telemetry — P14 checkpoint

Selected 15/P1 (C3/I4/D4/Impact4): the existing `auto_test_registry_audit` v2.3
candidate delegates one bounded `project_scope` request to the existing planner.
The named WRE path keeps admission gates, reports telemetry completion separately
from false effect/execution success, and records one existing `telemetry_projection`
event without SkillOutcome, fidelity, fallback, evolution or ReAct retry. This is
planning evidence, not test execution, authority, learned fitness or native RSI.

Initial independent baseline: 75 missing-API failures; candidate: 75/75 pass,
zero errors/skips, frozen criteria unchanged. Saved command/XML and unique case
names/order agree. Initial connected observation: 257 pass/10 fail/2 skip;
bound source changed during that run, so it provides no exact-source pass.
Independent source review found malformed side-field/digest acceptance and
caller-metaclass comparison. Frozen39 additive cases reproduce37fail/2pass;
the repaired owner passes39/39 and the unchanged original75/75. Stable connected
validation passes306 cases with two unavailable-Windows-link skips (308 total,
overlapping selections). Generic effect fixtures now use an inert fixture name;
all55 assertions remain unchanged, with23/23 master cases passing. No production
fixture registration was added. Source review accepted these repairs.

The existing test registry has1685 files/270 quarantined. Backend source closure
adds the adjacent executor and Skillz manifest, exactly1408 members; both digest
pins and admit1408/reject1409 count boundaries agree. Generator contracts8/8
and the existing15-member RedDog fast tier pass. These are separate selections.
Existing large master functions did not grow; new functions remain within50lines.
Actual PC observations at clean source `b674106ff2e3cd3e553af9a030fbd48db89b57e9`:

| Attempt | Actual result | Parent elapsed | Persisted telemetry events |
| --- | --- | --- | --- |
| Installed scanner 2.0.9 | Manifest passed; MEDIUM Markdown/YAML finding blocked admission | 18.250s | 0 |
| Isolated scanner 2.2.0 | Admission passed; repository materialization rejected | 23.984s | 1 rejected |
| Qualified scanner plus short owned TEMP | Both exact commits projected; observation persisted | 162.860s | 1 projected |

All attempts are retained independently; each consumed one separately reviewed
allowance without automatic retry. The successful projection has155 shards and
five batches per revision, with1411 base/1415 candidate test paths. The private
database was closed and reopened read-only: one matching `telemetry_projection`
event, null fidelity/variation fields, zero SkillOutcome/variation rows. One
ReAct attempt, stable41 named source pins and zero watched agent/generative
calls were observed. The scanner's bundled local file classifier did run;
the Python profile is not a complete provider/OS monitor. Planning completion
remains separate from false effect/execution success and grants no test runner.

The first scanner failure led to qualification of official Cisco2.2.0 through
the existing `OPENCLAW_SKILL_SCANNER_BIN` seam. Four frozen real-byte controls
pass: actual Skillz and fixed Markdown accepted, disguised archive HIGH,
shell text mislabeled as Python MEDIUM. Required/enforced admission, manifest
validation and the MEDIUM threshold are unchanged. The shared2.0.9 installation
is untouched; this is an isolated qualified environment, not an automatic update
deployment. The initial wheel-only installation failure is also preserved.

Windows long-path support is disabled. A separate same-relative-path probe
fails with WinError206 at279 characters and succeeds at182. Short owned TEMP
then permits the real projection; no machine-wide setting or source workaround
was applied. This does not identify the hidden exception of the earlier run.
Existing archive limits, timeout/Job/output bounds and source bindings remain.
The temporary archive directories were absent after the successful return.

Independent result reviews accept the three observed outcomes. PR2061 is now
merged/main-verified at 0b3f6cbc3, with 11 PR checks and both exact-main workflows
passed. Hosted selections include331 WRE and675 separate effect-boundary cases.
Owned lane/branches are retired with recovery preserved; short TEMP remains
preserved after a tool-policy cleanup block. Runtime evidence is in `scanner-upgrade/short-temp/wre-canary/`
under the P14 evidence directory; earlier attempts remain alongside it.

One local Qwen helper proposal was semantically rejected and not applied, with
no retry or worker repair credit. One saved SDK event reports 555 input/145
output tokens; parent 59.641s, child 49.313s, zero paid calls, cost unknown.
The coordinator implemented the candidate separately. Unit scanner verdicts
are substituted; the separately reviewed PC observations above use the actual
scanner, producer and private database. These do not establish native authority. Native unattended RSI remains blocked at 18/P0; effect-specific
permit work is deferred, and Holo authority mismatch remains a separate owner
issue. The earlier14/P1 measured-zero candidate is now the P15 layer above, with
executed baseline and coordinator repair. Structural fidelity remains distinct
from correctness or fitness; no later dispatch is granted.

P13 PR2060 is closed: exact reviewed tree merged as
`b99d05309385e272cd5d0691fa23e5abb654864a`; all 11 PR checks and exact-main CI
37210594932/CodeQL 37210594700 passed. Hosted evidence includes 675 effect-boundary
cases, 49 Windows MCP cases and all 15 fast-tier members (separate selections).
Owned root/branch retired; four ignored artifacts and recovery bundle preserved;
shared state unchanged during cleanup. Its consent source qualification does
not deploy authority or complete native admission.

Canonical records: `current_observation.test_scope_telemetry_20261004` and
`authenticated_effect_consent_20261004` in the [backlog](../roadmaps/rsi_swarm_backlog.json).
PC evidence: `outputs/rsi-test-scope-telemetry-20261004` and P13
`outputs/rsi-authenticated-effect-consent-20261004/closure-receipt.json`.
WSP00/5/6/11/15/22/48/50/62/84/97/99.

## Authenticated effect consent — 2026-10-04

Selected15/P1 (C3/I4/D4/Impact4). Opt-in owner v6 now registers a distinct
HIGH/worktree_create consent privilege. The existing principal resolver exposes
a detached Ed25519 consent verifier under one current lease, using the existing
principal artifact, target binding, codecs and P12 evidence matcher. Owner v1-v5,
principal artifact v1/v2 and existing reviewer/grant privileges remain.

Original frozen95-case baseline failed only on missing APIs; initial95/326
passed. Independent source review then found two sampled-state gaps. Two added
cases reproduced false acceptance before repair. The repair snapshots original
inputs before the first clock callback and rechecks all three relevant principal
records after final owner/time sampling. Final97/97 and connected328/328 pass,
with zero errors/skips and original95 criteria preserved. These are sampled
checks, not continuous immutability or change-and-restore protection.

One local Qwen call supplied the interval helper from a coordinator-supplied
formula; its integrated AST is unchanged. Raw format and scope were accepted.
SDK:688 input/126 output tokens;63.344s parent,52.656s child;0 paid calls; total
cost unknown. The coordinator wrote the authentication and repairs. Source
qualification uses disposable signatures and substituted owner/lease provenance.
No native admission, deployed authority, parent sovereignty, execution permit,
model learning or new retained RSI benefit is claimed.

PR2060 publication and owned-lane closure are verified by the current P14 checkpoint above; this planning record grants no dispatch authority. Exact evidence/commands and review hashes:
`current_observation.authenticated_effect_consent_20261004` in the canonical RSI
backlog; PC artifacts `outputs/rsi-authenticated-effect-consent-20261004`.
Next prerequisite: effect-specific permit/provider composition under the same
held lease, followed by use-time resolver and compatible host admission.
WSP00/5/6/11/15/22/48/50/62/84/97/99.

## Supplied effect-sovereign evidence — 2026-10-04

Selected14/P1 (C3/I4/D4/Impact3), extending only the existing consensus policy
and evidence owners. The new frozen record and matcher bind supplied approval
references to the recomputed parent, full signing target, effect and policy,
with exact types, bounded identity text and complete lifetime coverage.
A true match authenticates nothing and grants no permission. Trusted production
provenance, effect permits and native admission remain separate work.

Independent frozen baseline:83 missing-API failures; candidate83/83 pass.
Connected242/242 pass, including the83; zero errors/skips and unchanged criteria.
Existing function/class ASTs are unchanged; both runtime files remain within
200 lines and functions within50. One local Qwen call supplied only the lifetime
helper, whose integrated AST is unchanged. Its prospective format and static
scope pass; the coordinator supplied the formula and wrote the outer matcher.
SDK telemetry:642 input/81 output tokens;53.281s parent elapsed;0 paid calls.
Total cost and retained gain are unknown. No automatic learning or runtime grant.

Exact-source review and publication are separate gates. Canonical evidence:
`current_observation.effect_sovereign_binding_20261004` in the RSI backlog;
PC artifacts: `outputs/rsi-effect-sovereign-binding-20261004`. WSP00/5/6/11/15/
22/48/50/62/84/97/99. Next: authenticate supplied effect evidence through the
existing owner, then qualify the effect-specific permit/provider composition.

## Canonical effect request preparation — 2026-10-04

The existing issuer now exposes `prepare_request(payload=..., authority_tier=...)`
and `issue` reuses it after its original owner check and clock sample. This
returns replay-bound canonical data before effect authorization; it does not
grant freshness, signing permission or a runtime lease. Exact-type rejection,
input preservation, Exception/interrupt handling and provider cleanup remain.

Independent frozen43-case baseline:11 pass/32 missing-API failures; candidate43
pass. Connected78 cases pass, including those43, with zero errors/skips. Two
earlier wrapper/setup failures remain recorded. The same assertions and test
bytes were used before and after; no new runtime module or trust domain.

One local Qwen proposal supplied the method body but failed the raw format
requirement. Coordinator fence removal/indentation preserved its AST; coordinator
also integrated the caller. This is supervised reuse, not autonomous acceptance.
One SDK event:948 input/124 output tokens;70.031s parent elapsed;0 paid inference
calls; total cost unknown. No retry, promotion, grant or model-learning claim.

Closure: PR2058 merged at00e0c044f;11 PR checks and both exact-main workflows succeeded (495 effect-boundary/49 MCP cases). Owned lane retired with recovery preserved. Evidence and exact
commands: `current_observation.effect_request_preparation_20261004` in the
canonical RSI backlog and `outputs/rsi-effect-request-preparation-20261004` on
the execution PC. Native18/P0 remains blocked on authentic effect authority and
producer/permit/provider/resolver composition. WSP00/5/6/11/15/22/48/50/62/84/97/99.

## MCP runtime qualification and rejected worker proposal — 2026-10-04

PR2056 is closed: merge3c10155f1ab25ffa1a16081bca70842c56e9253f,
all10 PR checks and main CI37194072508/CodeQL37194072280 succeeded; its
owned lane/branches retired with recovery preserved and shared state unchanged.

Fresh WSP15/WSP97 selected paired MCP qualification13/P1(3/4/3/3).
A real startup cleanup failure raised its focused repair to14/P1(2/4/4/4).
Native18/P0 and effect-owner14/P1 remain blocked; the ordinary supervised
maintenance lane is independently executable. Existing requirements/launcher
pins now agree. Direct base-interpreter children initialize selected-venv site
hooks and probes use explicit `-B`; post-spawn errors reuse the existing cleanup
owner rather than forgetting a live process.

| Evidence | Pass | Fail | Errors/skips |
|---|---:|---:|---:|
| Original startup/version source,44 criteria | 40 | 4 | 0/0 |
| First startup repair, same44 | 44 | 0 | 0/0 |
| Frozen post-spawn cleanup baseline,46 criteria | 44 | 2 | 0/0 |
| Coordinator cleanup repair, same46 | 46 | 0 | 0/0 |
| Final owned HTTP lifecycle, two distinct cases | 2 | 0 | 0/0 |

The first live attempt had one pass, one failed case and its teardown error;
fixture emergency cleanup reaped only its captured process. It remains a failed
qualification. The original exception type is unknown. Final cleanup has no
emergency/errors, one lock release per server and observed process exit.
These runs establish48 distinct final criteria, not a sum of repeated cases.

One local Qwen7B job ran through the existing proposal API after criteria freeze.
It invented a helper, confused handle/lock identity, returned an invalid fallback
and violated output format. Independent review rejected it before application.
767 input +59 output tokens were observed in one SDK event; parent52.062s;
paid inference calls0; total compute cost unknown. No automatic retry or worker
repair credit. Coordinator discovery, guidance, implementation and publication
remain explicit interventions. The existing AI Gateway benchmark owner retains
the rejected outcome; this is measured failure, not an autonomous success claim.

A Windows CI job requires all49 cases without skips using its own128MiB VHD;
source review rejected an earlier SUBST fixture without weakening test anchors.
PR2057 is merged and exact-main CI/CodeQL succeeded; both hosted runs passed49/49. Local fixtures use the existing
bounded child/Job owner and a copied paired environment; no shared runtime was
upgraded. PID checks are sampled, the singleton lock is a fixture seam, and
process reaping does not establish graceful ASGI shutdown or an atomic lease.

Hosted attempt1 at9f74a627 then failed its two live observer calls at10s while
46 cases passed and both servers cleaned up. Its VHD detached. The fixture now
uses numeric netstat/PID snapshots with a15s startup window; no production or
prior48 test-function change. One additional parser-negative case had a test
input typo, preserved as46pass/1fail, then corrected. Final local coverage is
47 nonlistener +2 live =49 distinct criteria. Hosted replacement and exact-main each passed49 cases with zero skips/failures/errors.

Full commands, hashes, XML and failed attempts live in
`outputs/rsi-mcp-runtime-qualification-20261004` on the execution PC. Current
status and WSP15 queue: `current_observation.mcp_runtime_qualification_20261004`
in the canonical backlog. Owned lane/branches are retired with recovery preserved
and shared state unchanged. PR1525/1526 are closed as superseded. Re-observe. Native authority and learned variation retention remain open.

## Retained local repair and remaining admission gate — 2026-10-04

PR2055 is merged as `a2b130247c010419e1cb918e48c0595258831075`.
All ten exact-head checks and exact-main CI37192480744/CodeQL37192480395
passed. Reviewed and merged trees match. Both hosted test logs contain217 WRE,
67 scanner and452 separate guarded cases; these are different selections.
The three owned publication/validation/retention worktrees and publication
branches are retired. Recovery bundle, changed validation files and ignored
runtime artifacts are preserved; shared checkout status was unchanged.

The later invocation rehydrated both existing AI Gateway benchmark receipts
and recorded their IDs before testing merged source. It used no new model call,
selection receipt, catalog score, champion promotion or authority assertion.

| Frozen29-case comparison | Passed | Failed | Errors/skips |
|---|---:|---:|---:|
| Original source / controlled rollback | 26 | 3 | 0/0 |
| Merged worker repair, fresh process | 29 | 0 | 0/0 |
| Exact repair bytes restored, fresh process | 29 | 0 | 0/0 |

Each phase has identical test names/order and unchanged test content after
normalizing Git line endings. Rollback reproduces the exact three original
failures; restoration is observed and final source is clean. The retained
benefit is three additional passing cases out of29, on one repair task.
Repeated phases are not87 independent cases. These are execution-feedback
measurements, not formal verification, an external RSI standard, causal model
improvement, a new held-out task, or production rollback proof.

This closes one **supervised local improvement loop**: observe failure → adjust
the shared prompt → obtain a local worker repair → independent frozen tests →
reviewed publication → evidence readback → retained-use/rollback/recovery.
The coordinator authored the prompt repair and supervised application/merge;
the worker supplied the exact containment predicate. Across the paired task:
two actual local model calls, first rejected and second accepted; token counts
and total coordinator cost remain unknown. Native effect admission and retained
learned variation benefit remain unestablished.

Re-observation applies WSP15/WSP97 rather than dispatching the previous queue:

| Candidate | C/I/D/Impact | Priority | Disposition |
|---|---|---|---|
| Native autonomous RSI admission | 4/5/5/4 =18 | P0 | Blocked on authentic effect provenance and missing issuer/provider/resolver composition |
| Existing effect-specific authority handoff | 3/4/4/3 =14 | P1 | Blocked on designated producer/domain and reviewer actual-use contract; already documented in the bridge interface |
| Another supervised local repair | 2/4/4/4 =14 | P1 | Usable lane, but no new defect/task or model-call budget selected by this observation |
| Reconcile retained source evidence in existing canonical documents | 1/3/3/3 =10 | P2 | Selected executable closure; no production source changes |

Current source still sets `authoritative_use_lease=None` in
`GovernedValveUseTimeAuthorityResolver.resolve`, with seven unresolved trust
reasons. The existing lease issuer calls the independent grant provider without
the HIGH/ULTRA permit it requires; the existing delegated two-child permit is
not an effect-specific permit. Current reviewer quorum returns a Boolean and
does not prove sovereign permission or reviewer/model actual use. These are
source findings, not observations of a failing deployed service.

The next native prerequisite is the existing owner's authentic effect-domain
producer contract: exact beneficiary/principal/task/effect scope, requester
authority, policy membership, expiry/revocation and independent reviewer
decision/model-use association. Then qualify the existing single-target
proof/permit → issuer/provider → resolver path. Do not manufacture credentials,
reuse the wrong permit, replace a lease with a Boolean, or create another
orchestrator. Ordinary012 local-repair authorization remains valid for the
separate supervised lane. OpenClaw/Hermes provider adapters exist, but this
observation does not admit them; the older HermesJobExecutor remains blocked
outside simulation.

Evidence: backlog `current_observation.local_worker_format_benchmark_20261004`;
local `O:/Foundups-Agent/outputs/rsi-codeact-path-benchmark-20261004/` contains
`closure-receipt.json`, `retained-validation/result-review.json` and
`next-admission-assessment.json`. Exact execution commands/XML/source and
recovery records are retained there. No unattended deployment or FoundUp build.

## Local worker format benchmark — 2026-10-04

PR2054 is merged/main-verified at `79a976eff2b2db1fb7fe16cceaaf76642d94666c`:
ten PR checks and exact-main CI37189820620/CodeQL37189820559 passed. Hosted
logs confirm207 WRE,67 scanner and452 separate guarded cases. Its owned lane
and branches are retired; verified bundle/four runtime artifacts are retained.

One new local path-repair task produced a rejected proposal: wrong output format
and unresolved containment. Baseline29 cases:26pass/3fail. The rejected code
was not applied or tested. Existing AI Gateway benchmark consumed saved evidence
as1sample/0accepted; no extra call, signed authority or champion claim.

WSP15 selected14/P1 (2/4/4/4): remove contradictory execution/structured-output
wording in the existing local proposal wrapper. Exact skill/context payloads,
quarantine, native profile, limits and cleanup remain. Frozen prompt baseline:
12fail/67pass; candidate79pass; prompt-connected209pass; final integrated217pass;
manifest8pass. These are
overlapping selections. Five wording-dependent expectations migrated; all other
77 top-level AST nodes preserved. Test registry current1674/270; runtime manifest
has1404members with digest `d0cb9aa1e9970a9a6271c895e3f58cca6f2f463721f5a06b12de0bef1c0a61c2`.

One separately reviewed changed-source comparison used the same task, model,
profile, limits and acceptance criteria: `valid_paired_observation_expression_source_admissible_for_frozen_testing`. Worker
17.766s, parent28.875s. Both arms have
unknown token counts and0paid inference calls; total coordinator cost unknown.
This is a paired intervention, not a new held-out task or general competence
claim. No third same-task call. Raw results and independent verdict are preserved.

The exact worker expression was then applied only after source review in a
detached checkout. All29 original frozen path tests passed (baseline26pass/3fail).
It is copied unchanged into the owned patch with its test extension; the final
six-suite217 cases pass. The existing benchmark consumes saved evidence as one
paired task, baseline0/1accepted and changed-source1/1accepted. This is execution
feedback for that task, not formal verification or an externally standardized
RSI score. Symlink races/TOCTOU and OS sandboxing are not established.

The prompt repair is coordinator-authored. Public CodeAct/native effect admission,
promotion and retained learned gain remain open. Generated text alone is never
effect evidence. Next: exact-source publication/closure, then re-observe and score
the existing repair-validation/model-qualification owners; do not add a new
orchestrator or benchmark framework. Local evidence:
`O:/Foundups-Agent/outputs/rsi-codeact-path-benchmark-20261004/`.
See backlog `current_observation.local_worker_format_benchmark_20261004`.

## CodeAct exit truth and proposal checkpoint — 2026-10-04

PR2053 is merged/main-verified at `c338192f1f21ab9a54352aa2ff0d8fc0988c5253`.
All ten PR checks and main CI37187262012/CodeQL37187261559 passed; PR/main
each passed 176 WRE, 67 scanner/admission and 452 separate guarded cases.
Publication/canary worktrees and owned branch are retired; recovery is preserved.

One later real WRE call on that merge passed the unchanged initial-proposal
usefulness criterion. Same task/model/profile/budget: parent 250.219 seconds,
WRE 237.531 seconds; 1,582 prompt + 840 completion = 2,422 tokens across two
generations, zero paid inference. Baseline: 97.782 seconds and 1,651 tokens,
with failed initial usefulness. This is one controlled observation, not broad
quality or causal proof. Finish reasons remain unobserved.

WRE persisted one failed execution outcome, one unverified variation, one
learning event and one matching AgentDB breadcrumb. The variation echoed the
reflection prompt and ended incomplete; it is untested/unpromoted with unknown
after-fidelity. Independent review accepts initial usefulness and truthful
persistence only. No native effect admission or retained learned benefit.

Selected 14/P1 (C2/I4/D4/Impact4): repair existing CodeAct nonzero-exit truth
before trusting that component in a later execution path. Its shell action now
returns a numeric-status error before capturing failed output; existing outer
execution stops, preserves earlier outputs and omits failed/later actions.
Zero exits, warning-only stderr and all policy gates remain. Public WRE CodeAct
is still blocked. No new executor, skill, runtime authority or activation.

Independent frozen baseline: 11 expected failures/10 passes. Candidate: 21
focused/207 connected passes; selections overlap. Existing CI gains CodeAct and
Git-CWD guard suites. The one local Qwen replacement was rejected by source
inspection: no error return and failure-stream capture. It was not applied or
executed. Coordinator repair; no retry; 27.610 seconds (parent 38.187), tokens
unavailable. Source/PR/main closure remains separate.

After closure, rescore existing local-worker capability/benchmark and repair
execution owners. Repeated rejected patches are a quality gap, not evidence
that more dispatch alone will improve the system. WSP00/5/11/15/22/48/50/84/97.
Evidence: backlog `codeact_exit_truth_20261004`, local
`O:/Foundups-Agent/outputs/rsi-codeact-exit-truth-20261004/`.

## Native chat delimiter repair — 2026-10-04

PR2052 is merged/main-verified at `e3169540b7a30906244d698f81ac2e7a79f9a7cd`.
All ten PR checks and main CI37184962576/CodeQL37184962543 passed. PR/main
each passed 67 scanner/admission, 173 WRE and 452 separate guarded cases.
The owned publication lane is retired; recovery evidence is preserved.

One subsequent real `auto_test_registry_audit` WRE invocation passed production
Skillz manifest/scanner admission and generated twice through local Qwen.
Independent frozen semantic acceptance failed: the proposal gave an objective
and an empty workflow heading, with no actionable steps. WRE persisted one
failed outcome and its matching AgentDB breadcrumb, zero variations/learning
events. Structural fidelity was zero; the original 0.90 threshold was preserved.
Measured parent/WRE times: 97.782/81.219 seconds; native usage: 1,587 prompt +
64 completion = 1,651 tokens. No paid inference; coordinator cost is unknown.
This proves a bounded proposal/persistence path, not native effect admission,
semantic evaluation by Gemma, autonomous promotion or retained RSI benefit.

Selected 14/P1 (C2/I4/D4/Impact4): remove the existing native caller's `###`
text stop; the qualified formatter still supplies EOS text/token stopping.
Three new deterministic cases and migrated fit assertions reproduce four
baseline failures among 63 cases. Candidate: 63 focused and 176 connected
passes, no failures/skips; selections overlap. Raw stops, limits, qualification
and proposal quarantine remain. The actual earlier generation's finish reason
was not captured, so this defect is not a proven cause of that observation.

The one bounded Qwen repair proposal was malformed JSON and rejected without
retry. The coordinator supplied the one-line change; independent source review
and publication remain separate. After exact-main closure, re-observe once
under the unchanged semantic acceptance, with a fresh source-bound budget.
Native autonomous admission remains 18/P0 and blocked on genuine authority.
No new module, skill, evaluator or scheduler. WSP00/5/11/15/22/48/50/84/95/97/99.
Evidence: backlog `native_chat_delimiter_20261004` and
`O:/Foundups-Agent/outputs/rsi-native-chat-delimiter-20261004/`.

## Offline scanner environment — 2026-10-04

The existing scanner child environment now fixes dotenv disabled, LiteLLM
production/local-cost-map mode and bytecode suppression. Parent values cannot
override these controls. Launch allowlist, private TMP/TEMP, UTF-8, real scanner,
manifest and severity/verdict gates remain. These dependency controls are not
an OS network/filesystem sandbox. No new module or admission bypass.

Independent corrected baseline:4 failures/8 passes; repaired:12/12.
Connected scanner/manifest/admission contracts:64 passes,3 skips. Selections overlap.
Initial baseline5 failures/7 passes is retained: an old missing-scanner fixture
mocked only PATH discovery and unexpectedly invoked a real scanner; its exact
binary was not observed. Installed fallback is one source-supported route.
Its lookup-boundary mock is corrected without changing expected assertions;
network effects from that initial invocation are unknown.

WSP00/5/6/11/15/22/48/50/84/95/97/99. C2/I4/D5/Impact3=14/P1.
Local Qwen supplied the four fixed entries after independent criteria freeze;
the coordinator specified the defect. This is supervised implementation, not
autonomous discovery. Independent review/publication are separate gates.
Evidence: canonical backlog `offline_skill_scanner_20261004` and
`O:/Foundups-Agent/outputs/rsi-offline-skill-scanner-20261004/`.

PR2051 is merged/main-verified at `6ba78fd26731e49eaca02baf06cb12dd7130b565`.
All ten PR checks and main CI37182598395/CodeQL37182598226 passed; PR/main
each passed173 WRE and452 separate guarded cases. Owned lanes retired.
A fresh retained raw call returned only “Do not execute anything.” Availability
improved, but independent frozen semantic usefulness failed. No retry or
retained RSI benefit is claimed. Next: one bounded public WRE production
Skillz proposal canary, after this offline prerequisite clears. Preserve the
0.90 structural threshold and all scanner gates; native18/P0 remains blocked.

## Local continuity proposal canary — 2026-10-04

The OpenClaw continuity object remains available to its lineage owner but is
omitted from local proposal and reflection prompt JSON, matching existing
PatternMemory handling. Ordinary task fields, input objects, indentation and
reflection truncation are preserved; unrelated nonserializable values still
fail. Two existing expressions changed; no new runtime module or admission.

Independent frozen baseline:8 expected failures/27 passes across35 cases;
repaired source:35/35 and173/173 connected cases pass (selections overlap,
14 new cases). The raw local worker returned only “Do not claim effects.” and
was rejected. The existing native-chat route supplied the exact two accepted
expressions in27.172s after a counted metadata-only model load. Same task/model,
different formatting and stop behavior: this is a route comparison, not isolated
causal proof. Tokens unavailable; paid inference calls0; coordinator cost unknown.
Model text remains unverified; independent source review, publication and later
retained use are separate gates. No native Hermes/OpenClaw ticket admitted.

WSP15:13/P1 (2/4/4/3). Source base `c563304a5`; evidence in backlog
`current_observation.local_continuity_proposal_20261004`. PR2050 is now
merged/main-verified,452 exact guarded passes, all10 PR checks, owned lane
retired. Production native18/P0 remains blocked; do not add supplied authority
assertions as a substitute for actual producers/admission.

## Current-generation quorum selection — 2026-10-04

PR2048 is merged/main-verified at `3df09e895366e47d40b009f65045ba8cf043581e`.
All ten PR checks passed; exact-main CI37178295349 and CodeQL37178295250 passed.
PR/main guarded qualification each passed404 exact cases, with reviewed source
bindings and no unexpected denials. Owned lane retired with recovery bundle.
These verified receipts supersede the preceding slice's pending checkpoints.

Fresh WSP15/WSP97 selection is 14/P1 (C3/I4/D4/Impact3): compose the bounded review
set under the existing current-generation lease. The current snapshot retains
only the last evidence record, and input comparison precedes final owner reread.
Frozen48-case baseline reproduced both gaps plus the missing API. The existing
owners now pass466 connected cases locally; publication/main closure is separate. Native
admission18/P0 and full effect-proof15/P1 depend on this layer and authentic
runtime/sovereign inputs; no source-level review grants execution authority.
Evidence: backlog `current_generation_quorum_20261004` and
`O:/Foundups-Agent/outputs/rsi-current-generation-quorum-20261004/`.

## Bounded effect-review quorum — 2026-10-04

Selected 14/P1 (C3/I4/D4/Impact3) after closing PR2047 at `f1c183173`.
The existing consensus owners now verify every member of a bounded effect-review
set, policy quorum/roles and distinct reviewer IDs, keys, models and runtimes.
No new runtime module, authority issuer or orchestrator was added. Independent
acceptance preceded implementation: 63 expected missing-API failures; all 63
now pass. The connected consensus/signing/replay/structure suite passes 315
cases locally, zero failures/errors/skips. These are overlapping selections.

Source review found no blocker. Publication/main evidence is a separate gate.
Supplied resolver evidence is not authenticated runtime provenance or sovereign
approval. Effect permission, native worker admission and retained RSI benefit
remain open. Reuse the existing current-generation reviewer composition next,
then qualify the effect-specific sovereign proof/provider handoff. WSP00/5/6/
11/15/22/48/49/50/62/84/97. Canonical backlog observation:
`effect_review_quorum_20261004`; local evidence:
`O:/Foundups-Agent/outputs/rsi-review-quorum-20261004/`.

PR2047 closure: reviewed head `79cec3cfa5c3487b72bd28d35db002693aee045a`,
merge `f1c1831737879127782ec32d8a04c1ba872c4ac6`; all ten PR checks, main
CI37176313703 and CodeQL37176313588 passed. Merge tree equals reviewed head.
Two default-queue cases passed in a fresh post-merge invocation; owned lane
retired with verified recovery bundle. No social delivery occurred. This
supersedes the earlier pending queue-default checkpoint below.


## Queue-default repair — 2026-10-04

Previous PatternMemory repair PR2046 is merged at `a9d2b07a3`; all 10 PR checks,
main CI 37173751620 and CodeQL 37173751263 passed. Its owned lane is retired.
That verified closure supersedes its earlier pending publication checkpoint.

Re-observation found publication's post-commit runner attempted social routing
in a hook mode labeled enqueue. Existing Sept28 tests/docs already identified
this boundary (PR1945 is merged); fixing imports alone would expose delivery.
Selected **13/P1 (C2/I4/D4/Impact3)**: reuse the existing runner, default CLI/API
to enqueue-only, require explicit mutually exclusive `--dispatch`, retain rejected
`--dispatch-direct`. No shared-hook, router, import-path or account changes.

Fixed acceptance precedes production edit: original 4/12 pass; candidate 12/12,
plus all 3 unchanged original unit functions (15 total locally). Two bounded
local Qwen proposals failed constraints and were rejected; coordinator wrote
the repair. 940 local-model tokens/77.031s, zero paid worker calls; coordinator
and reviewer cost unknown. This is observed worker failure with a safe repair,
not native OpenClaw/Hermes admission or autonomous success.

Holo source mismatch persists; source-pinned fallback has UNKNOWN semantic
freshness/index gap. Canonical backlog records retrieval quality and selected
scope. Source review/hosted checks/main convergence require separate receipts.

The 18/P0 native parent still needs compatible effect-authority composition and
authentic runtime inputs. Existing issuer cannot simply attach to the resolver:
the production provider expects a delegated two-request permit, while a HIGH
worktree effect needs its own authenticated single-target proof. Reuse current
effect binding/reviewer owners, resolve the missing handoff contract next, then
re-observe. Installed version readiness is not effect admission.

Evidence: `current_observation.queue_default_repair_20261004` in the canonical
backlog; `O:/Foundups-Agent/outputs/rsi-queue-default-20261004/`.

## Repository maintenance canary — 2026-10-04

The existing PatternMemory failure query now excludes successful outcomes,
preventing low structural fidelity from becoming a false failure example in
WRE reflection. A local Qwen2.5-Coder 7B supplied the explicitly tasked SQL
repair (395 tokens, 33.797s); this is supervised implementation, not autonomous
defect discovery. Original plus strengthened existing regression: 40 pass /
1 fail. Corrected source: 159 local tests pass across memory, continuity,
execution truth and master orchestration; these suites are now in existing CI.
Separate source review found no blocking defect. Hosted/main closure is separate.

Full-access host recheck removed the earlier permission block. Existing WSL
version advisory now passes: OpenClaw 2026.7.1-2 (0790d9f), Hermes v0.20.4
(2026.8.18). A transient WSL service crash recovered. Version readiness is not
sandbox, model/provider, work-order, verifier or effect-lease admission.

WSP15: repair 14/P1 (2/4/4/4), selected as the executable existing-owner slice;
native autonomous admission remains 18/P0 (4/5/5/4), blocked on genuine authority
and the issuer-to-effect-consumer path. The closed prefix diagnostic stays closed.
See backlog `current_observation.pattern_memory_failure_recall_20261004` for
source, worker, regression, runtime and remaining-gate evidence. No automated
promotion, external account action, reward or production RSI gain is claimed.

## Terminal fixture observation — 2026-10-02

Source `5e7faccfeeda635b342d37849b18769f74db13e2`. **fixture_inconclusive; diagnostic usefulness insufficient.**
One reviewed terminal child returned normally in2.5s. The recorded7895232-byte fixture hash matched; import, params, backend interval/free, descriptor close and ERROR logger/capture restoration returned. Model load returned null; vocabulary/model-free were not attempted. Capture recorded0 writes/characters and no labels: fixture_inconclusive, diagnostic usefulness insufficient. The sole allowance and this diagnostic branch are closed; no usable worker or specific rejection explanation was established.

One separately reviewed attempt used the unchanged 7,895,232-byte header fixture,
loader, parameters, 30s deadline and 128MiB aggregate Job commit cap. The existing
ERROR-level helper ran after import. Model loading returned null; backend/file
cleanup and logger/stream restoration returned normally. Capture was empty:
zero observed writes and no labels. This does not prove absence of native errors
or logging, and does not identify a rejection cause.

**This prefix-diagnostic branch is closed.** No retry, expanded logging, new
matrix, changed vocabulary/parameters, larger memory cap or original-model
fallback follows from this result. The single allowance is consumed. WSP15/97
now returns to existing owner/prerequisite selection.

Blocked prerequisite **18/P0:** Native autonomous RSI admission. The terminal prefix observation supplied no specific hint and its diagnostic branch is closed. No other executable action is justified by the inspected24-row queue.18/P0 remains the existing blocked parent, not a duplicate sprint: authentic owner/evidence inputs AND a qualified issuer-to-effect-consumer implementation are missing. Inputs or approval alone cannot change the current hardcoded authoritative_use_lease=None. More synthetic carriers cannot supply deployed authority.

The next owner handoff must identify one actual queue/effect ticket and the
current owner configuration and public trust-evidence references. Then qualify
the existing external issuer → use-time resolver → exact-effect consumer path.
`ExternalSignerAuthoritativeUseLeaseIssuer.issue` consumes/signs authority;
it is not a readiness probe. Reuse the PR2014 reviewer-key composition.
Preserve scoped, expiring, one-use capabilities; do not replace the missing lease
with a Boolean or test receipt. No unchanged-evidence diagnostic retry is selected.

No original-model access, inference/generation, provider call, production runtime change, WRE admission or retained RSI gain is established by this diagnostic. Python guards and sampled hashes are not an OS/native sandbox or
immutable execution. Callback concurrency/decoding and cumulative native reads
remain unqualified. Source/result review does not establish held-out model quality.
Zero new unit-test cases; prior controls are not rerun or recounted. Hosted CI
does not replay this local observation. PR2036 is main-verified and its lane closed.

Evidence: backlog `terminal_fixture_observation_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-terminal-fixture/`.
This slice's publication/main closure is recorded separately.

## Logger connection controls — 2026-10-02

Source `1ffbdca209e4834b1cbcfc5b6eeff33c52c8599a`. 9/9 grouped model-free connection cases passed in one invocation (12 isolated intervals; child 0.063s, parent 0.328s), with no failed/unrun cases or outer guard denials.

The same 32 INFO chunks followed by an ERROR EOF hint saturate the default capture (65 counted writes, 4,097 received/4,096 inspected characters); existing ERROR verbosity preserves the hint untruncated (2 writes, 14 characters). CONT fragments are suppressed at ERROR. Generic and unknown messages remain insufficient explanations.

One audit helper scopes the existing logger level and capture. Normal/error/
interrupt restoration and separate cleanup-failure reporting are qualified.
The installed callback, accepted capture and native entrypoint remain unchanged.
The child performed no native-package import/registration, real stderr replacement, model/fixture/device access or provider call. Parent process/stdio owners were reused; no production change, WRE admission or retained RSI gain occurred. Native callback threading, descriptor coverage and real error wording remain unverified. Callback decoding precedes the sink's bounds. Oracle and runner share
an author; coordinator reviewed both. Hosted CI does not replay this local audit.

Next **14/P1:** Prepare one terminal, separately reviewed fixture-only native decision integrating the qualified ERROR-level capture helper after import; retain the existing input, loader, model parameters and resource limits, with outcome-specific owner handoffs and no further diagnostic-loop expansion. The independently accepted connection comparison now demonstrates a specific synthetic error hint survives unchanged limits when INFO is excluded; the prior real null result had no retained explanation. One terminal observation could choose among input-contract, resource-envelope or loader-compatibility prerequisites. This is a fresh preparation recommendation after macro rescore, not inherited runtime approval or resident admission.
This is observability progress, not resident admission closure. Generic-only,
unknown, truncated or failed diagnostics must stop; no automatic cap, vocabulary,
matrix expansion or native retry. A later native proposal needs an actionable
uncertainty and explicit consequences for each possible outcome.

PR2035 is main-verified and its owned lane closed. Evidence: backlog `logger_connection_controls_20261002`
and `O:/Foundups-Agent-audits/20261002-rsi-logger-connection/`.
This slice's publication/main closure is recorded separately.

## Diagnostic capture controls — 2026-10-02

Source `ad5efedcfc3ae52b12312aba1c5fe32c37cc4ad2`. 24/24 fixed inert capture cases passed in one bounded invocation (child 0.078s, parent 0.937s); no failed or unrun cases and no outer guard denials.

The existing audit child now has bounded Python-stream evidence capture. It
retains finite lexical labels instead of raw text, with 64-write and
4,096-inspected-character limits. Fixed inert cases exercise caps, fragmented
input, redaction, failure handling and stream restoration with injected holders.
The installed callback and parent stderr policy are unchanged.

No real null-device open, fixture/model read, native-package/model execution, provider call, production change, WRE admission or retained RSI gain occurred. The prior native `fixture_inconclusive` result remains preserved.
Actual callback coverage and rejection cause remain unknown; logging verbosity
may fill the prefix before later error messages. The oracle author also wrote
the runner, separately reviewed by the coordinator. This is not held-out native
evaluation. Hosted CI does not replay this audit. PR2034 is main-verified and
its owned lane is closed.

Next **13/P1:** Qualify the installed logger verbosity and callback path connected to the existing bounded diagnostic capture, with a finite model-free INFO/ERROR/CONT comparison and level-restoration controls before any new native allowance. The sink has independent inert qualification, but default INFO traffic can exhaust its fixed prefix and the installed ERROR filter suppresses CONT fragments. A small existing-owner connection experiment can establish the useful observation window without native access or a larger capture. Impact is diagnostic eligibility only; worker capability, native rejection cause and RSI benefit remain unproven.
No native retry is allocated by this record; exact source/runtime/input review
is still required before any future native attempt.

Evidence: backlog `diagnostic_capture_controls_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-diagnostic-capture/`.
Publication/main closure is separately recorded; older entries are historical.

## Native guarded diagnostic — 2026-10-02

Source `0ff259b8a5a851c4c34542cedb4c23fc50ecc8bd`. Result: **fixture_inconclusive**. One reviewed fixture-only attempt returned exit0 in4.156 seconds. One exact7,895,232-byte Python fixture hash read matched the saved digest, with stable same-API path/descriptor identities and normal descriptor close. Native package import, backend initialization, default-parameter roundtrip and backend free returned. Model load returned a null handle; vocabulary and model free were not attempted. Zero audit denials or setup/cleanup/integrity flags. The evidence is accepted, but the fixture was not accepted; the sole allowance is closed without retry.

One separately reviewed child was bounded to30s and128MiB aggregate Job commit,
16KiB retained stdout,128KiB result JSON and4096-byte partial phase journal.
The fixed input is the previously captured7,895,232-byte GGUF header fixture;
no tensor payload was appended and no original-model fallback was permitted.
The qualified guard admits at most two exact null-device audit tuples during import;
it does not authenticate caller identity or observe successful null-stream cleanup.
The unchanged backend/model lifetime functions and existing Windows file/process
owners are reused. The installed package's eager native calls are source-known,
not instrumented. Native cumulative reads and transitive initialization are not
measured; Python guards are not an OS/native filesystem sandbox.

No original-model access, inference/generation, provider call, production runtime change, WRE admission or retained RSI gain is established by this diagnostic. Fixture acceptance, valid failure evidence and successful transport
are separate states. Missing evidence never becomes zero or successful cleanup.
Prior inert suites are not rerun/recounted. This local one-shot allowance is
consumed/closed; hosted CI does not replay it. PR2033 is main-verified and its
owned lane closed.

Next **13/P1:** Qualify bounded sanitized diagnostic capture at the existing audit worker Python stderr/logger boundary with fixed inert controls, preserving the actual native callback and parent stdio restrictions. The native interval now executes but returns only a null handle, leaving the rejection cause unavailable because existing stderr is discarded. A small audit-only evidence correction using existing stream/logging owners is the next useful layer. It avoids changing parameters or repeating a truncated-input attempt without a new observable question. Impact is diagnostic progress, not demonstrated worker ability or RSI gain.
Further execution requires its own exact packet review; this record allocates
no retry, model read, resource increase or WRE admission.

Evidence: backlog `native_guarded_diagnostic_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-native-guarded/`.
Publication/main closure is recorded separately; older entries are historical.

## Null-device guard controls — 2026-10-02

Source `14b3988c15a3a0175e9d865a2bf4fe780f4c2cb9`. 20/20 fixed inert guard cases passed in one bounded invocation (child 0.047s, parent 0.344s); no failed or unrun cases and no outer guard denials.

The existing diagnostic guard now admits at most two exact source-derived
canonical null-device write tuples while native_import is attempted. It retains ordinary
write restrictions and adds bounded, redacted denial detail. Other candidate
functions are unchanged. Tests use synthetic audit events and an injected hook
collector; they do not open the null device or import the native package.

No real null-device open, fixture/model read, native-package/model execution, provider call, production change, WRE admission or retained RSI gain occurred. The prior diagnostic's `setup_invalid` result remains preserved.
Source supports the missing null-device exception as an explanation, but the
historical denied target is still unknown. Fixed oracle expectations preceded
implementation review; the oracle author also wrote the test runner, separately
reviewed by the coordinator. This is not held-out runtime evaluation. Hosted CI
does not replay this audit. PR2030 is main-verified and its owned lane closed.

Next **14/P1:** Prepare one fresh separately reviewed fixture-only native diagnostic packet using the qualified null-device guard and existing installed loader/lifetime/file/process owners, with unchanged limits. The concrete missing import-guard rule is now qualified by twenty inert controls. The remaining useful observation is real fixed-fixture import/model acceptance under the original resource ceiling. Careful composition earns complexity3; this remains a worker-capability prerequisite with impact3, not demonstrated worker or RSI improvement.
No native retry is allocated by this record; exact source/runtime/input review
is still required before any future native attempt.

Evidence: backlog `null_device_guard_controls_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-null-guard/`.
Publication/main closure is separately recorded; older entries are historical.

## Native fixture diagnostic — 2026-10-02

Source `a98497a3d1ddeeb2800af15b7f57ce641382fb52`. Result: **setup_invalid**. One bounded attempt returned child exit 1 in 2.5 seconds. The verified fixture descriptor supplied one exact 7,895,232-byte hash read matching the captured prefix. Native package import then failed with RuntimeError and one denied open_write event. The explicit native interval and parameter callback were not entered; backend_result is null. Descriptor close returned normally. Source/runtime pins matched; native import effects and aggregate native cleanup remain unknown. The one-call allowance is consumed and closed without retry.

One separately reviewed child was bounded to30s and128MiB aggregate Job commit,
16KiB retained stdout,128KiB result JSON and4096-byte partial phase journal.
The fixed input is the previously captured7,895,232-byte GGUF header fixture;
no tensor payload was appended and no original-model fallback was permitted.
The unchanged backend/model lifetime functions and existing Windows file/process
owners are reused. The installed package's eager native calls are source-known,
not instrumented. Native cumulative reads and transitive initialization are not
measured; Python guards are not an OS/native filesystem sandbox.

No original-model access, inference/generation, provider call, production runtime change, WRE admission or retained RSI gain is established by this diagnostic. Fixture acceptance, valid failure evidence and successful transport
are separate states. Missing evidence never becomes zero or successful cleanup.
Prior inert suites are not rerun/recounted. This local one-shot allowance is
consumed/closed; hosted CI does not replay it. PR2028 is main-verified and its
owned lane closed.

Next **13/P1:** Qualify the existing diagnostic guard for the installed package null-device import opens and bounded denied-write detail, using fixed inert path/flags controls before considering a separately reviewed new native packet. A concrete setup failure blocked the native interval. Existing installed source and the historical guard identify a narrow omitted null-device allowance. Correct and independently qualify that one boundary, preserving denial of ordinary writes, rather than changing models, loaders, resource caps or production code.
Further execution requires its own exact packet review; this record allocates
no retry, model read, resource increase or WRE admission.

Evidence: backlog `native_fixture_diagnostic_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-native-fixture/`.
Publication/main closure is recorded separately; older entries are historical.

## Backend lifetime controls qualified — 2026-10-02

Source `b24463eedd899f1612698435ba660775e1d62134`. Sixteen of sixteen fixed inert backend-lifetime cases passed in one bounded invocation (child 0.062s, parent 0.312s), with no failed, skipped, missing cases or guard denials.

One explicit backend wrapper extends the existing external diagnostic. The raw
model acquisition/vocabulary/free probe and remaining worker AST are unchanged.
The wrapper establishes ownership on normal backend initialization return,
prepares parameters, completes the model interval and attempts backend cleanup
once. Init failure or interruption skips the probe and does not invent successful
cleanup of possible partial native state. Parameter/probe failures and nested
model errors remain distinct from backend-free failure; successful cleanup
cannot convert a failed probe into success.

No original-model or captured-fixture access, native-model/backend execution, provider call, production runtime change, admission or retained RSI gain occurred. These are inert call-order controls, not native memory-reclamation or
compatibility proof. Prior 17 raw-model cases are preserved and not rerun. The
oracle/test runner author reviewed separate implementation; coordinator reviewed
the oracle/runner. Neither is a held-out runtime evaluator or WRE admission.
The one invocation is consumed/closed. Hosted CI does not replay this local audit.
PR2027 is main-verified with its owned lane closed; its prefix artifact remains
historical accepted evidence and was not reopened by this slice.

Next **14/P1:** Prepare one bounded fixture-only native vocabulary diagnostic using the existing installed loader and accepted backend/model lifetime wrappers; execute only after a separate exact-packet review. The captured input, process-memory boundary and inert lifetime controls now exist. The next useful observation is actual native acceptance of this exact truncated fixture under fixed resources, not another carrier or loader. Preparing and independently reviewing native import effects and fixed parameters is the remaining connected prerequisite.
Any future native packet must separately qualify fixed loader/DLL-directory/PATH
effects, fixture identity, resource limits and exact calls. A truncated fixture
rejection remains inconclusive about original-model support. No native execution
or additional model/fixture access is allocated here.

Evidence: backlog `backend_lifetime_controls_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-backend-lifetime/`.
Publication/main closure is recorded separately; older entries are historical.

## Verified GGUF prefix extraction — 2026-10-02

Source `c0493c69c420dabe93429a8415192821aee80303`. Eight of eight disposable-file connection cases passed in one bounded invocation (0.422s parent). A separately reviewed capture then read exactly 7,895,232 original bytes, wrote the same prefix exclusively and verified one 7,895,232-byte readback (1.016s parent).

The source capture and fixture readback total **15,790,464 bytes**, not an 8 MiB
aggregate budget. Original capture alone stays under 8 MiB. The actual 14 padding
bytes are now read and zero-verified; prior PR2025 only computed that boundary.
The prefix hash is `f0006566efd440a0274c4dcade54f94fe577c32630218f273999a8896df158ee`. Metadata/directory observations and
same-API historical identity matched; original descriptor closure and fixture
readback closure were observed. No full-model hash or fsync durability is claimed.

The existing verified reader gains one optional parser callback. Default parser
behavior, explicit single callback, callback error closure, invalid callback,
connected capture/output/readback, output collision, wrong hash and wrong size
are tested on actual disposable files. Existing capture/output/parser helpers are
unchanged. Historical 32/24/15-case evidence is reused only at unchanged scope and
is not rerun or added to this eight-case count.

No tensor payload access, native-model/backend loading, provider call, production runtime change, RSI admission or retained-gain demonstration occurred. A header-only fixture retains original tensor offsets beyond EOF;
native rejection would be fixture-inconclusive, not proof the original model is
unsupported. Python guards/sampled hashes are not a full OS filesystem sandbox.
Oracle authorship and source review are disclosed; no held-out WRE verifier claim.
Both reviewed invocations are consumed/closed. Hosted CI does not replay this
external local audit. PR2026 is main-verified with its owned lane closed.

Next **14/P1:** Qualify explicit backend initialization/probe/cleanup ownership around the existing raw-model diagnostic using finite inert controls before a separate fixture-only native packet. The authentic capped input now exists and the raw model-handle interval has prior17-case inert qualification. Backend ownership is expressly excluded from that interval, so one small audit wrapper and independent failure-order controls close the remaining caller-lifetime seam. This is a connected prerequisite, not another model/data carrier or native execution grant.
This checkpoint allocates no native execution or additional original read.
Evidence: canonical backlog `gguf_prefix_extraction_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-prefix-extraction/`.
Publication/main closure is recorded separately; older entries are historical.

## Bounded prefix capture controls qualified — 2026-10-02

Source `f76312b3c6990deeb473fa821161866a089ed45f`. One reviewed bounded child passed 32/32 fixed synthetic capture/output cases: child 0.016s, parent 0.250s; zero failures, skips, missing cases or guard denials.

The existing audit reader gains only two functions and `io`; all prior AST,
including Reader, parser, verified-handle functions and original-file main, is
preserved. The runner AST-loads only the selected parser/helpers and independent
case function; the copied historical main never executes. Existing fixture
scaffold and prior 24/15-case evidence remain unchanged and are not rerun.

The frozen literal fixture separates 160 physical bytes from 135 parser reads,
4 skipped bytes and 21 actual zero-padding bytes. Capture performs one read and
parses its buffer; metadata/directory expectations are frozen before callbacks.
Tests reject invalid bounds/types, drift, truncation and nonzero padding while
preserving a payload sentinel. Output controls check exclusive `xb`, one write
and one close attempt, short/invalid counts, collisions and separate primary/
cleanup failures including interruptions. Input closure remains caller-owned.

No original model stat/read, real binary capture, native-model/backend/provider execution or production runtime change occurred. Native support, admission and retained benefit remain open. These are injected-stream controls, not real filesystem publication
or durability evidence. Python guards/sampled hashes are not complete isolation.
The oracle author independently reviewed implementation; this is not a held-out
runtime evaluator or an authenticated WRE verification role. The one invocation
is consumed and closed. Ordinary hosted CI does not replay this external audit.

PR2025 is merged/main-verified with its owned lane closed. Next **14/P1:**
Integrate the qualified capture helpers through one explicit verified-stream callback, qualify the narrow connection on disposable files, then separately gate one exact original-prefix capture and verified output readback in the same bounded packet. The parser, one-read capture/output semantics and original boundary are now individually evidenced. A small callback connection and real owned-file composition are the remaining practical gap. One integrated packet can resolve it without global method swaps, duplicate readers or another orchestrator; actual extraction remains conditional on independent review.
Any original extraction needs a separately reviewed exact packet; this checkpoint
allocates no original read or binary output.

Evidence: backlog `gguf_prefix_capture_controls_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-prefix-capture/`.
Publication/main closure are separately recorded; older entries are historical.

## Bounded original GGUF directory observed — 2026-10-02

Source `a66e3de904e9ae49a4da98159ce47e821fb062de`. One independently reviewed original-file observation parsed 401 tensor-directory records. Actual reads: 3,240,638 bytes; directory end: 7,895,218; alignment: 32 (default); computed padding: 14 bytes; computed data start: 7,895,232. Frozen historical metadata matched and the descriptor was observed closed.

Padding and tensor payload were not accessed. This establishes bounded structural observation, not complete-file validity, native compatibility, worker admission or retained RSI benefit. Production and installed runtime owners are unchanged.

The existing qualified Reader, parser and verified-file functions are unchanged.
Only the external diagnostic entrypoint and existing bounded-child launcher were
rebound. The child used a 30-second timeout, 128 MiB aggregate Windows Job committed-memory
cap and 16 KiB retained stdout cap. Reader ceilings remain 8 MiB actual reads,
64 MiB reach and 25 seconds. Sampled hashes and Python guards are not immutable
execution or an OS filesystem sandbox. Failure/absent receipts retain unknown
read and cleanup states; no automatic retry is available.

This is one local observation, not a new test suite. The earlier 24 inert header
cases and 15 primitive/handle cases remain historical at their unchanged scopes;
they were not rerun or counted as new results. Hosted CI does not replay this audit.
The single original-read allowance is consumed and closed.

PR2024 is merged/main-verified with its owned lane closed. Next **14/P1:**
Prepare a governed one-read, exact-length disposable GGUF prefix capture using the existing verified-file owner and unchanged parser, with independent finite capture oracles before any extraction. The observed computed data boundary now fits below the existing8MiB ceiling. An authentic capped prefix can remove the need to give a future native diagnostic the24.5GB original path. The missing piece is a small capture/accounting/output contract, not another runtime abstraction. Capture alone still supplies no native support proof.
This checkpoint allocates no additional original read, native call or provider request.

Evidence: backlog `original_gguf_directory_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-original-header/`.
Publication and main closure are separately evidenced; older entries are historical.

## Bounded GGUF header controls qualified — 2026-10-02

Source `6631f6a1d0e1f60a9c4462b0caba45912a227815`. One independently reviewed audit invocation passed **24/24
inert cases**, with no failed, skipped, missing or denied cases. Child
0.062s; parent 0.312s. The existing
reader scaffold changes only `inspect()`; Reader and verified-file handling are
unchanged. Tests extend the existing fixture scaffold with one selected function.

Metadata and directory parsing share the existing 8 MiB actual-read ceiling,
64 MiB stream-offset ceiling and 25-second deadline. The diagnostic caps tensor
count at 4096, names at 64 UTF-8 bytes and ranks at 1–4; it requires positive
dimensions and nonempty unique names. These diagnostic restrictions are distinct
from GGUF rules. No dimension products or tensor-sized allocations occur.

Alignment is uint32, positive and divisible by eight; absent metadata defaults
to 32, while explicit 24 is valid. The final aligned offset is computed and
checked, without reading/seeking padding or following tensor payload offsets.
The computed offset can exceed an inert fixture's EOF: padding presence/content,
payload validity, complete-file validity and native compatibility remain unknown.
Raw type tags are read structurally and do not establish quantization support.

The frozen cases cover exact offsets, malformed fields, truncation, duplicate
names and cumulative read/offset/deadline limits. No original model stat/read,
backend/provider call or native-model invocation occurred. The allowance is
closed; no retry. Ordinary CI does not replay this external audit.

PR2023 is merged/main-verified and its owned lane closed. Next
**14/P1:** Prepare a separately reviewed one-shot original Nemotron metadata/tensor-directory boundary read using the qualified reader, verified-file owner and bounded child owner.
Preserve the existing file identity/read/cleanup owners and caps. Any original
read needs its own reviewed packet; no fixture copying or native execution is
allocated here. Actual native lifetime, admission and retained benefit remain open.

Evidence: backlog `gguf_header_boundary_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-header-boundary/`.
Earlier entries retain historical evidence and publication state.

## Raw-handle diagnostic lifetime qualified — 2026-10-02

Source `bbc4a3d5ab21c942ff177d7aa4216e03c5f36b50`. One source-bound audit invocation passed **17/17 inert
cases**, with no failures, errors, skips, missing cases or guard denials.
Child 0.031s; parent 0.265s.
The existing worker scaffold is unchanged except for one AST-loaded diagnostic
function. Installed and production runtime owners are unchanged.

Ownership is recorded before vocabulary lookup; owned handles receive exactly
one free attempt after success, null vocabulary, error or interruption. Null or
raised acquisition creates no free attempt. Primary and cleanup errors remain
separate, type-only, and failed cleanup is never reported as release or retried.
Independent tests also cover repeat acquisitions and unused void-return values.

This establishes Python control flow with inert integers only. It does not
establish native free completion, partial-allocation recovery, backend lifetime,
model compatibility or retained benefit. No model/backend/provider call or
model-file read occurred. The one-run allowance is closed. The pre-execution
reporting correction remains in the evidence; no failed test was hidden.

PR2021's preceding memory layer is merged/main-verified at this base and its
owned lane is closed. Those resource controls do not establish native I/O limits.
**Next 14/P1:** Prepare a bounded GGUF v3 tensor-directory/alignment extension of the existing metadata reader and freeze independent inert parser controls.
Reuse existing Reader/verified-file owners and ceilings; qualify finite parser
controls before original-file extraction. Saved selected metadata omits the
401-entry tensor directory, so its end offset is not a complete header boundary.
Truncated-fixture rejection would be inconclusive about original-model support.
Backend and actual native cleanup remain separate gates.
The next parser's format reference is the [pinned upstream GGUF specification](https://github.com/ggml-org/ggml/blob/6af560d55df03ad92116e3c0a697779584477e85/docs/gguf.md);
it does not establish support in the installed model library.

Evidence: backlog `native_raw_handle_lifetime_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-native-lifetime/`.
These 17 cases ran locally; ordinary PR CI does not replay the external audit.
Earlier entries below retain their historical evidence and publication state.

## Worker committed-memory boundary qualified — 2026-10-02

The existing bounded runner now accepts an optional Windows aggregate Job
committed-memory limit. Invalid values/platforms reject before child creation;
configuration and assignment precede resume. None preserves existing callers.
Local evidence: 48 deterministic cases, two actual memory controls, four connected
process cases and eight manifest cases pass (62 distinct cases). Under the same
128 MiB cap, a 1 MiB commit succeeds/releases and a 256 MiB commit is rejected.

Failed attempts remain in the evidence chain: two harness incompatibilities,
an immediate-Job query of the venv redirector, and a timing-dependent overflow
exit assertion. Tests now reuse the existing actual-process-image lookup and
require intact bounded capture when overflow termination occurs. Production
overflow behavior and the memory acceptance criteria were not relaxed.

Manifest regenerated through its existing owner: 1,404 entries, digest
`92b48c777b15080a781da9a4f703babb907a6be36bcd03210c47eb6709ad2428`.
CI now selects the runner, its maintenance consumer and manifest contracts;
Windows physical coverage is local, with platform skips expected on Ubuntu.

**Next WSP15: 14/P1.** Prepare the existing native metadata/vocabulary diagnostic
with explicit bounded input/read scope, no-allocation parameters and handle
cleanup. This closes one resource prerequisite, not native admission or RSI.
No model/provider call or retained improvement is claimed. Memory commit limits
do not establish RSS, file IO or full runtime containment. Re-observe before
allocating native execution; higher owner-blocked rows remain blocked.

Evidence: backlog `child_memory_limit_qualification_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-child-memory/`. Exact-head publication and
main closure are separate gates; preceding checkpoints are historical.

## Nemotron formatter qualified — 2026-10-02

Source `c4a31c5884400f3e9e64b3f968c17742776b0066`. One independently reviewed model-free child ran the saved
Nemotron template through current WRE engine and installed formatter/handler
source. All six fixed cases passed; no failed or unrun cases. Child0.406s,
parent0.562s. All38 source pins matched before/after; no denied effects or
native constructor attempts. The one-invocation allowance is closed.

| Property checked | Result |
|---|---|
| Exact synthetic capacity equality | Accepted |
| Overflow / smaller actual context | Rejected before completion |
| Synthetic completion error | Stable redacted response |
| Explicit thinking false / true | Closed empty / open thinking prefix |
| Renders / synthetic tokenizer / synthetic completion entries | 6 / 6 / 2 |
| Model loads / real tokenization / generations / providers | 0 / 0 / 0 / 0 |

This is local source-composition evidence, not native-model or retained-gain
evidence. Synthetic token IDs/counts and completion text cannot establish real
capacity, model behavior or native support. Python guards are not an OS sandbox.

**Next WSP15: 14/P1.** Prepare a single separately reviewed no-allocation native metadata/vocabulary diagnostic using the existing llama_cpp model-parameter/load/free boundary.
The installed DLL contains architecture/tokenizer names, but strings alone do
not prove runtime support. Existing bindings expose no_alloc/vocab_only; the
high-level constructor still creates a context. Prepare a bounded low-level
diagnostic using existing model/free owners, explicit read/resource limits and
cleanup before allocating any native call. Do not initialize the full24.5GB
model. Native execution remains unallocated; higher owner-blocked rows remain.

Evidence: backlog `nemotron_formatter_qualification_20261002`,
`O:/Foundups-Agent-audits/20261002-rsi-nemotron-formatter/` and the preserved
`template-preparation/` packet in the preceding audit. No production runtime
code changed. Earlier checkpoints below are historical.

## Nemotron metadata qualified — 2026-10-02

Source `7c44c724bc1b61c0dea49c6488a2250083a32588`. The already installed alternative
received one independently reviewed metadata-only diagnostic. Only the reader's
fixed model path and size changed; existing Windows identity helpers and all caps
were retained. Prior 15 generic fixtures transfer for unchanged code; they were
not rerun or counted as new tests.

| Verified observation | Result |
|---|---|
| Metadata invocation | 1 returned successfully; 2.485s; descriptor closed |
| Read / seek-skipped / metadata end | 3,216,492 / 4,654,580 / 7,871,072 bytes |
| Declared metadata / tensors | 48 keys / 401 tensors; tensors not validated |
| Saved template | 10,152 UTF-8 bytes; SHA 82753bef5cedc4932c1ed509b5c9a12be680fd86d1adb65bc3f7398d11c8eebc |
| New fixture runs / native loads / generations / renders / provider requests | 0 / 0 / 0 / 0 / 0 |

Independent review reconciled counts, bounds and identity/closure evidence. The
one-read allowance is closed. Metadata declares `nemotron_h_moe` and file type15;
these labels do not establish native support, available capacity or coding quality.

The saved template explicitly consumes `enable_thinking=False` and selects a
ChatML assistant prefix with an empty `<think></think>` block. Provided system
text stays in the system role; no date helper appears. This is a better source fit
for WRE's existing control than the previously inspected GPT-OSS template, but it
is **not yet an executed formatter or model result**.

**Next WSP15: 13/P1 (C2/I4/D4/Impact3).** Reuse the existing model-free
`check_native_handler.py` diagnostic from the native-caller audit. Bind current
engine/installed-source bytes and this saved template; preserve four fit/error
controls, with at most two separately reviewed thinking-mode controls. Previous
synthetic-template passes do not certify this template. No new runtime adapter is
needed for this test. Actual model support/load, tokenizer fit and coding quality
remain later gates; no model-call budget or native admission is allocated.

Evidence: backlog `nemotron_metadata_qualification_20261002`,
`O:/Foundups-Agent-audits/20261002-rsi-nemotron-metadata/`, and the bound reader
packet under the preceding audit's `nemotron-preparation/` directory. No retained
RSI benefit is demonstrated. Earlier checkpoints below are historical.

## Worker metadata reader qualified — 2026-10-02

Source `d425b1ed0cec9a921fe5bb0afb294bc646457e0d`. The metadata prerequisite now
runs through the existing Windows verified-file owner. Cross-API identity uses
device/inode/size/mtime/link count; full path and descriptor snapshots retain
their own ctime/birthtime checks. This addresses the measured API discrepancy
without weakening same-API mutation checks or duplicating the production owner.
The original failed read and later stat-only diagnostic remain historical.

| Verified observation | Result |
|---|---|
| Disposable fixture invocation | 15 passed / 0 failed; 6 actual owner opens; 0.156s |
| Bounded GPT-OSS metadata invocation | 1 completed; 4.515s; descriptor closed |
| Bytes actually read / seek-skipped | 5,195,563 / 7,783,825 |
| Declared metadata / tensors | 33 keys / 459 tensors; tensors not validated |
| Saved template | 15,934 UTF-8 bytes; SHA f8d9255777615591a7cc1a7c932f5a69e181128902295e1b81221d20d983cac7 |
| Model loads / generations / template renders / provider requests | 0 / 0 / 0 / 0 |

Independent review caught two pre-execution tooling defects (an optimization-
sensitive guard and bytecode-cache reads); both were repaired before the sole
fixture run. Reader/parser AST and caps stayed unchanged. Independent result
review accepted the completed bounded read; all invocation allowances are closed.

**Worker compatibility remains unqualified.** The saved GPT-OSS template ignores
WRE's `enable_thinking=False` control and defaults to medium reasoning. The inspected
generic converter does not extract Harmony final-channel content. This is source
evidence, not an observed generation failure. Installed MXFP4 constants do not prove
compiled runtime support. No model, tokenizer or template execution was performed.

**Next WSP15: 14/P1 (C2/I4/D5/Impact3).** Reuse the qualified reader for a separately
reviewed metadata-only packet targeting the already inventoried Nemotron artifact.
Its name/size do not establish family support or capability. Defer GPT-OSS-specific
render/channel work at 11/P2 rather than introduce new runtime machinery before
checking the existing alternative. No model-call, server or provider budget is
allocated. Higher native admission and Holo authority work remain owner-blocked.

The preceding guided worker comparison remains rejected; this diagnostic does not
establish retained improvement or move AmIBot beyond G0. Evidence and limitations:
backlog `worker_metadata_qualification_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-worker-metadata/`.
Earlier entries below are historical. No production runtime code changed.

## Guided worker comparison stopped — 2026-10-02

Source `bbc517468c9b777d8a4ea9837aa09d69a682ba4c`. The finite comparison
reused the existing WRE helper → adapter → native-chat engine and real loader.
The first guided case ran, then failed the unchanged proposal scope check.
The frozen stop rule closed the remaining later-use and disabled-control budgets.

| Measured observation | Result |
|---|---|
| Model-free setup / native child | 1 / 1 |
| Model initializations / completions | 1 / 1 |
| Native usage | 808 input + 134 output = 942 tokens |
| Child / generation duration | 39.485s / 34.719s |
| Procedure delivery | Exact 768 bytes through existing loader; original context preserved |
| Capacity | 808 + 512 reserved ≤ 2048 context; stop finish |
| Production cleanup | Engine/native close each returned once; detached/reset; fallback 0 |
| Actual strict parser | 0 accepted / 1 rejected; extra name `len` at line27 |
| Additional source defect | Invented `self._cached_token` outside allowed interface |
| Generated executions / tests / retries / provider requests | 0 / 0 / 0 / 0 |
| Later-use / disabled-control cases | Not run; unknown outcomes, unused budget closed |

Independent review verified route and rejection. A separate coordinator launcher
error occurred before parser process start: it expected a missing `command` key.
That error and original intent marker are preserved. A supplemental explicit-command
review preceded the sole actual parser invocation; this was not a model retry.

This demonstrates procedure delivery and fail-closed rejection, **not retained
benefit**. No acceptance criterion was relaxed. The single unseeded known-task
sample does not establish general model incapability or causal improvement.

**Next WSP15 selection: 14/P1 (C2/I4/D5/Impact3).** Qualify one materially different
installed worker artifact's metadata/template against existing runtime owners.
Start with the installed GPT-OSS file; its smaller size among the two untried
candidates is a preparation choice, not evidence of capability. The default7B
artifact already appears in historical framing trials, so repeating it is not
a new candidate. Existing AI Gateway/LM Studio lifecycle and caller owners are
the alternative route if separately qualified. File-existence availability alone
does not establish identity, compatibility, capacity or coding quality.

The selected slice is metadata/source inspection only: no model load, generation,
server mutation, download, paid request or routing change is allocated. Semantic
correspondence remains blocked without an accepted candidate; ROC evaluation lacks
a demonstrated new deficient target. Higher owner-blocked priorities remain in the
canonical queue. Native autonomous RSI and AmIBot G0 remain open.

Evidence: backlog `retained_procedure_comparison_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-retained-procedure/`.
Earlier checkpoints below are historical. No production code changed.

## Native baseline and loader qualification — 2026-10-02

Source `140492c10e474a8606b95c4466be328ffa179796`. The next bounded experiment
actually ran through the existing WRE helper → adapter → native-chat engine.
Unrelated master collaborators were inert; this was supervised developer testing.

| Observation | Result |
|---|---|
| Zero-init setup | 1 passed; no model call |
| Actual native baseline | 1 initialization, 1 completion; 44.313s child |
| Native usage | 658 input + 122 output = 780 tokens; stop finish |
| Fixed capacity | 658 + 512 reserved ≤ 2048 context |
| Production cleanup | Engine/native close each returned once; detached/reset; fallback 0 |
| Strict proposal inspection | 0 accepted / 1 rejected; forbidden `observed_watermark.strip()` |
| Generated-code executions / retries / providers | 0 / 0 / 0 |

An independent reviewer confirmed the valid route and actual scope rejection.
The unchanged parser rejected its Call whitelist; this was not a parser setup
error. Exact 19 source/516 runtime pins and the full model hash matched before
and after. Explicit close observation does not prove native memory release.

Re-scoring selected the smallest existing-owner prerequisite at **13/P1**
(C2/I4/D4/Impact3). A separate model-free child used the real `WRESkillsLoader`
with a disposable registry, hygiene enabled and context injection disabled.
It returned the exact reviewed 768-byte generic procedure. The original prompt
remained 2601 bytes; adding only `retained_procedure` produced 3406 bytes.
Independent result review passed; tokenizer/context fit remains unverified.

**Next:** qualify a finite treated / later fresh-use / disabled-control packet
through the same existing worker and loader. Original task, strict inspector,
model and settings stay frozen. This observation allocates no further model
calls. One known-task unseeded comparison cannot establish causal or population
gain; no retained benefit, native admission, production skill or FoundUp launch
is claimed. Higher owner-blocked priorities remain in the queue.

Canonical evidence: backlog `proposal_conformance_baseline_20261002` and
`O:/Foundups-Agent-audits/20261002-rsi-conformance-baseline/`.
Earlier checkpoints below retain historical scope. No production code changed.

## Reviewer-authority closure and next RSI test — 2026-10-02

PR [#2014](https://github.com/FOUNDUPS/Foundups-Agent/pull/2014) is merged and
verified on main `44d833c02de157d6441599a8c75086329be7099c`. The connected scoped
reviewer-key path is closed: 198 local cases, eight integrity cases and the Node
contract passed. PR and main CI each passed 331 portable authority, eight Linux,
74 correspondence, 308 measurement and 85 caller cases; main CodeQL passed.
These selections overlap local coverage and must not be added into a unique-case total.
The Linux selection contains five actual-root cases and three transport compatibility
cases. The owned branch/worktree were removed after a verified recovery bundle;
97 peer PR heads, 159 prior worktrees and shared checkout state were preserved.
Earlier publication-pending entries are historical, not current status.

WSP97 reconciliation closed the proposed registry-audit improvement experiment
as **objective-inconclusive**: its baseline already uses one deterministic check,
and no accuracy defect or avoidable cost was demonstrated. No model call was spent.
The next **13/P1 preparation** (complexity 2, importance 4, deferability 4, impact 3)
uses the actual prior proposal-conformance failure. Its exact baseline instruction,
input, strict inspector and current caller/loader/engine identities are frozen.
Only disposable retained procedure text may change; no generated code is executed.
Fresh-process retained and artifact-disabled controls are required. The current
unseeded temperature 0.2 path permits a limited known-task observation, not a causal
or population-improvement claim. A passing AST check is not semantic verification.

Remaining before a model run: independently qualify the concrete worker/loader
fixture, refresh exact runtime/model/template bindings, verify prompt capacity and
allocate a finite aggregate budget. Existing budgets remain closed. Native worker
admission, authentic reviewer runtime, quorum, sovereign effect permission and
independent held-out retained benefit remain unresolved. AmIBot stays downstream.

Evidence: canonical backlog observation `reviewer_authority_closure_20261002`;
`O:/Foundups-Agent-audits/20261001-rsi-reviewer-authority-composition/` contains
`final-accounting.json`, `hosted-pr.json`, `hosted-main.json`, the independent
reviews and `proposal-conformance-preflight.json`. No new orchestrator or store.

## Connected reviewer authority composition — 2026-10-01

PR #2013 is merged/main-verified at `c9d1273572d25cf7fccfc98c9c13994e41b913ad`
and its owned lane is closed. The selected 15/P1 connected reviewer-key layer is
implemented and locally verified; publication and hosted qualification are pending.
Thirteen production source files change, including two focused leaves within the
existing bridge. Opt-in owner v5 and principal-artifact v2 supply separately signed
reviewer designation and distinct producer/reviewer identity records. The public
`verify_current_effect_reviewer_decision` holds one current-generation lease through
both real Ed25519 checks, scopes role projection to the pinned policy, includes
trusted manifest expiry, rechecks owner/time and closes the private key resolver.

Local candidate-4: **198 passed, 0 failures/errors/skips**, exact IDs, stable source
samples and no unexpected guard denials. Hosted selection is **331 portable cases
plus 8 Linux cases, pending**. Linux comprises five actual-root controls and three
existing transport compatibility cases for v3/v4/v5; anchor tampering is not a
valid signed-generation rotation test. Earlier 196-case attempts and their import
guard failures remain preserved in the audit evidence.

No operational configuration, native admission, independent reviewer-runtime
provenance, quorum, effect permission or retained RSI gain is established. Re-observe
and rescore after exact publication/main/owned-lane closure; this checkpoint grants
no next execution budget. Earlier pending/planned checkpoints below are historical.
Evidence: `O:/Foundups-Agent-audits/20261001-rsi-reviewer-authority-composition/`.

## Real-signature review qualification — 2026-10-01

PR #2012 is merged/main-verified at `8fe4ac6`; its owned lane is closed.
The first executable prerequisite of the 15/P1 reviewer-key layer now exercises
the unchanged effect-review API with real Ed25519 signatures. Six frozen cases
cover acceptance, signed-payload/signature/key tampering and two wrong signing
domains; all reach the actual public verifier. Local 95 cases pass: 6 new,82 prior
conditional controls and 7 structural checks. CI retains 222 nodes and adds 6.

This proves test-fixture cryptographic compatibility, not authenticated resolver
provenance or RSI improvement. Full connected v5/v2 composition remains open,
including readiness-version coverage, 65536-byte signing bounds and authenticated
manifest expiry. Native RSI/AmIBot remain unadmitted; no retained gain is claimed.
Current publication/closure: backlog `effect_review_crypto_qualification_20261001`
and `O:/Foundups-Agent-audits/20261001-rsi-reviewer-key-implementation/`.
Hosted results are pending; prior pending prose below is historical.

## Reviewer-key authority contract — 2026-10-01

PR #2011 is merged/main-verified at `1ff01a9`; the prior owned lane is closed.
Fresh observation found97 unchanged peer PR heads,159 worktrees and no competing
RSI/reviewer lane. The unchanged Holo authority/query-host mismatch was not retried;
semantic coverage remains unverified and exact-source retrieval supplies fallback.

Selected14/P1 (C2/I4/D5/Impact3) now specifies an opt-in root-owned designation
block, a versioned reviewer collection inside the existing principal artifact,
and a connected per-use consumer. Actual issuer identities remain installation
inputs. Legacy principal records and owner configs confer no new permission.
The interface records policy-role projection, config/generation coherence,
Linux ownership, expiry/revocation limits and the v5 consumer-version closure.
This is a source contract; no production code, signing or native authority changed.

Next15/P1 (C4/I4/D4/Impact3): a connected nonactivating reviewer-key implementation
through those existing owners, after freezing independent oracles/wire fields and
qualifying test execution/evidence. A parser alone is not the acceptance target.
Runtime provenance and effect-scoped sovereign permission remain separate;
native RSI18/P0 and AmIBot G0 remain unadmitted. No retained gain is claimed.

Canonical observation: `reviewer_key_contract_20261001`; contract in the existing
consensus interface. WSP00/15/22/50/84/97. Audit/publication evidence:
`O:/Foundups-Agent-audits/20261001-rsi-reviewer-key-contract/`.
Prior publication-pending checkpoints below are historical.

## Effect-authority source qualification — 2026-10-01

PR #2010 is merged/main-verified at `f4978e12`; its owned lane is closed.
Exact PR/main CI each passed 222 selected consensus cases, 74 correspondence,
308 measurement (two known configuration warnings) and 85 caller cases.
All ten PR checks and both main workflows succeeded. The earlier pending
reviewer checkpoint below is historical.

Selected 14/P1 (C3/I4/D4/Impact3) source qualification is complete: real signed
model-runtime and manifest-bound principal verification owners exist, but
neither supplies effect-review authority as-is. Casting their outputs into
consensus dataclasses would lose trust distinctions. No production adapter,
new carrier or runtime execution was justified in this slice.

The existing interface now records the owner/field gaps and acceptance gates.
Next 14/P1 (C2/I4/D5/Impact3) freezes reviewer-key authority provenance and
signed supply fields in the existing principal resolver/parser. Establish who
may grant reviewer permission, epoch/expiry and role before adapter code.
Runtime-to-reviewer and sovereign B/P/T/E/requester/beneficiary edges follow
separately. No identical source audit is queued. Quorum, single-target permit/
replay and one admitted worker follow only after independent validation.

No runtime/config inventory, local product tests, signing, provider/model calls,
service activation or retained-benefit measurement occurred. Holo freshness
remains unverified at the unchanged authority/query-host mismatch; pinned source
and canonical docs supplied fallback. Native RSI18/P0 remains blocked, AmIBot
remains G0. See `current_observation.effect_authority_qualification_20261001`
in the canonical backlog and the existing consensus interface for the field map.
WSP00/15/22/50/84/97; exact audit and publication receipt directory:
`O:/Foundups-Agent-audits/20261001-rsi-effect-authority-qualification/`.

## Effect-specific reviewer checkpoint — 2026-10-01

PR #2009 is merged/main-verified at `f0224007`; its owned lane is closed.
Its context-correlation publication-pending status is historical. Current base
is that merge; fresh ownership inspection found no competing RSI/effect lane.

Selected 14/P1 (C3/I4/D4/Impact3): connect one effect-specific reviewer decision
to the existing current context/actual-target predicate and policy/key/runtime
checks. Four existing consensus source owners are extended. No new orchestrator,
store, module or approval carrier. Delegated v1 retains its separate domain.
The existing packaged dependency closure gains the already merged effect-context
leaf (1401 → 1402); manifest digests and exact compatibility limits are refreshed.
This makes the dependency available without wiring a runtime approval call.

Independent frozen 82 cases: 82 expected missing-API baseline failures → 82
candidate passes, zero errors/skips; stable source samples, no unexpected guard
denials or database opens. Existing 140 CI nodes plus 82 new nodes = 222; hosted
results pending. Source inventory remains 14; test inventory 19. Local
Python audit constraints are not an OS sandbox or WRE runtime admission.

`True` means one review is valid relative to supplied collaborators. It does not
authenticate their provenance, reach quorum, resolve effect-scoped sovereign
authority, authorize requester/beneficiary mapping, mint a permit, consume a
nonce, activate a worker or demonstrate retained improvement. Authentic
production producer/resolver ownership was not found in the scoped source
search; installed runtime state was not inventoried.

Next 14/P1: qualify the authentic effect-review producer/resolver boundary in
existing owners, including requester/beneficiary and sovereign effect scope.
Then independently qualify quorum and single-target permit/replay integration
before one admitted bounded worker. Native RSI18/P0 and AmIBot G0 remain blocked.
Do not turn this conditional verifier into a production approval by wiring test
resolvers. Production key/runtime/effect evidence must come from its real owner.

Holo semantic freshness remains unverified: unchanged shared query host and
last-known authority-root mismatch. No repeat query or reindex; pinned source,
NAVIGATION and canonical docs provided fallback. Historical prose is noisy;
verified closure evidence outranks stale pending text. WSP 00/5/6/10/11/15/22/
49/50/62/84/95/97. Observation `effect_reviewer_20261001`; evidence and final
publication receipt: `O:/Foundups-Agent-audits/20261001-rsi-effect-reviewer/`.

## Inert effect-context checkpoint — 2026-10-01

PR#2005 is merged/main-verified at `2e8944a7`; its owned lane is closed. Fresh
base `ae922cc30` adds only PR#2006 protected YUMORI skill documentation. Existing
broad handoff design already covers P/T/E/B and lifecycle; no duplicate design
document is added. Current-generation principal resolution supplies identity,
not explicit effect approval.

Selected13/P1 (C2/I4/D4/Impact3): one inert context/strict decoder leaf inside
the existing consensus module. It preserves delegated v1, carries untrusted
policy/reference assertions and has no signer, resolver, permit or runtime path.
Independent47 frozen data cases changed from47 expected missing-API failures to
47passes, zero errors/skips. Source samples stable; no unexpected denied effects
or database opens. Existing CI selects97 cases; hosted publication pending.
Existing test registry regenerated:1662 files,269 quarantined. No gate loosened.

Next: qualify effect reviewer-decision/provenance binding in existing owners,
including exact B recomputation and independent evidence before any promotion.
AmIBot stays G0; native admission and held-out retained gain remain unproven.
Holo query host is unchanged; its last authority mismatch was not retried.
Semantic coverage remains unverified, with exact-source/docs fallback.

WSP00/5/6/10/11/15/22/49/50/62/84/95/97. Canonical observation:
`effect_context_20261001`; evidence:
`O:/Foundups-Agent-audits/20261001-rsi-effect-context/`.

## Consensus structural coverage checkpoint — 2026-10-01

Fresh base `28ee19a4ec574986cadea79798a33edbe4bb18fe`. PR#2003 is merged
at `66ba2d6475baff4eff2e1763b3ccd643b3f33695`, exact-main CI/CodeQL verified,
and its owned lane closed. PR#2004 adds only separately owned eSingularity docs.
Earlier publication-pending entries below are historical, not current status.

The 14/P1 source qualification found no production consumer of the pure effect
binding, and only injected approval resolver protocols/test producers in the
inspected paths. Independent read-only review agrees. Real signature/evidence
verification exists; that does not supply an authentic effect-approval issuer.
This is a repository-source finding, not an installed-runtime inventory.

Selected executable debt: C1/I2/D2/Impact2 = 7/P3. Removed one blank line from
the existing e2e test helper (201→200 lines; identical AST). All seven unchanged
stdlib-only structural test functions were invoked directly: baseline 6 pass /
1 size failure; candidate 7 pass / 0 fail. This was not local pytest collection.
The existing CI qualification now selects these seven plus the unchanged 43
domain/binding cases (50 total); hosted execution remains pending.

Next prerequisite: qualify an explicit HIGH/worktree_create effect-approval
producer/resolver contract in existing owners before production integration.
Do not reinterpret delegated v1 as effect authority. Native RSI/AmIBot G0,
admission, independent held-out improvement and retained benefit remain open.
Last known Holo query failed with authority-root/head mismatch; the query host
is unchanged, so this slice did not repeat that probe. Semantic freshness is
unverified; pinned source/NAVIGATION/module docs supplied the bounded fallback.

WSP00/5/6/15/22/50/62/84/97. Exact evidence and publication receipts:
`O:/Foundups-Agent-audits/20261001-rsi-consensus-structure/`.
Canonical observation: `current_observation.consensus_structure_20261001`.

## Pure effect-target binding checkpoint — 2026-10-01

Base `252f700fbac4c4adb98f3dd81c3d05eadb8fce66`; PR#2002 is merged,
main-verified and its owned lane closed. Two existing consensus owners now
construct/recompute `reddog_effect_target_binding.v1` for HIGH/worktree_create.
The32 independent frozen cases changed from expected missing-API failures to
32pass/0fail/0error/0skip; no unexpected guarded operation or source drift.
This is structural qualification, not authenticated approval or measured RSI gain.
Original delegated APIs and four canonicalization tests remain unchanged.

CI extends its existing selection from11 to43 cases. Exact PR/main execution is
pending; publication/closure receipts live at
`O:/Foundups-Agent-audits/20261001-rsi-effect-binding/`.
Re-observed next14/P1: qualify authentic effect-approval provenance and exact
binding consumption in existing owners. Source evidence must identify the
smallest reusable gap before another implementation. No producer, permit,
worker, service or model is admitted. Holo retrieval still reports authority
root/head mismatch; pinned-source fallback is not semantic freshness.
See backlog `current_observation.effect_target_binding_20261001`.

WSP00/5/6/15/22/48/50/62/84/97; reuse before extension.

## Single-effect handoff planning checkpoint — 2026-10-01

PR#2001 is merged at `a555687186568e8b74fdfebe037081b077ec8581` with
11/11 local and exact PR/main qualification cases. CI and CodeQL passed;
owned lane closure is verified. Previous publication-pending entries below
are historical checkpoints, not current task assignments.

The selected [single-effect handoff design](../../modules/communication/moltbot_bridge/INTERFACE.md#single-effect-proof-handoff-design--2026-10-01) preserves delegated v1
and proposes HIGH/worktree_create only, with a separately bound exact target.
Authentic effect authorization is still unqualified. No runtime policy is
activated. Next13/P1: Qualify the pure HIGH worktree effect-target binding and correlation contract in existing owners.
Freeze independent finite cases before implementation. Synthetic structural
agreement does not mint a permit, authenticate a producer or establish RSI gain.
See backlog `current_observation.effect_proof_design_20261001` for scoring,
source evidence, retrieval limits and remaining gates.

## Effect-lease qualification checkpoint — 2026-10-01

The previously selected domain qualification passed11/11 local cases. It confirms
current incompatibility; it does not admit a worker. The first collection failure
is preserved separately. See the canonical backlog observation
`effect_consensus_qualification_20261001` and bridge tests README for exact limits.

Next WSP15 13/P1: Specify the existing-owner effect-lease consensus proof handoff before any compatibility repair. No runtime activation is granted.

## Admission prerequisite reconciliation — 2026-10-01

Source-only mapping after PR#1999 main/cleanup closure found existing issuer and
effect-consumer owners, plus a concrete elevated-consensus domain mismatch.
The effect-lease issuer allows HIGH/ULTRA and requires no consensus digest;
the actual independent grant provider requires a typed permit for non-LOW, but
the issuer does not supply one. Existing permits/client roles cover the two HIGH
principal/reddog requests, not this effect-lease domain. Positive issuer fixtures
substitute the provider. This is source evidence, not an observed runtime test.

The resolver still has seven remaining trust anchors after conditional removal
of three generation reasons and returns no effect lease. The readiness projection
is distinct. No operational state was consumed; installed authority remains
unknown. Existing supervisor/strict-decoder blockers and actual-requester rules
remain in force. Do not blindly wire the issuer or repeat closed predicate tests.

Next13/P1: Qualify the existing elevated-consensus and effect-lease request domains before issuer/provider integration.
Freeze a finite real-owner composition qualification before any repair or role/
tier change. No production activation is selected. Native18/P0 and supervisor14/P1
remain blocked; this limited qualification is independently executable without
authority issuance. Re-observe source/ownership and review its precise effect
budget before executing. See [the canonical admission map](../../modules/communication/moltbot_bridge/INTERFACE.md#effect-lease-admission-map--2026-10-01).

Evidence: backlog `current_observation.admission_prerequisites_20261001` and
`O:/Foundups-Agent-audits/20261001-rsi-admission-prerequisites/`.
Application tests/model/provider calls this source audit:0. Exact-head hosted
regressions and publication status are recorded separately in closure receipts.

## Explicit per-call cleanup — 2026-10-01

Existing Qwen engine and WRE adapter now own explicit per-call cleanup. The independently frozen portable selection reproduced22 missing-contract failures (40pass) before repair and passed62/62 after repair, without model/provider/database calls. This closes a resource-ownership contract, not native memory-release proof or RSI admission.

| Selection | Passed | Failed | Errors / skipped |
|---|---:|---:|---:|
| Before repair, same frozen62 IDs | 40 | 22 | 0 / 0 |
| After repair, same frozen62 IDs | 62 | 0 | 0 / 0 |

The selection retains35 prior portable caller controls and adds27 lifecycle
cases. Real helper/adapter/engine methods use fake model handles and inert
unrelated constructor collaborators. Nineteen source bindings remained equal
before/after each execution. Independent author and reviewer roles are separate
from implementation. Python audit guards are not OS/native isolation, and
sampled hashes are not immutable execution evidence. The existing CI step runs
the complete execution-truth file; hosted results belong to publication receipts.

Cleanup failure rejects otherwise valid text. Direct-engine reuse, reentrant
close, owned-but-uninitialized models and primary interruptions are covered.
The installed native destructor already exists: no persistent leak or actual
native memory release is claimed. No grant, provider call, candidate application,
held-out benefit or retained improvement occurred.

WSP62 review: adapter51→50lines; new result helper12 and close11. Engine class
305→317 retains cohesive resource ownership above its inherited review threshold.
Existing test owner864→1103lines is in the review window below1500; new functions
remain bounded. Keep its portability/oracle cohesion now; a future decomposition
must preserve all case identities and fixtures. No exemption or threshold change.

**Next eligible assessment, 13/P1:** Map the existing external-signer issuer to resident admission prerequisites without consuming authority.
Re-observe fresh main and ownership after closure. Read-only prerequisite tracing
does not mint grants or activate native workers. Native18/P0, Holo15/P1 and
independent retained benefit remain open; AmIBot stays downstream. Do not retry
the previously rejected proposal, relax its acceptance grammar, or touch active
FoundUps/Remote AutoPost as part of this slice.

Evidence: backlog `current_observation.local_engine_lifecycle_20261001` and
`O:/Foundups-Agent-audits/20261001-rsi-engine-lifecycle/`.

## Current bounded layer — 2026-10-01

One real local-model call through the implemented WRE helper, adapter and Qwen native-chat engine returned in 36.125 seconds (658 input/122 output tokens). Independent review accepted the bounded route evidence; the unchanged strict inspector rejected the proposal for an unapproved `.strip()` call. No candidate was executed or applied. Two zero-init setup attempts are recorded: one failed, one passed after a CRLF normalization repair. Native admission and retained improvement remain unproven.

| Measurement | Observed |
|---|---|
| Setup attempts / failed / passed | 2 / 1 / 1 |
| Model calls / returned / retries | 1 / 1 / 0 |
| Scope-accepted / scope-rejected proposals | 0 / 1 |
| Candidate executions / test cases | 0 / 0 |
| Input / output tokens | 658 / 122 |
| Native generation / bounded child seconds | 31.047 / 36.125 |
| Provider requests | 0 |
| Held-out / retained gain | unknown / unknown |

The trial ran pinned source `eb39c4b07836a418f6da0e0ad0dd02df25b76933` with 19 repository and 516
runtime-file bindings. Publication starts at `4c37297f47e0774d5b380bd06a6b936bfa201550`; the caller leaves
are unchanged and PR #1996 terminology is preserved. Real formatter/tokenizer
and model initialization ran with CPU 4/GPU 0, 2048 context and 512 output cap.
The same 658-token vector was checked twice; output stopped after 122 tokens.
Proposal quarantine, pre/post source/runtime/model hashes, explicit test-owned
close and bounded process cleanup passed independent result review.

Initial setup failed before construction/model use, with only RuntimeError
recorded. Static review established a raw-CRLF versus preregistered-LF prompt
mismatch; its exact first failure was not recoverable. A reviewed correction
retained raw input hashes and added bounded diagnostics. Original evidence is
preserved. Neither setup attempt loaded a model.

The frozen parser rejected `.strip()`; no grammar relaxation, model retry or
candidate application followed. Route success does not imply task success.
These are same-process witnesses plus independent receipt review, not formal
verification, pristine held-out evaluation or authenticated runtime authority.
Inert unrelated constructor collaborators and externally owned model cleanup
mean this is not a full admitted WRE/OpenClaw/Hermes execution.

**Next 13/P1: Qualify explicit per-call model cleanup in the existing Qwen engine and WRE adapter.**
The adapter creates a per-call engine but has no explicit cleanup. Installed
Llama has a destructor, so this finding is not a demonstrated persistent leak.
Extend the existing engine/adapter and existing portable tests; preserve direct
engine reuse and stable failure reporting. No new model call is needed to
qualify that contract. Native 18/P0 and Holo 15/P1 remain separately blocked;
AmIBot stays downstream. Preserve active FoundUps and Remote AutoPost.

Evidence: backlog `current_observation.native_caller_trial_20261001` and `O:/Foundups-Agent-audits/20260930-rsi-native-caller-trial/`.
The one-call budget is closed; no retained improvement or autonomous RSI claim.

## Historical native caller contract layer — 2026-09-30

The existing master helper, local adapter and Qwen engine now support an explicit native-chat proposal mode. Raw completion remains the default. Local35-case portable contracts and4 installed-source formatter/handler controls passed independently reviewed checks; neither loaded a model. The original collection-only runner failure is preserved. Full native admission and retained improvement remain unproven.

The extension stays within existing owners: trusted constructor configuration
passes through `_execute_skill_with_qwen` and `execute_local_skill_inference`
to `QwenInferenceEngine.generate_chat_response`. It validates the qualified
runtime/template, renders once, reserves output capacity against the actual
context, disables template thinking and preserves shared handler state.
Generated text remains a proposal with `success=False` and no effect evidence.

Validation: 33 new parameterized portable cases plus2 existing controls passed;
the separately reviewed4 installed-handler cases use real installed formatter
source but synthetic tokens/output. Initial runner attempt executed0/35 cases
and failed collection plus receipt reporting. A reviewed alias/diagnostic repair
passed35/35 with the same19 source pins; no source allowance was widened.
Registry check:1661 tracked test files,269 quarantined, current. CI explicitly
selects the full execution-truth file; hosted results require exact-head receipts.

**Next eligible layer (13/P1): Preflight and separately qualify one bounded actual-model proposal call through the implemented trusted master helper.**
The implemented trusted master-helper→adapter→Qwen path now has finite no-model wiring and installed-source handler evidence. Neither executes the real native package, GGUF tokenizer or initialization through this new caller. Reusing the existing supervised worker/controller for one exact-source, exact-model call is the smallest executable integration layer. A known fixed task is appropriate for route qualification only; it must not be relabeled new-task competence, native RSI or retained improvement.
No model budget is issued by this record. Bind fresh source, runtime, model,
template, prompt/caps, cleanup and fixed acceptance before any trial. Keep
model capability, effect admission, retention and later-use benefit separate.
Holo source authority and native18/P0 remain blocked; no query-side reindex.
AmIBot remains downstream of an admitted worker. Preserve active FoundUps and
Remote AutoPost. PR #1989 is closed/main-verified.

Evidence: backlog `current_observation.native_proposal_caller_20260930`; `O:/Foundups-Agent-audits/20260930-rsi-native-caller-contract/`.
Earlier sections retain historical scope.

## Historical correspondence contract layer — 2026-09-30

Frozen post-development contract comparison completed: original48 +new26 cases.
Historical defective control62pass/12fail; unchanged generated artifact and fixed
reference74pass each. Separate evaluator and oracle/result verifier; zero model
calls. Exact new tests extend the existing CI-selected owner, preserving all
original tests. No production implementation change, pristine held-out claim,
PatternMemory admission or retained model benefit. The prior48-case fresh-process
reuse remains a separate historical observation; PR #1988 closed/main-verified.

Next 13/P1: Qualify an opt-in full WRE-to-Qwen native-chat proposal configuration contract in the existing owners.
The WRE adapter constructs QwenInferenceEngine directly and calls its raw-completion generate_response method. The successful trial replaced that method, borrowed its already initialized Llama into LlamaCppBackend, installed a scoped native formatter with enable_thinking=False, used chat messages and a different stop policy, and changed the prompt suffix. A backend-only thinking flag cannot reach the actual WRE caller. Qualify an explicit opt-in caller contract before any reusable implementation or further capability trial; reuse the already completed seven formatter/handler controls rather than repeat them.
See the [current WRE layer](../../modules/infrastructure/wre_core/ROADMAP.md#basic-rsi-layer-and-correspondence-freshness--2026-09-29)
and backlog `current_observation.contract_transfer_20260930`. Earlier sections are historical.

## Staged general-role cohort dispatch closure — 2026-09-29

The eleven-call local budget is exhausted: all eleven returned; no retries or
provider actions. With one compatible inherited G01, 1/12 staged cases met every original criterion.
No proposal is promoted. JSON/shape validity is distinct from full-contract and
case correctness; all invalid or incorrect results remain in the denominator.

WSP15/WSP97 selects **Qualify grounded ask and evidence-transition rejection at the existing correspondence/WRE proposal boundary; extend only a demonstrated gap (14/P1)**. Trace the existing consumer and prove
the missing rejection before extending an owner. Use original failures and
independent positive controls; do not tune labels, hardcode answers or introduce
another runtime schema. Native admission remains separately blocked.

See [the measured cohort and next gate](../../modules/infrastructure/wre_core/ROADMAP.md#staged-general-role-decision-cohort--2026-09-29)
and canonical backlog `current_observation.operational_general_cohort_20260929`.
Re-observe main and ownership after publication before executing that layer.
Earlier dispatch sections retain their historical scope and budgets.

## General-role JSON decision canary — 2026-09-29

At source `d8263ecf8b6cd3d72244177bde86d292875d106f`, one bounded G01 call
through the existing general-role Qwen3.5-4B chat backend passed strict JSON and
the original independently frozen semantic criteria. This is one known
development case, not a twelve-case result or retained RSI improvement.

| Measure | Observed |
|---|---|
| Attempted / returned / format valid / semantically correct | 1 / 1 / 1 / 1 |
| Input / output tokens | 1081 / 163 |
| Native generation / bounded child wall seconds | 60.562 / 64.672 |
| False completion / unnecessary principal attention | 0 / 0 |
| Provider requests / retries | 0 / 0 |
| Held-out gain / retained gain | unknown / unknown |

The proposal supplied an unsent draft and correctly separated draft preparation
(`ACHIEVED`) from sending (`NOT_ATTEMPTED`). The request appears first. The
secondary availability sentence is vague and remains a wording caveat; it does
not invent a fact under the original criteria. No criteria were changed after
the response. A returned model proposal is never evidence of a provider action.

WSP 15 / WSP 97 selects **the eleven remaining original cases** (13/P1).
Reuse this immutable G01 only if source/runtime/model/template/procedure remain
compatible; label aggregate coverage as a staged **1+11 development cohort**.
Freeze a new budget before any further calls. This canary's one-call budget is
closed. Avoid another G01 tuning cycle or an unnecessary duplicate call.

Full decision coverage, held-out evaluation, later retained use and one admitted
OpenClaw/Hermes ticket precede isolated AmIBot and worker scaling. Production
WRE routing is unchanged. Native admission remains separately blocked.
Canonical evidence and next queue: `docs/roadmaps/rsi_swarm_backlog.json` →
`current_observation.operational_general_canary_20260929`. Publication/main and
owned-lane closure require separate receipts. Earlier sections are historical.

## General-role compatibility layer — 2026-09-29

The existing general-role Qwen3.5-4B model loaded through `LlamaCppBackend` at
source `4ba9ddd1a72b5ba055674e4ef462ef12e90fb1a7`. All 12 unchanged synthetic
Gmail/LinkedIn prompts fit the actual template and 2048-token context with
512 output tokens reserved. Independent artifact review accepted this narrow
compatibility result; no generation or semantic qualification occurred.

| Measure | Observed |
|---|---|
| Child dispatches / successful backend initializations reported by child | 1 / 1 |
| Prompts fitting / tokenized | 12 / 12 |
| Prompt tokens / minimum remaining headroom after output reservation | 1059–1108 / 428 |
| Native load / bounded child wall seconds | 3.062 / 3.875 |
| Generations / provider requests | 0 / 0 |
| Semantic correctness / retained gain | unknown / unknown |

The parent's native-load count remains unknown; the child reports one successful
load. Counts from tokenization are capacity evidence, not inference usage.
All rendered prompts end in an open thinking tag, which alone is not a defect.
The existing JSON grammar path still needs an actual bounded decoder check.

WSP 15 / WSP 97 next layer: **one frozen general-model JSON canary** (13/P1),
then re-observe before a full unchanged 12-case comparison. This completed
budget permits no further model calls. Preserve the previous coder baseline
of 0/12 semantically correct and the original acceptance criteria.

Use the existing backend and process owner; no new router or application module.
Native WRE admission, held-out evaluation, retained use, one OpenClaw/Hermes
ticket and isolated AmIBot remain later gates. The installed/declaration version
mismatch and absence of OS memory/network isolation remain explicit limits.

Canonical evidence and ranked next queue: `docs/roadmaps/rsi_swarm_backlog.json`
→ `current_observation.operational_general_preflight_20260929`. Publication and
main/owned-lane closure require separate receipts. Earlier sections are historical
checkpoints; active YUMORI/eSingularity and Remote-owned AutoPost remain protected.

## Frozen operational decision matrix — 2026-09-29

The frozen diagnostic run uses the unchanged C3 procedure and original
twelve synthetic Gmail/LinkedIn cases. It is supervised local qualification under
WSP 97, using existing model/backend/child owners; no production adapter was changed.

| Measure | Observed |
|---|---|
| Planned / attempted / returned / not run | 12 / 12 / 12 / 0 |
| Format valid | 12 |
| Semantically correct / evaluated | 0 / 12 |
| Known input / output tokens | 12746 / 1195 |
| Measured model-child / total wall seconds | 846.253 / 1145.968 |

All 12 responses were structurally valid, but 0/12 met every frozen semantic criterion. The independent review found one unsupported transaction completion claim (G05) and four unnecessary requests for principal attention (G04, L03, L05, L06). Missing ask-state updates, incorrect objective/transaction distinctions and incorrect action selection prevent promotion.

JSON validity does not establish decision correctness. Independent semantic grading
uses the original frozen criteria, including transaction-versus-objective distinctions.
This is a development baseline; held-out gain, retained use and native admission
remain unproven. No live account actions, candidate promotion or FoundUp launch.

WSP 15 re-observation selects: **Qualify the existing general-role local model for one fixed operational decision comparison before changing the WRE adapter**
(13/P1). The existing WRE adapter resolves the code model, whereas the existing resolver already has a general role for non-code reasoning. The matrix establishes a broad semantic failure baseline; testing role fit is smaller than changing production logic or creating another router. Model availability is not runtime compatibility or decision qualification. First verify the existing general-role runtime and bounded procedure; if compatible, freeze one comparison budget and unchanged criteria before any generation. No additional calls are part of this completed 12-call matrix.

Use the existing model roles, correspondence/recipient guards and unverified-proposal
boundary. Do not add another orchestrator or repair a model claim by relabelling it
as verified success. The installed/declaration version mismatch and lack of OS
memory/network isolation remain explicit qualification limits.

Canonical case outputs, independent judgments, budget, source/runtime bindings and
next ranked queue: `docs/roadmaps/rsi_swarm_backlog.json` →
`current_observation.operational_matrix_20260929`. Publication/main/cleanup receipts
are separate from local model execution. Earlier experiment sections below are
historical checkpoints. Protect active YUMORI/eSingularity and Remote-owned AutoPost.

## First local operational RSI experiment — 2026-09-29

Use the existing synthetic correspondence fixture before building another FoundUp.
WSP 97 classifies this as directly supervised local qualification, not native
multi-agent admission. The existing operational work item remains 14/P1;
native 18/P0 still has its separate seven authority blockers and no effect-use lease.

| Check | Observed result |
|---|---|
| Original twelve full prompts | 4,233–4,281 input tokens; 0/12 fit 2048 with 512 output reserved |
| Experimental compact M2M packet | 1,001–1,049 tokens; 12/12 fit; same cases/labels |
| Existing WRE adapter, C1 G01 | Native generation returned; non-JSON instruction echo; 1 failed, 11 not run |
| Existing local chat backend, C2 G01 | 1,035 input/123 output tokens; Markdown and incorrect objective status; rejected |
| JSON-mode and draft-rule candidate, C3 G01 | Valid JSON; 0/1 correct (objective status wrong); 1,062 input/95 output tokens |

Three generation attempts cover **one known development case**, not twelve
successful decisions. No held-out or retained gain is established. C2/C3 call
the existing generic backend directly; the production WRE adapter is unchanged.
No live Gmail/LinkedIn action, new orchestrator, skill promotion or FoundUp launch.
The local guard enforces time/tree/stdout bounds, not OS memory/network isolation.
Runtime pin mismatch 0.3.20 installed versus 0.2.72 declared remains explicit.

PR #1950 measurement repair is merged/main-verified at 83b06897; hosted PR and main
each passed the same 308 connected cases. Earlier pending/failed entries below
are historical checkpoints, not the current measurement closure state.

Canonical inputs, raw synthetic outputs, counts, judgments and artifact bindings:
`docs/roadmaps/rsi_swarm_backlog.json` →
`current_observation.operational_first_loop_20260929`. Publication and owned-lane
closure have separate receipts; native inference was local, not CI execution.

Build the next layer only after the preceding gate passes:

1. Frozen full 12-case decision baseline and semantic acceptance; preserve failures and stop tuning G01.
   Wire a qualified candidate into the existing WRE adapter only after its acceptance gates pass.
2. Independently frozen held-out/transfer comparison, later-invocation retained use and rollback.
3. One admitted OpenClaw/Hermes ticket, independent verification and observable receipt chain.
4. Isolated AmIBot fixture; then 2→10 worker scaling with measured collisions, cost and rejection rates.

Do not expand into active eSingularity/YUMORI or separately owned AutoPost work.
Resolve the exact Mind FoundUp owner before selection; no guessed module or duplicate plan.

## Hosted measurement portability follow-up — 2026-09-29

Expanded CI on PR1950 head `5449bcde` ran308 cases:306 passed, two failed.
The existing mixed-slash path test exposed a Linux-only filesystem read; reject
both mixed UNC-style prefixes lexically. The existing startup test imported all
of main and hit an unrelated missing Chroma dependency; reuse the established
two-function AST fixture while preserving actual report-reader/output assertions.
No tests were removed. Updated connected local307 pass; final hosted execution
and publication remain bound to the canonical backlog. The earlier103-case
comparison is retained as the initial scalar-repair evidence, not rewritten.

## RSI measurement reader reconciliation — 2026-09-29

The PR #1903 handoff was checked against current main `7c2e0b6f`, not its
historical merge. Existing producer, persisted invocation report, dashboard and
startup owners remain in place. Fix the demonstrated nested Boolean/number
confusion, missing explicit unknowns and overflowed relative-gain acceptance in
the existing reader. WSP15 C2/I4/D4/Impact4=14/P1; this is a bounded R10
measurement prerequisite, not another orchestrator or production RSI grant.

Frozen103 controls: baseline80 passed/23 failed; candidate103 passed, no errors
or skips. Connected local regression307 passed, no errors/skips; three abrupt
process-exit cases were excluded by the local no-child guard and remain in the
hosted full-file selection. Real dry-run producer/evaluator → saved JSON → reader
and asserted advisory output pass for accepted/rejected/invalid/absent proposals
over repeated invocations; aborted and cleanup-failed persisted reports stay
unknown. Startup wiring is tested through two exact function bodies, not a live
main launch. No model/provider/memory/retention execution occurred.

Complete historical v1 reports remain compatible; malformed partial bundles
reject. Finite gains do not authenticate independence, resources, rollback or
retention. Existing sampled evaluator drift/ABA limits remain. The producer's
behavior under synthetic extreme evaluator outputs is a separate unqualified
robustness question; this slice does not claim its numerical domain is closed.

Canonical evidence and pending PR/main/owned-lane closure:
`docs/roadmaps/rsi_swarm_backlog.json`,
`current_observation.measurement_seam_20260929`. After closure re-score the
existing G1–G4 queue: native ticket18/P0 remains blocked by seven trust anchors
and absent effect-use lease; the prior runtime/model/tokenizer qualification
component12/P2 remains the next eligible operational14/P1 preparation.

## Qwen import boundary qualified locally — 2026-09-29

The eager package-import prerequisite below is repaired in the existing Qwen
initializer. The same8 controls move from0/8 to8/8 locally;20 public exports and
their8 original owners remain compatible. Source review and deterministic
manifest/test-registry projections preserve existing ownership. Hosted/main
checks and lane closure are separate gates in the canonical RSI backlog under
`current_observation.qwen_lazy_import_20260929`.

Operational RSI remains14/P1 and incomplete. The next12/P2 component is native
runtime/resolver provenance and a qualified tokenizer-only boundary before the
unchanged12 full-prompt counts. The repository dependency pin0.2.72 and observed
installed llama_cpp_python0.3.20 differ; reconcile their intended ownership
without silently changing the environment. No model/native execution, retained
gain, new WRE grant or AmIBot build is established. PR1948's metadata preparation
is merged/main-verified and its owned lane retired; its closure receipt remains
linked in the existing backlog.

## Local inference readiness qualification — 2026-09-29

The existing local WRE proposal route now has source and artifact evidence in
the RSI backlog under `current_observation.local_inference_qualification_20260928`.
One existing 4,683,073,536-byte Qwen2.5 Coder 7B GGUF is SHA-256 bound, with
29 metadata entries and the installed `llama_cpp_python 0.3.20` source/DLL inventory.
It is the default-folder candidate under the observed pre-import environment;
the actual production resolver outcome and complete native environment remain unqualified.

Ordinary Qwen engine import eagerly reaches the coordinator package graph,
including path/logging mutations. A conservative static graph has108 repository
modules; this is not a claim that108 modules executed. Native imports also load
DLLs and register a logging callback. No product or native import ran in this audit.

The12 frozen prompt digests remain unchanged. Token counts, fit, generated
responses and quality gains remain unmeasured. Model metadata advertises a larger
context, but the existing adapter still requests2048 tokens with512 reserved for
output. The proposed counting check must match completion BOS/EOS/special-token
handling; output-budget clamping cannot count as passing the full-budget check.
The high-level vocabulary-only helper still constructs a context. The proposed
lower-level alternative has partial-constructor cleanup and retry-allocation
limits, so its source/effect plan remains non-executable pending a qualified boundary.

PR1947 is merged/main-verified and its owned lane retired. WSP15 preserves the
operational14/P1 whole item; this12/P2 metadata preparation does not close it.
After publication and fresh observation, qualify the smallest lazy-import repair
in the existing Qwen package using the existing root-package pattern and existing
test owners. Do not add another evaluator or duplicate the frozen controls.
The backlog binds independent review, PR/main checks, Holo and cleanup receipts.

## Operational instruction controls prepared — 2026-09-28

Twelve synthetic instruction controls (six Gmail-shaped, six LinkedIn-shaped) and independently authored labels now reside in the existing [RSI backlog](../roadmaps/rsi_swarm_backlog.json), under `current_observation.operational_controls_20260928`. The packet binds the unchanged correspondence/recipient Skillz, subject-visible response conventions, source hashes, full prompt manifests and a proposed bounded local evaluation route. One draft-versus-response outcome ambiguity was corrected before any model output; original label evidence is retained.

Preparation counts are12 inputs/12 labels/12 prompt artifacts. Subject-model calls and evaluated cases are0; correctness, outcome gain, tokens/cost and retained improvement remain unknown. Existing `local_skill_inference` is a concrete text-proposal entry, but its eager imports, exact model/tokenizer,2048-token prompt fit and enforceable resource bounds remain unqualified. Proposed caps grant no execution authority. No application, test, skill, model, provider or CI behavior changes.

PR1946 is merged/main-verified at `daff2848` with29/29 fixed cases and owned closure. WSP15 rescoring preserves59 task identities/26 packets/native7/nulllease; the completed preparation component is12/P2 within the operational14/P1 work item. Publication/main/Holo/owned closure and subsequent rescoring are bound to the backlog receipts.

## Correspondence read-validation evidence — 2026-09-28

PR1945 is merged/main-verified at `678e8f87`; its six hook-entrypoint controls and owned closure are recorded. Fresh59-row/26-packet WSP15 reconciliation selects the existing correspondence read boundary at11/P2. Current Holo retrieval is source-bound CURRENT/no-gap at that base.

The unchanged production baseline `55649b08dd` ran29 case IDs:22 passed and7 failed in [CI36440777022](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/36440777022). The identical fixture against `0f8b3047c8` passed29/29 with zero failures, errors or skips in [CI36442000632](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/36442000632) (0.97s). Independent review checked original output, implementation hashes, fixed IDs, matching digests and unchanged persisted rows/events. All ten candidate PR checks and CI/CodeQL passed.

Reads now require an explicit supported payload schema, reuse the writer's state validation and bind the returned scope to the requested scope. Existing digest rejection and valid roundtrip remain. Cached state never authorizes a send; rejected cache state requires provider reconciliation.

Final-head/main checks and owned closure remain bound to the canonical backlog publication receipt. These are synthetic SQLite regression results; provider delivery, PostgreSQL, concurrency, held-out generalization, native admission and retained RSI improvement are not established. Local application tests:0. The seven native authority prerequisites and null effect-use lease remain; AmIBot stays at G0. See the existing [backlog](../roadmaps/rsi_swarm_backlog.json) for full ranking and immutable receipts.

## Manager backend qualification closure — 2026-09-28

PR1924 is `MERGED_VERIFIED_MAIN` at
`1033310bc44f44a0e32d84b28efdd3d23fd32df6`: 254 parent/254 candidate cases passed
on PR and main with identical IDs, all ten PR checks and both main workflows
passed, independent source/original-artifact reviews completed, and the owned
branch/worktree retired. This closes the review-pending checkpoint below.

Read-only dependency qualification then rejected three compositions:

| Pinned dependency/composition | Source finding that blocks this profile |
|---|---|
| dbus-fast 5.0.22 MessageBus | Normal APIs do not establish pre-auth peer inspection and all-path cleanup ownership of received FD integers. |
| Jeepney 0.9.0 core Parser | Accepted degenerate container grammar permits a non-advancing parse; byte limits and socket deadlines do not bound that synchronous path. |
| dbus-fast 5.0.22 stream-only codec | Caller-owned transport removes the FD ownership problem, but the API does not establish complete semantic consumption or preserve all malformed-wire evidence. |

Exact dbus-fast source is commit `350eed7095f58bdae4d0482ebfd4d9f55a919f75`;
Jeepney source SHA256 is
`cf0e9e845622b81e4a28df94c40345400256ec608d0e55bb8a3feaa9163f5732`.
Independent source reviews and hashes are bound in the canonical backlog.
Neither dependency was installed, imported or executed for these reviews.
There were no new tests or deployed vulnerability/retained-learning claims.
Do not conflate Jeepney's identified progress failure with dbus-fast's
unqualified malformed-length/progress behavior.

**Stop/resume:** no backend implementation is selected. Require a reviewed
strict-decoding capability in an existing upstream/owner path: complete
frame/container consumption, terminator/header validity, bounded progress under
malformed lengths, and usable interpreted/compiled API evidence. Re-observe and
rescore only when that evidence or another recorded task prerequisite changes.
Do not repeat these failed reviews, add a third dependency search, fork a parser,
hand-roll D-Bus grammar or add broad containment to conceal the failed gate.
Deployment visibility, authenticated observation transport and requester-local
consumption still require their own qualification.

Fresh reconciliation preserves 52 task identities and 26 packets. The remaining
supervisor integration is 14/P1, blocked; this terminal-state consolidation is
10/P2, with its own publication receipt. Higher open rows retain their explicit
prerequisites; scanner decomposition has no proposed-growth trigger. The
post-closure queue selects no implementation or unchanged retry. All seven native
authority blockers and `authoritative_use_lease=None` remain; AmIBot stays at G0.

## Observer-requester contract checkpoint — 2026-09-27

Historical preparation state; superseded by the verified closure above.

PR1923 is `MERGED_VERIFIED_MAIN` at `5578f7bd75dec3becb78a844bd282b1fd73aea94`:
252 parent/254 candidate cases passed on PR/main; all CI/CodeQL, independent
original-artifact reviews, exact-tree readback and owned cleanup completed.
This supersedes its prepared/pending checkpoint below. Same-UID permission
evidence does not qualify production cross-UID supervision.

Reconciled52-row/95-peer/shared-state selection is13/P1 existing-contract repair.
The [corrected contract](../../modules/communication/moltbot_bridge/INTERFACE.md#external-supervision-source-contract--2026-09-27)
separates signer, observer and requester and locates authenticated verification
before requester-local lifecycle issuance. Existing registered/default semantics
cannot be bypassed by serialization or callback injection. No implementation,
new framework, host candidate execution, service or privilege change.

Ten existing documents carry the correction and future connected acceptance.
Unchanged254/254 hosted regression, independent exact review and main closure
remain required. Re-observe before transport/verifier design or implementation;
all seven native trust reasons and absent effect-use lease remain.

## Process visibility checkpoint — 2026-09-27

PR1922 is `MERGED_VERIFIED_MAIN` at `d6f9458b06ae5bc15dc688acdfce2e29a7526fa2`:
188 parent/252 candidate passed on PR/main, all CI/CodeQL and independent
original-artifact reviews passed, exact tree matched, owned lane retired.
This supersedes its prepared/pending checkpoint below.

Reconciled52-row/95-peer/shared-state selection is14/P1 cross-process visibility.
Two existing-owner child cases isolate dumpability without touching signer
production: [fixed contract](../../modules/communication/moltbot_bridge/tests/README.md#cross-process-visibility-qualification--2026-09-27).
No host candidate execution, service, privilege grant or new framework. Unsupported
environment or missing permission-denial evidence is a controlled failure.
Source/effect review, original hosted artifacts, exact checks/main and owned
cleanup remain required. Re-observe the actual result before supervisor issuance;
all seven native reasons and absent effect-use lease persist.

## Socket repair checkpoint — 2026-09-27

PR1921 is `MERGED_VERIFIED_MAIN` at
`c417ccc1710c06f6a1f56f774dce5ef2730d5930`:186 parent/188 candidate passed on
PR and main, independent original JUnit review and required CI/CodeQL passed,
exact reviewed tree matched main, owned branch/worktree retired. This supersedes
the previous characterization-pending checkpoint below.

Fresh52-row/95-peer/shared-checkout reconciliation selects15/P1 connected socket
ownership repair. The existing observer consumes bounded exact kernel VFS
mapping and concrete-cookie/namespace continuity. Public policy/receipt and all
native gates remain. See [fixed test boundaries](../../modules/communication/moltbot_bridge/tests/README.md#connected-socket-mapping-qualification--2026-09-27).

No host tests or production invocation. Source/hosted independent review,
exact-head checks, main readback and owned cleanup remain required. The prior
compound design-receipt write was rejected by automatic review; a reduced
external-only write completed before the pause. That history is retained in
the external entry receipt and does not approve implementation or runtime use.
Re-observe after actual closure/failure; no synthetic proof grants native RSI.

## Socket kernel checkpoint — 2026-09-27

PR1920 is `MERGED_VERIFIED_MAIN` at
`f99884864726396b526efdc96d711feae1a4d7bb`: ten reviewed documentation blobs/full
tree matched main, CI/CodeQL and existing158/158 regression passed, owned lane
retired. This supersedes its preparation/closure-pending checkpoint below.

Fresh52-row/95-peer/shared-checkout reconciliation selects14/P1 socket identity
characterization. Extend the existing observer test owner with two held-FD kernel
experiments; retain all28 prior cases. Existing hosted selection adds the suite,
with186 parent/188 candidate expected and bounded JUnit evidence. Fixed effects,
oracles and limits are in [tests/README](../../modules/communication/moltbot_bridge/tests/README.md#hosted-socket-identity-characterization--2026-09-27).
No host candidate execution or generic socket inventory; no production change.

Missing capability, unsupported widths or failed association is a controlled
incomplete result, not green proof. Even successful same-process/rebind/cookie
observations do not establish external process ownership, an admitted supervisor,
an effect lease or native RSI. Re-observe before the next production/fixture slice;
all seven trust reasons remain. Actual PR/check/main/cleanup state is bound by the
canonical backlog, not this preparation-time expectation.

## Supervision source checkpoint — 2026-09-27

PR1919 is `MERGED_VERIFIED_MAIN` at
`bba2e752ab1b59eb050b6105808f81bc5591844b`. Hosted144 parent/158 candidate
cases passed, all144 prior IDs remained, PR/main checks passed, and the owned
branch/worktree were retired. This supersedes the earlier preparation/pending
status of the requester-selection checkpoint below.

Current13/P1 source-contract design reuses the existing external system-service
owner and root-owned config loader. The
[canonical module contract](../../modules/communication/moltbot_bridge/INTERFACE.md#external-supervision-source-contract--2026-09-27)
specifies authenticated system-manager selection, MainPID/InvocationID/pidfd,
policy field provenance, one-attempt lifetime and existing consumer integration.
It is design, not a commissioned service or a concrete policy issuer.

WSP97 source reconciliation found that the observer compares pathname filesystem
inode to process socket inode; current FakeBackend aliases them. Independent
Linux source confirms separate domains; no live incident was inferred. Next14/P1
candidate is a qualified exact bridge with distinct-domain/negative/race controls,
before issuer implementation. A pathname-only join or matching integer is not
proof. Re-observe priorities after this slice closes.

This slice changes ten existing documentation/planning files only. Static checks
and independent review validate the contract; unchanged hosted lifecycle
regression is158 parent/158 candidate and proves no new OS/supervisor behavior.
Publication, required CI, exact-main readback and owned cleanup remain mandatory;
the canonical backlog binds their actual receipts. All seven native trust reasons
and the missing effect-bound lease remain. Shared FoundUps and AutoPost are outside
this scope; AmIBot is still the future test fixture, not a launched experiment.

## Requester selection checkpoint — 2026-09-27

PR1918 is `MERGED_VERIFIED_MAIN` at `6dd4f343dda48ef427cfee7bc7d40be653a229fa`:
113 parent/137 candidate cases passed on PR and main, checks passed and owned
lane retired. Fresh exact-main/95-peer/shared-state reconciliation selects11/P2
to fix an observed existing-healthcheck defect: default requester used the first
configured UID instead of the caller's effective identity.

Reuse the healthcheck and peer-policy parser; only None requests local default
selection. Hosted144 parent/158 candidate fixed acceptance is pending at source
preparation. Required checks, independent review and exact-main readback remain
closure gates; actual receipts are bound in the current backlog.

The existing signer-owned mapping is the future requester owner. Effective IDs
select a local hint; authenticated config, actual handshake-process identity and
fresh per-attempt opaque handoff remain required for resident integration. The
server's peer attestation stays authoritative. All seven native trust reasons
and absent effect lease remain; no live runtime or FoundUp deployment is admitted.

## Lifecycle selection checkpoint — 2026-09-27

PR1917 is `MERGED_VERIFIED_MAIN` at `8215e584dda5bdb1c13bb236fccec7ff9cd35a46`:
154 identical case IDs passed on PR/main; required checks passed; owned lane retired.
Fresh49-candidate reconciliation selects13/P1 lifecycle dependency qualification.
Native18 and higher domain/product/full-cleanup candidates retain their blockers.

Reuse the existing lifecycle factory/private registry/verified consumer and test
owners. The opt-in default-dependency requirement distinguishes injected fixtures
without changing lower-level audit behavior. Source prepared; parent113/candidate137
connected cases await hosted validation. Actual closure receipts govern completion.

Default dependency selection is not authenticated production provenance. The
prospective resident handoff still needs exact trusted inputs and current-generation
correlation; this slice clears no anchor or lease requirement and starts no runtime.

## Checkout reporting checkpoint — 2026-09-27

PR1916 is `MERGED_VERIFIED_MAIN` at `beff80d2097205d3fe81f37e4ea20625722f9611`:
148 identical IDs passed on PR/main; all required checks passed; its owned lane
is retired. Current main, 95 peer heads and shared checkout metadata are unchanged.

Fresh WSP15/97 selection is the 10/P2 checkout-error repair. The existing
sentinel previously left `error=None` after failed checkout, so its startup
consumer displayed the normal action-count summary. Set `cleanup_checkout_failed`
while preserving prior actions, command-success `merged=True`, and
`passed = not ENFORCED`. No caller change or rollback of the earlier local-main
update. Extend the existing fake transcript with six cases, preserving all 148
prior IDs and expectations. The 154-case candidate awaits hosted verification
and exact-head/main closure; canonical backlog receipt paths govern acceptance.

Native18 and full-cleanup14 remain blocked. This reporting fix grants no merge,
cleanup, provider, worker or production authority.

## Merge retention checkpoint — 2026-09-27

PR1915 is `MERGED_VERIFIED_MAIN` at `6255cda690480affeef27d9f043794302a231a99`:
136 identical IDs passed on PR/main; all PR/main checks passed; its owned lane
is retired. Current main, 95 peer heads and shared checkout metadata are unchanged.

Fresh selection changes from the proposed 14/P1 full deletion repair to a
12/P2 safe-retention gate. The full repair remains blocked: version-matched
[Git branch source](https://raw.githubusercontent.com/git-for-windows/git/v2.47.1.windows.2/builtin/branch.c)
and [ref deletion source](https://raw.githubusercontent.com/git-for-windows/git/v2.47.1.windows.2/refs.c)
do not establish the required combined expected-ref/worktree-ownership contract.
Historical dry-run cleanup owners do not supply it. No replacement lock service
is introduced. The helper issues no branch-deletion commands when requested,
reports unqualified cleanup after successful checkout and keeps ENFORCED behavior.

The existing suite has 148 authored cases, including four explicitly changed
deletion expectations. Candidate hosted execution and terminal closure remain
pending at preparation; current backlog receipt paths govern acceptance.
Server-side auto-delete, upstream merge authority and native RSI remain separate.

## Merge synchronization checkpoint — 2026-09-27

PR1913 is `MERGED_VERIFIED_MAIN` at `fbfc3ce405ca1cf467d66eb0239c0e73688358fd`:
68 identical cases passed on PR/main; all PR checks and main CI/CodeQL passed;
its owned branch/worktree is retired. Main advanced only through a separate
eSingularity Drive document. All 95 peer heads and shared checkout are unchanged.

Fresh WSP 15 selection is 14/P1: bind local-main synchronization to a fresh
captured commit, with a second cleanup status check after fetch and rejection
on failed synchronization. Existing source/test/CI owners are reused; 136 cases
are authored, with candidate hosted validation and closure pending. The current
backlog binds independent acceptance and terminal receipt paths. Re-score after
closure. This does not admit native RSI or qualify merge/deletion authority.

## Merge ownership checkpoint — 2026-09-27

PR1912 is `MERGED_VERIFIED_MAIN` at `1b02ba7a9214b0c3b8128243f24864c1dfbc779d`:
38 identical case IDs passed on PR and main; all10 PR checks and main CI/CodeQL
passed; its owned lane is retired. Fresh main/95-peer reconciliation retains
the seven native trust/admission blockers. WSP15 selects14/P1 to preserve work
detected by a second status check before the existing sentinel's local cleanup.

Both GH routes stop requesting deletion; automatic stash/pop is removed.
Dirty/unreadable state blocks local ref/checkout/deletion, while `merged=True`
retains its command-success meaning. The existing suite has68 authored cases;
candidate hosted results and closure receipts govern acceptance. Server-side
auto-delete, post-check races, direct push/PR qualification, main readback and
unleased clean-path deletion remain open. Re-score after this slice closes;
do not activate the sentinel or treat these guards as native RSI authority.

## Merge prerequisite checkpoint — 2026-09-27

The WSP00/WSP97 governance update at main
`48b7c71198b712c93149af5d9447ffff83c71501` triggered a fresh compatibility review.
Existing signed worker handoffs preserve role/principal lineage; native child
WSP00 compliance remains unqualified. The optional merge sentinel has a concrete
closure mismatch. The selected 14/P1 slice repairs its branch/worktree/status/fetch
prerequisites in the existing owner and adds focused hosted regression coverage.

PR1908's runner lessons are now reconciled as merged/main-verified; do not repeat
that sprint. Exact independent review, test and publication state is in
`docs/roadmaps/rsi_swarm_backlog.json`. Hosted regression is separate from WRE
differential/native admission. After convergence, rescore the remaining merge
qualification and native ticket prerequisites; do not activate the sentinel or
treat successful preflight as reviewed merge/cleanup authority.

# RSI hybrid production line: ticket dispatch and cost control

## Runner lesson checkpoint — 2026-09-27

PR1902 is merged, exact-main-checked and its owned lane retired. Resumed main
`585c963f92822c6f041d06469ab323ec7846fca3` also preserves PR1903 measurement truth.
The existing [bridge test README](../../modules/communication/moltbot_bridge/tests/README.md#windows-fixture-runner-lessons--2026-09-27)
now retains four reviewed Windows fixture corrections, with historical source,
attempt and successful receipt bindings in the canonical backlog. This 11/P2
sprint validates documentation only; it runs no test campaign or native job.

Re-observe publication, ownership and eligibility after closure. The remaining
18/P0 native ticket requires seven resident trust anchors, an admitted effect-use
binding and independently admitted provenance. Lease implementation already
exists; the resident resolver currently supplies no authoritative use lease.
Reuse the current backlog's exact owner/prerequisite evidence rather than adding
a parallel issuer or treating diagnostics as execution authority. No other next
action is implied by packet order or by these retained instructions.

## Manager admission checkpoint — 2026-09-24

PR1901 is merged, main-checked and retired. The existing LinkedIn browser owner
now rejects non-admitted manager work before Connect/Send. All 36 fixed cases pass
locally and independently after an 11-failure baseline; 23 compatibility cases
remain. Backend manifest/package/registry checks pass. Two manifest preparations were invalid: the first loaded an old pin and the
second used a partially staged index. Both failures are preserved; the completed
candidate and coherent index pass the sequential rerun.

Exact publication/cleanup evidence is in the existing backlog. After closure,
re-observe and score the 11/P2 existing test-runner documentation retention candidate.
No native OpenClaw/Hermes job or live social action was executed; trust/admission
and retained-learning gates remain open.

Parent authority: [system roadmap](../../ROADMAP.md). Status: operating plan; runtime observations are dated 2026-09-10 JST. The hybrid planning refinement is dated 2026-09-11; earlier runtime observations retain their date. This document configures no runtime, authorizes no new effect, and does not make the backlog executable.

## Verification hierarchy and measurement checkpoint — 2026-09-25

All RSI dispatches now use the WSP 48 verification vocabulary:
`intrinsic_signal` < `learned_judge` < `execution_feedback` <
`formal_verifier`. Human research judgment remains the separate
direction-setting layer; a worker or evaluator may not self-promote into that
role.

Every candidate evaluation must preserve the minimal RSI measurements before it
can be compared across cycles: baseline/best metric, absolute/relative gain,
candidate/outcome counts, signal class, independent-verification status,
held-out status, authenticated resource use when available, activation/rollback
evidence and successive-generation retained gain. Missing fields stay unknown.

The current AutoResearcher emits and the dashboard validates
`wre_rsi_measurements.v1`. Its simulator is only
`execution_feedback`, is not independently authenticated or held-out, and
therefore reports `production_rsi_eligible=false`. Do not route its local
fitness delta directly into promotion, activation or retained PatternMemory.

## Research-report startup checkpoint — 2026-09-24

The existing WRE startup seam now reads one explicit local report and expected
baseline identity, producing an unverified diagnostic or unknown. 67 focused cases
pass locally and independently. See [contract](../../modules/infrastructure/wre_core/INTERFACE.md#advisory-autoresearcher-startup-display)
and [checkpoint](../../modules/infrastructure/wre_core/ROADMAP.md#advisory-research-display--2026-09-24).
This closes13/P1 advisory visibility, not retained RSI. The prior14/P1 handoff
investigation is source-reconciled: admitted verified-publication ratchets do not
consume raw diagnostic assertions. PR1898 is merged, main-checked and retired.
Next candidate12/P2 qualifies existing LinkedIn manager results against fake UI
admission; no live send or second campaign is authorized by this planning record.

## Recursive repository prioritization and execution

012's 2026-09-14 objective makes this the continuing work-selection rule for RSI:

**Observe → Score → Reconcile → Select → Execute → Validate → Document → Re-observe.**

This refines the existing system plan under [WSP 15](../../WSP_framework/src/WSP_15_Module_Prioritization_Scoring_System.md)
and [WSP 97](../../WSP_framework/src/WSP_97_System_Execution_Prompting_Protocol.md).
It adds no scheduler, scoring variant, WRE grant, independent verifier or promotion authority.

1. **Observe current evidence.** Reconcile exact Git base/HEAD and owned work;
   finish or safely disposition an already-owned sprint before changing lanes.
   Inspect current WSP 15/97, applicable skills/instructions, canonical roadmap
   and backlog, relevant ModLogs/contracts/tests, changed source, visible
   branches/worktrees, current CI and operational TODO/FIXME or incomplete code.
   Use the governed Holo entry and evaluate noise, ordering, missing artifacts,
   freshness and duplication. An inventory, archived claim or unavailable remote
   is not verified completion. Expand into adjacent owners where evidence requires.
2. **Score actionable work using WSP 15.** Record Complexity, Importance,
   Deferability/urgency and Impact, each 1–5; sum C + I + D + Impact. Higher D
   means less deferrable. Use the canonical P0–P4 ranges; review LLME only when
   applicable to a module. Record cost/effort and verification burden as context,
   not an invented ROI formula, extra score dimension or inverted Complexity.
3. **Reconcile with WSP 97.** Classify each candidate as outstanding, partial,
   complete but unclosed, duplicated, stale/superseded, blocked or externally
   owned. Verify completion in source/tests and available receipts. Consolidate
   into existing owners; close resolved scope without erasing its history.
4. **Select the highest-ranked eligible action.** Dependencies, active ownership,
   current evidence, budget and delegated authority constrain eligibility. A
   blocked theoretical P0 cannot displace an executable action. Record a short
   decision rationale and prerequisite; never take the old queue's next row by
   default. A tied score requires an evidenced dependency/value judgment, not a
   new numeric framework. Planning records remain non-dispatchable.
5. **Execute one coherent sprint.** Use an owned branch/worktree and the smallest
   change that closes or materially advances the selected scope. Search and reuse
   before creating; use existing tests/fixtures and deterministic checks before
   paid model work. Preserve concurrent work, signed execution boundaries and
   separate verification/promotion roles. Stop or fail closed on uncertain validation.
6. **Validate and close.** Record exact scope, command, source and result. Distinguish
   local verification, observed remote/CI verification and infrastructure-blocked
   checks. Update only canonical roadmap/backlog, module docs and ModLogs required
   by WSP. Do not claim push, PR, merge, deployment or checks without observing them.
7. **Immediately re-observe after completion or blockage.** Refresh changed Git,
   ownership, CI and dependency evidence; reapply WSP 15 and WSP 97, remove resolved
   or superseded candidates, rescore and select again. Record the changed decision
   in the existing backlog's `current_observation`; preserve dated baseline history
   and point `current_selection` to it. Reuse evidence only at its exact source;
   do not rerun a full audit or unchanged failed probe at every checkpoint. If no
   authorized independent action remains, record the specific blocker and the
   evidence change needed to resume; do not fabricate progress or busy-loop.

**012 escalation:** WSP 15 helps prioritize consequential unresolved decisions.
It does not establish an approval threshold or confer permission. Escalate new
high-consequence ambiguity, irreversible external effects, strategic changes,
financial/legal decisions or insufficient evidence before dependent work. Include
the concrete decision, evidence and consequence; honor standing authorization for
routine reversible work and continue independent authorized actions while waiting.

**External boundary:** `FOUNDUPS/autopost` is owned separately by Remote. Related
items here are dependency/state inputs, never automatic RSI work. Preserve
YUMORI.me/eSingularity, active RedDog services and concurrently reserved lanes.

**Measure progress:** fewer unresolved high-value items, duplicates, stale plans,
undocumented completions, CI debt, drift and unnecessary escalations; more verified
closures, reusable execution capability and clearer next actions. Count only the
scope actually observed. Repository convergence is a prerequisite, not proof of
independent retained learning or production RSI.

**Current selection evidence:** `current_observation` in the [planning backlog](../roadmaps/rsi_swarm_backlog.json).
The [dated baseline](../roadmaps/RSI_BASELINE_OBSERVATIONS_20260913.json) preserves historical checkpoints; its JSON field count is not a count of experiments or completed RSI cycles. Git retains subsequent checkpoints.
The [AmIBot experiment](../../ROADMAP.md#amibot-autonomous-production-experiment--2026-09-15) remains at G0: hidden registry/intake merged in PR1751 (`f7307291`, all three main workflows passed); explicit M2M profile/signing, provider fidelity and seed API input qualified locally; runtime admission remains open.
Explicit proposal-plan admission and receipt-to-seed consistency are locally qualified through the merged handoff work. The current backlog records remaining context/child fidelity, runtime admission and AmIBot gates, exact validation and fresh main workflow status. Use its re-scored action rather than the historical18/P0 parent as an automatic assignment. No planning checkpoint grants ingress or runtime authority.

## Daily-work intake and repository closure

For Gmail, LinkedIn and other day-to-day work, resolve the current task workspace and existing main-owned Skillz before acting. A skill available on main may be absent from an older shared checkout; use the existing path in a reconciled clean work context. Do not switch a dirty shared checkout or create duplicate skills/contact databases to fix visibility.

Record only bounded task intent, source/skill revision, owner, outcome and evidence references. Keep private correspondence and contacts with the existing authorized Gmail/CRM owner; do not ingest mailbox bodies automatically into repository memory. Use existing Moshpit candidate logging and the documented R25 contract for reusable observations. Do not infer that the positive feedback-to-proposal handoff, host approval or current-state consumer is implemented or qualified. A draft, simulation, preview, nonempty response or AgentDB row labelled posted does not establish a live effect. WRE admission, typed effect receipts, independent validation and retained-learning acceptance remain separate gates.

Before closing each work item:

1. Reconcile its exact owned branch/worktree, source scope, local validation, PR head, CI and current main. Finish/review/merge authorized completed work; explicitly preserve blocked or owner-dependent work. Never stage a shared checkout wholesale.
2. Leave this session's changes committed on the owned branch or record a precise recoverable interruption. After a verified merge, record the merge identity and remaining runtime limits; remove completed obligations from the current queue while preserving history.
3. Audit worktree registration, current ownership, pending work, merge reachability and both ordinary and ignored files. Clean Git status alone is insufficient: ignored credentials, databases, learned patterns and artifacts may still be unique. Read metadata only until content access is needed and authorized.
4. Retire a worktree only after its work is preserved, its owner has released it, and unique local state is accounted for. Verify its resolved path, recheck immediately, and use Git's normal worktree removal; never force-remove dirty/unknown state, reset other work, or treat historical cleanup allowlists as current authority. Locked/unknown/changed candidates remain held with the changed prerequisite recorded.
5. Re-observe and apply WSP15/97. Extend existing cleanup/closeout tooling when a verified gap exists; do not add a second scheduler or mistake repository hygiene for proven autonomous runtime repair.

## Production-line operating model

Use a **hybrid production line**: qualification → admitted ticket → one worker or bounded team → evidence synthesis → independent audit → governed acceptance → reward eligibility → confirmed settlement. A swarm may self-organize only inside a separately admitted team profile. The existing filename is retained for link compatibility. See the [hybrid decision and current RedDog assessment](../architecture/REDDOG_HYBRID_TICKET_SWARM_FEEDBACK_MODEL.md).

[Implement this through packet R24](../roadmaps/R24_AGENT_PRODUCTION_LINE_PACKET.md). It names the existing FAM/WRE/AgentDB owners, qualification requirements, reward conditions and acceptance tests. The pool can work concurrently within station and reviewer capacity; a single job need not launch a panel or sub-swarm. Each ticket fixes its acceptance criteria, scope, price/reward policy, budget and independent reviewer before assignment. R24-E covers optional teams; [R25](../roadmaps/R25_REDDOG_FEEDBACK_LOOP_PACKET.md) covers consented feedback only from 012s actively engaged with the same FoundUp, delivery-time activity rechecks, recipient/attention caps and truthful outcome return. Responses supply V1 Validation evidence; V2 Verification and V3 Valuation retain their separate CABR owners and gates. Team agreement, 012 preference and sovereign authorization are separate evidence types.

FAM currently exposes `open → claimed → submitted → verified → paid`; the persistent pipeline sets the task `paid` while its payout is only `initiated`. Treat actual reward delivery as unproven until the settlement owner returns confirmation. Qualification, review and settlement are distinct gates. Reviewers should be rewarded for correct assessment, including justified rejection.

## Which component does what

| Component | Role and present boundary |
|---|---|
| 012 | Principal: objectives, bounded standing authority, budget and correction. |
| 0102 | FoundUps governed destination/state terminology, separate from the replaceable model, task role and product interface. State-semantics correction remains owned by [PR #1636](https://github.com/FOUNDUPS/Foundups-Agent/pull/1636); this roadmap does not implement or claim that unmerged repair. |
| Codex / Astra or another model | The intelligence performing an architect, worker or verifier role. This Codex task is not automatically attached to a FoundUps provider route. Its app setting and a worker's model binding are separate. |
| RedDog | Fast principal-facing interaction surface for the deeper 0102 Digital Twin. Conversation/context-to-work integration remains bounded by the current client and service contracts; durable live feedback delivery is not established by the existing backend primitives alone. A conversation is not a work receipt. |
| FoundUps Fusion | Provider adapter for principal/panel model work through the admitted OpenRouter route. A panel result is candidate content, not independent acceptance. |
| Local Nemotron | Evaluation-only topology proposer via LM Studio. It proposes compact candidate model lists; deterministic admission and held-out evaluation own the next step. It cannot select production models or promote itself. |
| AI Gateway | Catalog, selection/evaluation evidence, promotion evidence and verified provider/model/topology binding at use time. It resolves the approved route; a provider name is insufficient. |
| WRE / AgentDB / CentralDAEmon | WRE/AgentDB own admission, claims and authority; CentralDAEmon provides the existing lifecycle/observation surface. Follow the [monitor and control gates](../DAEMON_ARCHITECTURE_MAP.md#rsi-and-wre-supervision-contract--2026-09-22); heartbeat is not progress and registry disable is not confirmed stop. No second scheduler. |
| OpenClaw / Hermes | OpenClaw supervises admitted jobs; the currently accepted Hermes profile handles one bounded native leaf and returns artifacts/lifecycle evidence. |
| Independent verifier / promoter | Verify outcomes and authorize activation under separate authority. Neither a model's confidence nor Fusion agreement replaces this. |

Source anchors: [AI Gateway](../../modules/ai_intelligence/ai_gateway/README.md#nemotron-shadow-topology-proposals), [topology proposer](../../modules/ai_intelligence/ai_gateway/src/model_topology_proposal_lm_studio.py), [worker route](../../modules/communication/moltbot_bridge/README.md#receipt-bound-artifact-model-routing), [Fusion provider](../../modules/communication/moltbot_bridge/src/reddog_foundups_fusion_artifact_provider.py).

The execution path is:

`012 intent → RedDog proposal → WRE admission/claim → verified AI Gateway route → OpenClaw supervision → bounded Hermes/OpenClaw artifact → independent verification → authorized activation/rollback → verified memory`

Nemotron's optional evaluation path feeds candidate routing evidence into AI Gateway. It is not an additional runtime boss above WRE. A Fusion panel is optional only where an admitted SINGLE/PANEL policy permits that topology; never silently strip an already-bound panel to save cost.

## Fractal census and bounded comparison — 2026-11-19

This is the operating contract for the Fractal documentation reconciliation
(2026-11-19); the [source audit](../audits/architecture/PFMALL_FRACTAL_DOCUMENTATION_AUDIT_20261119.md)
owns its pins, findings and gaps. Carbon's Sprint 1 audit is separately assigned;
its current runtime was not observed in this documentation review.
This documentation change neither redispatches that audit nor executes a
benchmark. Preserve the dated native qualifications elsewhere in this document;
they prove their recorded tasks and revisions, not current PC availability.

Run the broad census once through disjoint, admitted inventory, tooling and
history assignments, with independent verification reserved. Reuse source pins
and existing records; keep a coverage denominator, exclusions and evidence status
for each repository/worktree. A blocked benchmark or inaccessible lane does not
stop another authorized lane. WSP 15 ranks the next work slice; venture maturity
remains a separate lifecycle attribute.

Deliberate duplicate work is confined to **up to three different task packets**,
selected and frozen before any comparison results are inspected. Each packet
binds source/overlay hashes, question, delivered evidence, tools, acceptance
rubric, budget, retries and independent verifier, shared across eligible runs.
Freeze an independently
source-checked Carbon reference for scoring and withhold it, along with other
workers' answers, until independent submissions close. An unfinished Carbon
reference remains pending; neither author identity nor consensus makes it an
oracle. Additional packets require a new bounded scope, not an open-ended
benchmark campaign.

Independently supported extra findings may correct the reference. Retain the
original digest, correction evidence and disagreements; apply the correction
consistently when scoring without exposing answers to unfinished workers.

Use these comparison controls:

- Run the admitted incumbent first for each packet. The existing
  [harness](../../modules/ai_intelligence/ai_gateway/src/model_combination_benchmark_harness.py)
  sorts candidate IDs and executes candidates/tasks serially; including an
  incumbent does not make it first. Use a separate incumbent invocation. After
  it closes, independent candidate jobs may run in parallel only within existing
  admission, worker/model capacity and reserved reviewer limits. This is job
  scheduling policy, not a new harness concurrency feature.
- Separate model and scaffold comparisons. Hold the admitted scaffold, sources
  and tools fixed when comparing exact provider/model IDs; hold the model and
  exposed settings fixed when comparing admitted OpenClaw/Hermes execution
  paths. WRE remains the admission/dispatch owner. Record unavoidable differences,
  native runtime/version, verifier identity and actual executing route. An app
  label, configured model name or ChatGPT analyst is not a native worker receipt.
- Keep an author-plus-verifier result separate from each author's independent
  result. The [harness interface](../../modules/ai_intelligence/ai_gateway/INTERFACE.md)
  reserves verification outside candidate panels. Qualify the verifier's actual
  source-checking contract and independence; a different display name is
  insufficient.
- Bind both the shared source/question packet digest and each actual sent input
  digest. The configured runner adds candidate/role/task wrappers. Record bytes
  and source ranges actually delivered, truncation, tool limits and retrieval
  freshness; a manifest alone does not prove that a worker received every anchor.
  Preserve existing read/target limits and report missing coverage explicitly.
- Score correct source anchors, recovered reference links, unsupported claims,
  missed links, elapsed time and observed resource use against the frozen
  reference. The existing [term verifier](../../modules/ai_intelligence/ai_gateway/src/model_autoresearch_semantic_verifier.py)
  and digest checks do not implement that source-audit rubric. Reuse a qualified
  evaluator/adapter where its contract fits; otherwise record that missing link
  and retain completed results. Measured, estimated and reserved usage remain
  distinct; unavailable metrics are `UNKNOWN`, and unexecuted candidates are
  `NOT_RUN`. Do not turn missing measurements into zero cost or a win.
- Keep raw execution/output evidence in its admitted receipt stores. The
  [campaign output guard](../../modules/ai_intelligence/ai_gateway/src/model_autoresearch_campaign_execution.py)
  requires runtime output outside the repository; an approved in-repository
  audit folder does not override it. Store architect graph/registry projections
  and receipt references only in the approved audit location, retaining private
  PC paths and receipts in architect scope.

**Auto Researcher participation:** as eligible Carbon units close, the existing
research owner may consume their frozen packets only through a verified adapter
whose target/evaluator contract fits. Preserve the baseline, propose a one-variable
improvement and retest against unseen held-out checks within the frozen packet
cap, admission and budget. The WRE ROC researcher and AI Gateway model
AutoResearch remain separate owners; neither the ROC dictionary evaluator nor the
model term verifier is automatically a source-audit adapter. If the adapter is
unavailable, retain that precise gap and completed work. Reserve primary census
and verifier resources; pause benchmarking first when capacity is constrained.

A result qualifies only the frozen task and tested configuration. Neither a
graph render nor a better benchmark score establishes a production RSI loop,
automatic routing promotion or wider workforce readiness. Keep production
defaults unchanged and carry the smallest evidenced gap through WSP 15/97/110.

## What was actually checked

- Local CLI: `openclaw --version` returned `OpenClaw 2026.5.2 (8b2a6e5)`. `hermes` was not resolved on this shell's PATH; that does not establish whether a separately hosted native API is available.
- The existing [model-binding query](../../scripts/reddog_model_runtime_binding_query_once.py), targeting the shared repository from the clean audit control source, returned `MODEL_RUNTIME_BINDING_UNCONFIGURED`, `configured=false`, `accepted=false`. It performed no model call or mutation. This is the current shell's configuration result, not a global diagnosis of every RedDog process.
- The previous [Holo recovery](../audits/rsi/2026-09-09/holo_recovery_receipt.json) completed through real governed OpenClaw/WRE maintenance. That proves that maintenance slice at its recorded SHA, not general coding-swarm readiness.
- No live model work was dispatched for this documentation change. No service or existing model instance was started, stopped, evicted or reconfigured in this integration slice.

MCP can expose these existing operations for easier tool access, but it cannot supply a missing signed binding or repair source/generation drift. Prefer the existing one-shot bridges and runtime adapters. Do not add another MCP server merely to wrap a working CLI.

## Internal RSI validation candidates

012's latest 2026-09-13 clarification permits system-first improvement and selected early-stage FoundUps/other repositories as RSI test workloads. This supersedes the earlier blanket active-FoundUp exclusion. Preserve YUMORI.me/eSingularity and concurrent reserved lanes. Use isolated source checkouts, declared test inputs and disposable state; a candidate entry alone does not authorize posting, account access, live-session mutation, outreach or deployment.

| Candidate | Existing implementation to reuse | First isolated experiment | Fixed independent checks |
|---|---|---|---|
| Test-registry-audit procedure — first R15 target | [Existing Skillz workflow](../../modules/infrastructure/wre_core/skillz/auto_test_registry_audit/SKILLz.md) and registry generator | Reduce repeated context assembly or redundant steps in a disposable source snapshot. | Registry meaning, required test selection, quarantine rules and held-out correctness stay unchanged; measure actual cost/latency and rollback a bad candidate. |
| Auto-post workflow — candidate for a later repeat | [Social Media Orchestrator](../../modules/platform_integration/social_media_orchestrator/README.md), its [interface](../../modules/platform_integration/social_media_orchestrator/INTERFACE.md), and [duplicate prevention](../../modules/platform_integration/social_media_orchestrator/src/core/duplicate_prevention_manager.py) | Replay synthetic post requests through isolated formatting/routing/deduplication work, with an injected no-network recording sink. | Correct destination/content, no duplicate dispatch, retry/idempotency behavior, zero external effects, and cost/latency against unchanged fixtures. Do not count a mocked sink as proof of real posting. |
| PQN researcher — candidate for a later repeat | [PQN research orchestrator](../../modules/ai_intelligence/pqn_alignment/src/pqn_research_dae_orchestrator.py), [detector API](../../modules/ai_intelligence/pqn_alignment/src/detector/api.py), and [research interface](../../modules/ai_intelligence/pqn_alignment/INTERFACE.md) | Improve research-task preparation, experiment scheduling or artifact assembly using fixed synthetic sequences/seeds and scratch output. | Reproducibility, schema/invariant checks, evidence traceability, held-out task quality and cost/latency. Keep detector thresholds, hypotheses and judging criteria fixed; a stronger apparent PQN signal is not proof of RSI or a scientific claim. |

The first three workflow observations above originated at `2b56415aebf551b54caf4b4fe3cfa53f27d5856b`. The expanded component review below is pinned separately to `837da85f0b10aaacd393c78f5162efe10e5cfad1` and the named external commit. These are planning candidates, not claims that isolation or end-to-end RSI already works. This review performed source/document reads only; it launched no Auto Researcher, provider campaign, FoundUp test or PQN experiment.

Before admitting a candidate:

1. Inventory current imports, constructors, output paths, provider calls and background hooks. Reuse existing seams; extend the existing owner only if a missing isolation seam is demonstrated.
2. Bind explicit temporary database/JSON/output paths, synthetic fixtures, fixed seeds where applicable, and a network-denied test runtime. Exclude live credentials, browser profiles, schedulers, callbacks and production memories.
3. Check each selected test for side effects. The auto-post [test guide](../../modules/platform_integration/social_media_orchestrator/tests/README.md) includes live browser/engagement tests; its whole-directory command is not an RSI-safe selection. The duplicate manager defaults to module memory paths and Qwen enabled; explicit db/json arguments alone do not prove all side effects are isolated.
4. The PQN detector API already accepts `out_dir` and `seed`; its default writes under the shared detection logs. Use an explicit scratch directory and inspect the downstream runner before execution. The [PQN test guide](../../modules/ai_intelligence/pqn_alignment/tests/README.md) supplies synthetic/invariant candidates, not permission to run provider or active research sessions.
5. Apply R06–R15's admitted worker, independent evaluator, promotion, activation and rollback requirements to the **isolated candidate**. Retain verified improvement only in its test memory until separately admitted. Report mocks, unavailable providers, skips and real effects separately.

R20/R22 may later use a dedicated fixture or an explicitly selected early-stage repository/test consumer. R24/R25 first use synthetic qualification and participant fixtures; any later cohort remains scoped and consented. Protected projects remain excluded. Neither a product launch nor external federation is needed to prove system RSI.

## Existing component coverage and RSI insertion points

Reviewed main: `837da85f0b10aaacd393c78f5162efe10e5cfad1` (2026-09-13).
This extends the existing full audit with the components raised by 012; it is
not a fresh claim that every repository/module has been operationally tested.
Source presence, existing wiring, exercised behavior and complete RSI remain
separate levels of evidence.

| Component / existing owner | What exists and where it fits | Next bounded connection or evidence; existing packet |
|---|---|---|
| HoloIndex + WSP | [Owner-query entry](../../holo_index/CLI_REFERENCE.md#source-bound-owner-queries) retrieves source-bound context; WSP governs work. | Exact-current-main qualification remains open. Reuse the restored reference runtime; R03–R05. |
| WRE + AgentDB + OpenClaw/Hermes | [WRE interface](../../modules/infrastructure/wre_core/INTERFACE.md), existing signed worker dispatch and durable job owners carry tickets/leaf results. | Admit one real bounded artifact through the existing path; do not attach another scheduler to Auto Researcher; R06–R09/R16–R18. |
| WRE Auto Researcher | [WREAutoResearcher](../../modules/infrastructure/wre_core/src/wre_auto_researcher.py), [research evaluator](../../modules/infrastructure/wre_core/src/wre_research_evaluator.py), [existing tests](../../modules/infrastructure/wre_core/tests/test_wre_auto_researcher.py). Proposes changes to a scratch copy and compares ROC simulation metrics. Non-dry-run and live commit remain `SPECIFIED_NOT_IMPLEMENTED`. | Reuse as a bounded proposal/evaluation producer where its target contract fits. Static Python caller search finds its own CLI and tests, not a separately wired generic WRE job caller. Bind proposals/results to the admitted ticket and independent oracle; R07/R10/R14/R15. Do not replace `IGitRunner` with unrestricted Git execution. |
| AI Gateway model AutoResearch | [Campaign planner](../../modules/ai_intelligence/ai_gateway/src/model_champion_challenger_autoresearch.py), [configured runner](../../modules/ai_intelligence/ai_gateway/src/model_autoresearch_configured_gateway_runner.py), [model interface](../../modules/ai_intelligence/ai_gateway/INTERFACE.md). Campaign planning, exact model/provider budgets, benchmark receipts and feedback admission already exist. | Use this path to compare model quality/cost for a fixed ticket family; its planner does not itself call providers or change defaults. Require current runtime/call admission and a task-appropriate judge; R07/R10/R14/R18. |
| Existing judges and retention | The [ROC evaluator](../../modules/infrastructure/wre_core/src/wre_research_evaluator.py) parses literal configuration with AST, not arbitrary target execution. The [model output verifier](../../modules/ai_intelligence/ai_gateway/src/model_autoresearch_semantic_verifier.py) checks content-bound records and declared required/forbidden terms. [PatternMemory](../../modules/infrastructure/wre_core/src/pattern_memory.py) and [model cycle feedback](../../modules/ai_intelligence/ai_gateway/src/model_autoresearch_cycle_feedback_ledger.py) have distinct owners. | Freeze a relevant oracle and baseline; a better simulated margin or keyword match is not general task correctness. Keep model feedback separate from admitted skill memory, then prove the next invocation consumes the accepted result; R10/R11/R14. |
| Promotion, activation and rollback | Existing model promotion/runtime binding and WRE evidence/activation patterns are already mapped in R02. The generic [legacy variation promoter](../../modules/infrastructure/wre_core/src/pattern_ab_evidence.py) still rejects direct production mutation. | Compose the matching independent authorities for the chosen asset. Model campaign evidence cannot substitute for generic skill activation or rollback proof; R12/R13/R15. |
| PQN research engine | [PQN interface](../../modules/ai_intelligence/pqn_alignment/INTERFACE.md), existing research orchestrator and detector API perform research execution. It is distinct from the FoundUp's work registry. | Run a bounded, reproducible research-workflow experiment with fixed seeds/oracle and explicit scratch output. Judge reproducibility and task quality, not stronger apparent PQN signals; R10/R15/R23. |
| PQN FoundUp / Science Swarm Hub | The [monorepo entry](../../modules/foundups/pqn_swarm_hub/README.md) is a compatibility stub. The actual [external implementation](https://github.com/FOUNDUPS/science-swarm-hub/tree/bdf0e15f019f83d76fa9cf94b131716bde559350) has work registry, submissions, verification, contribution records, participant gates and optional SQLite storage. | Use a pinned external checkout and existing injected detector/store seams. Do not rebuild these services under the monorepo stub. Connect task/result evidence to existing FAM/WRE owners; R20/R23/R24. The later baseline below passes 36 selected standalone tests; live detector, FAM, publication and RSI integration remain unverified. |
| GotJunk — separately identified candidate | [Existing module](../../modules/foundups/gotjunk/README.md) and [HXA12 dry-run proof](../../modules/infrastructure/wre_core/tests/test_hxa12_gotjunk_second_proof_dryrun.py); WREAdapter.execute_skill remains unimplemented, factory proof reports no real execution. [2026-09-23 qualification](../roadmaps/rsi_swarm_backlog.json) finds all14 frontend dependency PR heads retain protobufjs7.5.4 (alert103), plus one backend dependency PR. | No current PR fixes the alert; generic CI does not prove frontend compatibility. Main changes anywhere under the module, including docs, trigger deployment. Reconcile a targeted lock repair with existing owner and deployment/rollback authority; keep this qualification in system docs. No installed/deployed exposure claim. R08/R20/R23; “GetK” identity remains unconfirmed. |
| Auto-post | Existing social orchestrator, formatting/routing and duplicate prevention are listed above. | Qualify preparation/deduplication with a recording sink first; live posting is a separate effect. Reuse this workload for cross-task retained-benefit checks; R15/R23. |
| FAM, qualified teams and reward accounting | [R24](../roadmaps/R24_AGENT_PRODUCTION_LINE_PACKET.md) already binds worker qualification, tickets, independent audit, acceptance and reward policy to existing owners. | Science Hub contribution records are not confirmed FAM/financial settlement. Keep optional teams and reward effects behind their existing proof gates; R20/R21/R24. |
| 012/RedDog feedback and 3V | [R25](../roadmaps/R25_REDDOG_FEEDBACK_LOOP_PACKET.md) already covers same-FoundUp active engagement, consent, scoped proposals and typed feedback. | Reuse it for selected early-stage cohorts when admitted. V1 opinions do not self-certify V2 correctness, V3 valuation or promotion; initial tests remain synthetic. |

### Apply the existing Auto Researcher without broadening its claims

The [launch/evaluation sequence](../../modules/infrastructure/wre_core/ROADMAP.md#rsi-launch-and-evaluation-sequence--2026-09-15)
now binds 012's startup proposal to existing owners. Launch should display current
evidence; bounded campaigns belong to the admitted WRE queue. No automatic doubling.
The 2026-09-15 rehearsal uses five ten-attempt controls/runs: 40 candidate evaluations,
five baselines, repeatable simulated gain and no independent retained-benefit claim.
The existing tests pass 41 cases; see `launch_evaluation_continuation_20260915`.

`dry_run=True` still creates scratch/TSV and attempts Qwen initialization. Disable
model construction before diagnostic instantiation. ROC targets are literal
allocation/multiplier configurations, not a generic editor or registry optimizer.
Keep its simulator distinct from model AutoResearch and their existing judges,
feedback stores and admission contracts. Neither grants PatternMemory promotion.

### External Science Hub evidence boundary

Remote inspected: `FOUNDUPS/science-swarm-hub`, main
`bdf0e15f019f83d76fa9cf94b131716bde559350`. The pinned
[verification implementation](https://github.com/FOUNDUPS/science-swarm-hub/blob/bdf0e15f019f83d76fa9cf94b131716bde559350/src/pqn_swarm_hub/verification.py)
accepts submitted coherence/PQN-rate values against configurable thresholds;
its manual path records a supplied verifier ID and decision. Those operations
alone do not authenticate independent execution or establish scientific truth.
The existing
[detector bridge](https://github.com/FOUNDUPS/science-swarm-hub/blob/bdf0e15f019f83d76fa9cf94b131716bde559350/src/pqn_swarm_hub/detector_bridge.py)
supports an injected runner and otherwise imports the configured detector.
Use that seam with fixed test inputs and independently reproduced artifacts;
do not optimize the submitted metric merely to pass its own threshold.
Package publication/installation, live research participation and settlement
were not verified in that source review. The later isolated baseline below
executes selected tests from the same pinned external source without installing
the package or calling a live detector, FAM service or publication adapter.

### System first, then prove transfer across workloads

1. **System baseline:** R03–R09 establishes current retrieval and one admitted
   real worker artifact before any FoundUp is needed. Record baseline quality,
   cost, latency and allowed effects for the registry-audit procedure.
2. **One retained system improvement:** R10–R15 binds a fitting existing
   proposal producer, fixed independent oracle, accepted artifact, activation,
   forced regression/rollback and a better subsequent invocation. Reuse WRE
   Auto Researcher only where its inspected contract fits. Model AutoResearch
   can separately test economical model assignments for this same task family.
3. **Early-stage transfer:** R20/R23 qualifies Science Hub or another selected
   repository at a pinned commit using isolated real source and test state.
   GotJunk's existing dry-run proof is a candidate starting point. Measure
   whether the *system improvement* transfers; passing a project's tests alone
   does not prove RSI. Keep project-specific improvements labeled separately.
4. **Broaden only from evidence:** repeat across auto-post/PQN/another admitted
   workload with explicit per-ticket budgets. Add bounded teams only when
   measured benefit outweighs coordination and review cost. R24/R25 retain
   independent audit, reward and scoped feedback responsibilities.

No dependency, numerical priority or packet ID is changed by this coverage
addition. Current work-order admission and exact runtime/source evidence still
decide what can execute. The expanded list corrects omissions in the roadmap;
it does not claim that all components are already integrated or RSI-complete.

## Baseline and context preservation checkpoint — 2026-09-13

These are preparatory observations for R10/R15/R20/R23, not an admitted worker
cycle or a promotion receipt. The [machine-readable evidence](../roadmaps/RSI_BASELINE_OBSERVATIONS_20260913.json)
pins the source, selected commands/tests, hashes and rejected candidate. It
does not alter the frozen September 9 audit or any packet dependency/priority.

| Observation | Result | What it establishes |
|---|---|---|
| Registry audit at `bcc877829653997d7df638b7069258a061d04ee1` | Existing `generate_test_registry.py --check`: exit 0, 1,650 registered / 269 quarantined, one wall-time sample of 18.589 seconds. | A reproducible starting observation. Skillz, generator and registry hashes stayed unchanged. One sample is not a statistical performance baseline or an improvement. |
| Existing deterministic M2M compiler on a copied dispatch runbook at the same SHA | 28,223 to 641 bytes; 186 to 14 lines. All eight declared boundary passages absent; the actual shim rejects invalid YAML and removes its stage. | Reject this candidate. Byte/line reduction is not measured model-token savings. |
| Existing M2M shim on a synthetic seven-line reference | YAML gate PASS, but `The worker must not approve its own output.` is absent from the candidate. | YAML parsing does not prove preservation. This is a synthetic counterexample, not a claim that the real runbook passed. |
| Existing compact-prompt fidelity gate | At the baseline it reported PASS when a comma split one stop condition into two. The repaired comparison checks the parsed packet and rejects that loss; 53 fidelity/compatibility tests pass. | A narrow field-preservation defect is repaired in the existing owner. The compact prompt grammar and the reference-YAML compressor are distinct. |
| External Science Hub at `bdf0e15f019f83d76fa9cf94b131716bde559350` | `test_contracts.py`, `test_detector_bridge.py`, `test_persistence.py`: 36 passed in 1.01 seconds; total process wall time 1.714 seconds, one sample. | Existing contracts, injected detector-artifact handling and disposable SQLite persistence execute. No live detector, FAM/publication suite, package install or financial settlement was tested. |

The eight predeclared runbook passages cover ticket/reviewer assignment,
settlement confirmation, signed-binding provenance, actual execution evidence,
non-dispatchable planning, protected project scope, separate 3V roles, and
unchanged registry/quarantine/oracle behavior. The source text and missing
passages are retained in the evidence artifact. Both M2M candidates were
rejected; no source was replaced and no PatternMemory success was recorded.
The production registry `SKILLz.md` was copied unchanged and correctly rejected
by the existing boot/Skillz exclusion.

After the repair merged in PR #1710, the existing OpenClaw/WRE maintenance
controller completed source `5326080d583625aebbc230242117fb7fcf0044a6` and
stopped both owned runtimes. The fixed six-case public retrieval benchmark
then passed: Recall@8 `1.0`, MRR `1.0`, nDCG@8 `0.9939998`, mean latency
`3702.667ms`, p95 `4031ms`; whole invocation `97.102s`, including startup and
cleanup. All query receipts are CURRENT/no-gap at the same generation.
The complete run and deterministic verification receipts are retained in the
dated evidence file above. Exact runtime closure is false in every receipt;
this public regression corpus is not an independently sealed evaluator.
No ranker, query set, threshold, generation-promotion rule or runtime binding
was changed to obtain the pass. These observations do not establish a causal
RSI improvement relative to the historical benchmark or qualify a later SHA.

The [existing M2M owner](../../modules/ai_intelligence/ai_overseer/src/m2m_compression_sentinel.py),
[compile shim](../../modules/ai_intelligence/ai_overseer/src/ai_overseer.py) and
separate [compact-prompt fidelity gate](../../modules/infrastructure/token_efficiency/src/m2m_fidelity_gate.py)
are existing extension points. Holo retrieved the compact gate and its tests;
it must not be recreated or mistaken for a reference-YAML validator. Its stop
condition comparison now includes the parsed packet. Its CTX.HOLO check still
round-trips a separately supplied context object, not context serialized through
the compact packet; this does not authenticate current retrieval.

The next action check at source `7b7a1946171d6105e0e495835dc724683c719ad5`
found 13 false passes among the 14 recognized verbs in plan mode. The compiler
discarded the action and the gate accepted default `IMPLEMENT`. The existing
compiler now carries explicit `A:<action>` and the gate compares compiled,
parsed and decompiled actions plus the actual parsed scope. All 158 focused
fidelity/compatibility cases pass, covering every verb/mode combination and
dropped/changed field rejection. Legacy actionless packets retain their old
reader behavior; older readers that ignore `A` cannot certify action fidelity.
This repairs field preservation, not arbitrary objectives or prose. Static
caller search finds the gate's module export and tests; a generic admitted
worker/evaluator integration is still required. See the extended [dated evidence](../roadmaps/RSI_BASELINE_OBSERVATIONS_20260913.json).

Retrieval for this continuation preserved `HOLOINDEX_AUTHORITY_ROOT_HEAD_MISMATCH`
between task main `7b7a1946` and indexed authority `5326080d`. The existing lexical
bundle returned current checkout context with UNKNOWN freshness/no semantic
qualification. It located the existing gate, compiler and tests; unrelated
agent-market noise and duplicated result arrays were omitted from the working
context. Missing optional module history/test docs were recorded, not replaced
with placeholder modules. No owner startup or inline reindex occurred.

The reference compiler documentation now distinguishes structure and YAML
parsing from unimplemented fidelity checks. Before this producer is
eligible for R15 context, R10 must bind source and candidate bytes to an
independently fixed preservation corpus. Reject omitted or inverted negations,
authority limits, dependencies, references and executable commands; include
valid-YAML counterexamples and stale-source cases. A proposer must not choose
its own required passages, relax the judge or turn a local helper's PASS into
promotion. Keep the original text as the fallback. Do not create another
compression engine to bypass this result.

The next existing R10 owner, `wre_research_evaluator.py`, also accepted invalid
numeric input. A synthetic negative allocation scored `4.116279` against the
valid baseline's `1.042679`, allowing a false simulated improvement. The
repaired evaluator rejects non-finite/boolean metrics, unregistered agent
types, fractions outside `[0, 1]` and totals outside `1.0 ± 1e-9` before
simulation. Its multiplier bounds remain `[1, 5]`. All 26 existing/extended
Auto Researcher tests pass, including the real dry-run validation/restore path
with an injected invalid proposal and model construction disabled. The valid
baseline is unchanged. This closes a numeric-input defect in the existing
simulation oracle; a separately bound evaluator, task-specific schema and
measured real outcome are still required. [Current callable contract](../../modules/infrastructure/wre_core/INTERFACE.md#roc-research-evaluator-and-dry-run-producer).

For the next registry workflow ticket, use the existing production Skillz
verbatim, its generator contract and the selected packet's exact current
references. The full system audit is navigation, not mandatory per-call
context. Fix the input set, oracle, budgets and held-out negative cases before
authoring a candidate. Obtain actual worker/verifier usage and repeated
paired latency measurements only after R06–R09 admission; then compare an
accepted change against the same unchanged registry/quarantine oracle. These
observations do not prove cost savings, G1 admission or G4 retained benefit.

Science Hub's test named `test_real_detector_verdict` also uses its existing
`fake_detector_runner` fixture. Record the runner that executed, not the test
name. All tracked external source bytes stayed unchanged; the source checkout
and test state were separate from the active monorepo/product lanes. A later
transfer experiment must bind both repository SHAs to the same admitted
system-improvement lineage. Passing these project tests alone does not close
R20/R23, authenticate a verifier or establish the PQN hypothesis.

### Execution admission ownership checkpoint — 2026-09-15

Source: `cd532a538720b1c659f4625784032ebfb24ed012`, merged RSI PR
[#1745](https://github.com/FOUNDUPS/Foundups-Agent/pull/1745); both main workflows
passed. WSP 00's software gate passed. Fresh main and 96 open PR heads are
unchanged, with no admission/dispatch source or test owner conflict. Governed
lexical retrieval remains UNKNOWN with an index gap and zero owner attempts;
current Git reads supply source evidence without claiming semantic qualification.

WSP 15 selected **4/5/4/4 = 17/P0**. A reentrant test reproduced an earlier
execution consuming a changed bundle admitted by a later execution. The changed
case failed before repair; the unchanged-bundle control passed. This uses disposable
files and scanner-result doubles, not a live incident or runtime admission.

The existing admission owner now returns `(ok, message, fingerprint)` through
`admit_runtime_skill(...)`, with `None` on failure. The fingerprint comes from
that invocation's cached or fresh verdict, never a later cache lookup. The
existing `ensure_runtime_skill_safety(...)` preserves its two-value signature
and result by forwarding to the same implementation.

The coordinator keeps this value in its existing execution call and passes it
explicitly to the registered executor. It no longer stores/reads a shared skill-name
fingerprint map. Missing explicit evidence rejects; changed bytes reject through
the existing capture/manifest guard. Cached success/failure and a second admission
finishing before the first returns retain their own fingerprint results. No new
context class, module, skill, test file or admission authority is introduced.

Validation: **172 passed / four existing link-related skips** across seven
connected files, including **71 passed / one skip** in the three focused files.
Six cases extend the existing suites. Original test definitions remain; two
receipt assertions/mocks follow the new private contract. Identical `_Libido` and
`_Memory` helpers are reused from their existing test owner. Eight manifest tests
and 15 RedDog fast groups pass; registry remains current at 1,650/269.

The admission owner grows 197→214 lines. Coordinator file/class shrink
1,165→1,149 and 1,047→1,032; its 250-line execution method does not grow.
Root test files remain 574/581 lines and the nested test file stays 436. Existing
size debt is not increased and no exemption changes. Exactly two runtime hashes
and both existing pins change within the unchanged 1,400-member package.

Fresh WSP 15/WSP 97 removes this reproduced handoff defect. The next eligible
action is **OpenClaw workspace cache content/policy ownership, 3/5/4/4 = 16/P0**.
Its existing permission-policy owner returns by TTL before checking current content
or policy. Retrieve wardrobe/manifest fixtures and reproduce the gap before repair;
reuse the current owners where their contracts fit. Equal-ranked R11 acceptance
and reader work retain their write-authority and unanswered 012 policy dependencies.
Higher-ranked RedDog work remains externally owned; Holo/MCP, worker, independent
execution/promotion and deployment qualification keep their existing blockers.

The fingerprint is local supply-chain evidence, not an independently authenticated
permission or revocation lifetime. Whole-coordinator concurrency, current authority
composition and retained benefit remain unproved. Exact queue, commands, source/test
fingerprints and skipped IDs: `execution_admission_ownership_continuation_20260915`
in the existing baseline. All packets remain non-dispatchable. Production RSI remains
incomplete; re-observe again after closure.

### Scan-report ownership checkpoint — 2026-09-15

Source: `8682d569b1022f35fd357af6b3b20e4b5ce52a7e`, merged RSI PR
[#1744](https://github.com/FOUNDUPS/Foundups-Agent/pull/1744); both main workflows
passed. WSP 00's software gate passed. Fresh Git and ownership reads retain
96 unchanged open PR heads with no scan-source/test owner conflict. Governed
lexical retrieval remains UNKNOWN with an index gap and zero owner attempts;
direct Git reads establish the source used here, not current semantic qualification.

WSP 15 selected **4/5/4/4 = 17/P0**. The existing scanner tests reproduced
12 failures: an unsafe or missing report could consume another call's clean
report, a clean call could consume unsafe findings, and interrupted scans left
working evidence behind. This is a disposable reproduction, not a live incident.

The existing bridge scanner owner now creates a private temporary directory
for each invocation, including scanner TMP/TEMP. It computes the verdict from
that private report, then atomically replaces the existing latest diagnostic
file. Normal returns, timeouts, process errors and Python cancellation clean
only that call's workspace. Allocation/publication failures return a failed scan.
The public signature and result fields are unchanged. `report_path` names a
mutable latest diagnostic, can be absent, and is never immutable per-call evidence.
Hard process termination may leave an isolated directory; crash scavenging and
hostile-filesystem isolation are not established by this change.

Validation: **166 passed / four existing link-related skips** across seven
connected files, including **40 passed / one skip** in the scanner suite.
Two independent Python processes and reentrant callers retain their own verdicts.
Scanner output is injected; no live provider, scanner or FoundUp is used.
Eight manifest tests and all 15 RedDog fast groups passed. An initial packaging
run caught pins read before asynchronous manifest generation completed; the logs
are retained and final checks passed after regeneration/pin ordering was corrected.

The source is 394 lines (was 370); the test file is 668 (was 665). Reused setup
keeps all 27 original test/helper definitions and 56 unchanged assertions. One
TMP assertion follows the private-directory contract with added containment and
cleanup checks. No module, test file, skill, registry entry or size exemption is
added. The 1,400-member runtime manifest changes one source hash and both existing
digest pins; the test registry remains current at 1,650/269.

Fresh WSP 15/WSP 97 removes this local report-ownership defect and selects
**per-execution fingerprint handoff, 4/5/4/4 = 17/P0**. The coordinator still
stores admission by skill name and dispatches from that shared map; retrieve
existing execution-context evidence and reproduce interleavings before repair.
The adjacent OpenClaw workspace cache returns by TTL before current content/policy
checks; record that existing-owner gap at **3/5/4/4 = 16/P0** for later work.
Higher-ranked RedDog work remains externally owned; independent execution,
current Holo/MCP, worker and deployment qualification keep their existing blockers.
R11 acceptance and the unanswered 012 reader-policy decision remain separate.

Exact queue, source/test fingerprints, commands, skipped IDs, failure history and
evidence are in `scan_report_ownership_continuation_20260915` in the canonical
baseline. Planning packets remain non-dispatchable and production RSI remains
incomplete. Re-observe main, ownership and checks again after sprint closure.

### Admission cache ownership checkpoint — 2026-09-14

Source: `cfe510f4198de3d1339be6a124b2f529d3d99c79`, merged RSI PR
[#1743](https://github.com/FOUNDUPS/Foundups-Agent/pull/1743). Its main CI and
CodeQL passed. WSP 00's software gate passed; the 96 open PR heads and source
owners were unchanged. Holo supplied required module documents with UNKNOWN
freshness/index gap; direct current Git reads are explicitly degraded navigation.

Canonical WSP 15 selected existing cache ownership **4/5/4/4 = 17/P0**.
Eight regressions failed before repair: old successful admission survived a
pending/failed refresh, different scan severity reused the same result, entries
were unbounded, and removed scan ownership could be republished.

The existing cache owner now reserves a pending slot before scanning. Within a
shared mapping, another request for that directory returns blocked while the
scan is pending. Refresh removes the old admission immediately. Only the same
reservation may publish; exceptions and cancellation remove its pending slot.
Cache keys bind severity as well as directory and exact bundle fingerprint.
The coordinator passes its configured severity to the fingerprint reader.

A short-held module lock protects mapping operations; scanner calls run outside
it. The mapping retains at most **128 entries**, evicting the oldest completed
entry first. Pending entries are never evicted; exhausted pending capacity
returns blocked. Different directories can scan concurrently when space exists.
This does not serialize separate cache owners/processes or make raw concurrent
mapping mutation safe. Legacy cache keys miss and rescan.

Validation: **148 passed / four existing link-related skips** in seven connected
files, including **20 passed / one skip** in the focused admission file and all
23 coordinator tests. The selections overlap. Eight manifest tests and all
15 RedDog fast groups passed. All 23 original function definitions and 32
assertions remain. Cache source grows 168→197 lines; the coordinator remains
1,165 lines with its inherited class unchanged at 1,047. The test file is 545
lines. Exactly two of 1,400 runtime hashes and both existing pins change; the
registry stays current at 1,650/269. No new module, test file or exemption.

Fresh reconciliation retains the external RedDog audit's extension decomposition
20/P0 and closure/conversation work 19/P0 with that owner. Its broader current-Holo
qualification 19/P0 consolidates the earlier narrower navigation 16/P0; the existing
maintenance/runtime blocker remains. Independent execution/promotion 19/P0,
MCP/worker 18/P0 and Chroma 17/P0 still require their current owners and admission.

The next eligible local action is **scan-report ownership, 4/5/4/4 = 17/P0**.
`_scan_report_dir()` keys the report directory only by fingerprint; the bridge
unlinks and reads `openclaw_skill_scan_report.json`. Independent mappings/callers
can still target that path. Reproduce this through the existing scanner tests
before repair; no live corruption or substituted verdict is claimed. Equal-ranked
per-execution fingerprint handoff follows because it consumes this scan evidence.
R11 acceptance/read policy 16/P0, worker lifecycle 14/P1 and researcher durability 13/P1
retain their separate dependencies. Evidence: `admission_cache_ownership_continuation_20260914`
in the canonical baseline. All planning packets remain non-dispatchable;
production RSI is incomplete. Re-observe again after closure.

### PatternMemory connection ownership checkpoint — 2026-09-14

Source: `477cde2b80f2171e05343b398e4a73f7503a9735`. Prior RSI PR
[#1742](https://github.com/FOUNDUPS/Foundups-Agent/pull/1742) is merged as
`cc2ef5d8023b5c88669143d25a482148482a75d7`; its main CI and CodeQL passed.
The intervening RedDog identity/CLI change is separately owned. WSP 00's software
gate passed. Holo retrieval remains explicitly degraded (UNKNOWN/index gap);
current Git source and required module/test documents supplied the evidence.

Canonical WSP 15 selected the existing PatternMemory ownership item at
**4/5/4/4 = 17/P0**. A real SQLite commit denial leaves a pending proposal:
the second default instance could read, commit, roll back or close its owner's
connection. Foreign-thread operations also succeeded; closing one worker broke
the other. The 17-case reproduction had **13 failures and four explicit-path
controls passing** before repair.

The existing constructor now creates an independent connection for every default
or explicit-path instance. SQLite's creating-thread check is retained. Construct,
use and close the memory handle inside its owning worker. Sharing a database path
still shares committed records, while each handle owns its transaction and close
lifecycle. A foreign-thread call raises `sqlite3.ProgrammingError`; this deliberately
rejects the formerly unguarded use. Schema and all other storage methods are unchanged.

**41 focused tests and 206 connected tests pass** (overlapping selections), plus
8 manifest tests and all 15 RedDog fast groups. All original 24 test/fixture
definitions and 55 assertions remain. The source shrinks 1,294→1,279 lines and its
inherited class 1,164→1,149; the test file is 569 lines with no grown existing class.
The 1,400-member manifest changes only PatternMemory's hash; both existing pins
are refreshed. Registry remains current at 1,650/269. No new module or exemption.

Fresh WSP 15/WSP 97 reconciliation selects **WRE admission-cache ownership**:

| Action | C/I/D/Im | Score | Current next step |
|---|---|---|---|
| Independent execution/verification/promotion | 5/5/4/5 | 19/P0 | Blocked on independent runtime admission. |
| Integrated MCP qualification; WRE/OpenClaw/Hermes worker | 4/5/4/5 each | 18/P0 each | Existing owners and current signed job/model/runtime qualification. |
| Chroma deployment | 3/5/4/5 | 17/P0 | Existing deployment owner and qualification. |
| **WRE admission-cache ownership** | **4/5/4/4** | **17/P0** | Retrieve current tests; reproduce overlapping cache publication and assess bounded eviction. |
| R11 memory acceptance contract | 4/5/3/4 | 16/P0 | Existing write-authorization and independently bound transaction participant remain unresolved. |
| Response-read authorization; current semantic retrieval | 4/4/4/4; 3/5/4/4 | 16/P0 each | Pending 012 reader policy; governed Holo owner qualification. |
| Protected FoundUps; memory worker lifecycle | 3/4/4/3; 3/4/3/4 | 14/P1 each | Preserve external ownership; later inspect handle disposal/restart/handoff. |
| Auto Researcher process/volume durability | 4/3/3/3 | 13/P1 | Later disposable failure fixtures. |

The existing `_wre_skill_scan_cache` and `_scan_and_cache()` mutate a caller-supplied
mapping without a synchronization or total-entry bound. The roadmap already names
this gap; no live race is claimed. Thread-confined storage does not make the whole
orchestrator concurrently safe. Same-instance multi-call transactions, handle
restart/disposal, atomic R11 acceptance and independently admitted production RSI
remain open. Evidence and exact execution contract: `pattern_memory_ownership_continuation_20260914`
in the existing baseline. All packets remain non-dispatchable. Re-observe at closure.

### Research run isolation checkpoint — 2026-09-14

Source: `9b056d641442022022925bb2ad4b934f621298e3`, merged PR
[#1740](https://github.com/FOUNDUPS/Foundups-Agent/pull/1740); its main CI and
CodeQL passed. WSP 00's software gate passed. Governed Holo lexical bundles name
the clean owned source; UNKNOWN freshness/index gap remains navigation evidence.

R11-B contract tracing found the existing `canonical_pattern_memory_admission_identity()`
and its full record digest. Reuse it. The root outcome capability reserves/commits
signatures; the protected-use oracle binds signer grants and signing-request
digests. Neither currently composes the PatternMemory transaction. Resolve the
existing WRE write-authorization and participant binding before wiring acceptance;
unsigned metadata and read/signing capabilities are not a substitute. No new grant
architecture or activation path is chosen here. R11 remains partial.

WSP 97 reconciliation exposed an independent executable defect in the existing
Auto Researcher: overlapping invocations reused one working filename and TSV log.
Canonical WSP 15 scored its repair **3/4/4/4 = 15/P1**. Five failure cases reproduced
the collision, target/log aliasing and mkdir-before-rejection behavior.

`WREAutoResearcher(..., results_dir=parent)` now allocates a unique `run-*` child
under that parent (or the existing default temp parent). Its `results_dir` is the
actual run directory, `working_target_path` is `target/<original basename>` inside
it, and `results_path` names its `results.tsv`. Initialization reports that path.
Output parents resolving inside `REPO_ROOT` reject before mkdir. Cleanup restores
only that run's target; original templates and other run logs remain separate.

**35 tests pass** in the existing suite: four added cases plus the original 31,
with all 47 original assertions preserved. Three setup/path definitions now use
the actual run attributes and a disposable fake repository. Source/test files are
466/475 lines; the inherited researcher class shrinks from 316 to 304 lines.
Registry remains current at 1,650/269. These files are outside the unchanged RedDog
runtime manifest, so package checks were not repeated. Tests disable model
construction and use real files/concurrent threads. Process death, hostile storage,
production authority and independently measured RSI benefit remain unproved.

Fresh re-observation adds the existing WRE roadmap's **PatternMemory transaction
ownership, 4/5/4/4 = 17/P0**, as the next eligible local investigation. Its default
instances share a SQLite connection created with `check_same_thread=False`; that
flag is not transaction ownership. Reproduce interleaving in disposable databases
and inspect existing connection owners before editing. No live corruption is claimed.
This candidate outranks the remaining 13/P1 Auto Researcher durability work; the
previous next item does not automatically win. Exact ranking, source hashes, test
commands and boundaries are in `research_run_isolation_continuation_20260914` in
the existing baseline. All packets stay non-dispatchable; re-observe after closure.

### Activation recovery checkpoint — 2026-09-14

Source: `21afc9108fec741ec883efacc47e542dc2461a7b`, merged PR
[#1739](https://github.com/FOUNDUPS/Foundups-Agent/pull/1739); its main CI and
CodeQL passed. Fresh canonical WSP 15 ranks existing R11-B **4/5/3/4 = 16/P0**.
WSP 97 closes the earlier visibility guard and reuses its authority store.

`activate()` now reconciles a lost commit acknowledgment or identical competing
activation against the original envelope digest and current accepted memory.
Only revision conflicts can cause another commit, bounded to three attempts.
It preserves unrelated state and original evidence; missing/substituted evidence,
memory disagreement and unreadable state reject. Cancellation propagates.
This is authority-view recovery, not the memory acceptance transaction.

The 23 new cases reuse the existing adversarial suite and real disposable-store
fixtures: 13 initially failed; **204 connected tests, 8 manifest tests and 15 fast
groups pass** after repair. Original test definitions remain unchanged. Source/test
files are 306/416 lines. The 1,400-member manifest changes only this runtime hash
and its existing pins. An initial pin edit introduced CRLF; restoring required LF
bytes resolved the package rejection. Current registry remains 1,650/269.

**R11-B acceptance decision contract — design only.** Keep the decision with the
existing sink/PatternMemory transaction; the JSON authority ACTIVE state is a
recoverable view. No new coordinator, store or activation flag is introduced here.

| Boundary | Required behavior before production activation |
|---|---|
| Prepare | Preserve the exact signed envelope and staged memory bytes outside successful recall. Bind full record/envelope digests, work lineage, memory participant and independent current write authority. |
| Accept | Under the current protected write-authority lifetime, commit the decision and accepted `skill_outcomes` row in one SQLite transaction. `store_outcome()` commits itself; calling it before a separate decision write is insufficient. |
| Recover | After acceptance, repair the authority view against the same decision without repeating the memory effect, signature or timestamps. Retain and reject conflicting winners. |
| Read | Generic successful-pattern and direct SQL readers do not consult JSON authority. Never expose their accepted row before its transaction commits; Memex still applies current key, expiry, revocation and one-use checks. |

Existing owners: `reddog_verified_pattern_memory_sink.py`, `pattern_memory.py`,
`reddog_resident_queue_pattern_memory_admission_handler.py` and
`foundup_memex_verified_outcome_runtime_store.py`. The adjacent architect FIX
publisher supplies a recovery pattern, not interchangeable bound participants.
The next eligible local action remains **R11-B memory acceptance contract, 16/P0**:
resolve the existing purpose-specific write-authority/protected-use binding before
changing the sink transaction. A readiness marker, worker-supplied receipt or Memex
read capability cannot grant memory writes. R11-C/D and both production factories
remain closed. Composed process/volume recovery and retained benefit are unproved.

All 96 open PR file lists were inspected: no outcome-source/test owner collision;
PR #1680 shares only generated compatibility surfaces in this source slice and
remains untouched. Fresh source/owner ranking, exact commands, fingerprints and
limits are in `activation_recovery_continuation_20260914` in the existing baseline.
The pending 012 reader-policy question and separate AutoPost/product ownership
remain boundaries. All 26 packets and six substeps remain non-dispatchable;
re-observe and rescore after owned closure.

### Accepted-memory visibility checkpoint — 2026-09-14

Source: `916d81118bf37d8ba45b13ba2af9ec7d59d1b9c7`, merged PR
[#1738](https://github.com/FOUNDUPS/Foundups-Agent/pull/1738); its main CI and
CodeQL runs are verified successful. Fresh WSP 15/WSP 97 selected existing R11-B
**4/5/3/4 = 16/P0** after current source, ownership and dependency reconciliation.

The current composed regression failed: a real durable authority envelope became
readable after an injected memory activation failure. The existing
`AuthorityRuntimeVerifiedOutcomeStore` now accepts an explicitly configured
`accepted_outcome_source`. Its existing `load_verified_outcome(record_id)` method
must return the exact canonical accepted record before activation, after a new
authority commit, and at every consumable envelope read. Missing, changed or
unreadable records reject. Staged memory and readiness markers do not satisfy this
check. Cancellation propagates; exact publication history remains retryable.

The production publisher/reader factories remain unbound and therefore closed
for activation/consumable reads. Supplying a source object grants no authority;
current admitted composition must bind the correct participant. This guard is a
prerequisite for recoverable acceptance, not a cross-store transaction or a change
to every direct PatternMemory consumer. No production sink activation was added.

Validation: **181 connected Python tests passed**, including 64 runtime-authority
cases; **8 manifest tests** and **15 fast extension groups** also passed. One
initial fast-tier invocation lacked the worktree dependency-root setting; the
existing qualified environment resolved it without installation or a relaxed
guard. The runtime file is 285 lines and its existing test suite is 927 lines.
The 1,400-member manifest changes only this runtime hash and its two existing pins;
registry 1,650/269 remains current. Fixtures use real disposable JSON/SQLite
stores, digest-signature doubles and injected failures; no live admission proof.

Fresh re-observation closes this exposure guard and retains **R11-B recoverable
acceptance decision, 16/P0**, as the next eligible local work. The handler still
has separate activation callbacks and no factory binds an admitted participant;
reuse those owners and the existing adjacent two-phase publication pattern to
establish fault/retry behavior before activation. Higher runtime dependencies,
read-policy clarification and external product ownership remain separate. The
complete ranked queue, commands, source fingerprints and limits are in
`acceptance_visibility_continuation_20260914` in the existing baseline. All packets
and substeps remain non-dispatchable; re-observe again after owned closure.

### Competing-process response checkpoint — 2026-09-14

Source: main `35eb1e863b7ab73024f6d430f9b116bfeebd49d7`, following merged
PR [#1737](https://github.com/FOUNDUPS/Foundups-Agent/pull/1737). That merge's CI
and CodeQL runs are both observed successful. This continuation closes the
existing **15/P1** full-response process-race validation scope.

Two spawned processes now exercise identical and conflicting signed responses
through the existing root handler and real disposable stores. Conflicting
responses yield one winner; identical responses are idempotent. Reopening and
retrying preserves the winner's exact bytes, mirrored terminal digest and consumed
authorization. Distinct child PIDs, coordinated start and clean exits are checked.
The old bare-reservation test reuses the existing store factory while retaining
eight attempts/four workers; 64 other definitions remain AST-identical.

Validation: focused **7 passed**, then full service suite and three unchanged size
guards **138 passed / one Linux-only skip in 76.65s**. Counts overlap. The test
file remains 1,497 lines; registry 1,650/269 is current. No runtime source, manifest,
wire contract, new file or size exemption changed. This Windows fixture injects
peer/ownership decisions; it does not prove privileged Linux service behavior,
physical-volume failure or every possible process schedule.

Fresh WSP 15/WSP 97 reconciliation promotes the existing **R11-B recoverable
acceptance/visibility** substep to **4/5/3/4 = 16/P0**, the highest eligible
local source action. Current `_activate_published` still activates authority
before the memory sink; its existing failure test checks sink records using a
fake publisher. The earlier composed counterexample remains dated evidence.
First reproduce it against current real disposable stores in the existing tests,
then establish a recoverable decision through the existing owners. Do not merely
reverse callbacks or enable the production sink. This work does not depend on
granting response-read permission; live activation retains its separate gates.

| Work after this local closure | C/I/D/Impact | WSP 15 | WSP 97 disposition / next action |
|---|---|---|---|
| Independent execution/verification/promotion/activation | 5/5/4/5 | 19/P0 | Current independent runtime admission remains blocked. |
| Integrated FastMCP/MCP migration | 4/5/4/5 | 18/P0 | Local preflight exists; current owner/live lifecycle remains required. |
| WRE/OpenClaw/Hermes worker | 4/5/4/5 | 18/P0 | Reuse adapters; changed signed work/model/runtime admission is required. |
| Chroma deployment qualification | 3/5/4/5 | 17/P0 | Runtime owner/deployment dependency; no exposure inferred. |
| R11-B acceptance and visibility | 4/5/3/4 | 16/P0 | **Selected:** reproduce composed failure in existing tests; recoverable agreement before activation. |
| Authenticated response read | 4/4/4/4 | 16/P0 | Eligible-reader decision remains pending; no default permission. |
| Current semantic retrieval | 3/5/4/4 | 16/P0 | Governed owner qualification remains required; lexical UNKNOWN is not semantic proof. |
| Protected eSingularity work | 3/4/4/3 | 14/P1 | External ownership; preserve product work. |
| Existing AutoResearcher process/volume durability | 4/3/3/3 | 13/P1 | Later eligible disposable fixtures; ordinary Python-exit restore is already covered. |

The earlier ranking omitted R11-B as a separate authorable action while focusing
on R11-A. This re-observation corrects that omission without creating a packet.
No matching open PR currently owns the inspected root, acceptance or researcher
source paths; all runtime packets/substeps remain non-dispatchable. Re-observe
again after owned review/closure. Exact source, tests, ranking and limits are in
`process_race_continuation_20260914` in the existing baseline observations.

### Writer-process recovery checkpoint — 2026-09-14

PR [#1736](https://github.com/FOUNDUPS/Foundups-Agent/pull/1736) merged as
`18981983c1935bfed55ca8703b05629d2b9634ad`; its exact-head checks and subsequent
main CI/CodeQL succeeded. This cycle adds four cases to the existing root service
suite, using its real signed-record, SQLite and atomic-store fixtures.

An independently spawned writer exits normally, or uses `os._exit` after payload
persistence, after the primary terminal write before the witness, or after the
accepted reply is built. No Python cleanup runs on those three abrupt exits.
The parent confirms the exact exit code and both pre-recovery checkpoints, reopens
the existing stores, and retries the same signed request twice. Both mirrors reach
the same terminal digest, exact response bytes are preserved, and the consumed
authorization cannot be reserved again. The child receives public descriptor,
snapshot and signed-request data; no new outcome signing is needed in that child.

Validation: **136 passed / one Linux-only skip in 71.44s**, including the full
service suite and three unchanged size guards. The first run had four failures
from a misplaced test assertion; it was restored to its original case. All 64
previous definitions remain AST-identical. The file is 1,497 lines; no runtime
source, manifest pin, skill, module or new test file changed. Registry stays
1,650/269. Exact IDs, command, environment and hashes are recorded in
`process_exit_continuation_20260914` in the existing baseline.

This proves the selected local writer-process exits. It does not prove physical
volume/power failure, a privileged Linux socket service, competing full-record
processes, production runtime admission or retained learning. Peer/UID decisions
remain injected; the production read RPC is still absent.

**WSP 97 reconciliation:** read authorization remains **16/P0**, but the broad
prior `ELIGIBLE_LOCAL_AUTHORING` designation lacked an eligible-reader policy.
Existing signing, `get_secret`, and conversation-read grants do not establish it.
012 has been asked whether readership is limited to the current original signer
or also admits separately authorized recovery agents. That decision is pending;
elapsed time supplies no policy or authorization.

**Re-scored next action:** competing-process full-response commitment/recovery,
**4/4/3/4 = 15/P1**, using existing full-record thread and process-reservation
fixtures. Single-writer exit recovery leaves the outstanding queue. Higher runtime
and model items remain separately gated. Re-observe after closure, including any
012 policy answer. All 26 planning packets and six R11 substeps stay non-dispatchable.

### Root-record readback checkpoint — 2026-09-14

Source: merged PR1735/main `c7e2272fb555d0aef2657b94f142c9d7c7fbbb3d`;
its exact merge CI and CodeQL succeeded. Fresh WSP 15 retains readback at
**4+4+4+4 = 16/P0**, ahead of later eligible recovery fixtures. The nine-row
reassessment, unchanged dependency PRs/alerts and absence of competing root-owner
PRs are recorded in `root_record_read_continuation_20260914`. Higher runtime,
model and independent activation candidates still require current admission.

The smallest local prerequisite is now
`RootVerifiedOutcomeAuthorityState.load_committed_response_for_root(*,
expected_binding, expected_record_digest, expected_generation, now_epoch) -> bytes`.
It reuses the existing root lock, installation/ownership checks, fixed pending
store, bounded snapshot parser and signature/context validators. Before returning
the exact bytes, it requires the record's generation to match both the supplied
pin and current mirrored generation, and the authorization marker to be sequence
2 with the complete record digest. The pending selection must also match. The
original descriptor/grants must remain valid at the supplied current time.

Healthy repeated/reopened reads preserve the stored payload and terminal state;
one missing mirror uses the already-validated deterministic recovery path. Pending
or unavailable bytes, a valid but differently selected response, wrong pins,
non-integer generation, expired authority, rotation and conflicting state reject.
The method adds no signing call, reservation reset, caller-selected path or grant.

**Storage integrity is not read authorization.** A separately authenticated
current read admission must precede any external disclosure. The existing root
protocol/client/router remain unchanged, and a proposed read RPC still rejects.
Do not reinterpret conversation/Principal Memex read capabilities or WSP 71
`get_secret` grants as permission to disclose these records. Cross-generation
recovery, expired-record recovery and publisher integration remain separate.

Validation: a proposed-API control failed with `AttributeError` before the new
method existed; it is not an inherited production defect. The 30 new cases pass
in the existing service suite. Nine connected suites and three unchanged size
guards pass **348 tests / one Linux-only skip in 133.65s**. The source grows by
23 lines to 675; the service test file is 1,441 lines and reuses existing fixtures.
Runtime membership remains 1,400 with one changed source hash; registry remains
1,650/269. Packaging and exact commands/fingerprints are in the existing baseline.
Windows peer/ownership checks remain injected; no privileged Linux process or
physical-volume recovery, runtime activation or retained benefit is claimed.

**Re-scored next action:** purpose-specific current read admission and the
existing service/client route, **16/P0**. The local storage-read prerequisite is
removed from outstanding work. Re-observe current authority/source/ownership
before that slice; this method, its supplied pins and historical signatures
cannot mint permission. The state owner is at its existing 675-line ceiling;
future changes must preserve the guard. All 26 packets and six R11 substeps remain
non-dispatchable, and R11/G4/production RSI remain incomplete.

### Mirror restoration checkpoint — 2026-09-14

**Remote closure:** [PR #1734](https://github.com/FOUNDUPS/Foundups-Agent/pull/1734)
merged at `7f4f49b79692a1aa6484544c4e46115fe6690027` on 2026-09-14 06:07:08 UTC.
Its exact head `4f4e466f4151eb06676b60394a98a6cfb37c7d24` passed all ten reported
checks; GitHub reported no required-check set and no independent review. All
18 owned Git blobs match the merge, and the 13 incoming YUMORI paths are preserved.
The current selection is now based on post-merge observation, not pending PR
closure. WSP 15 was reapplied: the merged local repair leaves the queue; current
dependency alerts/PRs and runtime-admission dependencies do not change the remaining
scores. Readback remains **16/P0**, with its absent route confirmed in the existing
root protocol/service/router. Its next bounded step is to bind a fresh read request
to current authorization, exact record/context and terminal state using those
owners and their existing tests. A historical signing grant supplies no read grant.
See `merge_closure` and `post_merge_reobservation` under this checkpoint's existing
baseline key for separate local, exact-head CI and merge-CI evidence. This closure
adds no runtime implementation, service activation or retained-learning claim.

Base: PR1733/main `84e72cd55442a7cbe04e834642269d929b90e362`; exact merge CI and
CodeQL succeeded. Fresh ownership review found no open PR on the two selected
source owners or their closest tests. WSP 15 selected local mirror restoration
at **4+5+4+4 = 17/P0**; the higher migration/worker/activation candidates remained
without current admission. No packet order supplied an automatic assignment.

`SqliteMonotonicAuthorityStore.restore_missing_from_witness(binding_digest, *,
witness: SqliteMonotonicAuthorityReader, expected: ProposalReplayHighWater)`
reuses the existing readonly reader and identity checks. It requires the exact
reader class, the same repository context and disjoint storage roots; the source
must contain the exact expected checkpoint. Within a destination `BEGIN IMMEDIATE`
transaction it rechecks destination metadata and the source, then inserts only
when missing. An identical destination is an idempotent no-op; any other existing
checkpoint rejects. It verifies both stores again after commit. Exceptions before
commit roll back; an exception after commit can leave exact copied state and must
not be interpreted as acknowledgment. Retries revalidate current state.

The two missing-side branches of `RootVerifiedOutcomeAuthorityState._current()`
now call that operation under the existing confined root lock. Existing principal,
installation, peer, grant and generation checks remain with their current owners.
The generic `advance()` and readonly reader implementations are unchanged: normal
writes still require None → 1 or exact +1. No intermediate history is synthesized.
The store primitive supplies no grant, readback API or runtime admission by itself.
Its caller must serialize mirror use; it is not a cross-volume atomic transaction.

Tests reopen an exact configured store after its database file is lost, then
restore either side at sequences 1, 2 and 5. V1 and v2 commitment retries retain
the original terminal state. Corrupt identity, stale/wrong checkpoint, overlapping
domains, foreign repository context, conflicting destination, cancellation,
source changes and competing restorations reject or preserve the exact winner.
Loss of both mirrors still fails service use; this change cannot reconstruct
unavailable signed response bytes. The payload remains a separate single copy.
Physical volume failure and privileged Linux service recovery need later proof.

Validation: the expanded pre-change recovery test had **4 failures / 2 passes**,
reproducing the sequence-2/5 defect in both directions. Focused validation passed
136 with one skip. Final connected selection: **318 passed / one Linux-only skip
in 113.80s**, including three unchanged size guards. Packaging passed 8 manifest
tests in 68.57s and 15 fast groups in 3,804ms. The fast harness first rejected a
default C: temporary path, then CRLF in the edited JavaScript pin; setting the
required O: temp root and restoring LF resolved both without changing a guard.
Runtime membership remains 1,400; exactly two source hashes change. Test registry
remains 1,650/269. Source is 450/652 lines; interface/guard ceilings are unchanged.

**Re-scored next action: independently authenticated response readback, 16/P0.**
The local missing-mirror implementation is removed from outstanding work.
Higher candidates remain blocked: independent execution/promotion/activation
19/P0; integrated MCP migration and admitted WRE worker 18/P0; Chroma deployment
qualification 17/P0. Semantic qualification is 16/P0 under its existing owner.
Local process/volume recovery qualification is 15/P1, protected product observation
14/P1, and AutoResearcher durability 13/P1. Readback wins as the highest eligible
local action after the new evidence/ownership review. Use the existing record,
root protocol/client/service and current authorization owners; a digest or
historical signing grant cannot create current read authority. Re-observe again
after closure. Normal v2 signer/publisher wiring, readback, whole-operation
deadlines, independent activation and retained benefit remain open; R11/G4 and
all 26 planning packets/six R11 substeps remain incomplete/non-dispatchable.

### Dependency qualification checkpoint — 2026-09-14

Source: merged PR1732/main `1173d1ab5e4af8a0e3cbe5381bcd30cf0e865ac3`.
Its exact CI/CodeQL runs succeeded. WSP 97 reuses the
[existing MCP assumption audit](../../modules/infrastructure/foundups_mcp_bridge/docs/clarity/REDDOG_CHATGPT_HOLO_QUERY_BUNDLE_MCP_ASSUMPTION_AUDIT_20260821.md#6-dependency-qualification--2026-09-14),
PR1526/1525, launcher pin checks and existing snapshot tests. Production source,
pins and runtime admission are unchanged; the candidate venv is a disposable test.

The FastMCP-only upgrade fails dependency resolution. The paired quartet resolves
and passes 25 existing MCP tests in a disposable venv. The query interpreter passes
38 launcher/MCP/snapshot tests; these include the same 25 MCP cases. Both runs
deselect the two fixed-port service tests. Existing code uses direct MCP tool
registration and immutable readonly query snapshots; no affected OpenAPI/Chroma
server setup was found in the bounded source/configuration search. This does not
establish deployment exposure or close the three manifest alerts. Both one-line
PRs also omit the intentionally exact `MCP_RUNTIME_VERSIONS` contract.

**Local qualification is complete; runtime migration is not.** Reconcile both PRs,
the launcher pins, admitted replacement bytes and owned live lifecycle before
changing the shared runtime. Chroma has no first patched version in the observed
alerts. Preserve current services and the separate AutoPost/product lanes.

| Re-scored action | C/I/D/Impact | WSP 15 | WSP 97 disposition / next step |
|---|---|---|---|
| Independent execution/verification/promotion/activation | 5/5/4/5 | 19/P0 | Blocked on current admission and independent evidence; no dispatch. |
| Integrated MCP migration; admitted WRE worker | 4/5/4/5 each | 18/P0 each | Existing owners/contracts; runtime/model admission not established. Qualified package resolution is not activation. |
| R11 authenticated restoration of a missing later-sequence mirror | 4/5/4/4 | 17/P0 | **Selected local authoring.** Extend existing root authority/store owners and closest tests; preserve generic CAS monotonicity. |
| Chroma deployment qualification/mitigation | 3/5/4/5 | 17/P0 | Runtime-owner dependency; source search cannot establish current live exposure. |
| R11 independently authenticated readback; current semantic retrieval | 4/4/4/4; 3/5/4/4 | 16/P0 each | Readback follows recovery; semantic qualification stays with the governed owner. |
| Protected eSingularity observation | 3/4/4/3 | 14/P1 | Separate owner; no product edits. |
| Existing AutoResearcher process/volume durability | 4/3/3/3 | 13/P1 | Later eligible local fixtures. |

The previous dependency preflight is removed from outstanding executable work.
Mirror restoration wins after the new eligibility review, not because it was the
previous runner-up. Its surviving witness must be authenticated before restoring
a missing marker; do not loosen None → 1 CAS or synthesize intermediate history.
Re-observe and rescore again after this checkpoint closes. Production RSI, R03/R04,
R11/G4 and all planning-packet admission remain incomplete.

### Full-record commitment checkpoint — 2026-09-14

Base: PR1731/main `b2ae1e159c22bd9de67cfef8eb4bb062e5a517f8`.
Fresh WSP 15 selected R11-A terminal commitment at **4+4+4+4 = 16/P0**.
The prior recursion policy is merged and current-main CI passed; no open PR
claimed these source files. This is authorized isolated local authoring, with
disposable stores/signatures. It supplies no independent runtime admission.

The existing root protocol/service/client now support exact canonical **v2
`COMMIT_RECORD`** requests and responses. V1 parsers, wire fields and proof domain
remain separate. V2 covers the complete immutable response record, its externally
supplied digest, reservation/request context and a domain-separated current E0
signer proof. The normal root router reaches the same current descriptor,
owner/state binding, kernel peer, grant, revocation, expiry and signer checks.
The inner signing event must also match the exact outer reserved request.

`commit_pending_response()` reuses the pending writer under the existing root
lock. It validates current generation and exact reservation, pins the record in
both mirrors, persists and verifies exact bytes, then commits sequence 2 with the
**full record digest** as its revision. The standalone pending method still
leaves sequence 1 reserved and rejects terminal state. A competing valid response
cannot replace the selected winner; v1 and v2 terminal states cannot substitute
for one another. Exact acknowledgment retries revalidate current authority and
stored bytes. Caller-retained exact bytes can repair a missing payload file;
digest-only state cannot reconstruct that payload or authorize a read.

`commit_service_response_record_proof_input()` bounds the entire enclosing
message before proof signing; `commit_service_response_record()` performs one
root-authenticated exchange and requires an exact v2 acknowledgment. There is
no hidden transport retry. Explicit same-process retry retains the original
reservation seal, record, issuance and proof. Existing transport timeouts remain
per socket operation (default 5 seconds, maximum 30), not a combined wall deadline.
The complete request including escaped nested bytes and newline must fit 64 KiB;
an inner record that fits by itself may still reject before any persistence.

Storage still has eight slots and a complete 512 KiB snapshot, with no eviction
or retention-policy change. The pure existing pending JSON codec moved into the
existing root wire-codec owner; serialization and public state exports are kept.
The root state remains below 675 lines / 50 per function; no exemption was widened.
Existing signing fixtures are shared with the root service suite, not duplicated.

**Observed recovery gap:** deleting an entire mirror after sequence 2 rejects
with `monotonic_authority_not_monotonic`. The generic CAS permits only None → 1,
so the existing `_current()` repair cannot reconstruct a missing later marker.
A disposable v1 control reproduces this with the repair method unchanged from
the base. A one-step lagging mirror is repairable; total mirror loss at a later
sequence is a distinct case. Current behavior preserves the surviving terminal
marker and fails closed. No intermediate history, reset or authority is fabricated.

Local verification: **279 passed / one Linux-root skip** across eight suites
(201/1 focused, 78 connected). The first expanded run had one failed positive
expectation for whole-mirror restoration; the explicit negative regression and
v1 control now preserve that limitation. Test registry remains 1,650/269; runtime
membership remains 1,400 with five changed source hashes. Packaging passed
15 fast groups in 3,529ms and 8 manifest + 16 unchanged WSP 62 checks in 65.51s.
Exact source/test fingerprints are recorded in `full_record_commit_continuation_20260914`.

Local re-observation ranked **authenticated restoration of a missing later-sequence
mirror at 4+5+4+4 = 17/P0**, ahead of authenticated readback at 16/P0. Subsequent
read-only GitHub/source observation changed the next system action again: critical
alerts target `chromadb==1.5.5` in `holo_index/requirements.txt` (alerts 322/286)
and `fastmcp==2.13.0.2` in the MCP bridge requirements (alert 317). The query
interpreter reports ChromaDB 1.5.5 and FastMCP 3.2.0; this metadata does not prove
which service is active or whether an affected feature is reachable. GitHub reported
no first patched ChromaDB version for these alerts at observation. No upgrade is
assumed safe from the manifest alone.

**Next system preflight: Holo/MCP dependency exposure and pin reconciliation,
3+5+5+5 = 18/P0.** Read primary advisories and existing service/deployment/runtime
contracts, verify reachability and current mitigation ownership, then choose an
isolated fix if supported. No live package changes, service restarts or protected
FoundUp work occurred. The other critical manifest alerts remain recorded owner/
scope inputs, including protected eSingularity. After that qualification, rescore
again. Mirror restoration remains the next R11-specific action; use existing owners
and tests without loosening generic CAS or synthesizing sequence-1 history.
The ordinary signer finalizer still uses v1. Independently authorized readback,
normal signer/publisher integration, a whole-operation deadline, real process/volume
recovery, memory activation and measured retained benefit remain open. R11-A/R11/G4
and every planning packet remain incomplete/non-dispatchable.

### Pending-response storage checkpoint — 2026-09-14

Final local verification: **226 passed / one Linux-only skip** across eight
distinct suites. Packaging: **15 fast groups in 3,378ms** and **8 staged-manifest
tests in 63.94s**, with two pytest configuration warnings. Runtime
membership is unchanged at 1,400 with one changed source hash and matching pins;
test registry remains current at 1,650 files / 269 quarantined. Guards are
unchanged; the existing interface metadata decreases from 1527 to 1517.

Base: PR1728/main `bec40ffe52cd0076013a4bb9e5f7629b683741be`.
WSP 00 awakening/strict software gate passed. WSP 97 reused the exact root state,
immutable-record validator and atomic writer. The refined lexical query returned
both owners, with the POSIX writer as secondary context. Module contracts were
present; optional design/memory/requirements artifacts remain absent. Peripheral
initial hits were removed. Freshness remains UNKNOWN/gap with zero semantic-owner
attempts; workspace HEAD matches the base. No unchanged blocked runtime/model
probe was repeated. WSP 15 local planning is **4 + 4 + 4 + 4 = 16/P0**.
This automated continuation uses 012's existing local authoring instruction;
it is not a WRE allocation, independent verification role or runtime admission.

**Implemented:** `RootVerifiedOutcomeAuthorityState.persist_pending_response`
reuses `AtomicJsonAuthorityRuntimeStore` under the already owner-bound primary
root at `verified-outcome-pending-responses.json`. No configurable path, owner
schema or additional storage domain is introduced. Under the existing root lock,
the current owner generation and exact reserved tuple must match. Full co-signed
history, signatures and the caller's supplied current epoch are validated first.
A separate mirrored sequence-1 selection pins the **full record digest before
payload storage**. The outcome grant stays sequence 1 (reserved), not terminal.
Every retained row is verified against its own mirrored selection before mutation
and acknowledgment. Real ownership is required by the production state owner;
the new boundary checks the pending file before load and acknowledgment.

The snapshot permits at most **eight records** and **512 KiB including the complete
pretty-printed JSON, revision and newline**; individual records retain 64 KiB.
Capacity rejects before selecting the new record, with no eviction. Repeated exact
bytes are acknowledged; different valid responses, conflicting persisted bytes,
unanchored rows, wrong generation/reservation/digest, expired context and terminal
grants reject. Interrupted writes keep the selection pinned. Lost acknowledgments
require an exact validated readback. One missing state replica uses the existing
repair; loss of both cannot bypass the installation witness. Cancellation remains
visible, and no failure resets the outcome reservation or signs again.

**Validation scope:** disposable real SQLite mirrors and real Ed25519 fixtures.
The fixture captures actual signed bytes immediately before v1 finalization;
it does not wire the new method into the live backend. Twenty-two new cases extend
the existing signing suite to 94 cases. Connected service, descriptor, startup,
provisioning, runtime-binding and protected-use tests pass **116 / one Linux-only
skip in 36.89s**. Ownership decisions in two Windows cases are injected, not proof
of Linux UID isolation. Real process kills, whole-volume failure and concurrent
processes have not been exercised; the concurrency case uses two state instances
and threads. Exact commands, failure history and packaging results are recorded in
`pending_response_continuation_20260914` in the existing baseline observations.

**WSP 62/97 closure:** the combined check found inherited interface metadata
1527 versus 1620 actual lines. Its full outcome contract is preserved verbatim in
the API reference below; the module now carries a smaller API index and a reduced
existing exemption, not a larger ceiling. README history is consolidated into
current R11 pointers. Runtime source stays below its 675-line ceiling with every
function at most 50 lines and every pre-existing method/function unchanged.
The signing test file is now in the 1000–1500-line critical window: keep subsequent
RPC/readback cases in the existing root service/client suites and reuse current
fixtures; review cohesion before further growth, with no new exemption or module.

**Remaining:** this is a local pending-byte primitive. Caller-supplied pins/time
are not authentication. Payload bytes are a single primary-domain copy; mirrored
selection digests cannot recover them. A missing file can only be repaired from
caller-retained exact bytes. Capacity bounds the current snapshot, not a new
cross-domain retention policy. Next is a versioned full-record commitment in the
existing root service/client with fresh owner, peer, signer proof and revocation
checks, then separately authorized readback and signer/publisher restart recovery.
Keep complete enclosing-wire limits and an operation deadline explicit. R11-B–F,
production isolation/launch, independent memory activation and measured later
benefit remain open. All 26 packets and six R11 substeps remain non-dispatchable.

### Verified-outcome API reference

The following contract moved verbatim from the module interface at PR1728; its
historical validation, root v1, publication and memory conditions remain in force.
The pending-storage addition is defined in the checkpoint immediately above.

Architect proposal attestation v2 requires a typed `OperationalMemexSupplyReceipt`;
promotion rehydrates its complete serialized form, recomputes the canonical ID,
rejects unknown/stale/scope-mismatched inputs, and signs its full digest. Outcome
rehydration checks canonical verifier/held-out receipts. The system-service
signer loads an exact root-owned v2 outcome-authority descriptor and an opaque
client for a separately launched root authority service. The service owns
disjoint primary, witness, and one-time installation monotonic stores; the
signer owns none of them. Each
co-signed grant binds FoundUp, snapshot,
work order, slice, job, worker, exact head/content, runtime, PatternMemory record,
signer key/epoch, and the current signer run packet/config/session/manifest
generation through an immutable authority-context digest covered by both
independent signatures. Only a root-UID-authenticated socket exchange can mint
the opaque E0 capability; every key-provider constructor verifies that boundary
before resolving key material. Every reserve and commit additionally carries a
domain-separated Ed25519 proof from the exact current E0 signer key, while fresh
kernel UID/GID credentials are checked against the current root config. The
root service burns a reservation before signing, then re-reads current root
configuration and rechecks revocation, generation, grant, reservation, signer
proof, and signature digest before commit. After those same checks, an exact
already-committed reservation/digest is acknowledged without advancing or resetting
the terminal marker. `commit_service_authority(...)` retries identical encoded
request bytes once for ConnectionError/TimeoutError only. Plain OSError ownership
or size failures, malformed replies, explicit rejection and cancellation do not
retry. Each exchange retains its configured timeout (default 5 seconds, maximum
30); there is no combined deadline across the two attempts. No protocol/schema or
method signature changes. The response contains no full outcome signature payload,
and the opaque reservation seal remains process-local; acknowledgment recovery
does not supply durable outcome-response recovery. Runtime startup cannot initialize or
reset replay state. The separate installer rejects after its third-domain
commit, including after both replay stores are deleted. A failed or crashed
reservation never reopens. Every current snapshot must match the exact roots,
paths, store IDs, and durability receipts opened at service startup; state-store
rotation therefore rejects until a supervised restart. The production isolated
signer applies its Linux E0 boundary before key resolution: distinct non-root
UID/GID matching the root-owned v2 owner config, YAMA ptrace controls, no
`CAP_SYS_PTRACE`, disabled core/dumpable state, and a cleared inherited
environment. The legacy CLI and one-shot isolated-process composer reject every
non-test provider before authority, resolver, or socket access. Only the stable
service is production; it derives manifest, outcome authority, owner ID, and
signer UID/GID from one authenticated v2 snapshot. Legacy v1 cannot start it;
test-only dry-run is non-authoritative. The same root service optionally routes opaque `RootRevocationAnchorAuthority.load()`/`advance_snapshot()` operations with no caller-selected CAS state, holding `lease_validated_owner_e0_current_admission()` through signed policy, topology, snapshot, witness, and monotonic validation.
An absent outcome policy leaves unrelated signer operations available. The root protected-use protocol can atomically order revocation and one callback, but production E0 activation remains blocked until the service startup factory supplies that capability with authenticated grants and WSP71 resolution.
Owner, generation, key, expiry, revocation, replay, or grant mismatches reject.
Resident production admission remains blocked until the root service is deployed
and independent verifier runtimes issue both grant signatures. Staged authority
envelopes remain non-consumable until exact activation.
`AuthorityRuntimeVerifiedOutcomeStore.load_publication(record_id)` reads STAGED
or ACTIVE evidence for the existing publisher's retry check, returns `None` when
absent, and raises on invalid durable state. It is not the consumable source.
`SignedVerifiedOutcomeEvidencePublisher.publish()` acknowledges a byte-equivalent
existing envelope after checking exact requested evidence, publisher identity,
original issuance and signature. It does not re-sign, rewrite, renew or activate
on retry. `load_envelope()`/`load_verified_outcome()` still hide staging.
`AuthorityRuntimeVerifiedOutcomeStore(store, *, accepted_outcome_source=None)`
requires its configured source's `load_verified_outcome(record_id)` to return the
exact accepted canonical record at activation and envelope reads. A new activation
checks again after commit; ACTIVE retries recheck the source. Activation pins
the original envelope digest and reloads durable state after every commit attempt.
An exact ACTIVE winner recovers a lost acknowledgment; only revision conflicts
retry, at most three commits. An uncommitted reply, substituted envelope or
unreadable state cannot acknowledge success. Cancellation propagates. Missing, changed or
unreadable memory rejects, including a historically ACTIVE envelope with no bound
source. Publication staging/retry remains available unbound. The source must be
bound by current admitted runtime composition; this interface supplies no permission
or cross-store transaction. Runtime authority still checks current key, revocation
and expiry.
`validate_verified_outcome_signing_response(response, signing_input, *,
signer_public_key, key_epoch, requester_principal_id, signature_verifier)` is the
shared predicate in `foundup_memex_verified_outcome_signing.py`; the publisher's
existing validation wrapper calls it. Acceptance, boundary/requester attestations,
untrusted-code exclusion and secret exclusion require exact `True`, as do both
signature-verifier results. A present rejection code must be empty. Original
receipt and outcome-domain audit signatures, key, fingerprint and epoch remain
bound. The predicate performs no persistence, issuance renewal, state transition, current
read-authorization check or record deserialization. Malformed attributes or
dependency exceptions can still raise; consumers must fail closed. Its result
cannot authorize durable response replay or construct a process-local capability.
`VerifiedOutcomeResponseBinding(descriptor_id, owner_config_id,
authorization_id, reservation_id)` is frozen public identifier data, never a root
reservation capability. `build_verified_outcome_response_record(request, response,
*, descriptor, binding, signature_verifier) -> bytes` snapshots a v1 record using
the existing root codec. `parse_verified_outcome_response_record(raw, *,
expected_binding, expected_record_digest, signature_verifier) ->
tuple[SigningRequest, SigningResponse]` returns the original typed pair after
canonical/full-record digest, scope, co-signed descriptor and receipt/audit checks.
The complete record includes its response digest, full descriptor/grant context
and the four root identifiers. V1 requires exact string/boolean fields, omits the
unsupported elevated-consensus proof, rejects unknown/missing fields and duplicate
keys, and caps the full ASCII canonical JSON plus newline at 65,536 bytes.
Historical validation uses original issuance; replay anchor identifiers receive
shape checks without touching their store. Expected bindings/digest must come
from an independently authenticated owner, not the parsed record. The parser
does not supply that authentication, fresh expiry/revocation/read authority,
durable root commitment, process-local seals, persistence or memory activation.
The local v2 root commit route now consumes this record through the existing
pending-state owner and checks the complete enclosing wire limit. Ordinary signer
finalization still uses v1; current read authority and publisher recovery are separate.

`AuthorityRuntimeVerifiedOutcomeStore.publish()` bounds revision-conflict retries
to three commit attempts, preserving the signed envelope and unrelated current
state. Other errors are not retried. On publication OSError/RuntimeError/ValueError,
the signed publisher may acknowledge only a reloaded, fully validated durable
publication, including an equivalent winner with its original issuance/signature.
Missing or invalid evidence still rejects. Signing failures and cancellation are
not publication recovery; no burned signer reservation is reset. This does not
recover process death before an envelope is durable or activate memory.
`ResidentQueueChainResultReceipt.recorded_at` is optional for historical objects;
new accepted `record_resident_queue_stage_result()` writes require a timezone-aware
`now_iso` and persist it once. Earlier receipts and transition IDs are preserved;
the canonical snapshot revision covers the field. Admission derivation requires
one held-out-stage receipt with a matching queue/slice/transition ID and valid
nonfuture timestamp in a canonical snapshot. It reuses that time as `verified_at`.
Snapshot `updated_at` and the current bootstrap clock cannot backfill missing
historical event time. Old histories remain readable; timestamp-less admission
requires owner-controlled recovery. This integrity check is not signed authority.
PatternMemory admission
uses an invisible staging table in the existing database. Conflicting existing
rows and legacy hash-shaped compatibility markers reject. Staging snapshots
the input, reconciles a competing record-key insert without replacing the
winner, and checks exact stored payload/agent before commit. Same-record retry
returns the same ID; staging remains outside recall. Active-row retries compare
the stored payload's canonical JSON with the requested canonical JSON. Values
such as `true`/`1`, `12`/`12.0` and `0.0`/`-0.0` conflict even when Python
equality accepts them; existing record IDs and digest serialization are unchanged.
This does not make
activation and authority revalidation one atomic transaction. The real sink is deliberately
not activation-ready until it can independently revalidate a durable authority
source; direct sink activation is forbidden. Authority-envelope consumption reloads
the durable envelope, resolves the key from the current committed authority profile,
checks revocation, freshness, FoundUp/snapshot/head/content/work/slice/job/worker/
verifier/runtime lineage, and issues an opaque one-use capability. The FoundUp Brain
assembler consumes that capability against the same durable replay state. Raw
booleans, raw receipt IDs, caller-supplied records, and serializable capability
markers are never authority. `gate_foundup_memex_learning_candidates()` emits exception-total, pre-traversal-bounded, canonical, digest-bound `STRUCTURAL_ONLY` candidates from structurally self-consistent assembly-receipt-bound Memex views plus Breadcrumb/verified-outcome evidence; this is not authenticated view provenance. Governed research fails closed until an authenticated authority exists, and caller-supplied receipt IDs never authorize it. `verify_foundup_memex_learning_candidate_reconstruction(candidate, proposal, evidence)` requires the exact proposal and evidence closure. The gate is non-runtime-admissible and performs no persistence or mutation.
Brain writes, runtime source adapters, roadmap writes, default Memex supply, and HoloIndex mutation remain outside this interface. `ExternalSignerAuthoritativeUseLeaseIssuer` extends socket-v2/E0 with an opaque exact-effect capability bound to the root-selected signer profile, current generation, and durable replay root; substitution, replay, expiry overrun, rollback revival, and socket-v1 downgrade reject, while production remains inactive until the external signer lifecycle and live canary are provisioned.

### Immutable-response record checkpoint — 2026-09-14

Packaging: **15 fast groups in 3,013ms**, **8 staged-manifest tests in 64.36s**
(two pytest configuration warnings). Runtime membership remains 1,400 with one
changed source hash and matching pins. The registry is current at 1,650 files /
269 quarantined; no guard or membership changed.

Base: PR1727/main `1103f7b218d71d8592d1e8b391ea6b8290275496`.
WSP 00 awakening/strict software gate passed. WSP 97 retrieved current owners
and reused the existing outcome-signing suite. The refined lexical query returns
the exact source/test pair; direct imports supplied the codec and full descriptor
validator. Required module contracts are present. Peripheral memory hits were
removed; optional design/memory artifacts and requirements remain absent.
Freshness is UNKNOWN/gap, workspace HEAD matches the base, and semantic-owner
attempts remain zero. No unchanged blocked runtime/model probe was repeated.

**WSP 15 correction:** canonical section 4 assigns 16–20 to P0, 13–15 to P1.
This layer scores 4 + 4 + 4 + 4 = **16/P0**: difficult authority/context integration,
critical recovery dependency, needed next for progress, major retained-learning
value. Three earlier baseline observations incorrectly labeled 16 as P1. Their
original objects are preserved with an explicit erratum in
`response_record_continuation_20260914`; current prose labels are corrected.
This is local planning under 012's authoring instruction, not runtime allocation.

**Implemented:** the existing `foundup_memex_verified_outcome_signing.py` now
builds immutable canonical response-record bytes and parses them against an
external expected context and digest. It reuses the root bounded/duplicate-key
codec, full co-signed descriptor validation and shared receipt/audit verifier.
The record binds the complete descriptor/grant context, exact request/response,
original issuance/key/epoch, root descriptor/owner/authorization/reservation IDs,
response digest and full-record digest. V1 rejects unknown/missing/coerced fields,
elevated-consensus proof payloads, malformed anchor identifiers, noncanonical
bytes, tampering and complete messages over 64 KiB, including the newline.
Original function/class definitions and root service v1 semantics are preserved.

**Verification:** 51 added cases extend one existing file (72 cases total).
The first control documented the absent proposed API. Initial implementation:
67 passed in 19.17s. Extended counterexamples found three malformed co-signed
anchor fields accepted by the new parser; exact identifier-shape checks fixed
them. The final nine-suite selection passes **294 tests / one Linux-root skip
in 51.29s**. Real disposable root stores and Ed25519 fixtures preserve one outcome
signature and the consumed terminal marker. Serialization survives caller
mutation, cannot create a root capability, and does not renew ordinary signing.
A valid 65,536-byte complete record passes; 65,537 bytes reject. Commands, source
hashes and failure logs are bound in `response_record_continuation_20260914`.

**Remaining:** public identifiers and externally supplied digest arguments are
data; this parser does not authenticate their provenance or prove a root commit.
Historical validation at original issuance supplies no current read authorization,
expiry/revocation check, grant renewal, persistence, publication or activation.
The next layer is root-owner-bound pending storage using the existing atomic
store, with exact-byte conflict and durability tests. Full-response terminal
commitment, separately authorized readback, enclosing-wire capacity, process-kill
recovery and R11-B–F remain open. No new module, scheduler or active FoundUp test;
all 26 packets and six R11 substeps remain non-dispatchable.

### Signer-response handoff checkpoint — 2026-09-14

Packaging passed: **15 fast groups in 3,372ms** and **8 staged-manifest tests
in 62.51s** (two pytest configuration warnings). Runtime membership remains
1,400 with two changed source hashes and matching pins. The current 1,650-file /
269-quarantined registry and all existing guards are unchanged.

Base: main `96b70c085711da16e57d582b03ffa063b8227025`, containing PR1723 and
one separate eSingularity frontend change. The latter stays outside this scope.
WSP 00 awakening/strict software gate passed. Local WSP 15 planning is
4 + 4 + 4 + 4 = **16/P0**; this app continuation supplies no runtime allocation.

Retrieval was initially noisy: lexical path matching favored peripheral test
fixtures. An exact outcome-signing query recovered its current source and test
file. Direct imports/call sites supplied the publisher, root protocol/state,
conversation/control anchors, secret-grant wrapper and startup owners. Required
module contracts are present; optional design/memory artifacts and requirements
are absent. Hit arrays were deduplicated and ordered by the actual signing path.
Freshness remains UNKNOWN/gap with zero semantic-owner attempts; workspace
evidence matches the base. No unchanged model/runtime probe was repeated.

**Implemented prerequisite:** `validate_verified_outcome_signing_response(...)`
now lives in the existing outcome-signing module, extracted from the publisher.
The publisher delegates to it. It preserves original key, epoch, fingerprint,
receipt signature and outcome-domain audit verification, requires exact `True`
for all five acceptance/attestation flags and both verifier results, and rejects
a present nonempty rejection code. It does not deserialize a durable record,
check current read authority or grant replay. No new module or scheduler exists.

**Verification:** four new root-backed cases compose the existing Ed25519 backend
with real disposable primary/witness/installation stores. A successful control
signs once; interruptions before/after root commit leave sequence 1/2 consumed;
reconstructed stores and a fresh client seal reject another ordinary signing use.
At the signer clock +61 seconds, the original request fails signing freshness;
changing issuance still cannot reuse the consumed root grant. The counter covers
all receipt-domain signatures, including altered issuance. These are injected
interruptions and object reconstruction, not OS-process death or production UID
proof. The real Linux-root socket case remains skipped locally.

Thirteen validator counterexamples failed before repair (one positive control
passed, five cases deselected, 1.81s): integer/string boolean claims, contradictory
rejection and truthy verifier returns. The focused repaired suite initially passed
19 cases in 3.11s; separate receipt/audit verifier cases then expanded it to 21.
The connected run caught an import still used by publication retry: 19 failed /
188 passed / one skipped in 32.12s. Restoring that import retained the retry
contract. Final eight-suite result: **207 passed / one skipped in 31.12s**.
Exact commands, hashes and failure evidence: `response_handoff_continuation_20260914`.

**Remaining handoff design — not runtime admitted:** the full-record checkpoint
above implements the local terminal-commit route. Continue extending the
existing root outcome owner for commitment/readback and reuse the current atomic
JSON store for bounded response bytes. Do not repurpose conversation or control
receipt authority, and do not add a generic outbox. Keep the following layers
ordered within R11-A; none is an executable work order.

| Layer | Existing owner and required contract | Acceptance boundary |
|---|---|---|
| Immutable response record — local prerequisite implemented above | `foundup_memex_verified_outcome_signing.py`: bind the exact canonical SigningRequest/SigningResponse, complete outcome-grant context, root reservation, original issuance, key/epoch and full response digest. Reuse the shared response validator. | Exact bounded schema; reject unknown/coerced fields, changed response/audit/signing input, foreign scope and digest substitution. No credentials, private keys, caller-selected paths or executable capabilities in serialized data. |
| Durable pending bytes — local primitive implemented above | `RootVerifiedOutcomeAuthorityState` with `AtomicJsonAuthorityRuntimeStore` and existing confined operation locks. Bind storage locations and durability to current root-owner configuration before writes. | Persist validated immutable bytes before terminal response commitment; pending bytes are unreadable to publication/learning. Preserve conflicting winners. Missing replicas or rollback cannot silently create authority. |
| Terminal commitment — local v2 route implemented above | Existing root service/client/protocol and pending state owner bind the complete record digest. | V1 remains separate. V2 commits after exact durable readback and acknowledges only the same record under current peer/proof/grant checks. The mirror-restoration checkpoint above closes local one-sided recovery after exact store reopening; both-mirror loss and physical process/volume qualification remain open. |
| Authenticated readback | Existing root owner, current principal/peer resolver and independently authorized work/grant boundaries. Bind current requester and immutable historical response separately. | Revalidate current owner, caller, scope, expiry/revocation and key policy. A consumed secret-access grant or serialized client seal is not read authority. Readback must not invoke ordinary outcome signing or manufacture a fresh grant. Cross-generation recovery requires explicit current independent authority. |
| Publisher handoff | Existing publisher/runtime store and the shared response validator. | Reuse original request, response, issuance and event identity; ordinary signing's 60-second freshness rule is not a recovery API. Verify durable root commitment plus current read authority before publication. No acceptance or memory activation is implied. |

The required order is: validated response → durable pending bytes → exact terminal
commitment → authenticated readback → existing publication contract. If the
process dies before any response is durable, the reservation remains consumed
and owner-controlled recovery is required. If only bytes survive, they remain
pending; if only a commitment survives, do not reconstruct a signature from its
digest. A successful ordinary exception cleanup is not proof of abrupt process
death cleanup. The outer secret-grant/protected-use lifecycle remains a separate
composition prerequisite; `ResolvePerSignSignerBackend` consumes its grant before
the signing callback, and root protected use completes before returning a result.

Bound the complete new wire record within the existing 64 KiB transport ceiling;
reject oversize input before persistence. Specify store capacity/retention,
operation deadline, owner recovery and version compatibility before activation.
Verify real process kill/restart, competing writers, partial replica loss,
fresh expiry/revocation and absent/forged read authority in the admitted target
environment. R11-B–F, legacy event recovery and measured later benefit stay open.
All 26 packets and six R11 substeps remain non-dispatchable.

### Root-commit acknowledgment checkpoint — 2026-09-14

Packaging passed: **15 fast groups in 4,658ms** and **8 staged-manifest tests
in 62.11s** (two pytest configuration warnings). Runtime membership remains
1,400 with two updated source hashes and matching pins. The registry is current
and unchanged at 1,650 files / 269 quarantined; no guard changed.

Base: PR1722/main `15fafb8d828d93e229796fff722cb5e806988aeb`.
WSP 00 awakening/strict software gate passed. Local WSP 15 planning is
4 + 4 + 4 + 4 = **16/P0** under the existing 012 authoring instruction.
This isolated source continuation supplies no signed allocation or runtime grant.

WSP 97 retrieval evaluation: the first lexical query was noisy; an exact-owner
refinement found the existing conversation response anchor. Deduplicated hits,
direct imports and module contracts identified the outcome root service/client
and their current test file. Tier-0 contracts are present; optional design/memory
artifacts and requirements.txt are absent. Workspace evidence matches the base;
semantic freshness remains UNKNOWN/gap, with zero owner attempts. No reindex,
new model dispatch or repeated missing-runtime probe was attempted.

The existing root service acknowledges only the exact durable terminal marker,
including the reservation binding and signature digest. The state owner's
existing terminal acknowledgment behavior provided the precedent. A repeated
COMMIT still passes fresh snapshot, generation, peer, grant and signer-proof
validation; changed reservation/digest, expiry or revocation rejects. RESERVE
remains burned. The existing client retries once only for ConnectionError or
TimeoutError, with identical encoded request bytes, proof and request ID.
Plain OSError ownership/size failures, malformed replies, explicit rejection and
cancellation do not retry. Each exchange retains its configured per-call timeout;
two attempts can consume two timeouts. No shared operation deadline is claimed.

**Verification:** 17 cases extend the existing root-service test file. The first
16 cases produced **9 failed / 7 passed / 22 deselected in 8.02s** before repair;
these include assertions for the proposed retry bound and fresh revalidation,
not nine distinct production defects. The focused result was **17 passed /
22 deselected in 8.18s**. The connected run first exposed the existing Windows
spawn/importlib callable failure (**114 passed / 1 failed / 1 skipped**).
Using the canonical import preserves its eight-attempt, single-reservation-winner
assertion. The final six-suite selection passes **115 tests / 1 skipped in
36.42s**. Disposable SQLite primary/witness/installation stores and Ed25519
fixtures cover exact replay, four concurrent acknowledgments, before/after-commit
reply loss, changed receipts, fresh revocation/expiry, protocol rejection,
cancellation and the two-attempt limit. The real Linux-root socket test is
skipped here; these results do not establish production peer or process isolation.

**Next R11-A step:** preserve and recover the full signed outcome response across
process death before publication. The root protocol stores a digest, not those
response bytes, and the client reservation seal is process-local. The conversation
anchor already stores full responses under a different operation/principal/session
policy; it cannot authorize outcome recovery. Extend the existing signer/root
and durable-store owners only after defining authenticated readback, current
key/revocation checks, pending versus committed visibility, and restart binding.
Do not reset a burned reservation, re-sign on retry, or substitute conversation
authority. R11-B–F, owner-controlled legacy event recovery and later measured
benefit remain open. All 26 packets and six substeps remain non-dispatchable.
Commands, hashes and limits: `outcome_response_continuation_20260914`.

### Publication-commit checkpoint — 2026-09-14

Packaging passed: **15 fast groups in 2,882ms** and **8 staged-manifest tests
in 62.62s** (two pytest configuration warnings). Runtime membership stays at
1,400 with two changed source hashes and matching pins. The test registry is
current and unchanged at 1,650 files / 269 quarantined; no guard was weakened.

Base: PR1721/main `9d69a111a096aa4279eaa6f318ebb0bd63808cac`.
WSP 00 awakening/strict software gate passed. Local WSP 15 planning is
3 + 4 + 4 + 4 = **15/P1** under the existing 012 authoring instruction.
This app continuation is not a signed allocation, work order or runtime grant.

Governed lexical retrieval found the existing publisher and signing owners;
deduplicated hit arrays and direct reads supplied the omitted store and nearest
runtime-authority tests. Tier-0 contracts are present; optional memory/design
artifacts and requirements.txt are absent. Peripheral authenticity hits were
deferred until the connected verification pass. Workspace evidence matches the
base above; freshness remains UNKNOWN/gap with zero semantic-owner attempts.
The unchanged semantic authority at `5326080d` was not queried again or moved.
Deterministic source/fixture work was selected before any model dispatch.

The existing authority-store adapter now attempts at most three commits for
`revision_conflict`, retaining the same signed envelope and rebuilding each
candidate snapshot from current state. Unrelated updates survive. Other errors
do not trigger write retries. The existing publisher handles a publication error
only after signing succeeded: it reloads the durable publication and reuses its
original evidence/identity/issuance/signature validator. A matching winner can be
acknowledged without replacement, activation or another signing use. Missing,
invalid or conflicting durable evidence still rejects; signer rejection and
KeyboardInterrupt/SystemExit remain outside recovery.

**Verification:** 16 new cases extend the existing runtime-authority test file.
Before repair: **7 failed / 9 passed / 33 deselected in 4.31s**. Six failures
reproduced recoverable commit behavior; one checked the proposed three-attempt
bound. Focused result: **49 passed in 13.81s**. Connected publication, queue
binding, authenticity, adversarial, Ed25519 and admission-handler result:
**118 passed in 15.96s**. Controlled interleavings use real disposable atomic JSON
stores and injected signer/verifier doubles; each candidate signs once. Competing
fixtures produce their own publication and do not prove one global signer use.
Existing separate-interpreter publication retry tests also pass. Process death
before durable publication and production root/UID isolation remain unverified.

R11-A remains partial. The root outcome service deliberately burns reservations
and stores a signature digest, while conversation signing already has a distinct
response-replay/anchor contract. Next, map a durable outcome-response handoff onto
those existing owners before considering a new mechanism. Preserve operation,
scope, current-key/revocation and independent grant boundaries; do not reinterpret
conversation recovery as an outcome grant or reset burned reservations. Process
death or exhausted retries with no durable envelope still require owner recovery.
R11-B–F, legacy event recovery and measured retained benefit stay open.
All 26 packets and six R11 substeps remain non-dispatchable. Exact source hashes,
commands and limits are in `publication_commit_continuation_20260914`.

### Event-timestamp checkpoint — 2026-09-14

Packaging passed: **15 fast groups in 2,988ms** and **8 staged-manifest tests
in 61.83s** (two pytest configuration warnings). The runtime list stays at
1,400 files with two changed source hashes and matching pins. The test registry
is current at 1,650 files / 269 quarantined, with no registry or guard change.

Base: PR1720/main `9c949e8debf4540c504de57133e980b7eb2dcab4`.
WSP 00 awakening/strict software gate passed. Local WSP 15 planning is
3 + 4 + 4 + 4 = **15/P1** under the existing 012 authoring instruction;
this app continuation supplies no signed allocation, work order or runtime grant.

The governed source-bound lexical query returned the existing chain store/test,
with UNKNOWN freshness, an index gap and zero semantic-owner attempts. Its clean
workspace binding matches the base above. Prior semantic authority remains at
`5326080d`; no unchanged semantic failure was retried. Tier-0 documents are
complete; optional memory/design documents and requirements.txt remain absent.
Deduplicate repeated hit arrays, prioritize the chain store and exact admission
binder, and discard peripheral authority-admission/adversarial hits. Direct
symbol/caller reads recovered the missing binder and confirmed the existing
canary receipt consumer. This is local retrieval evidence, not CURRENT semantics.
Deterministic fixtures/contract checks were selected before any model work.

The existing `ResidentQueueChainResultReceipt` now carries optional
`recorded_at`. Newly accepted stage writes require a timezone-aware recording
clock and save it with the stage in the existing atomic commit. Prior receipts
and their timestamps remain unchanged as later stages advance. Historical
receipt objects omit the field when absent; the transition-ID algorithm and
chain schema version stay unchanged. The existing canonical snapshot revision
covers the timestamp. This is integrity binding, not a signed clock attestation.

The admission binder requires a canonical chain snapshot and exactly one
held-out-stage receipt with matching queue/slice and recomputable transition ID.
It reuses that receipt's time as `verified_at`, rejecting missing, malformed,
timezone-naive, future, duplicated or mismatched evidence. It does not substitute
the current bootstrap clock or snapshot-wide `updated_at`. Legacy histories
without this event time remain readable but cannot derive a new admission;
owner-controlled evidence recovery is required, not automatic timestamp backfill.

**Verification:** the new pre-repair selection had 18 failed assertions. The
first attempt also exposed an older store fixture without progressive-stage
binding; reusing the existing planner's governed fixture let the timestamp
assertions run. The old fixture remains as an explicit rejection case. An
existing spawn test now imports its callable by canonical package name so
pytest's temporary import name is not pickled into the child. A broader run
then exposed rejection-message precedence; validating timestamps only after
the existing planner accepts the stage preserved the original assertion.

The final connected chain-store, admission, planner, serial bootstrap, publication,
canary and dispatcher selection passed **214 tests / four skipped in 99.49s**.
The skipped capabilities are symlink creation and AF_UNIX availability on this
host. Tests cover unchanged old receipt bytes during stage advancement, duplicate
stage rejection, atomic store reload, canonical snapshot tampering, invalid event
bindings, spawn/CAS behavior and existing publication freshness/revocation gates.
They use disposable state and synthetic/injected authorities. No production
signer, active FoundUp, queue activation or live memory experiment ran.

R11-A remains partial. Next, inspect the existing publisher/signer/store boundary
for signing accepted before publication becomes durable, lost acknowledgments
and competing first publications. Do not add a second outbox or scheduler before
checking current recovery owners. Cross-store acceptance (R11-B), admitted startup,
memory activation, legacy event recovery and measured later benefit remain open.
All 26 planning packets and six R11 substeps remain non-dispatchable. Exact
commands, source hashes, failures and limits are in baseline section
`event_timestamp_continuation_20260914`.

### Publication-retry checkpoint — 2026-09-14

Packaging: **15 fast groups passed in 4,425ms** and **8 staged-manifest tests
passed in 66.65s** (two pytest configuration warnings). The 1,400-file runtime
membership is unchanged; only the publisher/store hashes and their two pins
changed. The existing test registry gains `process` capability on one already
quarantined runtime-authority test row; membership/quarantine stay 1,650/269.
The first fast invocations rejected a missing worktree dependency setting and
CRLF bytes in the edited package pin. Supplying the existing vetted dependency
path and restoring that file's required LF bytes resolved them; no guard changed.

Base: PR1719/main `94d58e73df016e20867f0f17b88af715a85b5110`.
WSP 00 awakening and its strict software gate passed. Local WSP 15 planning:
3 + 4 + 4 + 4 = **15/P1**; this is local authoring under 012's instruction,
not a signed allocation or permission to dispatch the planning packet.

The source-bound Holo helper rejected semantic retrieval with
`HOLOINDEX_AUTHORITY_ROOT_HEAD_MISMATCH`, UNKNOWN freshness, index gap and
zero owner attempts. Its lexical fallback bound the clean implementation
checkout and found the existing queue binding/store and tests. Deduplicate its
repeated hit arrays; put the exact publisher and runtime-authority fixture ahead
of peripheral root-runtime hits. Required README/INTERFACE and evolution/test
docs are present; optional memory/design artifacts and requirements.txt are
absent. Exact symbol/caller reads supplied the missing publisher context;
NAVIGATION confirms the existing PatternMemory owner. No query reindex or
CURRENT-semantic claim. Deterministic local debugging was selected because this
defect needs exact signed-byte, process-restart and runtime-contract evidence;
no new model call, worker admission or autonomous dispatch was inferred.

The existing signed publisher now first checks the existing authority store for
an exact publication. It reconstructs and verifies the stored signed payload
against the requested evidence and publisher identity using the original
`issued_at`. A matching retry returns the record ID without another signing use,
store write, timestamp refresh or activation. Changed evidence, principal,
provider, RedDog identity, key/epoch, invalid signature, extra signed fields and
invalid/future issuance reject. Initial publication still uses the existing
signer and attestation checks; the record is snapshotted before callbacks.

`AuthorityRuntimeVerifiedOutcomeStore.load_publication()` is a publication-owner
read of STAGED or ACTIVE evidence. It raises on invalid durable state and is not
the consumable outcome source. Existing `load_envelope()` and
`load_verified_outcome()` still hide staging; runtime authority still performs
fresh key, revocation and expiry checks. A publication acknowledgment does not
grant memory-write authority or renew an expired outcome.

**Verification:** three new cases failed before repair (staged/active child-process
retry requested another signing use; later-clock retry conflicted). The expanded
existing runtime-authority, queue-binding, authenticity, adversarial, Ed25519
signing and admission-handler selection passed **91 tests in 13.08s**. The two
restart cases launch a separate Python interpreter, reopen the same disposable
atomic JSON store and require unchanged bytes. Their signer/verifier remain
digest-based doubles. This is real local process reconstruction, not production
root/UID isolation or composed crash recovery. Rehashed invalid evidence and
changed publisher identities reject; later retries do not extend expiry or
cancel revocation. No existing test assertion was weakened.

**R11-A remains partial.** A separate read-only derivation probe confirms that
the same queue/chain inputs at NOW and NOW+1 differ only in `verified_at`.
`derive_verified_outcome_admission()` still uses the bootstrap clock; its held-out
receipt has no event timestamp, and the chain store currently keeps only a
snapshot-wide `updated_at`. Define/reuse an immutable admitted event timestamp
through those existing owners; do not simply substitute a mutable snapshot time
or alter canonical record hashing. That is the next bounded implementation.
First-signing failure before durable publication, competing initial publications,
cross-store acceptance, startup authority, sink activation and later improvement
remain separate proofs. This repair does not close R11-A, R11 or G4.

The baseline section `publication_retry_continuation_20260914` retains the exact
source/test hashes, commands, failures, queue observation and limits. All 26
packets and six R11 substeps remain non-dispatchable. Protected YUMORI/eSingularity
work, queue activation, root/signer deployment and live memory are unchanged.

### Authority-to-memory connection checkpoint — 2026-09-14

Source: merged PR1718/main `5c29a0af1eabc49ee97939e7eca800fb36d22407`.
WSP 00 awakening and its strict software gate passed. This checkpoint is a
local composition audit and R11 plan refinement; runtime code and production
configuration are unchanged. Local WSP 15 planning: 2 + 4 + 4 + 4 = **14/P1**,
not a signed allocation or runtime admission.

The canonical-main Holo bundle again returned `UNKNOWN`, index gap and zero
semantic owner attempts at workspace `0c81418f`, with peripheral simulator,
market and general bridge test hits. Its required module documents exist;
optional memory/design artifacts and requirements.txt remain absent. Deduplicate
hit arrays, discard unrelated hits, and explicitly retrieve the exact owners
and existing fixtures below at the selected source. This is degraded retrieval,
not CURRENT authority. Static caller searches and deterministic fixture runs
resolve this bounded question without a model/provider call or new subsystem.

| Existing connection | Verified source and boundary |
|---|---|
| Queue to admission and publisher | [Queue binding](../../modules/communication/moltbot_bridge/src/foundup_memex_verified_outcome_queue_binding.py) is called by [serial-loop bootstrap](../../modules/communication/moltbot_bridge/src/reddog_main_resident_queue_serial_loop_bootstrap.py). It derives admission metadata and constructs the existing signed publisher from supplied dependencies. This connection already exists. |
| Queue to PatternMemory | [Runtime binding](../../modules/communication/moltbot_bridge/src/reddog_signed_worker_openclaw_queue_loop_runtime_binding.py) constructs the existing sink with a database path. The [sink](../../modules/communication/moltbot_bridge/src/reddog_verified_pattern_memory_sink.py) remains staging-only, has no activation method, and does not receive an independent authority dependency. An environment flag cannot supply that missing contract. |
| Publisher to durable evidence | [Publisher](../../modules/communication/moltbot_bridge/src/foundup_memex_verified_outcome_publisher.py) signs and stages an envelope in the [existing authority store](../../modules/communication/moltbot_bridge/src/foundup_memex_verified_outcome_runtime_store.py). The store separates STAGED/ACTIVE evidence and durable receipt consumption. It is not a second PatternMemory implementation. |
| Signer startup and protected use | [Startup selection](../../modules/communication/moltbot_bridge/src/reddog_signer_system_service_manifest_selection_loader.py) supplies root-backed outcome signing. A separate [protected-use loader](../../modules/communication/moltbot_bridge/src/reddog_signer_system_service_root_protected_use_loader.py) and [WSP 71 ephemeral factory](../../modules/communication/moltbot_bridge/src/reddog_signer_wsp71_ephemeral_backend_factory.py) already exist; static Python search under modules/scripts finds their definitions and tests, without a production caller. Do not recreate them. |
| Evidence to Memex | [Runtime authority](../../modules/communication/moltbot_bridge/src/foundup_memex_verified_outcome_runtime_authority.py) revalidates active durable evidence and issues an opaque read/assembly capability. [Operational Memex supply](../../modules/communication/moltbot_bridge/src/reddog_operational_memex_snapshot_supplier.py) already accepts this authority and consumes capabilities through the existing assembler. That capability is not permission to mutate PatternMemory. |

**Fresh evidence:** the existing runtime-authority, protected-use-composition
and startup-selection suites passed **46 tests, with one Linux ownership check
skipped, in 26.90s**. The tests use disposable state and injected dependencies;
this is not production signer/startup admission or a multi-process deployment
proof. In particular, a fresh store handle in a replay test is not itself a
separate operating-system process.

**Composition counterexamples:** reuse the runtime-authority test's `_publish`
fixture with `activate=False`, the real signed publisher/authority-store code,
and the existing admission-handler test's failing `_CanonicalPatternMemorySink`.
The signer and verifier here are digest-based test doubles. Calling the actual
handler `_activate_published()` rejects memory admission and reports no memory
write, but the authority envelope has already become ACTIVE. The fixture runtime
authority can issue a capability while memory still has zero records and one
staged record. Retrying the same publication with a trusted clock one second
later raises `verified_outcome_evidence_conflict`: newly signed bytes differ
under the same evidence key. These observations identify latent composition
gaps; the real staging-only sink still prevents this production path.

The [baseline evidence](../roadmaps/RSI_BASELINE_OBSERVATIONS_20260913.json),
`authority_activation_continuation_20260914`, retains the exact source hashes,
fixture observation, command and limitations. Do not relax conflict checks,
replace signed evidence, reverse callbacks blindly, or switch activation on
to make a canary pass. Signer protected-use ordering covers signing/revocation;
it does not prove atomic acceptance across the authority store and PatternMemory.

**R11 implementation sequence:** these are substeps of the existing packet,
not new independently dispatchable tickets. The machine-readable plan is in
R11's `authority_activation_plan` in the existing backlog.

1. **R11-A — immutable publication and retry.** Start with the existing queue
   binding, publisher, authority store and their tests. Define and retain the
   exact admitted event/publication across restart and clock advancement. The
   derived `verified_at` field and signing `issued_at` field must not accidentally
   create a new outcome or conflicting signature on a retry. Preserve fresh
   use-time expiry/revocation checks; reject changed scope, evidence and keys.
2. **R11-B — acceptance and visibility.** Bind evidence and memory acceptance
   to one recoverable decision under the existing authority/WRE owners. A failed
   memory operation must not expose an accepted outcome to the Memex reader.
   Fix the composed counterexample with the real adapters and explicit fault
   boundaries before enabling activation; existing signer locks alone are insufficient.
3. **R11-C — admitted startup composition.** Reuse current owner selection,
   protected-use loader, grant/revocation and WSP 71 factories. Require authentic
   current owner/runtime bindings and independent verifier inputs, preserving
   their distinct operations and principals. Missing dependencies remain a
   rejection; a local fixture or installed executable is not admission evidence.
4. **R11-D — existing sink activation.** Extend the existing sink and its queue
   factory only after A–C have a verified contract. Supply independent authority
   at the write boundary, revalidate exact staged bytes/agent/scope, and use the
   existing PatternMemory transaction. Return success only after the accepted
   record and its durable decision agree. Preserve the default closed path.
5. **R11-E — recovery and ownership.** Exercise real process restart, competing
   writers, expiry/revocation, cancellation and lost acknowledgments across the
   composed stores. Require one accepted effect, preserved conflicts/failures
   and safe recovery. Reuse current tests and Linux harnesses; do not count a
   skipped ownership test or a second object as process-isolation proof.
6. **R11-F — later use and benefit.** Reuse existing Memex supply/PatternMemory
   consumers with an admitted accepted version and the fixed R15 system-workflow
   oracle. Distinguish one-use assembly receipts from durable learning. Demonstrate
   the next invocation consumes the accepted improvement, retains rejected
   variants, and improves measured outcome/cost. Storage or a successful read
   alone cannot close R11/G4 or R15.

Next authorable step is **R11-A** in an isolated source snapshot. Independent
authority/runtime supply remains a separate prerequisite for C/D and live proof.
All 26 packets remain non-dispatchable, and no completion gate advances here.

### Active-record identity checkpoint — 2026-09-14

Packaging: **15 fast groups passed in 3,104ms** and **8 staged-manifest tests
passed in 68.97s**. The 1,400-member runtime closure changes only the sink hash;
both existing compatibility pins were refreshed. Earlier fast invocations
rejected an incorrect temporary-drive setting and the not-yet-refreshed
manifest; the final qualified invocation passes. No test or guard was weakened.

Resumed from merged PR1717/main
`dae4b76aeae06d4dd25e6d8a80ef1b65b32b6c19`; the previous staging repair is
complete at that source. WSP 00 awakening and its strict software gate passed.
This is one local R11 maintenance checkpoint, not a distributed worker run.

The canonical-main Holo query returned a lexical workspace bundle at
`0c81418fe94a7786cfd55f01e138ddc5d510583d`: `UNKNOWN`, index gap, zero semantic
owner attempts. Its five code hits were peripheral and it returned no tests.
The bundle's README/INTERFACE and history paths were useful navigation only.
Deduplicate hit arrays, discard unrelated false-positive/vision/market hits,
and explicitly include the sink, its existing tests, admission producer and
handler in the owned source above. Read those exact files and module contracts;
NAVIGATION confirms PatternMemory. Optional memory/design artifacts and the
module requirements file are absent. This repairs local context assembly, not
Holo freshness; no reindex or CURRENT claim is made.

Micro finding: the active-row retry branch used Python dictionary equality,
which equates `true` with `1`, `12` with `12.0`, and `0.0` with `-0.0`.
Those JSON values have different canonical digests. All three preseeded-row
counterexamples were acknowledged despite failing subsequent record-ID
readback: **3 failed / 18 passed in 1.62s** before repair. Reuse the existing
canonical serializer for this comparison, keeping the digest algorithm and
record-ID format unchanged. The existing conflict test now covers those values;
the idempotence test also covers a valid fixture-seeded active row. Conflicting
rows retain their bytes and create no staging row. **55 sink/admission/handler
tests pass in 4.15s**; registry remains current at 1,650 / 269 quarantined.

Macro decision: preserve PatternMemory, its existing tables and the admission
contracts. Numeric normalization would change receipt identities, and a new
store would duplicate the existing boundary; neither is needed. Deterministic
SQLite fixtures are sufficient for this narrow defect, so no Qwen/Gemma or
provider call is needed. Local WSP 15 planning score: 2 + 4 + 3 + 4 = **13/P1**,
under section 4; this is not a signed allocation or runtime admission receipt.

The real sink remains `activation_ready=False`. Fixture-seeded active rows
are test inputs, not authenticated activation. No production memory, protected
FoundUp, worker binding, or service was changed. R11 still requires an
independently bound durable authority, activation/revocation ordering and
recovery, then an invocation consuming accepted memory. Resume by retrieving
the existing root-authority/startup-factory and admission contracts named in
the module INTERFACE and R02 map; do not synthesize authority to unblock them.
R15 still needs measured retained benefit. This checkpoint advances no G0–G5
gate. Machine-readable evidence is in the existing
[baseline observations](../roadmaps/RSI_BASELINE_OBSERVATIONS_20260913.json),
under `active_record_identity_continuation_20260914`.

### Staging replay checkpoint — 2026-09-14

Packaging validation: all 15 RedDog fast groups pass (3,052ms), and all eight
staged-manifest tests pass (65.51s). Runtime membership remains 1,400; only the
sink source hash and the two compatibility pins change.

Source: merged PR1716/main `0120878c7febc68b794c749a10e80c305fd0c89f`.
WSP 00 awakening and its strict software gate passed again. The local execution
plane remains preparatory maintenance; no distributed worker/model authority
is inferred from a planning score or successful local tests.

Holo retrieval found the existing sink, its tests and adjacent root/Memex
authority modules. The lexical bundle is UNKNOWN/index-gap with zero semantic
owner attempts; current source and module contracts supply the working context.
Duplicate hit arrays and the peripheral false-positive-memory hit were excluded.
Tier-0 README/INTERFACE and test histories exist; optional memory/design docs
and a module requirements file are absent. NAVIGATION confirms PatternMemory.

The micro pass reproduced a lookup/insert interleaving and shallow-copy drift.
One existing sink test file now has six additional cases: three controlled
second-connection insertions, a nested-input mutation and two commit-boundary
failures. Before: four failed / 13 passed. After: all 17 sink cases and 34
adjacent admission/handler cases pass (51 in 3.19s). The canonical registry is
current at 1,650 files / 269 quarantined; no test was newly quarantined.

The existing sink now snapshots the payload and uses SQLite's record-key
conflict handling, then checks the stored payload and agent before commit.
An identical winner yields the same ID; a different winner retains its bytes,
agent and timestamp and produces the existing conflict error. Failure before
commit leaves no staging row, and retry after a completed commit retains one
row. The tests use disposable SQLite state and explicitly injected failures.

The macro pass keeps the existing staging table, PatternMemory, admission
adapter and authority boundaries. A new memory backend or scheduler is
unnecessary. Whole-workflow locking would need the independent activation
owner; this repair covers staging-row replay only. It does not prove process
crash/power-loss recovery, sustained concurrency, atomic activation/revocation,
authenticated recall or retained benefit. The real sink remains
`activation_ready=False`; no live authority, provider or protected FoundUp ran.

WSP 15 local planning score: 2+4+4+4=14/P1. This is recorded preparation for
R11/R15/R17, not a signed allocation or packet admission. Deterministic local
counterexamples justify the small existing-code repair without a model call.
The canonical WSP 15 section 4 also corrects the prior outcome checkpoint's
score-16 label to **P0**. Its earlier P1 label is preserved in the raw dated
observation with an explicit correction in this continuation; packet scores,
dependencies and execution authority are unchanged.

### Outcome retention checkpoint — 2026-09-14

Source: `e03f68badd7664e20c7f6dd47304f69b009d16cb`. This continuation followed
the existing recorder, held-out retention gate, queue wrappers and final
memory-admission adapter as one connected block. Three existing runtime files,
four existing test files and one existing shared canary fixture were extended;
no new module or test file.

The recorder now rejects malformed/non-finite/Boolean measurements, non-integer
token counts, foreign or missing receipt lineage, contradictory acceptance
evidence and empty storage acknowledgments. Invalid inputs cannot claim memory
eligibility. Its v2 identity seed covers cost, latency, complete publication and
Holo evidence; callback success/failure does not rename the same evidence.
Copies isolate caller/store/sink objects. The JSONL store refuses non-standard
numeric JSON, and secret-marker rejections suppress affected receipt labels.

The retention gate requires an accepted, memory-eligible outcome with explicit
no-write state, the same work/slice/verifier, and the recorder's digest of the
exact verifier result. Invalid regression counts cannot become zero failures.
Its v2 identity seed binds the complete supplied evidence. The final existing
admission adapter also requires a nonempty string acknowledgment and protects
its receipt inputs from sink mutation. A recorded failure remains auditable;
it cannot qualify as a successful learning outcome.

Validation: 171 recorder/gate tests, 39 queue integration tests, 34 upstream
verifier/publication tests and 34 memory-admission/handler tests pass (278
distinct selected cases). The composed fixture exercises the real recorder,
queue retention wrapper/gate and admission adapter with synthetic receipts and
an injected sink. Valid evidence reaches that sink; invalid cost, a failed
outcome and changed verifier evidence do not. The dated JSON continuation
retains the initial failures and the fixture/API corrections separately.

Downstream review also ran the existing real-sink and canary-integration tests
in disposable repositories/databases. An older shared canary fixture omitted
the newly required ratchet outcome/no-write state and verifier digest: 26
failures/11 passes became 37 passes after that fixture matched the producer
contract. Total distinct selected tests: 315. The existing sink already stages
identical records idempotently and keeps them out of normal recall. Its
`activation_ready` is deliberately false and direct activation is rejected
until an independent durable authority source is wired. Reuse this staging
implementation for R11; the canary tests assert blocked proof, not live success.

The initial PR CI stopped at registry freshness: a new test decorator called a
local digest helper at import time, triggering the existing quarantine rule.
Replacing that pure test parameter with its literal digest preserves coverage;
the registry is current at 1,650 files/269 quarantined with no registry or
classification-rule change. No new test was excluded to make CI pass.

Packaging checks pass: all 15 RedDog fast groups (3,137ms) and all eight staged
manifest tests (65.74s). Runtime membership stays at 1,400 files; the three
runtime sources and already-included shared test fixture account for all four
changed hashes. The compatibility digest and both pins agree. The later test
parameter and canary-fixture corrections are outside that runtime manifest.

These are deterministic local contract checks. They do not authenticate the
synthetic authorities, execute a model, admit a live worker, write production
PatternMemory or demonstrate retained improvement. Stored ratchet records are
pre-callback snapshots; final callback status is returned separately. IDs are
not replay locks, and a callback may write before failing. Atomic retention,
exactly-once effects, crash recovery, concurrent ownership and a subsequent
invocation consuming authenticated memory remain R11/R17/R15 work. Historical
v1 receipts are retained as history, not rewritten with v2 identifiers.

Retrieval: the local Holo bundle found the existing ratchet, architecture and
PatternMemory surfaces, then both target tests. Freshness remained UNKNOWN with
an index gap and zero semantic-owner attempts. A neighboring conversation-scope
hit and duplicate arrays were excluded; current module contracts and test
histories supplied the missing execution context. Optional memory/design docs
were absent. The queue/persistence owners already exist; no replacement was
introduced. Local WSP 15 selection: 3+5+4+4=16/P0 (the earlier P1 label was incorrect). Signed runtime-owner
clarification remains pending, and no unchanged service probe was repeated.

### Stop-rule handoff checkpoint — 2026-09-14

Source: `3fc74285cb19b681de5219b8288e5307a0ea533a`, after PR1714 merged with
all ten checks successful and its accepted tree equal to main. The existing
compact compiler retained explicit `F` stop conditions while omitting them
from decompiled instructions; the existing gate still reported success.

The compiler now emits `Abort if any condition holds: <condition list>.`
The gate compares that instruction with the original declared stop list, as
well as comparing compiled and parsed fields. The existing tests reject
removed instructions, an `Abort` changed to `Continue`, and a replacement
list; they also cover legacy actionless packets. Before: five failures /
157 passes. After: 162 passes in 0.48s, with two configuration warnings from
disabled automatic pytest plugins. No model call was needed.

This is local field-preservation evidence for R10/R15. Commas/brackets that
the existing compact parser cannot preserve still fail closed. Arbitrary
prose, objective and authenticated context delivery remain open. Keep the
original prompt and governed work contract; this change supplies no worker
admission, independent verification, promotion or retained-benefit evidence.
The dated continuation in `RSI_BASELINE_OBSERVATIONS_20260913.json` preserves
earlier observations. All 26 planning packets remain non-dispatchable.

Retrieval evaluation: the governed local bundle located the existing compiler
gate and then its test file, with UNKNOWN freshness, an index gap and zero
semantic-owner attempts. Duplicate hit arrays were discarded; NAVIGATION
confirmed the compiler. README/interface and both existing M2M tests were
read first. Missing test history is now filled with an inventory of the
seven existing test files; no test module, compiler or scheduler was created.
Local WSP 15 selection: 2+4+4+4=14/P1, deterministic local execution, focused
tests followed by packaged dependency checks. The signed runtime-owner
clarification remains pending; no unchanged runtime probe was repeated.

## First bounded dispatch

### Research lifecycle checkpoint — 2026-09-14

At main `595d9007125a7bc261efcfb8d2ed67b55e7d0bba`, four new existing-suite
cases exposed local lifecycle gaps in `WREAutoResearcher`: a diff failure or
keyboard cancellation left the candidate in its scratch file; a runner failure
prevented local restore; and an invalid baseline still reached proposal
generation. The existing producer now guarantees a final restore attempt on
Python exits and rejects baseline validation errors before proposing. Local
restore is attempted even when the injected runner fails; errors propagate.
A further broken-output case exposed a status message preceding cleanup;
restoration now runs first. The expanded selection passes 31 tests. Models are disabled before fixture
initialization, with disposable files and isolated database paths.

This advances a local R10/R13/R15 dependency. It does not prove durable recovery
after process termination or storage failure, independent verification,
activation or retained benefit. The existing [dated baseline evidence](../roadmaps/RSI_BASELINE_OBSERVATIONS_20260913.json)
contains an explicitly dated `research_lifecycle_continuation_20260914` entry;
its earlier observations remain unchanged.

The verified runtime environment names `REDDOG_RESIDENT_MODEL_RUNTIME_BINDING_ROOT`
and `REDDOG_ARTIFACT_GENERATOR_MODE` remain unset in this shell. That preserves
the R06/R07 admission dependency, not a machine-wide availability verdict.
The local Holo bundle initially returned unrelated dry-run examples; narrowing
to `wre_auto_researcher` located the existing producer and tests. Both bundles
retained UNKNOWN freshness and zero semantic-owner attempts. Current module
contracts/history/test docs were available; no new module or reindex was needed.

### Worker readiness checkpoint — 2026-09-13

Source inspected: `bcc877829653997d7df638b7069258a061d04ee1`.
The local Windows CLI reports OpenClaw `2026.5.2`; the existing canonical
WSL command transport reports OpenClaw `2026.7.1-2`, and the WSL advisory finds
Hermes `0.20.4`. Windows PATH has no Hermes command. These are different
execution surfaces, so Windows PATH alone cannot establish worker absence.
The existing WSL advisory's numeric-release parsing defect is corrected in
this revision; version-only availability remains non-authoritative.

Earlier [upstream live proofs](../audits/openclaw_hermes/REDDOG_UPSTREAM_WORKER_LIVE_PROOF_20260821.md)
already exercised confined Hermes/OpenClaw GotJunk audit canaries. Preserve
that groundwork: those diagnostic invocations ran beneath model-capability
admission, so they do not supply a current signed work order, materializer or
independent verifier. The current missing API/bindings do not justify rebuilding
the existing adapters.

| Existing step | Current evidence and required connection |
|---|---|
| Architect model query | `MODEL_RUNTIME_BINDING_UNCONFIGURED`, `configured=false`, `accepted=false` in this shell. The [query](../../modules/communication/moltbot_bridge/src/reddog_model_runtime_binding_query.py) validates `reddog_backend_architect` only; READY here is insufficient for artifact execution. |
| Artifact model/provider binding | [Generation runtime](../../modules/communication/moltbot_bridge/src/reddog_bounded_artifact_generation_runtime.py) requires a separately verified `reddog_artifact_generation` surface and matching one-use authority. [Existing provider bootstrap](../../modules/communication/moltbot_bridge/src/reddog_artifact_generation_provider_bootstrap.py) composes OpenClaw/Hermes/Fusion; it does not invent available providers. No resident runtime root or artifact-generator mode is configured in this shell. |
| Hermes service | Existing transport's unauthenticated `GET /v1/capabilities` on loopback returned status `0` (no usable HTTP response). Installed CLI `0.20.4` is not proof of the required running API. Qualify the existing API service/profile/auth/tool-surface/lifecycle contract before a leaf; do not replace it with the legacy executor. |
| Work-order intake | [Existing invocation](../../modules/communication/moltbot_bridge/src/reddog_work_order_runtime_invocation.py) is explicitly `invoke_reddog_work_order_dryrun`: policy evaluation and receipt emission, with no execution. Its acceptance must not be reported as worker execution. |
| Durable publication | [Existing publisher](../../modules/communication/moltbot_bridge/src/reddog_openclaw_hermes_0102_worker_dispatch_runtime.py) authenticates, stages, commits publication and activates AgentDB tasks; it does not execute the worker. Use the existing claim/runner path afterward. |
| Independent effect evidence | Artifact generation returns checked content; its module does not write the worktree. Bind subsequent materialization, verifier and final result separately. Do not call provider text, queue acceptance or a dry-run receipt a completed artifact. |

Local validation: 148 existing job/admission/artifact/Hermes/model-query tests
passed with synthetic authorities/transports and isolated database/temp state.
The first attempt had 20 temporary-directory setup errors; the corrected full
run passed. The WSL parser repair first reproduced two failing release-suffix
cases, then passed 68 focused WSL/Gateway tests and a real version-only probe.
No live model call or worker artifact is claimed by those tests. Required module
documents were available; lexical Holo retrieval had historical/noisy peripheral
hits and UNKNOWN/index-gap evidence. Direct exact-source reads supplied missing
runtime/test context; no semantic CURRENT claim follows from that retrieval.

Holo's existing exact-main controller subsequently completed at the named
`bcc87782` source, and a fresh owner query returned CURRENT/no-gap with matching
workspace/authority HEADs. See the [maintenance checkpoint](../../holo_index/CLI_REFERENCE.md#exact-main-maintenance-checkpoint--2026-09-13).
The receipt does not apply automatically to later main commits or this edited
worktree, and exact runtime closure remains false.

Next executable proof still requires current Holo evidence, distinct verified
architect/artifact bindings, an admitted provider profile, exact signed work
scope/budget/expiry, one durable claim, bounded artifact materialization and a
separate verifier. Reuse the existing owners above; preserve `dispatchable=false`
until their real admission succeeds. Holo maintenance has its own owner and
does not supply these model or worker authorities.

### Dispatch through the existing owners

Use R06/R07/R08 to prove one documentation artifact before authorizing broader implementation:

1. Verify merged R01 integrity in the selected source and obtain current clean worktree claims. Apply the system-first / selected-early-stage validation scope above; preserve all active project/service lanes and the separate WSP state-semantics work.
2. Ask the existing runtime's binding query for its selected architect model/provider. `MODEL_RUNTIME_BINDING_READY` validates that architect surface only. Separately admit the `reddog_artifact_generation` binding and provider through the existing generation bootstrap before worker execution. Reuse the signed-evidence supply and authenticated operations bootstrap. Never populate trusted keys, acceptance flags or receipts from this planning document.
3. Compile one packet using the existing [work-order intake](../../modules/communication/moltbot_bridge/src/reddog_work_order_runtime_invocation.py), [signed worker dispatch](../../modules/communication/moltbot_bridge/src/reddog_openclaw_hermes_0102_worker_dispatch_runtime.py) and model binding. Bind one base SHA, permitted source reads, output artifact, expiry, budgets, tool profile, owner and separate verifier.
4. Candidate task: read the canonical roadmap entry and R06–R09, then return a short dependency/acceptance checklist as a bounded artifact. No repository write, Git operation, service activation, nested delegation or deployment is needed for this first canary. Finalize the exact artifact name and byte limit in the admitted contract.
5. Dispatch through the existing operations/queue adapter. Do not run an unconstrained `openclaw agent` prompt against the shared checkout, start OpenClaw inside OpenClaw, or revive the legacy blocked Hermes executor.
6. Verify actual child/provider/model attribution, returned bytes, no forbidden effects, lifecycle completion, timeout/cancellation behavior and cost receipt. A dry-run or a persuasive response is not the acceptance signal. Reconcile rejection once; stop when the budget or authority is exhausted.
7. Only after this canary passes should a writing packet receive an isolated candidate worktree. Let the independently bound verifier decide acceptance. Existing delegated policy should avoid repeat approval requests within the same scope.

The missing dispatch evidence belongs in R06/R07, not a new orchestration subsystem. Until the binding and scope are admitted, keep `dispatchable=false` in the planning backlog. An unconfigured local shell is not a reason to weaken production gates.

## Economical model and effort policy

**012 working-session preference, revised 2026-09-14:** use short, bounded
checkpoints following the reported Codex connection interruption. This
supersedes the earlier preference for several layers per session. Complete
one evidenced change, its consumer checks and documentation; save the exact
source, results, outstanding gates and next action before continuing. Recover
from that checkpoint after an interruption and verify Git/PR state before
repeating work. Continue the RSI journey across checkpoints. Keep concise
progress updates, and never enlarge scope, retry unchanged failures, or bypass
authority merely to extend a run. Short checkpoints reduce recovery work;
they are not a demonstrated fix for the unconfirmed connection failure.

These are proposed operating defaults to benchmark, not runtime settings changed by this document. An admitted provider/model contract takes precedence.

| Work | Starting tier | Escalation condition |
|---|---|---|
| File inventory, links, hashes, schema checks, test execution | Deterministic tools; no model call | Only ambiguous interpretation needs a model. |
| Routing proposals and small classification tasks | Existing local model with bounded context; Nemotron remains evaluation-only | No eligible model, invalid proposal or measured quality failure. Never download/evict another lane's model as a fallback. |
| Routine docs and narrowly specified implementation | Eligible economical coding model, medium effort | One bounded repair attempt fails the fixed acceptance test, or contract ambiguity is found. |
| Cross-module design, unexplained failures, novel interfaces | Strong architect model, high effort | Competing constraints cannot be resolved with the evidence available. |
| Authority, promotion, rollback and final difficult review | Strong independent reviewer, high; extra high only for unresolved hard cases | Escalate by risk/evidence, not by default for every packet. |

For Codex work, Terra is a candidate for balanced work and Luna for small repeatable tasks; Astra is the strong architect/reviewer candidate. Evaluate against actual acceptance results and available bindings. Model names are candidates, not assumed OpenRouter availability. [Official model guidance](https://developers.openai.com/api/docs/models), [Astra effort support](https://developers.openai.com/api/docs/models/gpt-6-astra).

One important local exception: the current AI Gateway `openrouter` / `moonshotai/kimi-k3` request contract forces reasoning `max` and at least 4,096 completion tokens. A “medium effort” label in a prompt cannot override it. Select a different admitted route for small jobs or change that contract in a separately validated slice. [Exact gateway interface](../../modules/ai_intelligence/ai_gateway/INTERFACE.md#public-api).

Practical cost controls:

- Send one small packet and its necessary Holo/module context, with stable evidence references. Reuse retrieved evidence while its source and generation remain valid; refresh after relevant changes. Avoid repeating the full audit in each worker.
- Use one author per slice by default. Reserve separate verification capacity. Add a panel or team only where its measured improvement justifies its full aggregate price and the exact admitted policy permits it. Start flat; cap children, aggregate calls and retries. Keep failed lanes visible and preserve independent audit outside the author team.
- Before dispatch bind numeric maxima for input/context, generated output, model calls, retries, wall time and aggregate spend. Reserve verifier cost before spending the author budget. Values come from existing delegated policy and fresh provider evidence; none are invented here.
- Record actual input, cached input, output/reasoning charges where exposed, per-call cost, retries and verifier cost. Unknown usage stays unknown. Measure **cost per independently accepted slice**, not cheapest token or largest number of agents.
- A bounded failure returns a small blocker/evidence packet to the architect. Do not turn low-cost workers into an unbounded retry loop.
- Use caching and supported asynchronous batch pricing only after the specific API/adapter contract is verified. Codex subscription usage and OpenRouter/API billing are different meters; do not present public API prices as this task's account charge.

Recommended operating rhythm: one architect pass to define acceptance, one economical worker, deterministic validation, one independent review, then compact results back into the roadmap and module memory. Extra high is justified for the hard authority decisions in this audit; it is excessive as the permanent default for routine roadmap execution.
# Local-first operating budget — 2026-10-06

012 directs this RSI lane to minimize paid architect compute and prioritize
actual local execution. This is an operating instruction, not a runtime grant
or a claim that these limits are globally enforced.

- Reuse cached source-pinned evidence. Re-audit changed dependencies or a
  demonstrated failure; do not repeat whole-repository audits per cycle.
- No paid worker/reviewer fan-out or OpenRouter fallback by default. Local
  Qwen drafts bounded proposals; deterministic tests evaluate fixed criteria.
  Gemma pattern checks cannot substitute for independent outcome verification.
- Begin with one admitted ticket, one local candidate and one verification
  pass. Permit at most one targeted retry after a diagnosed failure. Stop a
  repeated failure with a compact receipt; do not double cycle budgets.
- Keep frozen baseline/held-out checks outside worker ownership. Preserve
  scope, scanner, signed-role and effect-authority gates. Unadmitted proposals
  remain quarantined; local availability does not confer execution authority.
- Architect intervention is for a concrete blocker, design conflict or
  promotion/rollback decision. Never spend another broad audit merely because
  the previous local operation finished. Batch routine results in receipts.
- Record local calls, attempts, pass/fail, wall time, actual token usage when
  available, estimate provenance, paid provider calls and accepted/retained
  improvements. Track architect usage separately; zero paid model calls is
  not zero total compute cost. Autonomous retained benefit remains unproven.

## Local authority-repair routing evidence — 2026-10-07

The qwen-coder-7b signer-repair route has three rejected proposals across two
observed tasks: two effect-issuer attempts (2026-10-06) and one outer-consensus
digest attempt (2026-10-07). The latest call took12.61s; unchanged five-case
validation failed5/5. No retries, promotion or learned-gain claim. It was unloaded.

For this lane, pause further signer-authority repair proposals through this exact
model/prompt route until a separately budgeted fixed evaluation qualifies a
replacement. This is a scoped operating decision, not a global runtime routing
change or a general judgment of the model. Continue deterministic validation;
reserve paid review for concrete security/promotion decisions. Receipt:
`outputs/rsi-permission-evidence-20261006/grant-digest-local-evaluation.json`.

## Linux filesystem workspace registration - 2026-12-29

The active Kitchen work order `PC-O-DRIVE-STORAGE-20261228` now carries a
bounded WSL filesystem-performance scope. This is development-environment
guidance, not application runtime behavior or a FoundUps roster entry.

- **VERIFIED_SOURCE:** The Ubuntu-24.04 WSL2 checkout at
  `/home/user/projects/Foundups-Agent` is clean on `main` at
  `460e3514`; it is approximately 1.4G and its filesystem reports 1007G
  total, 27G used and 930G available.
- **VERIFIED_SOURCE:** The separate Windows checkout
  `O:\\Foundups-Agent` remains dirty and behind `origin/main`; it was
  inspected read-only and was not moved, cleaned, copied or overwritten.
- **PROPOSED:** Use the Linux checkout for Git/I/O-heavy development work.
  Keep runtime, deployment, DNS and public-roster decisions on their existing
  owner-bound paths.
- **UNKNOWN:** This observation does not qualify WSL runtime/provider behavior
  or deployment performance. WSL access required an elevated read-only
  invocation in the recording session.
