# RedDog Roadmap

## Current PAL reconciliation — PR1638

WSP15: C4/I4/D3/Impact4 = 15/P1. The existing local activity-ledger proposal is
integrated locally with main `4169b051` at source checkpoint `8a88810d7`.
Fresh Node24.22.1 focused, fast-tier and package checks pass; independent review
and hosted convergence remain pending. It is not a second memory store or an
RSI completion claim. Scope: key initialization/recovery rejection, authenticated
append, cooperating-process serialization, truthful write/context receipts,
and the existing command/package closure. Canonical detail and measured results
belong in [the existing integration receipt](docs/PRINCIPAL_ACTIVITY_LEDGER_INTEGRATION_RECEIPT.md).

Local source/behavior review is complete: 13 independent adversarial probes,
18 fast-tier members and the actual package/archive path pass within their
documented scopes. Remaining publication gates: fresh remote main/owner,
exact-head hosted checks and squash/readback. Before installed promotion:
VS Code/profile SecretStorage and filesystem qualification. Cross-root key sharing, automatic
stale-lock recovery, anti-rollback anchoring and multi-device sync are not proved
by the local candidate. Existing blockchain/PF Mall and native RSI lanes retain
their ownership. Historical version/release claims below keep their original
scope.

## AutoPost lens continuation

Extend the existing external [AutoPost roadmap](https://github.com/FOUNDUPS/autopost/blob/main/ROADMAP.md)
and local-vision work order; do not duplicate their camera, CaptureSkills,
identity store or connector responsibilities. [AutoPost PR 12](https://github.com/FOUNDUPS/autopost/pull/12)
adds provisional-reference freshness and merged on 2026-10-18
(`3c0fc19d40e225ed7f826541a33c38293f9fe664`; reconciled 2026-11-17). Repository
merge is not production deployment or real-phone/liveness acceptance.

- [x] Map enrollment, renewal, recipient-scoped sharing, peer requirements,
  recovery and model-membership boundaries in the existing canonical Lick design.
- [ ] Activate the merged provisional-freshness slice (`FOUNDUPS/autopost#12`,
  `3c0fc19d40e225ed7f826541a33c38293f9fe664`) and prove consent, expiry, guest
  fallback and renewal on a real phone with an available public RedDog host.
- [ ] Close AutoPost's existing local-vision phone gate before expanding models:
  observable output, capture-ID correlation, correction reuse and measured latency.
- [ ] Build possession-bound enrollment and server-verified step-up through the
  existing identity owner; then reviewed short-lived peer-proof delegation.
- [ ] Verify the existing Liberty ingress contract and approved publishing
  receipts before automatic dispatch. A model's scene label grants no authority.
- [ ] Audit existing entitlement/model-routing owners for optional smarter
  RedDog memberships. No billing stack or assurance upgrade is implied.

## Continuous Lick design and evaluation

Evaluated 2026-09-13 (Asia/Tokyo); reconciled 2026-11-17; runtime expansion is
`SPECIFIED_NOT_IMPLEMENTED`. Canonical
[design](docs/REDDOG_LICK_CONNECTION_HANDSHAKE.md#continuous-lick-and-mutual-verification-proposed)
and [audit](../../docs/audits/architecture/REDDOG_LICK_CONTINUOUS_VERIFICATION_AUDIT_20260913.md).
These are bounded follow-on slices, not new WSPs or completed security claims.

- [x] `LICK_CONTINUOUS_AUDIT`: distinguish request continuity, live-human
  evidence, participant/profile continuity, media provenance, and action
  authority. Evaluate Gemini's palette/000-222 coupling against source.
- [ ] `LICK_ENCOUNTER_RENEWAL`: finish existing stage-1 possession binding,
  participant/channel-change invalidation, corrections, and withdrawal UI.
  Keep sensing opt-in and reuse AutoPost capture plus existing session/AgentDB
  ownership. Prior draft host-recovery PRs `#1680` and `#1641` were closed
  unmerged on 2026-10-06 (see [host-recovery reconciliation](../../docs/audits/architecture/REDDOG_HOST_RECOVERY_RECONCILIATION_20261006.md));
  verify current `reddog_public_session_gate.py` and the
  [public-surface work order](docs/prompts/WSP97_REDDOG_PUBLIC_SURFACE_REMOTE_PROMPT.md)
  rather than creating another host, memory store, or guest-authority path.
- [ ] `LICK_MUTUAL_CONTINUITY_POC`: two local clients, synthetic data, explicit
  peer trust bootstrap, reviewed session-key delegation, both nonces, peer/role/
  channel/purpose binding, expiry, and signed acknowledgements. Prove replay,
  wrong-peer, wrong-channel, revocation, and reconnect rejection. Report human
  presence as unknown; this is machine/session evidence only.
- [ ] `LICK_STREAM_PROVENANCE_POC`: evaluate C2PA live-video support using one
  sender, receiver, and actual rendition path. Start from AutoPost's existing
  `foundupsAuthorIdentity.ts` signer/verifier; audit key custody, peer trust,
  stable-ID linkability, and received-byte comparison before extending it.
  Bind media to encounter/track/epoch; test altered, reordered, missing,
  cross-stream and replayed segments, clock rollback, expired keys, unsigned
  downgrade, and provenance stripping. Show receiver-owned evidence status and
  declared AI transformations. Measure delay and overhead; stop for review
  after this layer before sensor work.
- [ ] `LICK_CAPTURE_LIVENESS_EVALUATION`: define the capture trust boundary,
  local template custody, participant/track association, accessible challenges,
  and issuer trust. Test virtual-device injection, presentation artifacts,
  real-time relays, human-operated synthetic media, and compromised endpoints.
  Predeclare test sets/thresholds; measure attack acceptance, legitimate
  rejection, uncertainty, detection delay, device conditions, battery, and
  accessibility. No universal human-presence/deepfake guarantee follows.
- [ ] `LICK_GOVERNED_INTEGRATION`: consume scoped, expiring assessments in 3V
  Verification and existing action-specific authority checks. Verify that
  high semantic state, affect colors, peer assertions, signed media, and an
  authorized but unattended agent cannot mint human presence or extra effects.
  Retain guest communication when an optional modality is unavailable.

The affect palette is optional communication context, not an authentication
gate. The security target is bounded rejection of invalid evidence in conforming
clients, not making deepfake creation impossible. Ship no production human
assurance until the applicable capture/liveness and recovery gates pass.

## Status

Phase: RedDog 0.4.141 held builder-child identity rebind candidate.

0.4.141 first binds the corrected architecture: foreground RedDog is the
lightweight interaction/exchange surface, while 0102 remains the deep Digital
Twin, architect, and orchestration layer behind it. It preserves the 0.4.140
one-shot held-executable builder child and its suspended, Job-contained,
O:-runtime proof as bounded path-free evidence rather than the private builder
capability. No extension, Git, owner, route, maintenance, activation, or
execution authority is added. The prior 0.4.140 builder release evidence
remains exact-commit history; fresh 0.4.141
release, VSIX, and post-merge evidence remain mandatory promotion gates.

0.4.139 retains exact-task post-merge execution, receipt-bound owner
reacquisition, phase-aware liveness, repeatable supervisor release, and
same-repository dependency-runtime resolution. The maintenance source now also
has inert, descriptor-only composition and declared Windows/CPython ABI
generations that prevent payload mix-and-match and attest bounded
PE/wheel/RECORD relationships without loading native images. The ABI files are
outside the executable backend manifest and grant no VSIX runtime authority.
Every verified requery now
enters through the original workspace/control root while its captured clean
authority remains the proof target. The bounded operator controller is not an
extension command. A
trusted stage-zero verifier must still bind the full runtime, signature, and
empirical write denial, while normal operation still needs one persistent
owner and independently governed retrieval RSI.
The receipt-bound owner reproof and separately contained pre-owner exact-binding
repair are live-accepted at exact main `9c27cd03`: the governed OpenClaw/WRE
transaction completed, the ordinary owner query was CURRENT/no-gap/no-reindex
on attempt one, and full verification retained all 33 replica artifacts.
This exact-commit proof does not close runtime exactness, A-grade, RSI, or scale.

Current implementation:

- [x] Close the 0.4.136 pre-owner exact-main acceptance gate at `09e98fff`.
  The canonical task produced generation `sha256:7869f238...`; immutable
  revalidation retained 33 artifacts / 222,719,702 bytes. The controller did
  not reindex, and its owned OpenClaw runtimes stopped cleanly.

- [x] Bind candidate evaluation to the owner-loaded twelve-module source-ranker
  closure and reject missing, malformed, foreign-root, or mismatched digests.
  The pure A-grade gate reruns the public corpus and prevents caller-downgraded
  floors without granting index, maintenance, dispatch, or promotion effects.
- [x] Close governed cold-owner availability without enlarging its bounded wall.
  At exact main `66526ae5`, three fresh-process queries passed on attempt one in
  about 34 seconds each; a pre-warmed query passed in 10.3 seconds after a
  25.5-second bootstrap. This is single-owner readiness, not A-grade or scale.
- [x] Implement and production-shape-test a maintenance-only exact dependency
  materializer; it is intentionally not reachable from the VSIX runtime.
- [x] Implement and production-shape-test an inert exact Windows Python
  base-runtime materializer. It preserves runnable topology but is intentionally
  not reachable from the VSIX or owner runtime.
- [x] Compose the exact base and dependency generations into one path-free,
  descriptor-only identity with exact-equality reverse-order full-byte reproof
  and exact interpreter/isolation topology. This remains inert; the bounded
  proof is neither ABA resistance nor write denial.
- [x] Bind that composition to bounded PE32+ metadata, CPython/wheel/RECORD
  declarations, non-forwarded interpreter exports, and a declared-name graph.
  This proves declared ABI compatibility only; it does not invoke the Windows
  loader or import a native module.
- [ ] P0-A: add an external Windows native-loader closure, deterministic
  pre-import execution, signature, and empirical write denial.
  Then publish a route-v2 binding with atomic CAS; content addressing alone is
  not reproducibility or activation authority.
- [ ] P0-B: activate one authenticated resident owner against only that route-v2
  binding, with bounded startup/restart, serialized requests, and identical
  per-response freshness and immutable-closure proof.

- [x] Authenticated backend closure contains hardened shared FMAS proposal,
  parsing, and path contracts. The separate exact-HEAD WSP 62 health gate has
  collision-resistant identity, immutable/revalidatable receipts, and Unicode
  hardening, but no extension command/runtime caller; signed HealthReviewPacket
  composition and worker authority remain future work.
- [x] The authenticated backend closure includes the route-only Holo owner
  acquisition policy shared by one-shot and post-merge callers; the thin VSIX
  remains a caller and receives no owner token, route-publication,
  listener-adoption, Holo maintenance, or reindex authority.
- [x] Post-commit replica activation permits exactly one typed read-only
  stable-route proof recovery. Candidate admission is not retried; two failures
  remain `COMMITTED_UNVERIFIED`; successful recovery still revalidates the
  immutable replica before PASS.
- [x] Continuous foreground conversation classifier and VSIX adapter with
  independent intent/depth/effect axes, zero-effect chat, shared cross-language
  vectors, and a dedicated bounded test tier.
- [x] AgentDB conversation-scope/session authority substrate and a strict
  transport-neutral turn/status/cancel envelope exist in backend modules.
- [x] Existing-conversation admission now binds the envelope to verified
  current-generation session authority and current AgentDB state, then stores
  a content-free replay reservation without reserving conversation CAS.
- [x] Trusted empty-ID TURN resolution and current-generation E0 scope
  persistence bind exact intent/request/grounding/FoundUp identity and reject
  divergent nonce replay without retaining raw operator text.
- [x] The durable first-turn resolution link atomically binds original empty-ID
  request identity to the authenticated resolved ID/revision 0 in the existing
  AgentDB journal and supports signed later-revision replay validation.
- [x] RedDog package text materializes as LF across hosts through tracked Git
  attributes; package receipt v2 binds 66 text files, one binary, and the raw
  cap without treating one host's observed byte total as universal.
- [ ] Wire the inert host aggregates, add immediate-CAS operation handlers, and
  thin VSIX/PFMall/phone adapters. The existing browser event remains
  presentation-only.
- [ ] Durable personalized memory, voice, automatic async critic dispatch, and
  promotion-to-execution binding; each remains separately gated.
- [x] RedDog Lick non-biometric PoC: explicit session consent, guest/display-name
  claims, one-use request-continuity challenge, provisional encounter profile,
  expiry/withdrawal, AutoPost capture linkage, and a non-authoritative
  `LickReceipt`. Not deployed; possession proof, change detection, corrections,
  and deletion-tombstone UI remain before any biometric evaluation. AutoPost
  does not decide identity. Human presence and receipt signatures remain false.
  See `docs/REDDOG_LICK_CONNECTION_HANDSHAKE.md` and the continuous Lick section
  above for separately unimplemented mutual/media verification.

- Governed Holo resident binding (implemented / exact-main live acceptance passed): the VSIX one-shot and canonical
  resident/OpenClaw read-only worker now use the same verified replica resolver
  and owner-query contract. The resident path is child-process bounded,
  response/receipt bound, scoped before Fusion, and performs no reindex or
  Hermes dispatch. The 60-second parent wall reserves three seconds for cleanup
  around an at-most-57-second child operation. The real OpenClaw/AgentDB
  post-merge path completed again at exact main `66526ae5`, generation
  `sha256:f2013aeb...`; three fresh-process queries and one pre-warmed query were
  CURRENT/no-gap/no-reindex and all 33 artifacts reverified unchanged.
  Later HEADs require their own evidence. P1 throughput work may replace per-query cold
  starts and process-local-only serialization with a supervised lease only if
  identical route, cleanup, and receipt proofs remain.
- [ ] Close cross-process owner startup contention. Concurrent audit queries
  can still fail closed with `HOLOINDEX_QUERY_SERVICE_PORT_IN_USE`; a supervised
  owner lease/reuse boundary must remove that P1 scale limit without weakening
  exact route, cleanup, or receipt proofs.
- [ ] Add truthful post-commit feature-branch recall. The current same-HEAD
  authority intentionally rejects a branch commit beyond the sealed main
  generation; a bounded branch lexical/structural overlay or equivalent
  immutable per-commit replica must close that gap before RedDog can label the
  result CURRENT. Do not relax the exact-HEAD gate.

- Nemotron/Qwen routing slice: local Nemotron 3.5 Lightning can produce two
  compact shadow panel proposals through LM Studio's native reasoning-off API;
  deterministic AI Gateway admission owns role/provider/catalog binding.
  Verified runtime topology resolution is one-shot, expires after at most 60
  seconds, and is fail-closed. The deterministic AI Gateway incumbent is always
  injected into held-out proposal benchmarks outside Nemotron's control. The static
  evaluation fallback is GLM 5.2 plus DeepSeek V4 Pro, Qwen 3.8 Max, and Kimi
  K3. The extension query, advisory/Fusion bridge, bounded FoundUps Fusion,
  OpenClaw, and Hermes providers consume the shared resolver with explicit
  available-provider inventory and no retargeting. Configured
  task-by-candidate AutoResearch is atomically reserved before first egress and
  has been exercised live for two exact local Nemotron calls. Authenticated
  proposer/campaign authority and the single-model signed-evidence/runtime-
  binding handoff are implemented without embedded signing authority. Live
  production activation remains deployment-blocked on independent external
  signers, trust/revocation, durable replay configuration, and production
  evidence artifacts. Aggregate panel promotion remains shadow-only.

- Governed Git public receipt boundary (v0.4.101): internal absolute Git and
  fixed-SystemRoot verifier paths remain execution-only. Readiness/projection
  receipts and repository-state v2 expose digest-only executable v1 evidence.
  The Python snapshot consumer requires exact bounded schema, complete equal
  identities, and platform-specific signature/verifier proof after checking the
  body digest. This is structural/integrity validation, not a claim that the
  unkeyed body digest authenticates origin; Git DLL/helper closure remains open.

- Release test-tier orchestration (v0.4.101): package scripts now expose a
  bounded fast default, shard/plan contract tier, and extension-scoped release tier
  using installed Node only. The exact exhaustive shard body and its seven tail
  contracts (five governed-Git plus two bridge/package) remain the sole closure;
  a four-worker process-isolated owner
  authenticates membership before bounded concurrent execution, preserves
  deterministic diagnostics/failure propagation, and emits timing receipts.
  The explicit extension promotion command is `npm run test:release`; it does
  not replace repository-wide FMAS or backend-runtime WSP_62 validation.
  The 400-second child guard and 420-second release ceiling are not raised.
  First aligned promotion passed in 295.928 seconds, restoring 124.072 seconds
  (29.5%) of ceiling headroom without omitting a member or assertion. A repeat
  passed in 266.709 seconds; the conservative margin uses the slower run.
  Repair loop 2 removes ambient group selection, moves internal execution to a
  nonce-bound dedicated worker, enforces the overall 420-second parent deadline,
  and makes timeout/kill failure permanently fail closed with bounded process-
  tree termination. A hostile-selector run still executed all four groups and
  passed in 279.723 seconds.
  Repair loop 3 makes Windows termination evidence asynchronous and explicit:
  missing/inaccessible `taskkill.exe`, nonzero exit, and bounded taskkill wait
  all fail the receipt instead of escaping as an unhandled child-process error.
  Fixed argv and `shell: false` remain mandatory; POSIX behavior is unchanged.
  The first aligned loop-3 hostile-selector promotion passed in 274.537 seconds
  wall time with an owner receipt of 273.762 seconds and no termination signal.
- Governed Git child-environment least privilege (v0.4.101): all local config
  probes and bound content commands share one fixed closed environment builder.
  Provider/GitHub/AWS/generic credential-shaped values, ambient `GIT_*`,
  Python/Node/loader injection, SSH-agent/config, home/profile, and arbitrary
  caller fields are excluded; exact Git controls are reasserted after the
  platform launch/temp/locale allowlist. Focused tests capture real Git child
  options, pin non-mutation/fresh-object behavior and caller-override denial,
  and execute a Node preload non-execution probe. The executable authority now
  resolves lexical PATH/PATHEXT order once, binds canonical identity/size/hash
  plus platform signature policy, invokes only that absolute file with PATH
  removed, and revalidates before release. Direct proof intentionally excludes
  Git DLL/helper-program closure. Operations remain local, read-only, bounded,
  and non-network.
- Shared Python bridge environment least privilege (v0.4.101): replaces whole-
  editor environment inheritance on every Python child route launched from
  `extension.js`, including the governed Holo owner adapter and resident
  sessions, with fixed profiles. The provider credential
  is exclusive to the advisory provider bridge; Holo owner and resident
  authority credentials/configuration remain confined to their named routes;
  deterministic/default bridges receive no bridge-specific credentials.
  Focused contracts cover ambient-secret exclusion, OS/runtime preservation,
  empty input, immutable/fresh results, closed profile selection, resident
  authority isolation, the actual provider spawn environment, and live Holo
  query leakage/non-aliasing. The Holo query profile preserves only the
  canonical/legacy store roots required by the owner route. The extension no
  longer owns raw bundle/offline CLI fallbacks; the one-shot adapter assembles
  bounded lexical/direct-read bundles and fails semantic authority closed.
  Local `holo_query` omits `PYTHONNOUSERSITE=1` because the current
  configured/system interpreter needs per-user NumPy; universal isolation waits
  on a sealed/configured Holo interpreter closure, while explicit Python
  injection variables and credentials remain denied now.
- Query-replica production plumbing (current source candidate): the closed
  `holoindex_owner` and `resident_architect` profiles plus the bounded Start
  Operations promotion/control environment carry the explicit non-empty string
  stable `REDDOG_HOLOINDEX_QUERY_ROUTE_FILE` or exclusive legacy
  `REDDOG_HOLOINDEX_QUERY_REPLICA_ROOT` needed by the one-shot query and
  promotion boundaries. Normal host consumers take the activation lock only
  for a nonmutating terminal read: `CURRENT` requires a digest-bound journal,
  `PREPARED` fails pending, and recovery remains explicit controller work.
  Route-record/active-descriptor agreement is then proved before owner use.
  Live materialization, retention, and ChatGPT-app acceptance remain separate
  pending work.
  Capacity is already P1 debt rather than permission to widen gates: the
  candidate backend occupies 1,363/1,400 files (37-file headroom), its generated
  manifest occupies 305,126/327,680 bytes (22,554-byte headroom), and the
  package surface occupies 67 files / 945,990 bytes under its unchanged 1 MiB
  ceiling (102,586-byte headroom). The final exact-byte release passed all
  four groups in 202.154 seconds without a timeout; governed Git finished
  111.605 seconds below the unchanged 400-second child ceiling. A separate run
  under competing audit load correctly failed when core and governed Git both
  reached that ceiling. Profiling, scheduling, and reducing those long poles is
  P1 scale debt; no unverified cache or timeout increase is authorized.
- R9 shared-store-independent Git authority (v0.4.101): replaces recursive
  whole-common-store identity with canonical topology, relevant-control, exact
  current-ref, and A/B requested-output binding. Linked reads survive unrelated
  sibling/main/object/ref/replacement/packing activity while current HEAD/ref,
  index, config, shallow/info controls, topology, required objects, and every
  requested output remain fail closed. Loop2 adds required canonical ordinary
  `info`/`objects/info` directories, per-component heads-ref grammar, and exact
  packed-current classification. Loop3 centralizes no-follow absent/present/
  error classification and validates the current-ref parent chain. Full
  acceptance is green in 279.575 seconds after those runtime changes. On the
  9,768-path linked acceptance worktree, 30 narrow
  receipts measured 15.248 ms mean/17.161 ms p95; the twice-executed four-name
  authority batch plus final receipt measured 1,118.705 ms mean across three
  runs. Global special-file hygiene, continuous ABA detection, and
  transactional FoundUp registry/schema byte reads are explicit separate gaps,
  not guarantees of this layer. Control reads now allocate exactly the capped
  opened size, issue only explicit remaining-length fd reads, reject incomplete
  reads/growth/path substitution, and hash the binary index without a UTF-8
  copy. Exact-current-ref parsing remains deliberately narrow; malformed
  unrelated packed entries fail when a requested Git authority command parses
  them rather than becoming a new global receipt audit.
- R9 repair loop 4 (v0.4.101): replace the ASCII branch-name allowlist with a
  Git-faithful bounded `refs/heads/*` parser that admits Unicode and `+`, and
  admit the standard 40- and 64-hex detached/loose/packed current OID shapes.
  The former 1,460-physical-line focused contract is split
  into cohesive direct modules and a small orchestrator; current candidate JS,
  functions, and non-historical docs are below the WSP_62 400/30/1,000 limits.
  Backend runtime WSP_62 remains independently gated. General repository-wide
  WSP_62 debt is out of this bounded repair and remains visible rather than
  being converted into an exemption.
- R9 repair loop 5 (v0.4.101): remove the partial object-format config parser.
  The structural receipt now accepts exactly 40 or 64 hex while retaining the
  capped config bytes in its fingerprint. Git's own `HEAD^{commit}` resolution
  is the semantic object-format/commit proof for bound named batches and
  projections; true unborn refs remain explicitly classified. All four Git-
  accepted SHA-256 setting forms (canonical, quoted, hash-comment, semicolon-
  comment) are covered in direct and linked repositories. Cross-format shapes
  can pass only structural receipt validation and fail every governed release
  path. Readiness remains structural/config evidence, not command success.
- R9 repair loop 6 (v0.4.101): replace projection follow-target existence
  decisions with no-follow final classification and stable canonical ordinary-
  directory checks for every existing parent component. True tracked deletions
  remain representable; dangling/interposed links or junctions, non-directory
  parents, lookup errors, absent untracked records, and component substitution
  fail the whole snapshot. Replace unbounded `readFileSync(fd)` capture with an
  exact opened-size allocation and cumulative positional fd reads under the
  unchanged 2 MiB file and 16 MiB aggregate caps.
- R9 repair loop 7 (v0.4.101): require opened-fd regular/single-link identity
  and a safe integer size within the unchanged 2 MiB cap before projection
  allocation or reads. The bounded reader repeats the explicit cap. Deterministic
  pre-open growth, replacement, invalid-size, exact-cap, and cap-plus-one
  fixtures preserve the existing post-open growth/short/truncate coverage.
- R8 optional worktree-config absence correction (v0.4.101): immutable Git
  metadata receipts distinguish absent, present, and invalid
  `config.worktree`. Authenticated absence is the valid empty optional scope;
  presence retains risky-setting validation; state changes before the final
  receipt fail the whole governed operation. No configuration write occurs.
  Focused and direct offline RDD validation were green; exhaustive acceptance
  was blocked at FWG-006 until the R9 authority receipt above superseded the
  whole-common-store fingerprint.
- R7 Windows projection identity and WSP_62 containment correction (v0.4.101):
  rejects normalized path aliases, ignored case/prefix/separator aliases, and
  duplicate canonical existing-file identities before content capture while
  preserving Linux case-sensitive names. `extension.js` currently measures
  exactly 8,370 canonical LF lines, below the unchanged 8,428-line hard
  ceiling. This does not
  claim that inherited exempt functions satisfy the ordinary function limit.
- HOLOINDEX_TIER0_RETRIEVAL_HARDENING_PHASE1 (v0.4.101): pins the generated
  backend closure for bounded exact README/INTERFACE retrieval, explicit
  non-vector provenance, strict pair completeness, and truthful non-strict
  warning degradation. The reconciliation also restores complete repo-audit
  manifests under host ownership mismatch through an exact command-scoped
  `safe.directory` plus explicit readiness evidence, and preserves bounded
  WSP_97 excerpts ahead of ordinary evidence. No execution authority is added.
  R4 adds start/end Git-storage receipts around the single projection and
  rejects before-first, between-command, and before-final control mutations.
  R9 supersedes the O(N), 20,000-entry whole-store identity described by R4.
  Current validation is authority-scoped and intentionally performs two
  output observations plus a final receipt per released named batch. Related
  FoundUp authority reads are grouped into one bounded four-command snapshot,
  retaining the same two-receipt rule while eliminating six redundant full
  metadata traversals per context. The exhaustive contract passes in 289.65
  seconds under the unchanged 420-second release ceiling.
  R5 removes arbitrary batch argv and adds an atomic four-name operation map.
  Worktree projections now use stable bounded byte captures plus a
  point-in-time projection receipt; ignored entries are excluded with
  count/set-digest proof rather than making an ordinary checkout unusable.
  A 500-changed/5,000-ignored cap fixture measured 589 ms for the fixed
  four-operation batch and 5.340 seconds for the captured snapshot.
  The final expanded R5 exhaustive contract passed in 303.7 seconds under its unchanged
  420-second ceiling; independent WSP_97 verification remains required.
- WRE_TEST_IMPACT_DIFFERENTIAL_RUNTIME_BINDING_PHASE1 (v0.4.76): exact-ID parent/candidate diagnostics, deterministic focused/module/systemic scope, and exact work-order/commit/policy binding; local test evidence cannot authorize promotion.
- REDDOG_EXTENSION_CONTRACT_SUITE_MODULARIZATION_PHASE1: test-only WSP_62 repair; the exact 6,857-line exhaustive body is integrity-bound across 18 ordered <=400-line shards executed in one shared VM context by a <=200-line orchestrator. No runtime, package, manifest, or authority change.
- REDDOG_BASELINE_CONTRACT_RECONCILIATION_PHASE1 (v0.4.75): canonical read-only `AUDIT_NO_EFFECT` bootstrap stage; prompt-bound WSP_15 architect fixtures; platform-independent Copy-MD sanitizer proof; digest-bound signed worker intent assertions.
- REDDOG_BOUNDED_ITERATIVE_REPOSITORY_RETRIEVAL_CONTROLLER_PHASE1 (v0.4.74): deterministic two-round Holo owner refinement; exact-HEAD direct evidence; global query/deadline budgets; no-progress, root, generation, and poisoned-summary fail-closed gates; no query-time reindex authority.
- REDDOG_ORCHESTRATION_PROMPT_TRANSPARENCY_AND_WSP_CONTRACT_PHASE1 (v0.4.73): content-free pre-gate policy projection; exact gate-redacted task-prompt display after admission; generic repository-health prompts use the existing deep-dive manifest/direct-read gate; worker prompt artifacts require WSP_00/WSP_97/WSP_15, execution plane, closed non-authoritative prompt boundary, and closed fail policy. Prompt text remains advisory and effect authority remains receipt-bound.
- REDDOG_SINGLE_INPUT_AUTHORITY_BOUNDARY_HARDENING_PHASE1 (v0.4.71): operator-only input is classified at ingress; unmarked mixed text and timestamped/JSON/logfmt/command-result diagnostics remain inert; explicit one-field evidence boundaries are supported; resident submission requires a digest-verified process-local Wardrobe owner proof.
- REDDOG_PROGRESSIVE_POLICY_STAGE_RUNTIME_PHASE1 (v0.4.72): audit dialogue remains available without action planning; bounded execution is an explicit UI request but the resident editor runtime remains clamped to audit pending a root-owned activation source. The bounded contract requires complete canonical WSP_15 evidence, exact paths, signed authority, and an independent verifier; high-risk and production effects remain blocked.

- REDDOG_SINGLE_CONVERSATION_INPUT_AND_GOVERNED_ACTION_ROUTING_PHASE1 (v0.4.70): one conversational textarea; bounded intent/evidence separation; assessment-only diagnostics remain advisory; explicit action requests automatically submit to the existing authenticated resident AgentDB/OpenClaw architect cycle after all local gates pass. Signed worker promotion and effects remain backend-owned.

- Semantic HoloIndex grounding is generation-bound to the authenticated owner service. Stale, lexical, unreceipted, or repository-mismatched owner results are withheld and surfaced as an index gap; RedDog never re-indexes during a reasoning run.

- Cursor command: `RedDog: Open`.
- Bottom-composer webview with scrollback output.
- OpenRouter bridge with redaction gate.
- Exact single/Fusion completion-budget parsing with a 131,072 maximum and
  pre-provider fail-closed rejection; Kimi K3 retains its 4,096 floor.
- [x] Fail-closed VS Code workspace capability declarations and a deterministic
  67-file VSIX surface (66 text files plus the icon) derived from the complete runtime require/worker/Python
  closure; live VSCE listing is release-only and creates no artifact.
- [x] Governed Git executable provenance: lexical PATH/PATHEXT binding, exact
  absolute identity/hash proof, Windows Authenticode fail-closed verification,
  pathless child environments, v2 readiness/projection receipts, replacement
  output withholding, and JS-to-Python Start Operations repository receipts.
  Git DLL/helper-closure attestation remains a future hardening boundary.
- WSP_00/WSP_97/WSP_15 operating prompt.
- HoloIndex recall through one governed owner adapter: generation-bound semantic evidence, bounded lexical/direct-read bundles, and no raw extension fallback.
- Manual lead+panel mode for review-packet traceability.
- REDDOG_FUSION_ORCHESTRATOR_PHASE1: internal task classifier, auto effort, schema validator, one repair pass.
- REDDOG_UX_PACKET_POLISH_PHASE1 (v0.3.19): Working Tail above controls; 0102 Role label; Copy MD Run Trace; mojibake flag; validation-failure packet semantics.
- REDDOG_BLOCKED_COPY_POLISH_PHASE1 (v0.3.21, #878): Work Trail dedupe; conservative blocked-local Governed Handoff.
- REDDOG_EXTERNAL_ACCEPTANCE_BASELINE_PHASE1 (docs): fixed 15-prompt pack, rubric, runbook, artifact template for 012 replacement scoreboard.
- REDDOG_WORK_FOCUS_TARGET_DERIVATION_PHASE1 (v0.3.44): repo paths named with read-intent in free-form prose / WSP_99 M2M / "Read first" sections (not only under the exact `Required direct-read targets:` header) are promoted to required direct-read targets so the governed fetch fires even on HoloIndex semantic miss; command/validation fences and scope-out sections excluded.
- REDDOG_WORK_FOCUS_READ_CAPTURE_PROSE_TOKENIZATION_PHASE1 (v0.3.45): flowing-prose `Read first:` lines are tokenized with the bounded path-token regex (not the comma-splitter), so a path followed by prose and an embedded-slash English fragment (`breadcrumb/handoff`) no longer corrupt derived targets; tiered strictness (flowing prose requires a file extension, explicit/M2M/bullet tiers keep slash-OR-extension); slash-only prose fragments reported in `work_focus_targets_dropped_low_confidence` and never flip `target_recall_ok`; `}` added to trailing-punctuation trim.
- REDDOG_EXTENSION_TO_WRE_OPERATIONAL_SPINE_DRYRUN_WIRE_PHASE1 (v0.3.46): Copy MD/review packet emits typed WRE operational spine dry-run preview; no Python spine invocation, worktree create, task execution, OpenClaw enqueue, Hermes dispatch, PR, push, merge, or repo mutation.
- REDDOG_JUDGMENT_GENERATION_WIRING_PHASE1 (v0.3.47): Determine prompts now request canonical `## Determine Answers` JSON and run a local deterministic verifier against already-fetched direct-read evidence; Run Trace/Copy MD expose verifier verdicts and advisory INDEX_GAP metadata. No re-index, WRE enqueue, shell, repo mutation, or network authority is added.
- HOLOINDEX_READONLY_QUERY_GUARD_PHASE1 (v0.3.48): RedDog launches HoloIndex with `HOLOINDEX_QUERY_READONLY=1`; HoloIndex search/query mode is read-only by default, search-time auto-refresh requires explicit `--allow-auto-refresh`, and collection reset refuses read-only query contexts.
- REDDOG_EXTENSION_GOVERNED_WORK_ORDER_RUNTIME_EMISSION_PHASE1 (v0.3.49): WRE preview embeds a full `RedDogGovernedWorkOrder` candidate with digest, derived path scope, HoloIndex evidence posture, nonce, expiry, and fail-closed authority readiness flags. It still does not invoke Python, create a worktree, run tasks, enqueue, push, merge, or settle rewards.
- REDDOG_EXTENSION_WORK_ORDER_PERMISSION_AND_SIGNATURE_BINDING_PHASE1 (v0.3.50): WRE preview candidate now binds supplied permission-snapshot and signed-authority verifier metadata. It can mark a candidate ready only when the permission snapshot is fresh/trusted, the signed-authority result is accepted for the same work order, path scope exists, and the explicit worktree valve is requested. No GitHub probe, crypto verification, WRE invocation, worktree, enqueue, PR, merge, or reward settlement is performed by the extension.
- REDDOG_EXTENSION_TO_WRE_OPERATIONAL_SPINE_RUNTIME_WIRE_PHASE1 (v0.3.51): extension runtime now emits a guarded WRE invoke result and has a stdin-only Python bridge to the landed explicit-valve guard. Default runs skip invocation; Python is called only when a ready candidate plus explicit invoke metadata, sovereign wardrobe-selection receipt, valve environment, permission snapshot, and accepted signed-authority result are supplied. No task execution, file edits, OpenClaw enqueue, Hermes dispatch, PR, merge, or reward settlement is added.
- REDDOG_EXTENSION_OPERATOR_WARDROBE_SELECTION_RUNTIME_BRIDGE_PHASE1 (v0.3.52): extension runtime now calls the deterministic operator-loop wardrobe-selection dry-run and emits its receipt into Copy MD/review packets. This supplies the runtime wire with a local selection receipt while preserving no-execution/no-enqueue and fail-closed authority boundaries.
- REDDOG_EXTENSION_GITHUB_PERMISSION_PROBE_RUNTIME_BRIDGE_PHASE1 (v0.3.53): extension runtime now calls the existing read-only GitHub permission probe and emits a fresh `repo_permission_snapshot` into Copy MD/review packets. This removes the missing-permission-snapshot blocker when `gh` reports trusted repository permission, while preserving no signing, no worktree, no enqueue, no PR/merge, no reward, and no HoloIndex mutation.

## Architecture Direction

This extension is the IDE-side RedDog thin client. RedDog is the lightweight
fast interaction/exchange surface; 0102 is the principal-scoped Digital Twin
and deep cognition/orchestration layer behind it. Resident services host
conversation/model state while OpenClaw supervises admitted work, WRE retains
execution authority, and Hermes receives bounded leaf jobs.

RedDog is the continuous conversation and attention surface across thin
clients. 0102 is the resident FoundUps architect and deep reasoning layer.
Fusion is one internal reasoning mode; authority-bearing work remains in the
signed OpenClaw/WRE/Hermes worker path.

### RedDog and the Recursive 0102 DAE Ecosystem

012 does not orchestrate every worker. 012 talks to RedDog; RedDog exchanges
bounded intent and context with 0102. The deeper 0102 layer participates in the
recursive DAE ecosystem. Autonomous WRE/DAE agents perform bounded work under
OpenClaw supervision and WRE authority; Hermes receives bounded leaf jobs.

```text
012 work focus
  -> RedDog fast interaction / exchange surface
  -> 0102 digital twin / architect layer
  -> recursive 0102 DAE ecosystem
  -> OpenClaw policy / control supervision
  -> WRE execution authority -> Hermes bounded leaf jobs
  -> HoloIndex memory / retrieval
  -> Skillz / Rolodex capability catalog
  -> autonomous WRE/DAE agents
  -> Sentinels / AI overseer review
  -> WRE verification + repo/process authority
  -> CABR / pAVS benefit validation
  -> receipts / memory / recursive improvement
```

Autonomous WRE/DAE agents are NOT 012 work. 012 provides work focus, testing, sovereign approval, and override. 0102 DAEs communicate recursively and perform bounded autonomous work.

Target path:

```text
IDE extension POC
  -> RedDog Architect contract hardening
  -> WSP_109 FoundUps intake packet generation
  -> WRE/OpenClaw/Hermes dispatch surface
  -> pfMALL RedDog surface
  -> governed public FoundUps launch flow
```

## Moshpit conversation navigation and pins (planned)

Status: `SPECIFIED_NOT_IMPLEMENTED`. Canonical requirement:
[Moshpit conversation navigation and pins](docs/MOSHPIT_ACTIVITY_MEMORY_ARCHITECTURE.md#conversation-navigation-and-pins-specified-not-implemented).

- Reuse existing conversation/Breadcrumb/Brain-Memex ownership and inspect the
  Google Wave-inspired GotJunk message components before implementing persistence
  or a new UI. No separate Moshpit memory store.
- Add contextual pin/unpin for messages, Markdown blocks and artifacts; a single
  bottom/thumb-accessible pin icon opens a scoped tray and jumps to original
  sources. Pins retain source identity/revision and current access checks.
- Show conversation history oldest-above/latest-near-bottom, preserve the reading
  anchor while paging or receiving live replies, and retain a return-to-latest
  action. The newest-first project activity/audit view remains separate.
- Select the smallest implementation slice using WSP_15 after owner/dependency
  reconciliation. Verify pin persistence/isolation, source lifecycle, pagination,
  focus and scroll behavior in isolated soft-proto; desktop and physical-phone
  acceptance are outstanding. A documented requirement is not runtime readiness.
- Reconcile project-Moshpit activity filtering through the canonical
  [principal-significance inclusion gate](docs/MOSHPIT_ACTIVITY_MEMORY_ARCHITECTURE.md#principal-significance-inclusion-gate-include--exclude--needs_resolution)
  (`include` / `exclude` / `needs_resolution`), `0102-delegated` consequential-result
  attribution, `EVIDENCED` truth class, and 14 acceptance cases while keeping
  recoverable conversation history and pinned sources separate, preserving Contact
  and read-only Memex emitter boundaries, and routing stale HoloIndex updates
  strictly through the governed `WSP_00` / WRE / CI maintenance owner.

This is part of the existing Moshpit/RedDog roadmap, not a parallel Wave project.

### Next bounded slices: actions, search and AutoPost convergence (2026-11-17)

Canonical contract: [Moshpit RedDog layers, actions, search and AutoPost convergence](docs/MOSHPIT_ACTIVITY_MEMORY_ARCHITECTURE.md#reddog-layers-moshpit-actions-search-and-autopost-convergence-2026-11-17-proposed).

- **Reconcile first:** inspect existing Wave message components (never route private captures/chats through `gotjunk_messages`/`gotjunk_blobs` public-read Firestore rules), RedDog thread/history owner, PAL, Breadcrumb/Brain-Memex projection, AutoPost capture/DAEmon and current PRs; classify actual runtime readiness before allocating a sprint.
- **2026-12-15 Kitchen WAVE Integration (`WAVE-MODULE-20261215`, `VERIFIED_LOCAL`):** `modules/communication/moltbot_bridge/src/kitchen_wave_adapter.py` binds the portable `FOUNDUPS/fractal-mall` `engine/wave/kitchen.py` state machine (`READY -> CLAIMED -> BUILDING -> REVIEW -> VERIFIED -> INTEGRATED`) to `AgentDB.add_breadcrumb(..., data={"moshpit": ...})`, `moshpit_projection.py`, and read-only `docs/0102_session_briefings/work_ledger.schema.json` projections without creating a duplicate authoritative ledger, enforcing `denied_prefixes=("gotjunk_",)` via `WaveBoundaryViolation` and non-self-certification (`auditor != builder` on agent and session). Live deployment, auth, concurrency and recovery remain production gates. The [Kitchen procedure](../../.claude/skills/foundups-kitchen/SKILL.md) identifies the Drive ACTIVE row as the sole claim record. Gmail retains the recipe and applicable legacy receipts.
- **Ordered WSP_15 sprint dependency sequence:**
  - **Sprint 1 — Moshpit Navigation** (`C2 + I5 + D5 + Imp5 = 17`, **P0**): conversation history navigation, stable reading anchor on incoming messages, bottom pin tray, idempotent pin/unpin, return-to-source, and explicit separation of generic conversation (oldest-above/latest-near-bottom), AutoPost white Moshpit (swipe-up over live camera, latest-at-top), and project Moshpit (newest-JST-day-first).
  - **Sprint 2 — Contextual Actions** (`C2 + I5 + D4 + Imp5 = 16`, **P0**): text-labeled long-press menu (`Pin / Unpin`, `Audit`, `Store`, `Archive`, `Delete`), archive-not-delete, confirmed delete with `DeletionReceipt`, non-certifying `Audit`, truth-preserving `Store`, and zero external side effects.
  - **Sprint 3 — Scoped Search** (`C3 + I4 + D4 + Imp4 = 15`, **P1**): active-context default (`conversation`, `pins`, `foundup_moshpit`), explicitly selected/authorized cross-FoundUp scope, provenance, source jump, and bounded pagination.
  - **Sprint 4 — RedDog Controls & Muzzle** (`C3 + I4 + D4 + Imp4 = 15`, **P1**): shared `+` controls (`AI Models`, `Listening`, independent `Muzzle` output mute, `Reasoning: Instant [default] / Think / Deep / Auto [post-verification]`, `Autoplay`, `DAEmon`, left/right switchable RedDog placement); preserve open decisions on muzzled queueing and recording-mic linkage.
  - **Sprint 5 — AutoPost Integration** (`C4 + I4 + D3 + Imp4 = 15`, **P1**): shared translucent dock below shutter with `+` and RedDog, sticky video recording toggle (stop never shoots a photo), local perception proposal + 012 review/correction, PAL/Breadcrumb/Brain-Memex admission into Moshpit; zero automatic public upload or identity assertion.
  - **Sprint 6 — 0102 Continuity** (`C4 + I4 + D3 + Imp4 = 15`, **P1**): authenticated 0102 context retrieval, reconnect, open-loop recovery, bounded `Instant -> Think -> Deep` escalation, and separate Lick encounter-consent boundary.
  - **Sprint 7 — DAEmon Verification** (`C3 + I3 + D3 + Imp3 = 12`, **P2**): model load duration, inference latency, media/network symptoms, failed actions, retries, recovery, and 012 corrections via existing DAEmon owners (no duplicate telemetry DB).
  - **Sprint 8 — SoftProto capture evidence handoff** (`C4 + I5 + D4 + Imp5 = 18`, **P0 dependency for preview acceptance**): reuse the existing SoftProto preview and external AutoPost capture owners; require a real phone-openable exact-revision link, persistent or explicitly restored RedDog context, user-authorized on-demand screenshot then bounded ten-second recording, synchronized sanitized DAEmon event window, preview/consent/stop and correlation receipt into the existing feedback/task owner. No parallel recorder, logger or task queue; do not merge UI runtime without physical-phone tap/swipe acceptance. Continuous cross-app sharing remains deferred.
- **Testing:** phone-sized soft-proto, desktop pointer/keyboard, and physical-device acceptance (when authorized), cross-principal denial, reconnect, revoked/deleted/superseded sources, permission denial, corrected classification and audit receipts. Use WSP_15, WSP_97 and soft-proto promotion gates.


## WSP_15 Priorities

| Work Item | Complexity | Importance | Deferability | Impact | MPS | Priority | Notes |
|---|---:|---:|---:|---:|---:|---|---|
| Layout + RedDog Architect contract | 2 | 5 | 5 | 4 | 16 | P0 | Required for usable 012 feedback loop |
| Tier-0/Tier-1 memory files | 1 | 4 | 4 | 4 | 13 | P1 | Required for HoloIndex discovery |
| WSP_109 intake packet mode | 3 | 5 | 4 | 5 | 17 | P0 | Converts external project ideas into FoundUps intake artifacts |
| Review packet persistence | 3 | 4 | 3 | 4 | 14 | P1 | Enables outcome learning and model performance memory |
| pfMALL RedDog binding | 4 | 5 | 3 | 5 | 17 | P0 | Public/operator surface after safety contracts harden |
| WRE/OpenClaw dispatch bridge | 4 | 5 | 3 | 5 | 17 | P0 | Must remain governed; extension cannot dispatch directly |
| Linked-worktree authority fingerprint isolation | 3 | 5 | 5 | 5 | 18 | P0 | Tests-first follow-up: tolerate unrelated shared-store additions while binding the checked-out HEAD/ref, index, config, and safety invariants |

## External RedDog Lane Queue (post-#888) - historical snapshot

Goal: **RedDog replaces Claude Code-style work** - not only extension polish. Advisory RedDog must bridge to governed WRE execution before random implementation.

This block preserves the queue recorded after PR #891; it is not a current PR
tracker or runtime-readiness claim. Current reconciliation (verified against
GitHub and commit ancestry on 2026-08-21): the numbered `DONE` entries below
are merged; the former live-enqueue contract and FoundUpJob adapter dry-run
landed in PRs #905 and #904 respectively; and later merged work contains the
bounded worktree-create spine. Those merges do not grant live enqueue, task
execution, push, or merge authority. Current authority blockers are stated in
the top-level `Status` section and the detailed slice records below.

```text
DONE
1. #886 Unicode / UTF-8 bridge (ca5703611, v0.3.25)
2. #888 schema repair hardening (9c3a8f829, v0.3.27)
3. #889 governed repo work-order contract (764084bc4)
4. #890 governed work-order dry-run validator (bd68ab83a)
5. #891 post-#890 queue docs (3cbc58913)
6. #892 GitHub permission probe (21aeff32d)
7. #893 OpenClaw policy gate (329db7113)
8. #894 Hermes-compatible receipt (b42db2165)
9. #896 runtime invocation dry-run (f65ecff4e)
10. #897 WRE isolated worktree executor contract (2fe60a280)
11. #898 WRE executor plan dry-run (e215bf890)
12. #899 RedDog continuation memory (c70433d7d)
13. #901 OpenClaw FoundUpsJob adapter contract (2c8df23dd)
14. #903 WRE execution valve (2761f2e65)

P0 NEXT (historical label at snapshot time)
15. REDDOG_OPENCLAW_LIVE_ENQUEUE_CONTRACT_PHASE1
    - refreshed contract boundary for future live OpenClaw enqueue; no runtime enqueue
15. REDDOG_OPENCLAW_FOUNDUPJOB_ADAPTER_DRYRUN_PHASE1
    - propose FoundUpsJob / autonomous_task intake; no live enqueue

P1 (historical label at snapshot time)
16. REDDOG_WRE_ISOLATED_WORKTREE_EXECUTOR_WORKTREE_CREATE_PHASE1
    - first real isolated worktree; valve OPEN only
17. REDDOG_WRE_OPERATIONAL_SPINE_WORKTREE_CREATE_PHASE1
    - compose invocation dry-run -> executor plan -> valve -> worktree create; no task execution
18. REDDOG_SANITIZED_TARGET_CONTEXT_PROVENANCE_PHASE1
19. REDDOG_RUN_TRACE_TELEMETRY_CORRECTION_PHASE1
20. HOLOINDEX_REDDOG_GOVERNED_WORK_ORDER_INDEX_GAP_PHASE1
21. HOLOINDEX_REDDOG_WRE_EXECUTOR_CONTRACT_INDEX_GAP_PHASE1
22. HOLOINDEX_REDDOG_WRE_EXECUTOR_DRYRUN_INDEX_GAP_PHASE1
23. HOLOINDEX_REDDOG_OPENCLAW_ADAPTER_CONTRACT_INDEX_GAP_PHASE1

P2/P3 (historical label at snapshot time)
24. REDDOG_REVIEW_CONSENSUS_RECEIPTS_PHASE1
25. REDDOG_AUTONOMOUS_MERGE_POLICY_PHASE1 (blocked)
```

**Rationale:** Sanitized provenance and telemetry are real polish issues, but the strategic blocker is that RedDog still cannot safely become a worker. The work-order contract is the missing bridge between "advisory RedDog" and "RedDog can direct WRE to do meaningful code work."

## Next Slices

### RedDog extension.js WSP_62 decomposition

- **Owner:** RedDog Maintainers.
- **Temporary exemption expiry:** 2026-09-30 (2026-Q3 technical-architect review).
- **Current boundary:** `extension.js` is a measured 8,400-canonical-LF-line legacy thin-client integration file, at the candidate gate's reduced ceiling and below the temporary 8,428-line exemption. `no_growth: true` is a hard containment ceiling, not permission to grow. Conversation intent/depth/effect policy now lives in `conversation_plane_policy.js`; generation-bound HoloIndex logic remains in its focused module, repository-audit receipt projection lives in `repo_audit_grounding.js`, and webview CSP/nonce construction lives in `webview_security.js`. This measurement does not assert that every inherited touched function is within the ordinary WSP_62 function limit; `callFusion` retains its exact temporary exemption.
- **Holo lifecycle extraction:** generation/receipt admission, bundle projection,
  configured-interpreter provenance, and owned child lifecycle are separate
  runtime modules below 400 physical lines. Interpreter SHA-256 proof streams
  64 KiB descriptor chunks on a worker thread; the 256 MiB acceptance ceiling
  is unchanged and no whole-file executable allocation remains. The closed
  package surface is consequently 67 files (63 runtime plus 4 public files,
  including the repository-authoritative license).
- **Remediation:** extract model configuration plus stdin bridge invocation first, then UI rendering, retrieval/context assembly, and governed work-order receipt composition into separately tested JavaScript modules of at most 400 lines.
- **Parity gate:** retain the focused Fusion panel ingress/payload contract and exhaustive extension contract across each extraction; preserve no-network, stdin-only model payloads and review-packet truth.
- **Exit criterion:** remove `extensions/reddog/wsp_62_exemptions.yaml` once `extension.js` and its touched functions comply with WSP_62 limits. If the expiry arrives first, block additional extension feature work and renew only through a new architect-reviewed remediation slice.

### RedDog advisory Python bridge WSP_62 decomposition

- **Owner:** RedDog Maintainers.
- **Temporary exemption expiry:** 2026-09-30 (2026-Q3 technical-architect review).
- **Current boundary:** `scripts/advisory_model_once.py` is 1,217 lines, an inherited 17-line overage above its temporary 1,200-line file ceiling; this candidate adds no lines to it. Pure bounded input/formatting lives in the 266-line `reddog_advisory_bridge_support.py`; panel collection remains a focused 39-line function. `_run_foundups_fusion_core` is 189 lines and `main` is 188 lines, both below their unchanged 201-line exact-function ceiling but above the ordinary 50-line threshold. The exemption is containment debt, not permission for growth or a global-green claim.
- **Remediation:** extract manual Fusion provider fan-out, quorum/synthesis assembly, request normalization, and CLI routing into focused helpers while preserving a single stdin/stdout bridge contract.
- **Parity gate:** retain both focused panel-mode matrices, hostile metadata proofs, provider-call fail-closed assertions, and the exhaustive RedDog extension contract across each extraction.
- **Exit criterion:** remove the `scripts/advisory_model_once.py` entry from root `wsp_62_exemptions.yaml` once both named functions are at most 50 lines. If the expiry arrives first, block additional bridge feature work and renew only through a new architect-reviewed remediation slice.

### REDDOG_EXTERNAL_ACCEPTANCE_BASELINE_PHASE1

- **Baseline pass (v0.3.21):** 15 fixed prompts, 012 rubric, redacted artifact template (`docs/REDDOG_EXTERNAL_ACCEPTANCE_BASELINE_PHASE1.md`).
- Measures "Can 012 use Foundups(R)Agent instead of Claude Code for advisory work?" - does **not** require fixes in the same slice.
- **Replacement pass (future):** rerun same pack after HoloIndex index-gap and dispatch improvements; compare against baseline artifacts in `docs/acceptance/`.

### REDDOG_EXTERNAL_ACCEPTANCE_REPLACEMENT_PHASE1

- Re-run baseline prompt pack after HOLOINDEX + dispatch slices land.
- Pass criteria: improved rubric scores and 012 verdicts vs baseline artifacts.

### FOUNDUPS_AGENT_INTAKE_MODE_PHASE1

- Assess arbitrary external repositories for FoundUps integration readiness.
- Produce advisory WSP readiness audit, FoundUps intake packet, Skillz map, and integration risk report.
- No automatic onboarding, repo mutation, package install, or execution.
- Governed WRE handoff recommendation only.

### REDDOG_BRIDGE_HARDENING_PHASE1

Addendum B required controls (after v0.3.15 lands):

- Python resolver: configured path -> .venv/venv -> system fallback; report selected interpreter in non-secret metadata
- Subprocess output caps: hard stdout/stderr caps; kill on exceed; bounded failure reason
- Orphan cleanup: webview dispose kills in-flight bridge child
- Python panel cap: advisory_model_once.py max 6 panel_models
- Retry invariant: only HTTP 429/502/503, max 2 retries, same redacted body, no re-redaction, no retry on redaction block or 400-class (except 429)
- Retry tests: 429-then-success and 400-no-retry
- Context budget: bounded char budget before bridge; truncation_applied + truncation_reason in packet
- Failure taxonomy: redaction_blocked, valve_closed, missing_key, timeout, retry_exhausted, http_error, malformed_response, subprocess_failed, output_cap_exceeded

Add slice spec section before WSP_15 table or after - actually add to ROADMAP with full acceptance criteria

### REDDOG_REDACTION_GATE_CONTEXT_ERROR_DIAGNOSTIC_PHASE1

- **Trigger:** Post-#882 EXT-ACC-001/003 probe returns `redactor_error` on `wsp_holo_skillz` bounded context (~25k chars).
- **Purpose:** Identify what in post-#882 bounded context triggers `redactor_error`; preserve fail-closed behavior.
- **In scope:** Low-cardinality reason telemetry; safe category reporting (`blocked_policy`, `residual_forbidden`, `non_text_context`, etc.); redaction tests.
- **Out of scope:** Policy weakening; raw blocked snippets in Copy MD; OpenRouter routing changes.
- **Acceptance:**
  - Same EXT-ACC-001 prompt no longer returns `redactor_error`
  - If blocked, reports specific safe category (not generic `redactor_error`)
  - No raw blocked content included
  - Redaction gate tests pass
- **Blocks:** `REDDOG_CONTEXT_TARGET_CONTENT_INCLUSION_PHASE1` until diagnostic lands and probe reruns successfully.

### HOLOINDEX_REDDOG_EXTENSION_INDEX_GAP_PHASE1

- Index `extensions/reddog/extension.js`, `scripts/advisory_model_once.py`, and Skillz/Rolodex discovery paths.
- Improve semantic recall for RedDog auto-router, WSP_15/97, and governed-handoff queries.
- Add regression retrieval tests so extension bridge code ranks above adjacent WRE routers.
- **Status:** **LANDED** #882 (`99d0e35c2`) - ranking + target recall telemetry only; not source-content inclusion.

### REDDOG_WORK_FOCUS_READ_CAPTURE_PROSE_TOKENIZATION_PHASE1 (v0.3.45)

- **Status:** VERIFIED_READY (draft PR only; do NOT self-merge -- merge is harness/012-gated, VSIX build is a 012 host step). P0 hotfix on the live derivation path.
- **Problem (OBSERVED):** a real 0.3.44 run on a FLOWING-PROSE `Read first:` prompt (three files named in one sentence, `.../breadcrumb_tracer.py. Determine ...` then `and the breadcrumb/handoff layer`) reported `target_recall_ok: false`. The read-capture branch tokenized the prose line with the COMMA-splitter, gluing trailing prose onto the path (`breadcrumb_tracer.py. Determine current lane-state sources` -> `not_a_file`, breadcrumb_tracer.py MISSED) and capturing the embedded-slash English fragment whole (`and the breadcrumb/handoff layer` -> garbage). Result `required_targets_total=4 / recalled=2`.
- **Fix (extension.js only; no Python change):** (A) NON-bullet read-capture prose is tokenized with the bounded path-token regex (`extractInlinePathTokens` via new `extractProsePathTokens`), not the comma-splitter; CLEAN BULLETS keep the comma/`or`-splitter to preserve the `a / b / c` alternatives shape. (B) Tiered strictness: flowing-prose tokens (read-first prose + inline + backtick) are required ONLY with a lowercase file extension (file shape); slash-only-no-extension prose fragments (`breadcrumb/handoff`) are dropped, reported in `work_focus_targets_dropped_low_confidence`, and EXCLUDED from `required_targets_total` / `_missing` (cannot flip `target_recall_ok`). Explicit header / M2M / clean bullets keep the broader slash-OR-extension tier. (C) `normalizeTargetPath` adds `}` to the trailing-punctuation trim set.
- **Guards / reuse:** `extractProsePathTokens` REUSES the existing bounded ReDoS-safe `extractInlinePathTokens` (no new backtracking regex); `stripListMarker` untouched. Governed direct-read gate (`bundle_json.py`) unchanged; derived paths still flow through it. No ranking/index/reindex change; no live-writer / orchestration-brain / budget-prioritization change.
- **Telemetry:** `work_focus_targets_dropped_low_confidence` (OBSERVED). Tests WFTD-015..WFTD-020 (the exact failed 0.3.44 prose prompt as fixture) plus WFTD-001..014 regression.
- **Follow-up:** none new (budget-prioritization deferred to Phase 2, out of scope here).

### REDDOG_WORK_FOCUS_TARGET_DERIVATION_PHASE1 (v0.3.44)

- **Status:** VERIFIED_READY (draft PR only; do NOT self-merge -- merge is harness/012-gated, VSIX build is a 012 host step).
- **Problem (OBSERVED):** a real multi-lane-orchestration audit named three repo files in prose bullets, not under the exact `Required direct-read targets:` header -> `required_targets_total: 0`, `direct_read_fetch_attempted: false`; the whole direct-read stack stayed dormant. RedDog was retrieval-blind to free-form targets.
- **Fix (extension.js only; no Python change):** `deriveWorkFocusTargets(taskText)` derives required direct-read targets from read-intent shapes (`Read first:` / `READ BEFORE EDITING`, WSP_99 M2M `READ:` arrays, M2M `CTX.FILES` / `CTX: FILES:` arrays, markdown bullet path lists, inline + backticked prose paths). `collectRequiredTargets(taskText)` merges the explicit-header list (FIRST, byte-identical for the header-only shape) with derived targets, deduped case-insensitively; `evaluateTargetRecall` + `buildBoundedRepoContext` consume the merged list so a named path makes `required_targets_total > 0` and fires the SAME governed direct-read fetch regardless of HoloIndex recall.
- **Guards:** (A) bounded/anchored ReDoS-safe path-TOKEN regex (slash-less token requires a LOWERCASE extension, so M2M keys / acronyms and surrounding prose words are not captured); (B) command/validation fences (```powershell / ```bash with `git diff --check`, `node --check`, `python holo_index.py ...`) and scope-out / `Do NOT touch` / `OUT OF SCOPE` sections excluded; ambiguous read-intent prefers precision.
- **Governance:** denied paths (`.env`, traversal, secret-like) emitted honestly and rejected by the UNCHANGED Python direct-read gate; denylist / byte budgets / redaction / packing untouched. No ranking/index/reindex change; no live-writer / orchestration-brain change.
- **Telemetry:** `work_focus_targets_derived`, `work_focus_target_derivation_sources` (both OBSERVED). Tests WFTD-001..WFTD-013 including a real end-to-end regression on the multi-lane prompt.
- **Follow-up if not indexed:** `HOLOINDEX_REDDOG_WORK_FOCUS_TARGET_DERIVATION_INDEX_GAP_PHASE1` (SPECIFIED_NOT_IMPLEMENTED).

### REDDOG_REQUIRED_TARGET_MARKER_FORGERY_HARDENING_PHASE1 (v0.3.39 -> v0.3.40 dedup -> v0.3.41 all-section + legacy-path closure)

- **Status (v0.3.41):** VERIFIED_READY. Closes the LAST two forgery vectors so `forgery_inert=true`
  holds on ALL paths/sections, not only the authoritative (packProtected=true) path.
  - **VECTOR A (incomplete lower-section neutralization):** four raw file-body lower sections still
    pushed UN-neutralized content that could carry a literal `### Required direct-read target: <path>`
    marker minted from file CONTENT -- target-recall (`buildTargetRecallContentSection`), WSP_97 excerpt
    (`buildWsp97ProtocolExcerpt`), Skillz/Wardrobe/Rolodex (`skillzWardrobeRolodexContext` ->
    `readBoundedRepoFile`), and the plain direct-read section (`buildDirectReadContentSection`, reachable
    only when packProtected=false). Fix: EVERY `lowerSections.push(...)` now routes through
    `neutralizeRequiredTargetMarker`; no file-body section can emit the marker prefix into the splitter.
  - **VECTOR B (legacy None path):** `audit_context=true` + `packProtected=false` (direct-read code_hits
    present -> audit_context true, `direct_read_fallback_used` false -> `authoritativePacked=[]`) collapsed
    `[]` -> `None` in `scripts/advisory_model_once.py`, hitting the legacy `_isolate_required_targets(None)`
    no-filter path where every marker (incl. content-minted phantoms) is checked/counted. Fix: under
    `audit_context_requested` forward an EXPLICIT EMPTY tuple `()` -> the gate builds an EMPTY
    `authoritative_set` so every marker folds back as ordinary content (checked==0, no forged
    `blocked_paths`), while a real token in a folded body STILL fails the whole payload closed. Non-audit
    legacy behavior stays byte-identical (absent/empty -> None); the direct None legacy contract unchanged.
- **Completeness / forward-safety (v0.3.41):** MFH-J-008 ENUMERATES every `lowerSections.push` site and
  asserts 100% route through `neutralizeRequiredTargetMarker` -- a FUTURE new raw-body section pushed
  un-neutralized fails the runner rather than silently reopening the forgery. MFH-J-007b pins the four new
  file-body call sites. Python: `test_mfh_vectorb_*` (empty-set folds every marker, zero counts, still fails
  closed on a token, differs from legacy None) + `test_vectorb_*` (bridge forwards `()` under audit_mode,
  `None` on the non-audit path). No weakening: identification/counting-only; no ACTION_BLOCK detector
  relaxed; `AUDIT_STRUCTURAL_CATEGORIES` untouched; #917 content-safety + #914 budget preserved.

### REDDOG_REQUIRED_TARGET_MARKER_FORGERY_HARDENING_PHASE1 (v0.3.39 -> v0.3.40 dedup completion)

- **Status:** VERIFIED_READY (this slice). Required-target telemetry is now AUTHORITATIVE and
  unforgeable by file content. JS `computeRequiredTargetContextProof` iterates the packer's
  structured record (`protectedInfo.included_paths`) plus `requiredTargetSectionSurvived`, NOT marker
  substrings scanned from merged text. JS `neutralizeRequiredTargetMarker` breaks literal marker bytes
  inside excerpt bodies at pack time (defense-in-depth). The extension threads
  `required_targets_authoritative_paths` through the bridge payload as `required_target_paths`; Python
  `_isolate_required_targets(context, authoritative_paths)` treats marker-delimited sections as
  required-target sections only when their path is in the authoritative list -- phantom markers minted
  by file content fold back as ordinary content and cannot inflate checked/passed/blocked/missing or
  forge `blocked_paths`.
- Root cause it fixes: marker-reparse forgery -- realistic self-referential audit bodies containing
  `### Required direct-read target: <path>` could flip never-fetched targets to in_model_context (JS)
  or mint phantom sections that inflated per-target redaction counts (Python).
- **v0.3.40 dedup completion (closes the residual duplicate-authoritative bypass):** the 0.3.39 JS
  neutralization protected only the packed EXCERPT bodies; the LOWER sections (git diff, HoloIndex
  recall JSON, active editor) merged UN-neutralized into the same `gate_context` Python splits, so a
  MODIFIED required file whose OWN body contains its authoritative marker line rendered a SECOND marker
  section that normalized to an ALREADY-authoritative path -- checked/passed exceeded the authoritative
  count and a hard-block token in that diff body forged a `blocked_paths` entry for the clean protected
  section. Closure: (1) PRIMARY robust fix -- Python per-path dedup in `_isolate_required_targets`
  (first occurrence is authoritative; any later marker whose normalized path is already-consumed folds
  back as ordinary content) so each authoritative path is checked/passed/blocked AT MOST ONCE and the
  invariant checked/passed/blocked/missing <= authoritative count now HOLDS FOR REAL; (2) defense-in-depth
  -- `neutralizeRequiredTargetMarker` now also wraps the git-diff / HoloIndex-recall / active-editor
  lower-section bodies before assembly; (3) JS threading contract assertion (MFH-J-006) pins the bridge
  payload line that sets `required_target_paths` from `bridgeMeta.required_targets_authoritative_paths`
  so a future edit cannot silently drop it (which would make Python receive None -> forgeable fallback).
- No weakening: identification-only. No ACTION_BLOCK detector relaxed; AUDIT_STRUCTURAL_CATEGORIES
  untouched; #917 per-target isolation preserved (one blocked sibling omitted, rest survive).
- Tests: 9 Python MFH tests (6 authoritative + 3 dedup regression) -- 98/98 gate pass; the 3 dedup tests
  FAIL without the per-path dedup (proven non-vacuous) and PASS with it; contract MFH-J-001..007
  adversarial + threading + lower-section-neutralization proofs; full JS contract suite exit 0 on 0.3.40.
- Golden bar: 6-file prompt yields `required_targets_in_model_context: 6`,
  `required_targets_context_missing: []`, `required_targets_redaction_blocked: 0`; adversarial fixture
  with embedded phantom AND duplicate-authoritative markers cannot inflate counts;
  `required_targets_redaction_checked` never exceeds authoritative packed count.
- Stacked on REDDOG_REDACTION_PER_TARGET_ISOLATION_PHASE1 (#917).

### REDDOG_REDACTION_PER_TARGET_ISOLATION_PHASE1 (v0.3.38)

- **Status:** VERIFIED_READY (this slice). The audit-mode redaction gate now isolates each
  required-target excerpt INDEPENDENTLY. When the merged context carries the stable marker
  `### Required direct-read target: <path>`, the Python redaction layer
  (`fusion_redaction_gate.py::_isolate_required_targets`) splits it into preamble + per-target
  sections, evaluates each section's block status on its own, OMITS only the sections that hit a
  non-audit-structural hard block (marker + a redaction notice kept, body gone), preserves the rest,
  reassembles, and runs the UNCHANGED whole-context audit-mode gate over the survivors.
- Root cause it fixes: the packing path (#914) merged all required excerpts into ONE context gated as
  a single unit, so ONE hard-block token (private_reasoning / private_key_residual) blocked the ENTIRE
  payload (`redacted_context=None`) and dropped ALL required targets even in audit_mode.
- No weakening: granularity-only change. No ACTION_BLOCK detector relaxed; nothing added to
  AUDIT_STRUCTURAL_CATEGORIES; audit-mode value-vs-structure behavior unchanged; a blocked target's
  secrets never reach the model. Fail-closed: no markers / ambiguous split / block outside a section
  all fall back to the unchanged whole-context block.
- Telemetry: 5 new counts-only fields in the Run Trace scorecard (`required_targets_redaction_checked`,
  `_passed`, `_blocked`, `_blocked_paths`, `_blocked_reasons`), emitted by the gate report through the
  bridge. Default zero/empty on the non-audit / no-marker path (backward compatible).
- Golden bar: the 6-file FoundUps-creation audit (clean, 0 triggers) yields
  `required_targets_redaction_blocked: 0` and `required_targets_in_model_context: 6`. Adversarial proof:
  N>=3 sections with exactly ONE private_reasoning trigger -> only that target omitted, the rest survive,
  overall gate passes. 89/89 Python redaction tests pass; JS contract suite exit 0 on 0.3.38.
- Stacked on REDDOG_RUN_TRACE_BUILD_VERSION_FIELD_PHASE1 (#916).

### REDDOG_RUN_TRACE_BUILD_VERSION_FIELD_PHASE1 (v0.3.37)

- **Status:** VERIFIED_READY (this slice). The `## Run Trace` scorecard now emits
  `- extension_version: <EXTENSION_VERSION>` near the top of the block (after the header, before the
  role/tier fields). It reads the real installed-build constant, NOT any prompt/packet/model value.
- Incident driving it: a golden rerun was mistakenly run on a STALE 0.3.34 build while the model OUTPUT
  header claimed "Build: 0.3.36" (it parroted a "Version expected:" prompt line). The trace carried no
  machine-checkable build field, so staleness was invisible from telemetry.
- Purely additive telemetry. No packing/redaction/fetch/continuation change; no new file-read; no
  execution authority.
- Golden bar: `buildRunTraceSection(...)` output contains `- extension_version: ` == package.json version;
  the source line reads the EXTENSION_VERSION constant. 012 gates build staleness on this field, not model
  text.
- Stacked on REDDOG_CONTINUATION_DEFAULT_OFF_PHASE1 (#915).

### REDDOG_CONTINUATION_DEFAULT_OFF_PHASE1 (v0.3.36)

- **Status:** VERIFIED_READY (this slice). The webview "Use last RedDog packet" checkbox now defaults
  UNCHECKED - continuation is opt-IN, not opt-out. One-line HTML edit removed the `checked` attribute; the
  feature stays manually available (012 checks the box to append the prior WSP_97-safe summary).
- No backend logic change: the #911 fail-closed backend (`message.useLastPacket === true`) already treats
  missing/false as OFF, so an unchecked default yields `continuation_enabled=false` AND
  `continuation_appended=false` with no new code. The "Continuation: disabled for this run." status line
  (from #911) renders by default.
- No packing change (#914), no direct-read change, no redaction change, no new telemetry.
- Golden bar: default submit yields continuation_enabled=false AND continuation_appended=false; manual
  check still appends when a prior packet exists. Golden rerun no longer needs a manual uncheck.
- Stacked on REDDOG_REQUIRED_TARGET_CONTEXT_PACKING_PHASE1 (#914).

### REDDOG_REQUIRED_TARGET_CONTEXT_PACKING_PHASE1 (v0.3.35)

- **Status:** PACKING COMPLETE (this slice). Golden 6-file FoundUps-creation audit on 0.3.34 proved senses
  PASS (direct_read_fallback_used=true, 6/6 recalled) and audit egress PASS, but the MODEL claimed fetched
  files were "not in bounded context". Root cause = PACKING: `buildBoundedRepoContext()` joined all sections
  then applied one `.slice(0, 42000)` tail cut, so the HoloIndex JSON blob + git diff + self-file
  `extension.js` snippet crowded out the fetched required-target excerpts.
- Fix: when an explicit "Required direct-read targets" list is present AND the governed fetch succeeded, pack
  a PROTECTED required-target block FIRST with stable markers `### Required direct-read target: <path>`
  (per-target min 1800 / max 6000 chars, protected total 30000). Lower-priority sections yield to the 42K cut;
  the self-file snippet is demoted/omitted and can never precede the required-target markers.
- Proof (ADDENDUM B): `required_targets_in_model_context` / `_context_missing` / `_context_chars` /
  `_context_truncated` computed from the FINAL post-cut context string (marker scan), not fetch telemetry.
  Run Trace shows BOTH `required_targets_recalled` (fetched) and `required_targets_in_model_context`
  (model-visible).
- Backward compat: no required list => byte-identical packing, proof fields `unknown`. No new fs read path,
  no execution authority, no redaction/allowlist change.
- Tests: RTP-001..005 + ADDENDUM B in `verify_extension_contract.js` (`GOLDEN_6FILE_FOUNDUP_PROMPT`).
- HoloIndex: static anchors in INTERFACE/ModLog; indexing follow-up
  `HOLOINDEX_REDDOG_REQUIRED_TARGET_CONTEXT_PACKING_INDEX_GAP_PHASE1` if queries still miss the packing files.

### REDDOG_AUDIT_CONTEXT_BRIDGE_WIRE_PHASE1 (v0.3.34)

- **Status:** WIRE COMPLETE (this slice). Golden 0.3.33 proved senses stack PASS but egress FAIL
  (`BLOCKED_LOCALLY`) because `audit_mode` never reached `advisory_model_once.py`.
- Wire path: `buildDirectReadContentSection().audit_context` -> `buildBoundedRepoContext().audit_context`
  -> `callFusion()` payload `audit_context` -> `evaluate_redaction_gate(..., audit_mode=True)`.
- Run Trace: `audit_context_requested`, `audit_context_applied`.
- Default path unchanged: no governance direct-read => strict gate unchanged.
- HoloIndex: static anchors in INTERFACE/ModLog; indexing follow-up
  `HOLOINDEX_REDDOG_AUDIT_CONTEXT_BRIDGE_WIRE_INDEX_GAP_PHASE1` if queries still miss implementation files.

### REDDOG_DIRECT_READ_FALLBACK_BY_PATH_PHASE1 (slice 2/3)

- **Status:** GOVERNED FETCH (this slice), stacked on slice 1 (#906). When slice-1's detector reports
  `index_gap_detected=true` with missing required targets, the extension asks the Python bundle layer to FETCH
  those exact repo files (via `--bundle-must-include`) so RedDog reasons on real source instead of HOLDing blind.
- Fetch lives in `holo_index/cli/commands/bundle_json.py::_direct_read_fetch` (NOT raw fs in extension.js; no
  shell-out, no model/router change). Fetched hits splice into `code_hits`; slice-1 recall re-runs and flips
  `target_recall_ok` true; `direct_read_fallback_used=true`.
- HARD security allowlist: repo-relative only; realpath must stay in repo root (rejects absolute, `..` traversal,
  symlink-escape); hard-deny `.env*`/`*.pem`/`*.key`/`id_rsa*`/`id_ed25519*`/`*.p12`/`*.keystore`/
  `*secret*`/`*credential*`/`*token*`/`.git/`; per-file cap (12KB) + total budget (96KB) spread across many
  targets; denials recorded (`direct_read_rejected`), never abort the bundle.
- New telemetry: `direct_read_paths`, `direct_read_rejected`, `direct_read_bytes`, `direct_read_truncated`.
- **Slice boundary:** NO redaction-category change, NO audit-mode change (slice 3); NO execution authority.
  Fetched content passes the EXISTING redaction gate unchanged (governance content may still be over-sanitized
  until slice 3 - that is the slice-3 deliverable). Slice-2 bar = targets fetched + present + recall satisfied,
  NOT final answer quality.

### REDDOG_TARGET_RECALL_PATH_AWARE_PHASE1 (slice 1/3)

- **Status:** DETECTOR ONLY (this slice). Parse an explicit "Required direct-read targets" prompt list; compare against
  content-bearing bundle locations (path-aware), with a self-file guard so retrieving `extension.js` (RedDog itself)
  cannot satisfy a required target.
- Fixes the `content_included(any file) != required_targets_recalled` false negative: RedDog now HONESTLY reports
  `index_gap_detected=true` when required targets are absent instead of falsely reporting no gap.
- New scorecard fields: `required_targets_total`, `required_targets_recalled`, `required_targets_missing`,
  and honest `target_recall_ok` / `index_gap_detected` (never `unknown` when a required list exists).
- Backward compatible: prompts with no required-target list keep prior inferred-target behavior.
- **Slice split:** 1/3 = this detector; 2 = direct-read-by-path fetch (0/8 -> 8/8 recall); 3 = audit-mode redaction.
  This slice makes the blindness VISIBLE; it does NOT add any file-read or change redaction.

### REDDOG_ALWAYS_HOLOINDEX_GROUNDING_PHASE1

- **Status:** **LANDED** #885 (`888d0c9cc`) - REGULAR auto context `none` -> `wsp_holo`.
- Every auto-routed tier attaches HoloIndex bundle-json at minimum; REGULAR stays single-model without Skillz/git.
- Prerequisite: #883 landed (target content + sanitization on v0.3.22).
- Does not fix output validation, made_network_call telemetry, or mojibake (separate slices).

### REDDOG_CONTEXT_UNICODE_NORMALIZATION_PHASE1

- **Status:** **LANDED** #886 (`ca5703611`) - JS surrogate normalization + bridge UTF-8 stdin (0.3.25).

### REDDOG_OUTPUT_SCHEMA_REPAIR_HARDENING_PHASE1

- **Status:** **LANDED** #888 (`9c3a8f829`) - v0.3.27; 012 smoke PASS (2026-06-27).
- Repair telemetry, isolated Work Trail (`repair_single_*`), section-aware merge, OSR-007..010.
- Run Trace: `repair_context_mode: repair_minimal`, `repair_mode: openrouter_single`.
- Stale `provider_reasoning_note` deferred to `REDDOG_RUN_TRACE_TELEMETRY_CORRECTION_PHASE1`.

### REDDOG_GOVERNED_REPO_WORK_ORDER_CONTRACT_PHASE1

- **Status:** **LANDED** #889 (`764084bc4`) - docs/audit only; no runtime wiring.
- **Canonical audit:** `docs/audits/architecture/REDDOG_GOVERNED_REPO_WORK_ORDER_CONTRACT_PHASE1.md`
- **Purpose:** Authority model for RedDog -> WRE worker path; `RedDogGovernedWorkOrder` schema draft.
- **Records:** authenticated principal -> GitHub permission snapshot -> governed work order -> OpenClaw -> Hermes -> WRE -> review -> merge gate.
- **RedDog receives bounded delegated capability per work order** - does not hold standing repo authority.
- **F0 autonomous merge:** SPECIFIED_NOT_IMPLEMENTED (not planned until prior gates land).
- **Blocks:** runtime execution slices until dryrun + permission probe land.
- **HoloIndex:** `--index-docs` gate PASS for audit doc (query 1); INDEX_GAP for extension ROADMAP/INTERFACE (probe 7) - follow-up slice required.

### REDDOG_GOVERNED_REPO_WORK_ORDER_DRYRUN_PHASE1

- **Status:** **LANDED** #890 (`bd68ab83a`) - pure validation; stdlib only; `no_mutation_performed: true` invariant.
- **Module:** `modules/communication/moltbot_bridge/src/reddog_governed_work_order_dryrun.py`
- **Tests:** 13 pytest in `test_reddog_governed_work_order_dryrun.py`

### REDDOG_GITHUB_PERMISSION_PROBE_PHASE1

- **Status:** **LANDED** #892 (`21aeff32d`) - read-only `probe_repo_permission()` in github_integration.
- **Module:** `modules/platform_integration/github_integration/src/reddog_github_permission_probe.py`

### REDDOG_OPENCLAW_WORK_ORDER_POLICY_GATE_PHASE1

- **Status:** **LANDED** #893 (`329db7113`) - `evaluate_work_order_policy_gate()` in moltbot_bridge.
- **Module:** `modules/communication/moltbot_bridge/src/reddog_openclaw_work_order_policy_gate.py`

### REDDOG_HERMES_WORK_ORDER_RECEIPT_PHASE1

- **Status:** **LANDED** #894 (`b42db2165`) - `emit_work_order_receipt()` + SQLite audit store.
- **Module:** `modules/communication/moltbot_bridge/src/reddog_work_order_receipt.py`

### REDDOG_WORK_ORDER_RUNTIME_INVOCATION_DRYRUN_PHASE1

- **Status:** **LANDED** #896 (`f65ecff4e`) - `invoke_reddog_work_order_dryrun()` chains #893 + #894.
- **Module:** `modules/communication/moltbot_bridge/src/reddog_work_order_runtime_invocation.py`

### REDDOG_WRE_ISOLATED_WORKTREE_EXECUTOR_CONTRACT_PHASE1

- **Status:** **LANDED** #897 (`2fe60a280`) - contract-only audit doc; no executor code.
- **Canonical:** `docs/audits/architecture/REDDOG_WRE_ISOLATED_WORKTREE_EXECUTOR_CONTRACT_PHASE1.md`

### REDDOG_WRE_ISOLATED_WORKTREE_EXECUTOR_DRYRUN_PHASE1

- **Status:** **LANDED** #898 (`e215bf890`) - `plan_wre_isolated_worktree_execution_dryrun()`.
- **Module:** `modules/communication/moltbot_bridge/src/reddog_wre_executor_dryrun.py`

### REDDOG_REVIEW_PACKET_MEMORY_AND_FOLLOWUP_PHASE1

- **Status:** **LANDED** #899 (`c70433d7d`) - in-memory WSP_97-safe continuation; v0.3.28.

### REDDOG_WORK_ORDER_TO_OPENCLAW_FOUNDUPJOB_ADAPTER_CONTRACT_PHASE1

- **Status:** **LANDED** #901 (`2c8df23dd`) -- contract-only audit doc; OpenClaw owns worker loop.
- **Canonical:** `docs/audits/architecture/REDDOG_WORK_ORDER_TO_OPENCLAW_FOUNDUPJOB_ADAPTER_CONTRACT_PHASE1.md`
- **Ruling:** `AssignmentDispatcher` is simulated scaffold -- **not** canonical intake target.

### REDDOG_WRE_EXECUTION_VALVE_PHASE1

- **Status:** **LANDED** #903 (`2761f2e65`) -- `evaluate_reddog_execution_valve()`; default `VALVE_CLOSED`.
- **Module:** `modules/communication/moltbot_bridge/src/reddog_wre_execution_valve.py`
- **Contract:** `docs/audits/architecture/REDDOG_WRE_EXECUTION_VALVE_CONTRACT_PHASE1.md`

### REDDOG_OPENCLAW_FOUNDUPJOB_ADAPTER_DRYRUN_PHASE1

- **Status:** **LANDED** #904 (`4c5dd3578`) -- `plan_reddog_openclaw_adapter_dryrun()`; propose only, no enqueue.
- **Module:** `modules/communication/moltbot_bridge/src/reddog_openclaw_adapter_dryrun.py`
- **Contract:** `docs/audits/architecture/REDDOG_OPENCLAW_FOUNDUPJOB_ADAPTER_DRYRUN_CONTRACT_PHASE1.md`

### REDDOG_WRE_ISOLATED_WORKTREE_EXECUTOR_WORKTREE_CREATE_PHASE1

- **Status:** **IMPLEMENTED (worktree-create only)** -- `create_reddog_wre_worktree()` consumes an accepted executor dry-run plan plus `VALVE_OPEN_WORKTREE_CREATE`, creates the isolated worktree through an injected runner, and stops before edits/tests/PR/merge.
- **Module:** `modules/communication/moltbot_bridge/src/reddog_wre_worktree_create.py`
- **Runner:** `modules/communication/moltbot_bridge/src/reddog_wre_worktree_runner.py`

### REDDOG_WRE_OPERATIONAL_SPINE_WORKTREE_CREATE_PHASE1

- **Status:** **IMPLEMENTED (worktree-create spine only)** -- `run_reddog_wre_worktree_create_spine()` composes #896 invocation dry-run, #898 executor plan, #903 execution valve, and `create_reddog_wre_worktree()` into one callable API.
- **Module:** `modules/communication/moltbot_bridge/src/reddog_wre_operational_spine.py`
- **Boundary:** no task execution, file edits, tests, PR, OpenClaw enqueue, Hermes dispatch, push, or merge. VS Code extension live invocation is a future gated slice.

### REDDOG_EXTENSION_TO_WRE_OPERATIONAL_SPINE_DRYRUN_WIRE_PHASE1

- **Status:** **IMPLEMENTED (extension dry-run preview only, v0.3.46)** -- `buildWreOperationalSpineDryRunPreview()` emits a typed candidate envelope into Copy MD and `review_packet.wre_operational_spine_dryrun_preview`.
- **Boundary:** no `cp.execFileSync` call to `reddog_wre_operational_spine.py`, no worktree create, no task execution, no file edit, no PR, no OpenClaw enqueue, no Hermes dispatch, no push, no merge. Blocked-local packets skip the preview.
- **Runtime emission:** **IMPLEMENTED (candidate only, v0.3.49)** -- `governed_work_order_runtime_emission` embeds a full `RedDogGovernedWorkOrder` candidate with digest and not-ready reasons. It is not executable authority.
- **Authority binding:** **IMPLEMENTED (metadata only, v0.3.50)** -- `permission_binding` and `signed_authority_binding` can make a candidate invocation-ready only when trusted/fresh and matching; the extension itself still does not run the GitHub probe or signature verifier.
- **Runtime wire:** **IMPLEMENTED (guarded bridge seam, v0.3.51)** -- `invokeWreOperationalSpineExplicitValveBridge()` emits a skipped/rejected/accepted invoke result and can call the one-shot Python guard only after a caller supplies accepted binding metadata plus `VALVE_OPEN_WORKTREE_CREATE` / sovereign wardrobe selection. Default runs skip invocation.
- **Wardrobe selection:** **IMPLEMENTED (dry-run receipt, v0.3.52)** -- `runOperatorWardrobeSelectionBridge()` emits the WSP_97/WSP_95 selection receipt that classifies the work focus into solo/audit/implementation/sovereign planes without executing or enqueueing.
- **GitHub permission probe:** **IMPLEMENTED (read-only snapshot, v0.3.53)** -- `runGithubPermissionProbeBridge()` emits a fresh trusted `repo_permission_snapshot` for the governed work-order candidate when the local authenticated `gh` context can observe repository permission. It performs no repo mutation.
- **Next gate:** RedDog must produce or receive accepted signed authority automatically before the runtime wire can create a real WRE worktree without 012 copy/paste.
- **Discoverability:** `HOLOINDEX_REDDOG_EXTENSION_GOVERNED_WORK_ORDER_EMISSION_INDEX_GAP_PHASE1` -- query-only preflight finds adjacent RedDog work-order modules/contracts but not the extension runtime-emission surface; WRE/CI re-index remains the maintenance owner.

### REDDOG_REVIEW_CONSENSUS_RECEIPTS_PHASE1

- **Status:** **P1 QUEUED** - Sentinel + reviewer signed opinions; Hermes receipts.

### REDDOG_AUTONOMOUS_MERGE_POLICY_PHASE1

- **Status:** **P3 BLOCKED** - until dryrun, permission probe, OpenClaw gate, WRE executor, review receipts land.

### HOLOINDEX_REDDOG_GOVERNED_WORK_ORDER_INDEX_GAP_PHASE1

- **Status:** **P1 REQUIRED** - probe query 7 misses `extensions/reddog/{ROADMAP,INTERFACE}.md`; `index_docs_entries` excludes `extensions/`.

### REDDOG_SANITIZED_TARGET_CONTEXT_PROVENANCE_PHASE1

- **Status:** **P1 QUEUED** - tell RedDog target snippets may contain egress-safe placeholders; not repo source truth.
- **Trigger:** model misreads `[SANITIZED_BLOCK:NN]` in bounded context as live repo source (F10 class).

### REDDOG_RUN_TRACE_TELEMETRY_CORRECTION_PHASE1

- **Status:** **P1 QUEUED** - report-only telemetry fixes; not functional blockers.
- **Scope:** stale `provider_reasoning_note: Report-only in v0.3.23`; `made_network_call: unknown`; Work Trail duplicate cleanup.

### REDDOG_CONTEXT_TARGET_CONTENT_INCLUSION_PHASE1

- **Status:** VERIFIED_READY on #883 (v0.3.22) - stacked base for grounding slice.
- Inject target file **content/snippets** into bounded bridge context when HoloIndex ranks the path but omits source body.
- Trigger: EXT-ACC-001 criterion #2 fail with model egress (path hit ~7.4%, no source body) - **OBSERVED**.
- Run Trace: `target_content_included`, `target_content_paths`, `target_content_chars`, `target_content_omitted_reason`, `target_content_truncated`.
- WSP_97 tasks: bounded protocol excerpt section.
- Bump version **0.3.22** (install hygiene after #882 no-bump trap).
- Distinct from HoloIndex ranking (#882); bounded context assembly in `buildBoundedRepoContext`.
- 012 only: installed Cursor UX smoke + Copy MD usability after PR VERIFIED_READY.

### REDDOG_GOVERNED_HANDOFF_CONTRACT_PHASE1

- **Status:** DEFERRED - implementation follows `REDDOG_GOVERNED_REPO_WORK_ORDER_CONTRACT_PHASE1` audit.
- Typed handoff from RedDog review packet to WRE/OpenClaw/Hermes.
- Skillz match recommendations become structured dispatch payloads.
- Extension remains advisory; WRE retains execution authority.

### REDDOG_PFMALL_SURFACE_BINDING_PHASE1

- Bind RedDog architect review packets to pfMALL operator surfaces.
- Classify public vs member-gated flows.
- No automatic publication without verification gate.

### REDDOG_REVIEW_PACKET_MEMORY_AND_FOLLOWUP_PHASE1

- **Status:** **LANDED** #899 (`c70433d7d`) - in-memory WSP_97-safe continuation summary; "Use last RedDog packet" toggle (default OFF as of v0.3.36 - opt-in; see REDDOG_CONTINUATION_DEFAULT_OFF_PHASE1).
- Sanitized follow-up memory from last run; appends to WSP task prompt without raw Copy MD paste.
- No disk persistence, no WRE/OpenClaw runtime wiring.

### REDDOG_REVIEW_PACKET_MEMORY_PHASE1

- **Status:** **PARTIAL** - Phase 1 in-memory continuation only (`REDDOG_REVIEW_PACKET_MEMORY_AND_FOLLOWUP_PHASE1`).
- Persist redacted review packets for HoloIndex recall and cross-session continuity (future).

### REDDOG_FUSION_ORCHESTRATOR_PHASE2

- Structured JSON review packet schema for findings/evidence/fixes/WSP_15 rows/truth labels.
- Parser tests proving output remains copyable and shareable with 0102.
- Optional effort override audit trail in review packet.

### REDDOG_ARCHITECT_EXTENSION_CONTRACT_PHASE2

- Add a structured JSON review packet schema for findings, evidence, fixes, WSP_15 rows, and truth labels.
- Add parser tests proving the output remains copyable and shareable with 0102.
- Keep advisory-only boundary.

### REDDOG_FOUNDUP_INTAKE_PACKET_MODE_PHASE1

- Add worker mode that produces WSP_109 packet drafts:
  - `INTAKE_SOURCE.md`
  - `OUTCOME.md`
  - `SOLUTION.md`
  - `PAIN.md`
  - `POC_SCOPE.md`
  - `PROTOTYPE_GATE.md`
  - `SKILLS_MAP.md`
  - `FOUNDUP_MANIFEST_DRAFT.md`
- Do not write files automatically.
- Output as advisory packet for 012/0102 review.

### REDDOG_PFMALL_SURFACE_AUDIT_PHASE1

- Audit current pfMALL RedDog surfaces and determine where the advisory packet belongs.
- Explicitly classify public vs member-gated flows.
- No runtime wiring in audit slice.

### REDDOG_WRE_OPENCLAW_HANDOFF_CONTRACT_PHASE1

- **Status:** DEFERRED - folded under work-order contract + dryrun phases.
- Define a typed handoff from RedDog review packet to WRE/OpenClaw.
- No direct Hermes/Kanban dispatch from the extension.
- WRE remains dispatch authority.

## Non-Goals

- No direct merge authority.
- No direct repo creation.
- No automatic pfMALL publication.
- No CABR/payout/source-authority claims.
- No hidden access to `.env` or gitignored files.
- No automatic F0 mutation.
- No worm-like self-propagation, auto-install, or background repo modification behavior.

## Reasoning shade + 0102 workload dot — proposed (2026-11-19)

Status: `SPECIFIED_NOT_IMPLEMENTED`. Place after existing conversation-plane reasoning-depth semantics and before any production workload visualization; do not block current foreground chat on telemetry.

- [ ] POC: map existing `FAST` / `CRITIC` / `PANEL` to light / medium / dark RedDog shade, independent of 0102 activity and theme.
- [ ] Prototype: define a scoped, timestamped, freshness-checked, privacy-safe 0102 workload telemetry adapter; measure actual processing activity, not mode or latency proxies. Distinguish unavailable/unknown from measured zero.
- [ ] Prototype: bind dot size and pulse to measured workload with bounded, accessible motion; settle after work completes, including while `PANEL` remains selected. Use neutral animation when telemetry is missing or stale; respect reduced-motion settings.
- [ ] Verification: test all 3 reasoning modes against idle, active, completed, missing and stale telemetry; verify theme inversion does not alter state; verify foreground conversation continues during permitted asynchronous cognition; avoid claiming backend CPU/GPU utilization unless directly measured.
- [ ] MVP gate: real instrumentation, integration tests, browser accessibility evidence, and authenticated resident transport; no fabricated compute readings or implied effect authority.

See [dual-loop architecture](../../docs/architecture/REDDOG_DUAL_LOOP_COGNITION_ARCHITECTURE.md) and [README](README.md).

## Single-owner multi-voice coordination — proposed (2026-11-19)

Status: `SPECIFIED_NOT_IMPLEMENTED`. Extends the [dual-loop cognition architecture](../../docs/architecture/REDDOG_DUAL_LOOP_COGNITION_ARCHITECTURE.md#multi-voice-coordination-task-ownership-and-affect-separation-2026-11-19-proposal) and existing reasoning-shade / measured-workload-dot plan. No new voice transport, executor, emotion detector, runtime authority, or deployment is implied.

- [ ] POC: feed three synthetic Standard/Advanced/Little Dog voice-source streams into a shared scoped event log. Normalize transcript/event provenance, detect real duplicates, and preserve legitimately repeated utterances.
- [ ] POC: demonstrate one task owner, one authorized speaker, one final reply per turn with scoped owner/epoch/version checks and supersession on interruption; multiple read-only reviewers may run behind 0102.
- [ ] Prototype: bind intent-based `FAST / CRITIC / PANEL` routing to existing conversation policy and AI Gateway; hold conflicting/stale writers, and enforce separate WSP/governed authorization plus effect idempotency receipts.
- [ ] Prototype: render independent signals for tier shade, measured workload dot, and optional, correctable communication affect. Link the [existing Lick affect boundary](docs/REDDOG_LICK_CONNECTION_HANDSHAKE.md#affect-palette-un-dao-du-and-wsp-authority), not a new emotion-state authority. No inferred feelings or unmeasured compute consumption.
- [ ] Verification: simulate duplicate STT, speaker overlap, delayed out-of-order results, reconnection, retry, task handoff, cancellation, unknown telemetry/affect, theme switch and reduced motion. Assert one published response and no duplicate authorized effects.
- [ ] MVP gate: authenticated scoped transport, durable ownership/epoch journal, exact-result/receipt reconciliation, failure recovery, accessibility review and observable live-device evidence. A visually shared conversation alone is not proof of a single backend process.
