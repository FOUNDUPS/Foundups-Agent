# foundups_mcp_bridge - ModLog

## 2026-11-30: Observe origin/main read-only before mutating HoloIndex authority fetch (RedDog Slice 3)

WSP 22/50/62/71/91/97. Extracted `src/reddog_holoindex_authority_git.py` (97 lines) from `src/reddog_holoindex_authority_transaction.py` (bringing the transaction coordinator from 599 to 557 lines) and switched initial/final remote HEAD checks to read-only `git ls-remote --exit-code origin refs/heads/main` (`observe_origin_main`) so unchanged authority performs zero mutating `git fetch` calls. Added fail-closed `_unproven_final_remote_result` quarantine on final remote observation failure without invalidating proven prior state.

## 2026-11-15: Harden Windows chained-venv resolution in _mcp_runtime_python

WSP 22/50/97. Updated `_mcp_runtime_python()` in `scripts/launch.py` to retain
the outer Windows environment's `Lib/site-packages` directory while walking
chained `pyvenv.cfg` files (`base.parent.parent / "pyvenv.cfg"` or
`base.parent / "pyvenv.cfg"`) with a resolved-path `visited` cycle guard and
`Path(fields["home"]) / base.name` cycle fallback until reaching the true
non-venv runtime executable (returning `(candidate, None)` cleanly on invalid
or cyclic chains). Extended
`test_windows_venv_runtime_uses_base_interpreter_and_preserves_pid` in
`tests/test_mcp_launcher_http.py` to cover 2-level chained venvs and cycle
handling while preserving the 60-case MCP compatibility test count.

## 2026-11-15: Widen PC Git inventory tool section to stashes

WSP 21/50/97. Widened `get_git_inventory` `section` parameter annotation in
`src/mcp_server.py` from `Literal["summary", "branches", "worktrees"]` to
`Literal["summary", "branches", "worktrees", "stashes"]` and added a `"stashes"`
schema assertion inside `test_git_oauth_exact_discovery_and_single_tool` in
`tests/test_git_inventory_oauth.py` (preserving the 60-case MCP compatibility count).

## 2026-11-12: Read-only PC Git inventory

WSP 21/50/84/97. Add an opt-in authenticated HTTP tool using the WRE Git
lifecycle reader. Readiness checks the selected tool set and verifies a fresh
Git receipt for the inventory profile. The default Holo and stdio profiles
retain their existing tool sets. The Git-only OAuth profile uses the existing
draft bridge's bounded introspection verifier with a fixed `git:read` scope.

## 2026-11-11: Isolated private draft sender

WSP 00/10/22/50/71/96/97. Keep draft effects out of the existing Holo MCP
allowlist. The new service bounds OAuth caller, mailbox, sender, revision,
scope, approval window, MIME bytes and provider routes. A durable reservation
and encrypted snapshot precede the only allowed update. Exact readback or
a hold determines the result; provider CAS is unavailable. No credentials,
case material, or activation are shipped.

## 2026-11-01 — Snapshot admission qualified within local scope

WSP11/15/22/48/50/62/84/97. Existing snapshot publication uses the shared
[Holo API](../../../holo_index/INTERFACE.md#stored-chroma-settings-admission--2026-11-01) and captured metrics before paging. [TestModLog](../../../holo_index/tests/TestModLog.md#stored-settings-local-qualification--2026-11-01) retains
failed attempts, explicit corrections and final local/safe-scratch evidence.
Protected publication/new-source PC/Holo and controller release remain pending.

## 2026-10-26: Coordinated FastMCP 3.4.11 security candidate

Update the HTTP launcher's exact dependency contract, requirement, and query
candidate disjointness regression together from FastMCP 3.2.0 to 3.4.11. The
upstream release fixes authorization after component transforms and denied
resource-template fallback (GHSA-7xgj-8392-5q4r); the 3.4.11 follow-on
requires certifi >=2026.10.19 after the eMudhra trust incident. MCP 1.30.0,
Pydantic 2.12.3 and Uvicorn 0.38.0 stay pinned. PR2190's requirement-only candidate failed four
of the existing 49 Windows criteria because the declared version and launcher
contract disagreed; this repair preserves exact equality instead of relaxing it.

Disposable Linux Python 3.12.14 validation: 28 passed, 19 Windows-only skipped,
two Windows HTTP lifecycle cases deselected; pip check and the actual candidate
capability probe passed. All 49 criteria without skips in hosted Windows CI
remain required. No installed environment, runtime manifest, frozen LOW service,
authentication, remote tool allowlist, process ownership or cleanup policy is
changed. This source candidate is not a live runtime upgrade or activation.

## 2026-10-19: Coordinated MCP 1.30.0 security upgrade

Upgraded the MCP dependency, launcher exact-version gate, and isolated query
candidate's disjoint-dependency regression together to 1.30.0. FastMCP 3.2.0,
Pydantic 2.12.3 and Uvicorn 0.38.0 remain pinned. The requirement-only update in
PR2146 failed two version contracts and two HTTP startup cases in hosted CI
38804918263 (45 passed, 4 failed). The launcher correctly refused the changed
runtime; this repair updates its reviewed version contract rather than removing
the check. Authentication, remote tool allowlist, child environment closure,
process ownership, and cleanup gates are unchanged.

Local isolated Python 3.12.14 validation: 28 passed, 19 Windows-only skipped,
two Windows HTTP cases deselected; the real candidate capability probe passed.
Earlier whole-selection attempts failed at fixture setup (symlink interpreter,
then missing Windows observer); neither is accepted lifecycle evidence. Hosted
Windows CI must still pass all 49 criteria without skips. This source upgrade
does not upgrade or activate any installed service or grant native execution.

WSP00 detector bootstrap lacked torch; the documented tracker fallback reported
gate_passed=true, with no detector witness claimed. Source-bound lexical Holo
retrieval reported UNKNOWN freshness/index gap; direct source checks confirmed
all three executable version declarations. Manual bounded maintenance follows
WSP50/71/97; no new WRE orchestration or model runtime was started.

## 2026-10-04: Paired MCP runtime and startup ownership qualification

The existing launcher now pins FastMCP3.2.0/MCP1.28.1 with unchanged
Pydantic2.12.3/Uvicorn0.38.0. Direct Windows base-interpreter launches initialize
the selected venv's normal site hooks for both server and readiness children;
this closes a reproduced missing-PyWin32 startup failure. Capability probes use
explicit `-B`. Unexpected post-spawn exceptions reuse the existing termination
owner, retaining the handle and lock when termination fails.

Local evidence:47 nonlistener cases and two real owned loopback HTTP cases
pass, with no errors/skips. The earlier live attempt failed cleanup and remains
in the evidence. Frozen cleanup baseline:44pass/2fail; coordinator repair:46pass.
The new Windows CI job requires all49, including real lifecycle checks, using
its own128MiB VHD. Hosted verification/publication are pending at this checkpoint.

One local Qwen proposal was rejected before application: invented helper,
incorrect handle/lock identity and invalid fallback. The coordinator authored
the production repairs; no worker repair success is claimed. One observed SDK
completion:767 input/59 output tokens;52.062s parent; zero paid inference calls.
The existing benchmark owner records that rejection; no automatic retry.

This is ordinary supervised maintenance. Shared runtimes were not upgraded,
native effect admission remains blocked, and sampled PID ownership checks do
not establish an atomic endpoint lease or graceful ASGI shutdown. The fixture
uses a private mock lock, so real singleton cleanup is outside this qualification.
Evidence: `outputs/rsi-mcp-runtime-qualification-20261004` on the execution PC;
canonical sequencing: root ROADMAP and `docs/roadmaps/rsi_swarm_backlog.json`.
WSP00/15/22/50/84/97; no new module, skill or orchestrator.

First hosted attempt:46pass/2livefail because its PowerShell ownership observer
timed out at10s, while both owned processes cleaned up correctly. The revised
fixture uses fixed System32 netstat numeric TCP/PID projection with unchanged
ownership criteria and a15s startup observation window, capped10s per probe.
One added projection negative test initially had a PID/port substitution typo;
that failed run is retained. Corrected input and final47+2 local cases pass.
The prior48 test-function ASTs and production source remain unchanged. Hosted
replacement qualification remains pending; the first failure is not erased.

## 2026-10-02: Optional aggregate committed-memory limit for the existing child owner

- Added `job_memory_limit_bytes=None` through the shared runner and Windows
  Job owner. Exact positive integer/`SIZE_T_MAX` and platform checks precede
  process/Job creation; `0x200` combines with existing kill-on-close `0x2000`.
  Configuration and assignment complete before resume. Default call shapes,
  existing output/deadline controls, and cleanup paths remain intact.
- Appended independent deterministic and Windows controls to the existing test
  owner. Local evidence is 48 deterministic + two physical memory + four
  process/maintenance + eight manifest cases: 62 distinct passes across separate
  runs. Original failed attempts remain documented in `tests/TestModLog.md`.
- The physical fixture now reuses the existing OS process-image owner to avoid
  the venv launcher's nested Job; the 128 MiB limit and allocation oracles stayed
  fixed. Two older overflow tests now require intact bounded capture instead
  of a timing-dependent zero exit after deliberate tree termination.
- Publication and hosted CI are pending; these are local qualification results.
- Aggregate commit is separate from RSS, native file I/O, or full containment.
  No model, provider, production service, runtime activation, or RSI gain is
  part of this change. Historical totals below remain dated evidence.
  WSP 00, 15, 22, 50, 62, 97.

## 2026-09-14: Existing MCP dependency candidates qualified without activation

- Extended section 6 of the existing `docs/clarity/REDDOG_CHATGPT_HOLO_QUERY_BUNDLE_MCP_ASSUMPTION_AUDIT_20260821.md`; its expired historical decision is not renewed. Traced direct tool registration and immutable Holo snapshots against the FastMCP/Chroma advisories. Live topology remains unverified; alerts stay open.
- Reconciled open PR1526/1525: FastMCP-only resolution fails; the paired quartet resolves and passes 25 existing MCP cases in a disposable venv. Both PRs leave `MCP_RUNTIME_VERSIONS` unchanged. A combined migration must retain the exact gate and qualify a replacement runtime before activation.
- Existing query-environment MCP/snapshot selection: 38 passed, 2 live-service cases deselected. Source, requirements and shared environments remain unchanged. System re-score proceeds to R11 mirror restoration while runtime migration remains separately gated. WSP 00, 15, 22, 50, 84, 97.

## 2026-09-13: Holo startup diagnostic and existing interpreter reuse

- Observed the existing owner through the shared bounded capture primitive in an external diagnostic harness. Retained only exit codes and allowlisted error categories; both failed children exited 1 with missing NumPy. No production diagnostic API or runtime code changed.
- The existing trusted_holo_site_packages guard rejects the ambient interpreter's different base. The canonical venv satisfies the guard and restores normal reference semantic retrieval with one attempt at `78b79c36`; current-main authority mismatch remains separate.
- Existing runtime-selection tests passed 2 / 16 deselected. Holo CLI_REFERENCE.md and canonical retrieval instructions now select dependencies separately from source. Exact closure/admission remains unproved; no guard, route or index was changed. WSP 22, 50, 84, 97.

## 2026-08-30 - Held builder child phase 2C3c

- Added one bounded held-executable child over the exact Phase 2C3a runtime.
  The parent performs complete before/after composition proof, supplies only a
  fixed isolated import path and O:/E: temp environment, validates canonical
  bounded evidence, and retains no serialized authority capability.
- Reused the existing held-executable proof and extracted the maintenance
  subprocess logic into a WSP_62-bounded shared runner. Maintenance public
  names and limits remain intact; live stdout overflow now terminates the tree,
  and direct parsing is independently capped. Evidence wrappers reject direct
  accidental construction.
- A later hostile audit reproduced direct-parent exit with a live inherited-
  stdout descendant. Windows children now start suspended, enter a private
  kill-on-close Job Object, and resume only after assignment; Job setup fails
  closed. Final audit removed ambient `taskkill` lookup: cleanup explicitly
  terminates the Job before handle release, and every lifecycle failure surfaces.
- A real O:-materialized CPython 3.12.10 child passed. The known source-only
  security-update gap remains explicit; producer provenance, pre-import/native/
  subprocess closure, deterministic effects, signing, write denial, activation,
  A-grade, and retrieval RSI remain false. The backend is 1,398 files at
  `700d50f84e12...86e09ed`. (WSP 00/6/12/15/22/50/62/84/97)
- Independent NO-GO review exposed unstaged `-B`, WSP_62 doc growth, missing
  falsifiers, a pending receipt, and two writable-runtime pollution events.
  Every finding was reproduced and closed; both invalid generations remain in
  O: forensic quarantine, the exact runtime was rematerialized, and final
  physical/adjacent/release replay leaves active and source trees bytecode-free.
- Current runner unit evidence is 22/22; the focused physical runner/
  maintenance/process-image/child matrix is 70 passed / two capability skips in
  108.06 seconds and includes the physical child. Generator is eight, registry
  is 1,640/269, and the WSP_97 receipt is structurally
  complete/compliant. (WSP 6/15/50/62/84/97)
- Full bridge replay surfaced one order-dependent health-boundary defect: a
  raised process recursion limit could admit unused 2,000-level JSON. The new
  string-aware 128-level pre-parse cap failed authentic RED then passed all 160
  focused vectors; final original-order macro replay is 1,694 passed / 23
  capability skips in 638.81 seconds.
- Final runtime hygiene found four encodings pyc files in the writable qualified
  source image, all timestamped before the resumed release closure. The entire
  affected runtime is retained in O: quarantine; rematerialization matches all
  3,845 archive members with zero missing, changed, or extra files. The
  canonical Holo host command now applies `-B` and
  `PYTHONDONTWRITEBYTECODE=1`; source and active images both end at zero bytecode.
- The post-gate check found a second four-file encodings cache stamped 08:27:30,
  also before the resumed exhaustive/release runs. Its creator cannot be proven
  from filesystem evidence. The complete image is retained at
  `O:\RedDog-Builder-Artifacts\quarantine\source-runtime-3.12.10-encodings-pycache-recurrence-20260830-091617`;
  archive-only rematerialization again proved 3,845 members with zero missing,
  changed, or extra files.
- Independent final review then reproduced ambient cleanup-executable lookup,
  unchecked Job termination/close results, and reader-thread startup escape.
  Cleanup now uses only the Job and direct process handles, explicitly terminates
  before closing, surfaces lifecycle failures, and contains reader startup. The
  focused physical runner/maintenance/process/child matrix is 70/2 capability
  skips; runner unit boundary is 22/22.

## 2026-08-30 - Base-prefix consumer correction phase 2C3b

- Corrected the process root validator and candidate composition validator to
  use the real `<generation>/python-runtime/python.exe` topology. Descriptor,
  inventory, and generation identity remain rooted at the generation directory.
- Existing synthetic fixtures had collapsed generation and prefix roots, so
  28 passing tests / one skip were false-green for this boundary. A shared real
  materialization produced three authentic RED failures before the two-line
  production correction; both legacy fixtures now keep the roots distinct.
- Final focused evidence is 31 passed / one expected skip; the exact 13-file
  adjacent base/runtime/ABI/composition surface is 206 passed / four expected
  capability skips. All changed Python functions are at most 45 lines; README
  growth is zero at its recorded inherited 1,044-line WSP_62 boundary. The
  registry is current at 1,638 / 269 quarantined and the 1,394-file backend
  digest is `2ed73a864da8...dc5b`.
- This topology-only repair launches no child and earns no import, producer,
  pre-import/native/subprocess closure, write-denial, activation, A-grade, or
  retrieval-RSI authority. (WSP 00/6/12/15/22/50/62/84/97)

## 2026-08-30 - Inert builder-runtime composition phase 2C3a

- Added a WSP_62-bounded contract and coordinator that reuse Phase 2C2b and the
  existing runtime-composition materializer. The result cross-binds all durable
  dependency fields, preserves exact reuse booleans, emits path-free evidence,
  and forces every producer/process/loader/execution/activation claim false.
- Authentic RED collection failed on the absent module. Independent hostile
  review found and closed a hidden exception-chain path disclosure before
  packaging. Final focused coverage passes 36 tests, including the real
  reviewed O: wheel with an exact synthetic base; the adjacent builder/base/
  composition selection passes 318 with six expected capability skips.
- Real composition exposed inherited topology drift: base runtimes use the
  `python-runtime` payload root but Phase 2B process/candidate consumers still
  assume `python.exe` is at the generation root. This slice launches nothing;
  the consumer repair is the next independently allocated P0 transaction.
  (WSP 00/6/12/15/22/50/62/84/97)

## 2026-08-29 - Sequential builder/dependency composition phase 2C2b

- Added a WSP_62-bounded coordinator and path-free contract for exact source
  S1, dependency materialization, and source S2 sequencing. Both source calls
  require current fixed-pin live authority; durable S1/S2 identity deliberately
  excludes call-local publication truth, and the source tree digest must equal
  the dependency generation ID.
- Reused the existing sealed Phase 2C2a source and dependency materializers.
  No outer lock, nested cross-store lease, rollback, deletion, or persistent
  composition artifact was added. A valid source generation remains intact on
  later failure. Independent hostile review found and closed a type-confusion
  path in the publication-lease field before this transaction was packaged.
- Added a focused interface document rather than growing the inherited
  oversized `INTERFACE.md`; the module README remains at or below its inherited
  line count. Public evidence is path-free and explicitly denies cross-store
  atomicity, simultaneous snapshot, persistent write denial, post-return
  immutability, provenance/signature, install/import/execution, authenticated
  builder/loader/native/subprocess/exact-runtime closure, deterministic effects,
  activation, A-grade, and retrieval RSI. (WSP 00/6/12/15/22/50/62/84/97)
- Focused composition coverage passed 19 tests, including sealed public first
  publication and full reuse of the real reviewed O: wheel. The exact 16-file
  adjacent builder/dependency surface passed 246 with seven expected opt-in or host
  skips; generated registry/manifest coverage passed 58; and WSP_97 validator
  coverage passed 66 with one expected capability skip. The registry remains
  current at 1,636 tests / 269 quarantines. The authenticated backend closure
  is 1,391 files at `a5831a36d548...85509`.

## 2026-08-29 - Wheel-bound inert packaging source phase 2C2a

- Added a private retained-wheel payload capability shared by Phase 2C1
  admission and Phase 2C2a. Exact bytes and parsed members never cross the
  public API, and the original parent/file handles remain live through source
  staging proof, no-replace publication, repeated full target proof, and an
  unconditional scope-exit source reproof.
- Added five WSP_62-bounded source modules: strict contract and generation ID,
  O(depth) Windows create-new writer, Windows store/root/topology leasing,
  canonical wheel-to-tree verifier, and serialized materializer with
  ownership-safe no-delete quarantine/reuse.
  Generation identity binds both wheel image and extracted tree; the verifier
  reparses the stored wheel and compares every member byte-for-byte. Independent
  review then forced public fixed-pin proof, exhaustive path-free nonclaims,
  O:/E:-only stores, pre-mutation planning/token validation, wheel-file
  ADS/hardlink/reparse rejection, and two consecutive complete verifier passes.
  A hostile tail-mutation re-audit then forced bounded retained child file and
  directory handles across pass two plus terminal handle/topology reproof.
  A real-wheel authority re-audit then proved unsigned descriptor booleans could
  launder historical lease authority. Durable verification now returns lease
  authority false; only the live materializer grants current-verification
  authority, and publication authority is true only for its own new publish.
- Extracted the focused Phase 2C2a API contract under `docs/clarity/` so this
  slice does not grow the inherited oversized `INTERFACE.md`. (WSP 62/83)
- Source extraction/materialization is now true at this layer. No dependency
  runtime is composed, and no provenance/signature/install/import/execution/
  builder/loader/native/subprocess/determinism/write-denial/activation/A-grade/
  retrieval-RSI authority is added. Phase 2C2b remains separately allocated.
- Authentic RED collection failed only for the absent modules. Focused source
  and scale coverage is 44 passed / one expected opt-in skip; the exact O:
  wheel passed first publication plus 200 full reuses in 105.09 seconds with
  unchanged source SHA and bounded resource deltas. The exact 15-file adjacent
  builder/dependency surface passed 227 / seven expected skips; registry and
  manifest coverage passed 36; the WSP_97 validator passed 66 / one expected
  skip; and both extension compatibility/package checks passed.
  (WSP 00/6/15/22/50/62/84/97)

## 2026-08-29 - Reviewed packaging wheel admission phase 2C1

- Added a Windows retained-parent/file admission API for the exact
  repository-reviewed `packaging-26.0-py3-none-any.whl` filename, 74,366-byte
  size, and SHA-256. The implementation reads once through a duplicated held
  descriptor and retains the leases through strict proof and final identity.
- Added a bounded raw deflate-only wheel parser and shared packaging
  distribution contract. Hostile verification forced exact EOCD/central/local
  layout, flags/method/attributes, CRC/deflate consumption, Windows-illegal and
  case/prefix identity rejection, expansion ceilings, and exact
  METADATA/WHEEL/RECORD ownership.
- Split synthetic byte proof from the public result after independent review
  caught false reviewed-pin/held-lease claims. The public path-free receipt is
  now constructed only after the fixed pin and final live-handle reproof.
- Focused unit and exact physical repeatability evidence is recorded in the
  test ModLog. The generated backend closure is 1,381 files at
  `f3cdaacf716a115e4c1d411dddab3f6e1c13a83eb27b313c3ef388f9acd99054`.
- No network/download occurs in the production API. Official provenance,
  signature, extraction, installation, publication, builder/import/loader/
  native/subprocess/exact-runtime authority, execution, determinism,
  write-denial, activation, A-grade, and retrieval-RSI remain false. Phase 2C2
  materialization is separately blocked. (WSP 00/6/15/22/50/62/84/87/97)

## 2026-08-29 - Phase 2B.1 pinned-Git test-contract correction

- Corrected one opt-in live O:/E: test that incorrectly expected the pinned-Git
  component to reject a worktree-only byte mutation. Direct reproduction proved
  HEAD, tree, index flags, and committed blobs remain invariant, which is the
  component's intentional authority boundary.
- Kept worktree-byte rejection in source authority, where bytes are compared to
  the backend manifest and exact HEAD blobs. No production code, public API,
  runtime, route, owner, activation, or RSI claim changed.
- Recorded the verified assumptions and failure disposition in
  `docs/audits/security/HOLOINDEX_QUERY_RUNTIME_BUILDER_GIT_TEST_CONTRACT_CORRECTION_PHASE2B1.md`.

## 2026-08-29 - Inert query-runtime builder authority phase 2B

- Added separate process, packaging, pinned-Git, repository-source, and receipt
  modules. The receipt path-free cross-binds source-root and dependency-inventory
  identity but keeps all execution, loader, native, subprocess, deterministic,
  signing, write-denial, activation, exact-closure, A-grade, and RSI claims false.
- Hardened packaging ownership to require literal `packaging/` and
  `packaging-26.0.dist-info/`, one exact Name/Version header, canonical ASCII
  RECORD sizes and base64url hashes, exact case, complete physical inventory,
  and every loaded `packaging.*` origin. Replaced quadratic RECORD lookup with
  one collision-checked index.
- Extracted a bounded pinned-Git authority: one O:/E: executable handle encloses
  pre/post descriptor hashing and all sanitized Git plumbing calls; exact HEAD,
  ordinary index flags, bound committed blob IDs/bytes, and `.git` topology bind
  the result. Worktree porcelain was removed because hostile local
  config/attributes can make `git status` launch an unpinned filter process;
  this component makes no global-clean claim. Bounded stdin now supports one
  batched `cat-file --batch` request.
- Bound two observations of loaded source bytes to the backend manifest and
  exact HEAD blobs; replaced quadratic committed-file lookup with a strict
  exact-case index and reject second-pass source mutation.
- Added public-wrapper before/after mutation/error tests and hostile component,
  path, RECORD, loader, topology, index, source, and held-image falsifiers.
  Latest focused result is **83 passed / one expected unprovisioned O:/E: Git
  skip**. The opt-in upper-shape result is **72,261 packaging rows / 1,500 Git
  and source rows in 34.438s, +6 handles, +77,557,760 RSS bytes**.
- The scale tier is algorithmic, not a physical packaging or public-builder
  proof. The current host has no O:/E: Git image and the ambient 42-row
  packaging installation is not source-only. Typed wrapper seals are
  same-interpreter misuse guards, not authenticated provenance. Public candidate
  build/reproof remain unbound.
- Security assumptions and nonclaims are recorded in
  `docs/audits/security/HOLOINDEX_QUERY_RUNTIME_BUILDER_AUTHORITY_ASSUMPTION_AUDIT_PHASE2B.md`.
- The generated backend closure is 1,378 files at
  `48a91fa832bd99de90d9580394ac2a5da492a0925aed36b90c3cea7508d3fc1d`;
  the extension compatibility constant and independent digest test carry the
  same pin. A new packaged VSIX remains a separate release gate.

## 2026-08-29 - Inert clean query-runtime candidate phase 2A

- Added WSP_62-bounded candidate inventory, descriptor, distribution-metadata,
  graph, input, source, and RECORD modules. The diagnostic derivation path
  derives approved volumes/components from one inert composition, binds its
  exact dependency tree and selected local RECORD bytes, derives a canonical
  declaration digest, and reproves clean exact-HEAD repository identity plus
  the exact declared Phase-2A module set/origins before and after derivation
  without importing or launching target candidate code.
- Independent review proved the isolated `packaging==26.0` pin did not bind the
  executing parser/interpreter/stdlib. Public build and reproof now fail closed
  on `QUERY_RUNTIME_CANDIDATE_BUILDER_RUNTIME_UNBOUND`; the private seam is
  diagnostic only. A sealed evidence-builder runtime is the next Phase-2B gate.
- Broad metadata and local RECORD ownership are retained before dependency
  selection. Prefix-local Scripts/share/include RECORD rows are validated as
  explicit byte-unverified exclusions and cannot become files, module owners,
  or subprocesses. The offline `packaging` pin is separate from the exact
  four-package MCP launch requirements.
- Requires-Dist remains evidence rather than authority. Startup hooks,
  editable/direct installs, traversal/case collisions, ambiguous owners,
  invalid extras/Requires-Python/wheels, disguised or undeclared executables,
  and unused subprocess declarations fail closed. Unrecorded installed
  topology remains a nonclaim. All runtime-completeness, loader,
  subprocess, determinism, signing, write-denial, activation, exact-closure,
  A-grade, and RSI claims remain false.
- Three independent WSP_00/WSP_97 audits returned NO-GO on the first draft and
  reproduced disconnected graph/schema inputs, contradictory marker/launch
  environments, optional import grounding, dist-info aliasing, marker-extra
  errors, incomplete RECORD provenance, unbounded selected reads, invalid
  receipts, and documentation overclaims. The architecture was repaired; no
  finding was waived or downgraded.
- Evidence: [Phase-2A assumption audit](../../../docs/audits/security/HOLOINDEX_QUERY_RUNTIME_CANDIDATE_ASSUMPTION_AUDIT_PHASE2A.md).
- Hostile audit proved the broad venv is not a candidate: optional-package
  presence changes behavior and `-I -S` reaches a base runtime outside O:/E:.
  Physical clean O:/E: materialization is the next P0.
- Final current-byte evidence: focused 73 passed / two expected skips; opt-in
  45,450-member soak passed in 4.56 seconds; adjacent runtime contracts passed
  274 / 11 expected skips; backend generator tests passed 8 and manifest check
  retained 1,366 files / digest `4e634b8c...`; registry remained current at
  1,625 tests / 268 quarantined. Independent architecture and security reviews
  returned GO only for the inert diagnostic boundary.

## 2026-08-29 - Inert declared Windows/CPython ABI attestation

- Added WSP_62-bounded PE parser, metadata verifier, declared-name graph,
  strict inventory/descriptor contract, independent verifier, and isolated
  materializer for one exact runtime composition. The layer rehashes every
  admitted native byte and binds AMD64 PE32+, compatible wheel tags, unique
  exact RECORD ownership, normal/modern-delay imports, exports/forwarders, and
  direct/reachable CPython ABI evidence without loading an image. Every
  nonzero export target is mapped, every EAT slot is aggregate-accounted,
  decoded name work is cached/bounded, and present delay tables are cardinality
  matched.
- Three independent WSP_00/WSP_97 audits returned NO-GO on the first draft.
  Repaired delay dialect ambiguity, null/mismatched INT/IAT/HMOD structure,
  multiplicative thunk work, forwarded Python exports, traversal/duplicate
  RECORD rows, aggregate graph/resource bounds, absolute-path error leakage,
  and Windows extended-path publication/quarantine. Added exact falsifiers for
  each counterexample.
- Split the declared graph into its own module and decomposed the fixture and
  contract validators. Every new infrastructure source is below 600 lines and
  every touched/new function is at or below the WSP_62 50-line ceiling.
- Focused ABI/PE coverage passed 67 / one capability skip; the explicit
  ABI/acceptance/composition/base/dependency/environment/process-image/sealed-
  runtime adjacency passed 259 / seven expected capability skips.
- The read-only O:-local production-shaped parser scan saw 396 native-suffix
  artifacts: 388 PE32+ (384 AMD64, four ARM64) plus eight rejected PE32. The
  broad dependency payload also retains duplicate RECORD ownership, so current
  production admission correctly fails. No owner, route, Holo maintenance, or
  Skill registry changed. The ABI source remains outside the executable
  manifest and VSIX; only the shared long-path publication repair changed the
  backend manifest and triggered the separately verified 0.4.139 release.
  (WSP 00/15/22/50/62/83/84/87/97)

## 2026-08-29 - Inert exact runtime-composition generation

- Added WSP_62-bounded contract, verifier, and materializer siblings that bind
  one exact base generation to one exact dependency generation without copying
  either payload. Canonical identity includes all component descriptor,
  inventory, and tree digests/counts plus the exact interpreter member and
  isolated launch topology.
- Reused the existing full-byte verifiers, isolated-store proof, confined JSON,
  machine-wide operation lock, no-replace publication, and owned quarantine.
  Component substitution, stale/tampered payloads or contracts, aliases,
  overlapping stores, mutation across publication, and public path leakage fail
  closed.
- Hostile WSP_97 review found that the first sequential verifier result could
  become stale while the second component was checked. Canonical verification
  now uses exact-equality `B1 -> D1 -> D2 -> B2` full reproof. Injected
  post-base and post-dependency mutations fail closed; this does not claim ABA
  resistance or durable write denial.
- Focused contract passed 24 tests / 1 capability skip; the bounded non-scale
  adjacent base, dependency, environment, process-image, and sealed-runtime
  matrix passed 159 / 6 skips. ABI/native-loader/determinism/pre-import/signature/write-denial/
  activation/exact-closure truth remains false. (WSP 00/15/22/50/62/84/87/97)
- Production dependency materialization passed 72,261 files / 11,639
  directories / 1,853,891,335 bytes in 2,856.73 seconds. Composition generation
  `sha256:44e21db7...` published in 588.32 seconds; a fresh repaired-verifier
  process accepted it in 579.54 seconds with descriptor `sha256:cbbfe268...`
  unchanged and all activation-grade flags false.

## 2026-08-29 - Inert exact Windows Python base-runtime generation

- Added strict inventory/descriptor, materializer, and full-byte verifier
  modules for a runnable Windows Python base-prefix topology. The generation
  binds root interpreter/VCRuntime files, `DLLs`, `Lib`, `tcl`, file roles,
  empty directories, and explicit admission/exclusion policy while keeping
  `Lib/site-packages` in the separate dependency generation.
- Reused the bounded dependency tree-copy path with explicit projection roots.
  Added a read-only Windows source-lease mode because the real protected
  installed-Python root correctly denied the former unnecessary DELETE access;
  competing write/delete sharing remains denied.
- The production shape exposed four unclassified `DLLs` catalog/icon artifacts;
  they are now explicitly bound as runtime data. Final materialize/publish/
  reprove/reuse passed 4,068 files / 372 directories / 81,515,843 bytes in
  239.94 seconds as generation `sha256:3efe4fba...`.
- The descriptor deliberately leaves external native-loader closure,
  deterministic effects, signature, write denial, activation, exact runtime
  closure, A-grade, and RSI false. No owner, route, replica, maintenance, or
  VSIX state changed. (WSP 00/15/22/50/62/83/84/87/97)

## 2026-08-28 - Producer-ranked typed-stream merge

- Reproduced a live quality defect where collection-local hybrid ranking put an
  exact symbol first but global owner flattening sorted every item again by raw
  similarity and moved it to rank two.
- Replaced the second independent full sort with a deterministic k-way merge of
  producer-ranked typed streams. Existing current-truth classes are applied as
  a stable within-stream authority partition before head comparison. Global
  score, casefold deduplication, and producer-attested module Tier-0 reservation
  remain unchanged.
- The policy is generic and contains no benchmark query or target path. This
  candidate performs no query, reindex, maintenance, route change, activation,
  promotion, or outcome write. (WSP 00/15/22/50/62/83/84/87/97)

## 2026-08-28 - Current-truth owner response ordering

- Extended the immutable snapshot adapter with one bounded exact-string
  `record_kind` query filter required by the diverse summary stream. Unsupported
  keys and malformed values reject; no general Chroma filter grammar or storage
  authority was added. The adapter is now in the twelve-module ranker digest.
- Preserved low-cardinality document authority through global typed-bucket
  flattening for broad current-status queries and normalized path identities
  before deduplication. Exact PR/slice, historical, and baseline queries retain
  ordinary score order; exact module Tier-0 reservation remains authoritative.
- Reconciled operational documentation with exact main `5ca0c0aa...`, active
  generation `sha256:a913b641...`, the below-floor public benchmark, and the
  absence of retrieval promotion RSI. Corrected the acquisition-cycle claim:
  the one-shot accepts disjoint cycles, but activation still uses the default
  cycle for candidate and immediate post-commit proofs.
- This candidate changes response policy and documentation only. It performs no
  owner start, index mutation, maintenance, route change, activation, or
  promotion. (WSP 00/15/22/50/62/83/87/97)

## 2026-08-28 - Receipt-bound owner acquisition cycles

- Kept the shared two-attempt, 300-second, fixed-transient policy and extended
  its PID-sharded selector with 32 bounded acquisition cycles. All 64 ports form
  one deterministic permutation; cycle zero preserves compatibility and cycle
  one cannot reuse either first-proof shard.
- The root one-shot rejects bool/out-of-range cycles before owner startup,
  forwards the exact cycle to both low-level attempts, and seals it into result
  and query receipt. Communication verification independently enforces range,
  type, equality, and receipt integrity.
- The isolated acquisition suite is **28 passed**. No route, owner, replica,
  Holo store, maintenance, Git, or network state was changed by tests.
- The activation-order counterexamples, authority boundaries, phase deadlines,
  supervisor-release race, and remaining recovery limits are recorded in the
  discoverable
  [assumption audit](docs/clarity/REDDOG_HOLO_POSTMERGE_ACTIVATION_ORDER_ASSUMPTION_AUDIT_20260827.md).
  (WSP 00/05/06/11/15/22/34/50/62/64/84/97)

## 2026-08-28 - Inert dependency-runtime materialization layer

- Added a canonical, content-addressed `site-packages` planner/materializer and
  full staging/generation verifier. The contract binds file bytes, relative
  paths, sizes, and complete directory topology while enforcing file,
  directory, depth, path, byte, inventory, and descriptor limits.
- Reused confined store/path/file primitives and introduced an `O(depth)`
  Windows copy traversal instead of the existing all-file-handle model copy.
  Exact existing generations are verified and reused before any second payload
  copy; staging is proved before no-replace publication and canonical bytes are
  reproved afterward.
- Serialized the complete public plan/materialize/reuse transaction with the
  shared machine-wide runtime-operation lock so concurrent builders cannot
  duplicate a 1.85 GB staging copy. Abandoned OS locks remain recoverable.
- Added fail-closed coverage for literal links/junctions, reparse points,
  aliases, hardlinks, mutation, unlisted files/directories, Windows file and
  directory alternate data streams, contract-envelope streams, parser
  canonicality, substitutions, and direct limit validation. Removed ambiguous
  descriptor claims about payload secret content.
- The first real installed-payload run failed at a legitimate deep ONNX path
  with `WinError 206`. Replaced ordinary Windows directory, enumeration,
  metadata, stream, and confined-digest operations at that boundary with the
  shared extended-length spelling; full materialize/verify/reuse coverage now
  reproduces a path beyond legacy `MAX_PATH`.
- Production-shape evidence passed 72,261 files / 11,639 child directories in
  1,708.812 seconds first-copy and 836.969 seconds reuse. The repaired exact
  real tree passed 72,261 files / 11,639 child directories /
  1,853,891,335 bytes as `sha256:1f02b47c...` in 2,250.675 seconds first-copy
  and 798.191 seconds full reuse, with one generation, zero successful-root
  orphans, peak handle delta 31, and peak RSS delta 537,284,608 bytes.
- Bound the WSP_00/15/22/50/62/83/87/97 execution and independent audit
  evidence in
  `docs/audits/infrastructure/HOLOINDEX_INERT_DEPENDENCY_RUNTIME_WSP97_EXECUTION_RECEIPT_PHASE1.json`.
  The receipt explicitly keeps
  HoloIndex A-grade, exact activation, resident ownership, and retrieval RSI
  blocked rather than projecting inert materialization as completion.
- This layer is intentionally inert: it neither changes the live Holo route nor
  claims signing, write denial, activation, interpreter/native closure, or
  retrieval RSI. Those remain separate P0 authority transactions.
  (WSP 00/15/22/50/62/83/84/87/97)

## 2026-08-27 - Exact runtime identity and cold-start truth correction

- Added the owner-computed runtime-environment digest across authenticated
  health, query responses, clients, receipts, and retrieval candidates. It
  binds executable content, ABI/platform, verified RedDog source bytes,
  distribution build records, replica/model artifacts, and observed knobs.
- Removed false parent-environment projection, verified the actual required
  child environment, rejected raw site-package links/reparse points, and used
  descriptor-stable source reads. The A-grade gate rejects while installed
  distribution payload bytes remain unverified.
- The benchmark retains one authenticated owner across its corpus. At this
  transaction point, post-restart one-shot queries failed closed during
  semantic warm-up at 60/180 seconds. A later base-bound query superseded that
  diagnostic for base usability only. Resident owner activation remains P0. No query-time index,
  route, repository, or promotion effect was added.
- Applied WSP_62 decomposition to owner startup, authenticated health,
  response composition, and owner construction. Every candidate-created or
  candidate-grown function is at or below 50 lines and the owner class is
  below 200 without an exemption.
  (WSP 00/15/22/50/62/83/87/97)

## 2026-08-27 - Exact-main cold-owner readiness closure

- The real broker-managed OpenClaw supervisor claimed and completed
  `holoindex_postmerge_refresh:66526ae5...` through AgentDB with retry count
  zero, publishing generation `sha256:f2013aeb...` on route revision 10.
- Three fresh-process governed owner queries returned CURRENT/no-gap/no-reindex
  on their first attempt in about 34 seconds each. A separately pre-warmed owner
  started in 25.5 seconds and served the same governed path in 10.3 seconds.
- Full descriptor verification after the live queries retained 33 artifacts /
  221,204,272 bytes and identical descriptor, replica, and path-identity
  digests. No timeout, authority, mutation, or retry contract changed.
- This closes cold-owner usability for exact `66526ae5`, not A-grade retrieval
  quality or RSI. Executable/dependency/environment sealing, independently
  administered evaluator/proposer trust, non-test admission, promotion, canary,
  rollback, and outcome learning remain separate transactions.
  (WSP 00/15/22/50/62/83/84/87/97)

## 2026-08-27 - Owner-loaded retrieval ranker attestation

- Added a shared Holo retrieval runtime binding and emitted it from query and
  health responses. The digest is computed from the ten modules actually
  imported by the owner, not from a separate clean authority checkout.
- Made authenticated health and the loopback client reject absent or malformed
  runtime ranker digests. Retrieval AutoResearch additionally requires exact
  equality with its candidate ranker binding.
- Added mixed-root, linked-file, source-change, missing/malformed response, and
  candidate-mismatch falsifiers. No ranker, index, route, or replica mutation
  authority was introduced. Executable/dependency/build environment identity
  remains an explicit P1 rather than an A-grade claim.
  (WSP 00/15/22/50/62/87/97)

## 2026-08-27 - Stable-route callback environment correction

- Preserved the failed exact-`f058f87b` OpenClaw task and activation receipt.
  The route and Holo generation are CURRENT, but AgentDB remains failed because
  both post-commit proofs raised `ACTIVATION_QUERY_PROOF_INVALID`.
- Reproduced the hidden inner cause through the production callback contract:
  `query_once` already passed `environment` in resolver kwargs and the stable
  callback supplied it again. The deterministic `TypeError` was normalized to
  `HOLOINDEX_QUERY_REPLICA_REQUIRED`; the 0.4.118 retry repeated the same call.
- Stable resolution now explicitly projects the canonical roots and replaces
  route inputs with only the committed route-file capability. No legacy root,
  retry, maintenance, mutation, or authority expansion was added. RED failed
  committed-unverified; GREEN is **13 passed / 1 expected skip**, **90%**
  coverage, and **191 passed / 1 expected skip** adjacent. The complete bridge
  macro is **1,136 passed / 8 expected skips in 549.69 seconds**. Registry and
  backend projections are current at **1,588 / 268 quarantined** and **1,350
  files** (`0de0c08c0181...afa28`). RedDog release is **4/4 groups in 191.972
  seconds**. WSP_15 is 16/P0. Exact-main completion remains unproven.
  (WSP 00/15/22/50/62/84/87/97)
- Repository-bound WSP_97 evidence is attached at
  `docs/audits/infrastructure/REDDOG_HOLO_STABLE_ROUTE_RESOLVER_WSP97_EXECUTION_RECEIPT_PHASE1.json`.

## 2026-08-27 - Bounded post-commit query-proof recovery

- Preserved the exact `a48e9b61` failure instead of treating a committed route
  as completed: candidate receipt publication and route revision 5 succeeded,
  the first stable-route proof failed `ACTIVATION_QUERY_PROOF_INVALID`, and the
  activation/task remained `COMMITTED_UNVERIFIED`/failed. Later governed
  canaries proved the same route CURRENT and immutable.
- Added one typed, read-only recovery attempt only after commit, reused by fresh
  activation and receipt-less committed-route recovery. Candidate admission is
  still one-shot, unexpected exceptions are not swallowed, the retry count is
  fixed at two total stable proofs, and PASS still follows immutable route
  revalidation.
- RED reproduced the absent recovery. GREEN: **13 passed / 1 expected skip**,
  **90%** activation-controller coverage, and **205 passed / 1 expected skip**
  across the adjacent owner/bootstrap/acceptance/post-merge/authority/
  coordinator closure. Production is 528 lines with a 39-line maximum
  function, within WSP_62. The complete bridge macro is **1,136 passed / 8
  expected skips in 550.92 seconds**. (WSP 00/15/22/50/62/84/87/97; WSP_15
  17/P0)
- Repository-bound WSP_97 evidence is attached at
  `docs/audits/infrastructure/REDDOG_HOLO_POSTCOMMIT_PROOF_RECOVERY_WSP97_EXECUTION_RECEIPT_PHASE1.json`.

## 2026-08-27 - Post-merge route continuity repair

- Reproduced the exact-main OpenClaw failure after canonical refresh without
  touching Holo data. The long-lived process carried the retired direct-root
  value while the current user environment carried the stable route file; the
  ordinary query wrapper reconciled that state, but the post-merge composer
  passed ambient configuration directly.
- Reused the existing allowlisted owner-acquisition boundary once per
  post-merge transaction. Both owner probes and activation now receive the same
  private route snapshot, current user route precedence removes only the
  inherited legacy root, and ambient state, credentials, low-level ambiguity
  rejection, route CAS, and activation authority are unchanged.
- Focused result: **34 passed**; the changed composer reaches **92%** statement
  coverage. Adjacent post-merge, route-resolution, coordinator, and authority-
  order result: **85 passed**. The complete bridge macro is **1,135 passed / 8
  expected host-capability skips in 548.82 seconds**. Exact-main live replay
  remains required after merge. (WSP 00/15/22/50/62/84/97; WSP_15 19/P0)
- Repository-bound WSP_97 evidence is attached at
  `docs/audits/infrastructure/REDDOG_HOLO_POSTMERGE_ROUTE_CONTINUITY_WSP97_EXECUTION_RECEIPT_PHASE1.json`.

## 2026-08-27 - Supported Holo owner acquisition reliability

- Reproduced the plain supported query failure in a long-lived process while
  the same exact-base query passed after manual route normalization. The fault
  was caller continuity, not Holo data: inherited legacy route configuration
  masked the current stable user route.
- Added a route-only Windows current-user refresh and exact validated owner-port
  propagation. The supported one-shot wrapper uses 64 PID-sharded ports and
  gives every process-owned second attempt a diversified shard for the complete
  transient set: port contention, startup exit, poisoned owner, semantic
  backend unavailability, and Tier-0 lookup failure. It never copies
  credentials, mutates the process environment, weakens route verification,
  adopts a known pre-existing listener, or kills a foreign process. The
  authenticated post-probe race boundary is not a hostile same-user claim.
- Final delta evidence is **119 passed**, with **100% statement coverage** on the new
  owner-acquisition boundary. Two independent OS processes simultaneously
  returned `CURRENT`, exact base, no gap, and no reindex with distinct receipts
  in 38.04 seconds; both used attempt 1. Injected contention and process-shard
  falsification tests exercise attempt 2 without claiming live contention.
  The complete bridge macro is **1,117 passed / 10
  expected capability skips in 515.45 seconds**. Registry and authenticated
  backend projections are current at **1,588 / 268 quarantined** and **1,350
  files** (`52cacf9a4cf2...1f818d9b`). Port sharding is explicitly
  bounded availability; the per-user resident IPC broker remains the next
  scaling slice. Assumptions and rejected alternatives are attached at
  `docs/audits/security/REDDOG_HOLO_OWNER_ACQUISITION_ASSUMPTION_AUDIT_20260827.md`.
  WSP_97 evidence is attached at
  `docs/audits/infrastructure/REDDOG_HOLO_OWNER_ACQUISITION_WSP97_EXECUTION_RECEIPT_PHASE1.json`.
  Exact secret-free command/result evidence is attached at
  `docs/audits/infrastructure/REDDOG_HOLO_OWNER_ACQUISITION_EXECUTION_EVIDENCE_PHASE1.json`.
  (WSP 00/15/22/50/62/83/84/87/97; WSP_15 19/P0)

## 2026-08-27 - Exact-main automatic replica activation accepted

- Closed the split-lease composer's live gate at exact main
  `cfd1e0051ea0e5624c7a7fcc8f7e2bc4e442aae9`. The canonical incident bridge
  queued the existing post-merge task; the real OpenClaw supervisor claimed it
  through AgentDB and the sealed executor completed the authority refresh,
  absent-only materialization, route CAS, governed query, final authority proof,
  and atomic task completion.
- The active route is CURRENT at revision 3 and generation
  `sha256:60d062749983...06f3c66`. The production verifier rehashed all 33
  artifacts / 220,800,343 bytes before and after a fresh normal owner query;
  descriptor, replica ID, and path identity remained exact.
- This is commit-bound production-shaped evidence, not permission for query-time
  maintenance or a claim about later HEADs. The earlier `a7302344` failure
  remains historical truth. Secret-free route, AgentDB, and artifact evidence
  is attached at
  `docs/audits/infrastructure/REDDOG_EXACT_MAIN_LIVE_ACCEPTANCE_EVIDENCE_PHASE1.json`.
  (WSP 00/15/22/34/50/62/83/97/108)

## 2026-08-27 - Exact-main post-merge replica composition

- Reproduced `HOLOINDEX_QUERY_REPLICA_REQUIRED` after a successful exact-main
  refresh: the authority transaction held the authority lease while the
  existing activation controller attempted its own ordered authority and
  maintenance lease admission.
- Retained one process lock but split the authority lease around activation.
  The new bounded composer first probes the normal owner, allocates only absent
  replica/receipt names, invokes the existing real activation controller, and
  reprobes the owner. Final completion requires exact canonical HEAD,
  generation, receipt, committed route, and unchanged replica evidence.
- Extracted the authority-block marker, transaction types, and activation step
  per WSP_62. Public production entrypoints use sealed dependencies;
  dependency seams remain private and test-only. The authority transaction is
  599 lines, its type module is 59 lines, and every function in both is at most
  50 lines. `no_growth: true`; further phase growth moves to a focused engine.
- Exact `a7302344` is already live through the prior manual activation at
  generation `sha256:d654414a...`. This candidate has not rewritten that
  history and requires a new exact-main post-merge replay after merge.
  Focused cross-module result: **62 passed**. Backend closure: **1,349 files**
  at `4095e31c989bfd6a9d66d82dcc389de23afaaf697257ef0f2d81a4771a714e46`.
  (WSP 00/15/22/50/62/78/84/87/97; WSP_15 19/P0)
- Full bridge acceptance is **1,096 passed / 10 expected host-capability skips
  in 493.58s**. The duration is macro/release evidence, not an interactive
  developer-loop target; focused contracts remain the operational fast tier.

## 2026-08-23 - Exact query-replica activation controller

- Added an inert-by-default trusted-host controller and thin CLI composing the
  existing exact-main maintenance proof, planner, compact materializer, route
  CAS, supported owner query, replica revalidation, and private no-replace
  receipt publisher. Maintenance-only proof was separated from owner startup.
- WSP_97 falsification rejected synthetic authority evidence, duplicated query
  validation, late committed-state recording, receipt/runtime collisions,
  configurable or empty canaries, and missing interrupted-commit finalization.
  The accepted path rereads exact clean workspace state, reuses the shared
  validator and `route.revalidate()`, requires semantic hits, records commit
  truth immediately, re-proves exact clean state after materialization and
  again after the candidate query immediately before commit, and can finalize
  a receipt-less exact committed route after a fresh stable query.
- WSP_62 extracted the bounded maintenance process runner, kept the activation
  module at 506 lines with a 39-line largest function, and kept the expanded
  483-line test at a 41-line largest helper. Adjacent
  activation/route/planner/materializer/descriptor/maintenance/acceptance/CLI
  evidence is **470 passed / 7 expected host-capability skips**. No live Holo
  route, environment, replica, owner, or canonical store was changed.
  (WSP 00/15/22/50/62/84/87/97)

## 2026-08-23 - Maintenance isolated-probe runtime provenance

- A governed exact-current-HEAD Holo retrieval failed closed as
  HOLOINDEX_FINAL_COLLECTION_SNAPSHOT_PROBE_FAILED with detail
  RUNTIME_DEPENDENCY_UNAVAILABLE; it performed no reindex, retry,
  downgrade, route change, or authority mutation. The failure exposed that the
  launcher could silently omit invalid governed runtime authority and that
  sys.executable could name a Windows virtualenv redirector rather than the
  process image actually held across the refresh.
- Added one strict runtime boundary for the exact virtualenv site-packages
  directory and actual process image. The proof is created before lease
  acquisition/invalidation, held across the refresh runner, forwarded as a
  typed pair to the existing isolated snapshot verifier, and revalidated in
  the child. Ambient Python overrides are scrubbed; linked, changed,
  ambiguous, partial, or unproven authority fails single-shot with the same
  stable code/detail. Only a caller that supplied no governed runtime input
  retains the direct runtime-free contract. No path, proof, or credential is
  serialized into a receipt.
- Focused diagnostics are **13 passed / 1 host-capability skip**; the complete
  maintenance boundary is **106 passed / 2 skips**, and adjacent
  process/owner/acceptance/isolated-runtime/CLI coverage is **119 passed / 2
  skips**. Candidate WSP_62 passed with the changed runtime/handshake at
  237/593 lines and no threshold increase. The authenticated backend closure
  is **1,382 files** at
  77b25ba7da6085431f5685b7f1fca2efba1092cf0c9555bbd5bdd7002df213a0.
  (WSP 00/15/22/50/62/84/87/97; WSP_15 19/P0)

## 2026-08-23 - Owner lifecycle deadline propagation

- Added an optional exact-positive startup budget to the existing owner
  bootstrap. The remaining one-shot deadline now bounds configured semantic
  health, owner startup/probe/shutdown, query, and retry without changing the
  extension's authenticated owner/replica proof.
- Refactored launch and locked admission into bounded helpers; the bootstrap is
  585 lines with a 48-line maximum function. Invalid timeout values fail closed
  and the default host lifecycle remains compatible.
- This is deadline propagation, not route authority or a new owner. The shared
  one-shot and resident process wall own higher-level serialization/termination.
  Focused combined owner/adapter/bootstrap result: **128 passed**.
- WSP 00/15/22/50/62/84/87/97.

## 2026-08-23 - Stable route-file owner resolution

- Extended the existing verified owner-route resolver instead of creating a
  parallel path. `REDDOG_HOLOINDEX_QUERY_ROUTE_FILE` now loads the journaled
  private route under a bounded lock and requires exact `CURRENT` authority,
  canonical HEAD/root/generation/receipt, replica root, and all four descriptor
  bindings before owner construction. The legacy direct root remains available
  only by itself; dual configuration fails closed.
- Independent WSP_97 review established that query consumers must not recover
  a `PREPARED` transition and that a `CURRENT` record without its terminal
  journal is not commit proof. The resolver now uses a nonmutating terminal
  read; unjournaled `CURRENT` fails, while explicit controller `load()` retains
  rollback recovery.
- Preserved the route pointer through RedDog's `holoindex_owner` and
  `resident_architect` environment profiles and the existing bounded Start
  Operations promotion/control allowlist. The latter now copies only exact
  non-empty strings. No credentials or unrelated bridge children receive it.
- WSP_15 allocation is **C4/I5/D5/Impact5 = 19/P0** because this closes the
  production-consumer edge required by activation. Governed Holo retrieval
  failed closed first on candidate/main mismatch and later on a dirty external
  authority checkout, always with zero owner attempts and no reindex; direct
  Tier-0/Tier-1 retrieval then extended the existing resolver/store/profile
  seams in explicitly degraded mode.
- Final focused route contract/store result is **46 passed / 1 host-capability
  skip**; the expanded resolver/route/owner/maintenance/one-shot matrix is
  **173 passed / 1 skip**. Independent WSP_97 replay of its exact focused
  selection is **121 passed / 1 skip**, with no remaining code P0/P1.
- Backend closure is **1,381 files** at manifest digest
  `d818aefa512d...9e88e`; all 8 generator/provenance contracts, the extension
  backend pin, environment matrix, Start Operations contract, 13-member fast
  tier, and exact package surface pass. Registry is **1,574 / 267
  quarantined**. No live route, environment, owner, Holo store, replica,
  query, or activation was changed. (WSP 00/15/22/50/62/84/87/97)
- Capacity remains explicit P1 scale debt: the candidate closure is
  **1,381/1,400 files** (19-file headroom), its generated manifest is
  **309,370/327,680 bytes** (18,310-byte headroom), and the package surface is
  **66 files / 962,637 bytes** under the unchanged 1 MiB ceiling (85,939-byte
  headroom). No cap was raised.
- The exact composed candidate then passed the isolated four-group RedDog
  release in **288,505 ms** with no timeout. Governed Git finished 111,605 ms
  below the unchanged child ceiling. A prior concurrent-audit run timed out
  core/governed Git and remains P1 contention/profiling debt.
- WSP_62 proof keeps owner resolution at 255 lines / 43-line maximum function,
  route store at 300 lines / 183-line class / 33-line maximum function, and
  confined I/O at 191 lines / 139-line class / 40-line maximum function. The
  two expanded route test modules remain below the 800-line test ceiling.

## 2026-08-23 - Private query-route CAS and crash recovery

- Added exact immutable route/journal contracts with canonical ASCII JSON,
  duplicate/non-finite rejection, exact scalar/container shapes, bounded
  revisions, generation coherence, absolute private roots, and immutable nested
  bindings.
- Added a stable route store that no-replace initializes `EMPTY`, serializes on
  one machine-wide lock, requires exact revision+digest CAS, journals PREPARED
  before atomic selection, and commits only on normal context exit after an
  explicit request. Failure or crash restores and re-proves the prior record;
  an unknown route/journal combination returns `QUERY_ROUTE_ROLLBACK_UNPROVEN`.
- Independent WSP_97 falsification found and closed two P1 boundaries before
  commit: recovery now compares structural route digests before selected-root
  liveness so a vanished candidate can still restore the predecessor, and
  direct route/journal construction now exact-validates and copies nested proxy
  maps so proof bytes cannot drift behind mutable backing state. Stable error
  codes cover hostile direct scalar types.
- WSP_62 extracted confined private-file I/O into
  `reddog_holoindex_query_route_io.py`; route state/recovery policy remains in
  the 196-line `QueryRouteStore`, while the 133-line I/O class owns bounded
  reads, private-file proof, atomic replacement, and lock-path confinement.
- Added concurrent-winner, stale/ABA expectation, both prepared-crash windows,
  unknown state, replace failure, rollback failure, late failure after commit
  request, path alias/link, canonical JSON, hostile type, and binding-chain
  falsification. Focused result: **33 passed / 1 capability skip**; the tracked
  registry is **1,573 tests / 267 quarantined**, with both route suites
  collectable. The sequential route/plan/manifest/materializer matrix is **111 passed
  / 3 capability skips**. The unchanged backend closure remains current at
  **1,377 files**, digest `5c038a465ec8...776d35d`.
- No live route, environment variable, canonical store, replica, owner, model,
  query, receipt, or activation was changed. Controller integration remains a
  separate gate. (WSP 00/15/22/50/62/84/87/97)

## 2026-08-23 - Exact query-replica activation planning

- Added a read-only planner that requires clean exact-HEAD/CURRENT canonical
  admission and emits exactly the selected model plus 22 sealed snapshot
  manifests for the existing materializer.
- Rejected source links/reparse points, hardlinks, special files, aliases,
  hostile boundary types, directory swaps, and same-size/restored-mtime file
  mutation. Every file is descriptor-hashed twice, a final enumeration closes
  second-pass swaps, and the complete binding is revalidated through production
  generation/manifest contracts. Later change remains materializer-owned.
- Preserved model-resolver source-path evidence on the planner-only call path;
  default resolver behavior is unchanged. Added confined streaming digest
  proofs that bind expected and final descriptor/path identity.
- Focused and adjacent validation passed **109 tests / 4 host-capability
  skips**. This slice performs no materialization, route mutation,
  maintenance, owner startup, or activation. Route CAS/controller work remains
  separately gated. The tracked registry is **1,571 / 267 quarantined** and the
  regenerated RedDog closure is **1,377 runtime files** at canonical manifest
  digest `5c038a465ec8...776d35d`. (WSP 00/15/22/50/62/84/87/97)

## 2026-08-23 - Narrow generation-bound replica materialization

- Replaced full legacy `vectors/` materialization with the exact selected model
  plus generation-bound 22-file sealed snapshot closure. SQLite/HNSW, extra or
  missing snapshot files, and snapshot-generation drift fail before copy.
- Extracted manifest/generation policy into a cohesive module and added a
  snapshot-store manifest preflight that validates topology and byte budgets
  without loading vector payloads. Existing full-vector descriptors remain
  readable only when one coherent model, SQLite, and complete legacy HNSW
  segment cores are present. Historical audit never grants retained snapshot
  execution; new materialization requires the narrow closure.
- Static identity preflight requires canonical receipt/root/file paths, exact
  NFC/POSIX spelling, scalar types, full path bounds, order and aliases before
  the first replica-root mutation. Selected-model topology rejects nested
  case-variant resolver markers, and every inner snapshot binding must equal
  the outer manifest before copy.
- Exhaustive RedDog release validation exposed an eager snapshot-store import
  that pulled NumPy into the stdlib-only one-shot query path. Centralized the
  set-manifest filename in the existing lightweight snapshot contract and
  deferred store validation until materialization; a `python -S` regression
  proves the owner-client import surface remains site-package-free.
- The final exhaustive RedDog release rerun passed all four isolated groups in
  385.561 seconds with no release or group timeout.
- WSP_62 differential review reduced the materializer from 498 to 380 lines,
  kept the descriptor at 649 lines, and split focused policy
  tests before the primary test module crossed 800 lines.
- Focused synthetic acceptance is 80 passed / 2 expected host-capability skips.
  One inherited HTTP adapter test used a synthetic owner without the mandatory
  replica binding; the fixture now reuses the established exact binding
  verifier. The complete bridge package is **981 passed / 7 expected skips /
  14 inherited warnings in 328.28 seconds**.
  The backend generator contract initially exceeded 240 seconds because five
  read-only assertions rebuilt the same closure; one module-scoped immutable
  fixture reduced it to a final 8/8 in 68.38 seconds while the staged-index
  blob proof remains independent and uncached at backend digest
  `8e72d82c2f8e...`.
  Live narrow activation remains gated on merge, exact-main maintenance,
  materialization, route CAS, owner query, and post-query immutable proof.
  (WSP 00/5/6/15/22/34/50/62/84/87/97)

## 2026-08-22 - Resident owner bounded replica revalidation

- Live one-shot evidence reached exact authority `0dce910a...` but failed
  closed with `QUERY_TIMEOUT`: the 15-second request repeated a complete 8.29
  GB, 10,556-artifact replica proof before and after semantic retrieval.
- Kept complete digest admission once in the trusted route and independently
  once in the isolated owner. Retained route/owner proofs now revalidate the
  exact descriptor/manifest, canonical repository/receipt/leases, and rehash
  only the model plus immutable query snapshots reachable by the backend.
  Chroma, SQLite, and HNSW remain unopened; no timeout or cache TTL changed.
- Live read-only benchmark: complete admission 42.422 seconds; retained proofs
  1.297 and 1.359 seconds with the same generation/binding. Focused contracts
  are 101/101; generated/one-shot/snapshot adjacency is 171/171. The complete
  bridge package is 961 passed / 6 expected host-capability skips under the
  base interpreter, with zero failures.

## 2026-08-22 - Immutable snapshot query backend integration

- Follow-up production evidence showed decomposed Unicode in knowledge rows.
  Snapshot export now normalizes document and metadata strings/keys to NFC and
  rejects normalization key collisions before publication.
- Live replica forensics showed Chroma 1.5.5 writes SQLite on every Rust
  startup and rewrites HNSW bytes during query/close, even with validate-only
  migrations. A catalog overlay was therefore rejected after its integrated
  immutability test failed.
- Connected the existing R27 path-free snapshot codec and exact-vector adapter
  to governed maintenance, Holo read-only startup, owner generation admission,
  and backend lifecycle cleanup. All seven baseline snapshots must publish
  before PASS; replica reads no longer open Chroma, SQLite, or HNSW.
- Added deterministic store, tamper, real-Chroma export, generation mismatch,
  and maintenance lifecycle coverage. (WSP 00/15/22/34/50/62/84/87/97)

## 2026-08-22 - Live Holo query-replica materialization closure

- Reproduced four synthetic-only gaps against the current 8.1 GB Windows Holo
  store: mixed-case manifest ordering, the CRT descriptor ceiling, descriptor
  redaction truncation after 128 files, and a 2 MiB descriptor ceiling.
- Canonical snapshot enumeration now uses the validator's NFC/casefold order.
  Windows copy retains raw OS file/directory handles through final proof while
  opening only transient CRT descriptors, preserving no-replacement and
  source/destination continuity without the 512-descriptor limit.
- Private JSON secret scanning now covers every item admitted by its byte bound
  and still rejects a secret in the final item. The shared replica descriptor
  ceiling is 4 MiB; oversize descriptors continue to fail closed.
- Live evidence: exact-generation replica materialization completed for
  `cff2694e...`, publishing 10,444 files / 8,136,157,518 bytes under a short
  disjoint `E:` root. Owner cutover remains bound to merging this code and
  refreshing the resulting new `main` SHA. (WSP 00/5/6/15/22/50/64/84/97)

## 2026-08-21 - Query-replica production route plumbing

- Added an explicit trusted-host resolver that proves an existing disjoint
  `REDDOG_HOLOINDEX_QUERY_REPLICA_ROOT` and exact active descriptor before
  constructing `QueryReplicaOwnerRoute`.
- One-shot semantic queries and maintenance owner starts now pass the sealed
  route into the existing owner API. Configuration/proof drift reduces to
  `HOLOINDEX_QUERY_REPLICA_REQUIRED` before owner start or query, with no path
  disclosure, materialization, re-index, or fallback.
- Focused route/query/maintenance/promotion selection passed 110 tests; owner,
  dispatch, and postmerge dependencies passed in the broader integration
  selection. (WSP 00/5/6/15/22/50/64/84/97)

## 2026-08-21 - ChatGPT Streamable HTTP and governed Holo bundle slice

- Added loopback-only FastMCP Streamable HTTP `/mcp`; removed the unmounted SSE
  canary and retained old launcher names only as aliases to the same HTTP lock.
  Official MCP client readiness now performs initialize/list/lexical safe-call.
- Added `holo_query_bundle` through the existing one-shot owner/bundle adapter
  and a 256 KiB secret-free repository-relative public projection. A transitive
  audit then reduced the remote allowlist from 16 tools to exactly that one
  tool. Repository/file/doc, Overseer/SQLite, dependency, raw Holo, Git,
  RedDog-state, and signal tools remain local bridge APIs only.
- Added exact schema constraints, conservative ToolAnnotations, loopback-only
  binding, optional local/dev bearer semantics, worktree common-dir MCP runtime
  discovery, exact capability/readiness receipts, and pinned runtime
  dependencies. WSP_97 Annex A audit records this slice only; external Secure
  MCP Tunnel/OAuth and live ChatGPT acceptance remain pending.
- Reproduced the combined import-capable lifecycle RED: the former in-process
  server could retain its runtime/lock after `should_exit`, and the following
  bad-auth canary projected only an outer task-group label. Replaced the dual
  import-dependent lifecycle with one capability-proven direct-PID subprocess;
  bounded nested exception projection now preserves HTTP 401 while redacting
  bearer material. Every changed/new launcher function is at most 50 lines.
- Closed two later verifier REDs without widening authority: server/readiness
  children now receive a closed OS/runtime environment plus exact repository,
  dependency, and optional token fields; a dead subprocess handle releases its
  retained lock exactly once before restart. Direct and subprocess readiness
  require the exact one-tool inventory plus inner `ok=true`, zero lexical owner
  attempts, no-reindex proof, bounded projection, and exact encoded bytes.
- Decoupled package initialization from the optional bridge/tool dependency
  stack. The documented `FoundUpsMCPBridge` export remains lazy-compatible,
  while freshness-gate imports now pass under `python -S` without loading the
  bridge server or MCP/Pydantic packages.
- Closed a runtime-version assumption exposed by independent verification: an
  import-capable FastMCP 3 environment was previously admitted despite the
  exact 2.13.0.2/1.20.0/2.12.3/0.38.0 dependency contract. Capability probing
  now requires all four exact versions; tests retain compatible 2.x/3.x tool
  inventory inspection without widening production admission.
- Focused evidence: projection/launcher **21 passed**; full FastMCP server suite
  **13 passed**. An authenticated local live run proved the owned PID equals the
  server PID, official `/mcp` initialize/list/lexical call, unauthenticated 401,
  clean stop, exact lock release, and no listener/orphan. This is local code
  evidence, not a live ChatGPT/tunnel receipt. Final combined selection:
  Additive version-drift and requirements-binding regressions make
  projection/launcher **23 passed** and the combined selection **36 passed**.
  (WSP_00/15/22/50/62/87/96/97)

## 2026-08-21 - Final verifier WSP_62 function-debt repair

- Reproduced the exact HEAD differential before editing: candidate growth in
  `holo_search` (244->245), candidate growth in `search_repo` (75->77), and a
  new 61-line `_bounded_repository_analysis_scans` function. Extracted cohesive
  input/scope/backend/fallback helpers, strict-UTF-8 ripgrep execution/parsing,
  and cache setup/wrapper/install/receipt helpers. Public signatures, response
  envelopes, warning strings, strict decoding, exception behavior, one-scan
  bounds, and deep-copy isolation remain unchanged. Every changed/new function
  is at most 42 lines; the exact post-repair differential has zero errors.
- Corrected the cache inventory rather than repeating the earlier arithmetic:
  the 122 original test names own 368 AST assertions after two additive,
  selection-independent support invariants; the one intentional mutation-
  isolation test brings the complete split closure to 123 names/369 assertions.
- The exact accepted bridge set remains non-zero: `INTERFACE.md` 1,054 WARNING,
  append-only `ModLog.md` 1,277 WARNING, `holo_tools.py` 1,094
  WARNING, `test_mcp_bridge.py` 1,313 WARNING, and
  `tests/TestModLog.md` 917 WATCH plus `test_holo_query_service_edges.py` 787
  WATCH. No threshold or exemption was changed. (WSP 00/15/22/50/62/87/97)

## 2026-08-20 - Integration-candidate WSP_62 repair and evidence correction

- Split repository-analysis cache classes/fixtures from `test_mcp_bridge.py`
  into non-test support and a standalone, self-populating receipt. The frozen
  122-test/368-assertion inventory is preserved after two additive,
  selection-independent support invariants and before one explicit new
  mutation-isolation test; the combined closure is 123/369. Individual, class,
  and original-file selections are independently valid. The monolith is 1,313
  lines, below its applied 1,425-line candidate ceiling but still a warning.
- Split owner-bootstrap contracts into 20 configuration/binding-adversarial and
  21 lifecycle functions with shared non-test support. Names, decorators,
  fixture behavior, 140 assertions, and 52 collected parameter cases are
  preserved. Extracted candidate query/activation validation and receipt/
  finalization proof: the public orchestrator is 498 lines, the combined
  function inventory remains exactly 30, and every function is at most 50
  lines with unchanged signatures, constants, and `__all__`.
- Full FMAS remains non-green. That run's pre-entry bridge findings were
  accepted debt, not zero warnings; the current exact accepted set is recorded
  in the 2026-08-21 entry. No threshold, exemption, suppression, or warning
  vocabulary changed.
- Corrected the ungrounded Holo 237/1 statement to the exact reproducible
  six-file **233 passed / 1 skipped** selection. Governed Holo retrieval failed
  closed with `HOLOINDEX_AUTHORITY_ROOT_HEAD_MISMATCH`; no owner, maintenance,
  reindex, store, model, or `E:` mutation occurred. (WSP 00/15/22/50/62/87/97)
- The repaired complete bridge selection finishes naturally under the unchanged
  cap: **901 passed / 7 skipped / 10 warnings in 220.32 seconds**. The warnings
  remain the inherited LinkedIn invalid-escape `SyntaxWarning` reports.

## 2026-08-20 - Deterministic legacy-suite scaling and UTF-8 fallback

- Reproduced the unbounded legacy bridge contract as CPU-bound: the monolith
  exceeded 364 seconds and its signal-normalization family alone exceeded 244
  seconds. Added module/class-scoped, test-only snapshots for exact immutable
  repository inputs; foreign or disposable roots always execute the real scan,
  cached values are deep-copied, and teardown proves one scan per used key plus
  mutation isolation. No production cache or timeout increase was introduced.
- The monolith now completes naturally at **121 passed in 174.68 seconds**.
  Two independent full bridge runs complete under the unchanged 360-second cap:
  **899 passed / 7 skipped in 200.66 seconds** and **899 passed / 7 skipped in
  314.42 seconds**. Both retain ten reports of the pre-existing LinkedIn
  invalid-escape `SyntaxWarning`; warnings were not hidden.
- Accounted for the full-run variance rather than averaging it away. The slow
  repeat received about 247.55 CPU seconds over 317.8 wall seconds (~77.9%),
  while two uncontended receipt runs finished in 182.25 and 181.33 seconds and
  observed the identical cache cardinality: mapping 7 keys/125 requests/7
  scans, module 57/2,434/57, reverse 12/303/12. The variance is host CPU
  contention; repeated-scan/cache-key nondeterminism is fail-closed by the
  exact receipt test.
- The first final-tree run exposed one scheduler-dependent 20 ms assertion in
  cold-health warmup coverage (**899 passed / 1 failed / 7 skipped**). The
  runtime correctly failed closed; the test had treated host scheduling as a
  functional guarantee. Its deterministic inline receipt now executes the same
  proof chain and asserts every computed post-warmup budget remains at or below
  20 ms, never the 300 ms warmup budget. No production timeout changed. The
  exact test passes in ten independent processes, its file is **16/16**, and
  final full bridge is **900 passed / 7 skipped in 215.31 seconds**.
- Made ripgrep JSON decoding explicit strict UTF-8 instead of host-locale text
  decoding. Invalid UTF-8 fails closed. Repaired stale federation tests to use
  registered `gotjunk_001` and restored the documented canonical scope-deferral
  warning alongside the registry-validation warning. Focused closure is
  **16 passed**. (WSP 00/15/22/50/62/97)

## 2026-08-20 - WSP_62 integration repair and exact test decomposition

- Reproduced full FMAS as non-green rather than treating the RedDog npm release
  receipt as repository-wide compliance. Inherited module/document size,
  structure, and unavailable security-tool findings remain visible.
- Split the 2,616-line supervisor contract into startup/runtime, binding,
  authenticated-health, and lifecycle/live-probe modules plus one non-test
  support module. Split the 1,068-line candidate-acceptance contract into
  handoff, lifecycle, and integrity modules plus one non-test support module.
- Preserved the frozen inventories exactly: 75 tests, 192 assertions, and 266
  collected supervisor cases; 31 tests, 141 assertions, and 34 collected
  acceptance cases. All ten verifier-identified functions are now at or below
  50 lines without deleting or weakening an assertion. Focused closure is
  **389 passed / 3 unchanged host-capability skips**. (WSP 00/15/22/50/62/97)

## 2026-08-20 - RedDog main/acceptance integration and fixture hardening

- Integrated the immutable query-replica, candidate-acceptance, process-image,
  snapshot-codec, and owner-routing layers while retaining main's FastMCP
  allowlist/auth lifecycle and bounded JSON-only maintenance diagnostics.
- Preserved the tests-first Windows process fixture RED: under full-suite load,
  the 0.25-second timeout could expire before the child published its PID pair.
  The test Popen seam now waits at most two seconds for that explicit readiness
  signal before starting the unchanged timeout assertion; production timeout
  and descendant-failure behavior were not relaxed.
- The complete affected bridge selection is **762 passed / 6 host-capability
  skips**. Live Holo maintenance, model access, a public tunnel, and a ChatGPT
  app session were not run or claimed. (WSP 00/6/15/22/34/50/97)

## 2026-08-18 - Historical FastMCP SSE surface (superseded)

- Enforced server-level fail-closed authentication: `AuthMiddleware` and
  `build_asgi_app` raise `ValueError` when `require_auth=True` and the token is
  empty; the CLI exits nonzero.
- A failed runtime termination retains the lock and runtime handle.
- `REMOTE_READ_ONLY_ALLOWLIST` restricts remote registration to 33 perception
  tools; mutation and dispatch tools are absent. Bearer headers are required
  when auth is enabled and URL query tokens are rejected.
- The readiness canary proves negotiation, tool inventory, forbidden-tool
  absence, and one safe tool result. Focused tests were 11/11. (WSP 22/34/97)

## 2026-08-17 - R27 immutable collection snapshot codec and read adapter

- Added a path-free deterministic codec for one non-empty Holo collection:
  canonical ASCII JSON manifest/JSONL rows sorted by unique UTF-8 ID and
  contiguous little-endian float32 embeddings. The manifest binds collection,
  metric, embedding identity, dimensions, counts, byte lengths, and SHA-256.
- Added a read-only Chroma-shaped adapter for the exact Holo retrieval subset.
  It supports bounded squared-L2, cosine, and inner-product distance scans with
  stable tie ordering; it exposes no mutation methods and performs no path I/O.
- The first independent hardening RED reproduced **33 failed / 49 passed** and
  reached **82/82**. A second verifier RED reproduced **19 failed / 83 passed**;
  focused GREEN is now **102/102**. The codec preflights vector bytes before
  NumPy, rejects hostile containers and recursive non-NFC/non-scalar text, and
  preserves deterministic bytes without normalization. The adapter validates
  path filters, lazily materializes only requested fields, enforces explicit
  result cardinality before search, and preflights the exact compact-JSON wire
  bytes before deepcopy/vector expansion. Query matches stay as NumPy arrays;
  current computation plus retained matches from prior queries are accounted
  under one session workspace ceiling. Released memoryviews fail with the
  stable buffer error. The third verifier RED was **11 failed / 101 passed**;
  its GREEN was **112/112**. A fourth verifier RED was **1 failed / 112 passed**:
  cosine counted only one dimension-sized float64 array while the chunk and
  norm-square product coexist. The corrected conservative formula counts
  the single-row case. A fifth verifier RED was **2 failed / 114 passed**:
  multi-row reductions retain an additional full chunk-sized scratch. Cosine
  now reserves `24 * dimension + 96` bytes per row for chunk/square/reduction;
  L2 reserves `32 * dimension + 32` for chunk/delta/square/reduction. The IP
  matmul probe showed no dimension-sized hidden scratch, so its independently
  tested chunk/dot/subtraction formula remains unchanged. Focused GREEN is
  **116/116**. Exact adjacency is freshness/module-intent
  **87/87** plus owner/embedding **36/36** = **123/123**; combined evidence is
  **239/239** (the preceding aggregate was **236/236**). The 100-query warm
  loop still proves zero rehash and zero file access. WSP15 is 20/P0.
- Scope remains synthetic only: no maintenance exporter, replica artifact
  session, byte-only model loader, owner route, live Holo/MCP/store/model/E:
  access, reindex, network, package, commit, or push occurred. Integration stays
  RED and no production claim is made. (WSP 00/15/22/50/62/87/97)

## 2026-08-17 - R24 acceptance closure and supervisor WSP62 extraction

- Reproduced the wider **2 failed / 94 passed / 3 skips** RED: cold start lacked
  the mandatory route and the public supervisor class spanned 203 lines.
- Migrated the disposable slow-loopback fixture to full canonical/replica roots,
  no-op recorded capability verification, digest-shaped replica binding, all
  four response fields, split argv, and scrubbed child environment. Verification
  order is exactly verify/spawn/verify; no Holo/store/model is used.
- Extracted stop/close/context behavior without compression into a `Self`-typed
  internal lifecycle base. The public class is span186/max50; base span34/max12;
  module517. Configured context works and raw route-less context fails closed.
- Focused acceptance is **3/3**; exact ten-file verifier adjacency is **96 passed
  / 3 unchanged skips**; supervisor **265/1**; lifecycle **317/1**; exact eight-
  file closure **411/4**. Three production route blockers remain unchanged.
- WSP15 is 16/P0. Generation is 1,360 files at
  `fdf3643a2cb8...befc3592129e`; registry is 1,527/265. No live Holo/MCP/owner/
  store/model/E:/maintenance/reindex, external network/process kill, commit,
  push, package, or PR ran. Only the
  existing disposable loopback fixture opened a socket. (WSP 00/15/22/50/62/97)

## 2026-08-17 - R23 health HTTP exception and close precedence

- Preserved local RED: `IncompleteRead` with partial bytes escaped from bounded
  response read although close ran. Expanded focused RED was **7 failed / 7
  passed** across the stdlib HTTP exception family and close precedence.
- Exchange now maps `HTTPException` from request/getresponse/read to unavailable.
  A seven-line close leaf contains only HTTP/OSError close failures after the
  proof decision, preserving ready or unavailable without hiding unexpected,
  programming, or resource exceptions.
- Unchanged **14/14** covers IncompleteRead partial bytes, BadStatusLine,
  RemoteDisconnected, ResponseNotReady, CannotSendRequest, TimeoutError/OSError
  controls at all stages, exact event prefixes, single close, ready preservation,
  and prior-failure precedence. Combined R16-R23 is **214/214**; lifecycle is
  **316 passed / 1 host skip**; closure is **410 passed / 4 unchanged skips**.
- WSP15 is 16/P0. WSP62: health283/max49, decode22, close7; transport43/max15;
  service448/max50. Generation is 1,360 files at `6f93d87356f6...cb1db09f33a`;
  registry is 1,527/265. No live Holo/MCP/owner/store/model/maintenance/reindex/
  network/process/`E:` access ran. (WSP 00/15/22/50/62/97)

## 2026-08-17 - R22 strict health JSON conformance correction

- Preserved local fake-response RED: duplicate top-level `ok` false then true
  used `json.loads` last-wins semantics and returned ready. The expanded matrix
  began **24 failed / 10 passed**.
- Added one module-local strict decoder using the existing descriptor/receipt
  object-pairs pattern. Duplicate keys at every depth raise a private locally
  caught parse error; `parse_constant` rejects NaN and both infinities. Unicode,
  syntax, recursion, primitive, and oversize representations return unavailable
  without catching `BaseException` or `MemoryError`.
- The unchanged matrix is **34/34** with all 19 readiness/canonical/replica key
  positions, nested duplicates, depth 64/2,000, malformed/primitive/UTF-8/
  oversize/status cases, unique control, and exact request/read(65,537)/close.
  Combined R16-R22 is **200/200**; lifecycle is **302 passed / 1 host skip**;
  exact closure is **396 passed / 4 unchanged host-capability skips**.
- WSP 15 is 16/P0. WSP 62: health 274/max49, decoder22; transport43/max15;
  service448/max50. Generation is 1,360 files at `bc54dadeb9d1...5693a2e91e`;
  registry is 1,527/265. No live Holo/store/owner/model/MCP/maintenance/reindex/
  network/process/`E:` access ran. (WSP 00/15/22/50/62/97)

## 2026-08-17 - R21 expected-replica exchange ordering correction

- Preserved the exact tripwire RED: string, list, tuple subclass, hostile
  object, and partial replica expectations plus probe/rejection wrappers reached
  `HTTPConnection` **7** times while hostile methods remained untouched.
- Authenticated exchange now parses canonical expectation first and replica
  expectation second, before transport normalization/HTTP construction. It
  retains the parsed exact tuple for both response helpers. Invalid expectations
  return the stable secret-free binding mismatch; wrappers construct nothing.
- The focused matrix moved **13 failed / 2 passed -> 15/15** and covers bytes,
  mapping, generator, bool element, whitespace, empty, under/over length,
  deterministic canonical precedence, zero hostile calls, and one valid
  connection control. Combined R16-R21 held-outs are **166/166**; full lifecycle
  is **268 passed / 1 host skip**; exact closure is **362 passed / 4 unchanged
  host-capability skips**.
- WSP 15 is 16/P0. WSP 62 is green: transport 43/max15, owner health 247/max49,
  service 448/max50. Governed generation is 1,360 runtime files at
  `61a512386a6d...aa4f3cc3`; registry remains 1,527/265. No live Holo/store/
  owner/model/MCP/maintenance/reindex/
  network/process/`E:` access ran. (WSP 00/15/22/50/62/97)

## 2026-08-17 - R20 exact health transport scalar correction

- Preserved RED: hostile host/token truth, port integer conversion, and timeout
  float conversion executed attacker methods; wrappers inherited the flaw. The
  corrected focused matrix began **49 failed / 19 passed**.
- Added one dependency-leaf transport normalizer. Host is exact literal
  `127.0.0.1`; token is exact, trimmed, printable, and at least 32 characters;
  port is exact int 1..65535; timeout is exact int/float, finite, positive, and
  <=300 seconds. Bool/subclasses, aliases, whitespace/control, containers,
  generators, nonfinite, and out-of-range values fail before connection.
- Direct health read reuses the authoritative token leaf before request/header
  formatting. Service imports and re-exports the same token-minimum constant;
  there is no duplicate weaker policy. Expected-binding rejection retains
  precedence over transport validation.
- R20 is **69/69**; combined R16-R20 held-outs are **151/151**; lifecycle is
  **253 passed / 1 host skip**; the exact closure is **347 passed / 4 host
  skips**. WSP 15 is 16/P0. WSP 62 is green: transport 43/max15, owner health
  242/max44, service 448/max50.
- Governed generation is **1,360 runtime files** at
  `c64d0ad5786604742aa860e828b526b87efa419ca8c67ad483647263380c5f4e`;
  registry remains **1,527 / 265**. Residual non-health transport coercions in
  supervisor lifecycle timeout construction, service query timeout handling,
  and configured-owner environment/handoff parsing remain separate audits.
- Three route-construction blockers remain unchanged. No live Holo/store/
  owner/model/MCP/maintenance/reindex/network/process/`E:` access ran.
  (WSP 00/15/22/50/62/97)

## 2026-08-17 - R19 exact health-payload container correction

- Preserved the container RED: `isinstance(payload, Mapping)` admitted a hostile
  `dict` subclass, so binding, replica, rejection, binding-rejection, and ready
  seams each invoked attacker-controlled `get`. The focused tests began **12
  failed / 7 passed**; R18 field exactness did not protect the container.
- Added one lowest-boundary exact payload guard. Only an exact built-in `dict`
  returned by JSON decoding is admissible. Dict subclasses, custom `Mapping`,
  `UserDict`, `MappingProxyType`, list, string, arbitrary objects, and composed
  hostile nested fields reject before `get`/items/keys/values, iteration,
  contains, length, boolean/string/repr/equality, or error formatting.
- JSON read, binding, replica binding, ready contract, terminal rejection,
  binding rejection, and authenticated exchange share the guard. Invalid
  containers produce empty bindings/readiness/rejections without raising;
  exact plain JSON dictionaries remain valid.
- Final synthetic evidence is **22/22** for expanded R19, **82/82** for combined
  R16-R19 held-outs, **184 passed / 1 host skip** for full lifecycle/admission,
  and **278 passed / 4 host-capability skips** for the exact eight-file closure.
  WSP 15 is 16/P0. WSP 62 is green: owner health is 238 lines and its maximum
  function is 44 lines.
- Governed generation remains **1,359 runtime files**, digest
  `0acd06f2da13c76b5526fe2bffc98d77f802d876c22af1a17d0e61202c602bb4`,
  and **1,527 tests / 265 quarantined**.
- No other owner-health response consumer admits Mapping. Separate non-health
  trust-boundary audit candidates remain in `holo_query_freshness_gate.py`,
  `holo_query_semantic_proof.py`, `holo_query_service_request.py`,
  `holo_query_service_response.py`, and candidate acceptance; this slice does
  not change them. The three route-construction blockers remain unchanged.
  No live Holo/store/owner/model/MCP/maintenance/reindex, process control,
  network, or `E:` access ran. (WSP 00/15/22/50/62/97)

## 2026-08-17 - R18 exact canonical-binding correction

- Preserved the canonical RED: malformed actual values were string-coerced and
  admitted by empty expected wildcards, while hostile actual/expected objects
  invoked `__bool__` and `__str__`. The new matrix began **15 failed / 13
  passed**; this was residual R17 drift, not an acceptable compatibility seam.
- Added one generic dependency-leaf exact parser and made the R17 replica
  parser its strict wrapper. Canonical health, exchange, startup, supervisor,
  configured-owner, route, bootstrap, reuse, verify, and private-handoff seams
  now require an exact built-in four-tuple of exact, trimmed, printable built-in
  strings. Only expected canonical fields may be explicit empty wildcards;
  actual canonical and replica fields are always nonempty. No hostile boolean,
  string, or equality method is invoked.
- Malformed expected values fail before connection, repository hashing, route
  revalidation, verifier, stop, spawn, health, or handoff. Malformed actual
  JSON/proof values return the stable secret-free
  `HOLOINDEX_QUERY_SERVICE_BINDING_MISMATCH` and never become ready.
- Final synthetic evidence is **58/58** for the combined R17/R18 exact contract,
  **162 passed / 1 host skip** for lifecycle/adversarial coverage, and **256
  passed / 4 host-capability skips** for the exact eight-file bounded closure.
  The extra current-host skip is unavailable process-image symlink creation;
  the virtualenv redirector, query-replica symlink, and portable special-file
  skips are unchanged. WSP 15 is 16/P0. WSP 62 is green across eight changed
  production files: all functions are <=50 lines.
- Governed generation is **1,359 runtime files**, digest
  `3ae56612f845023c9a669e452a855aa5fa4a8762128e2f3ca5f24710808ceef4`,
  and **1,527 tests / 265 quarantined**; manifest,
  registry, digest, and extension-pin currentness are regenerated below.
- The three production route-construction blockers and all R17 invariants are
  unchanged. No live Holo/store/owner/model/MCP/maintenance/reindex, process
  control, network, or `E:` access ran; independent verification remains
  required. (WSP 00/15/22/50/62/97)

## 2026-08-17 - R17 exact replica-binding type correction

- Preserved the type-confusion RED: a four-character string and four-item list
  passed start admission, while malformed expected health bindings could raise
  `TypeError` and actual health fields were string-coerced. The focused matrix
  began **15 failed / 11 passed**; this was permissive contract drift.
- Added one dependency-leaf parser used by route, configured health,
  supervisor, startup, authenticated health, bootstrap, reuse/restart, and
  private handoff. It accepts only an exact built-in four-item tuple whose
  fields are exact built-in, trimmed, nonempty strings. It rejects container
  and string subclasses, scalar/list/mapping/generator/nested shapes, non-string
  fields, whitespace, empties, and wrong lengths without coercion or side
  effects. Duplicate exact strings remain valid because uniqueness is not an
  admission invariant.
- Malformed expected bindings now return the stable secret-free
  `HOLOINDEX_QUERY_REPLICA_REQUIRED` before verifier/stop/spawn/health/handoff.
  Malformed actual health/proof bindings are never ready and use
  `HOLOINDEX_QUERY_SERVICE_BINDING_MISMATCH`; they never raise `TypeError`.
- Final synthetic evidence is **30/30** for the expected type matrix,
  **125 passed / 1 host skip** for lifecycle/adversarial admission, and **220
  passed / 3 host skips** for the bounded owner/service/HTTP/descriptor/
  materializer closure. WSP 15 is 16/P0. WSP 62 is green across seven changed
  production modules (all <=600 lines/functions <=50 lines).
- Governed generation is **1,358 runtime files**, digest
  `430936e327c569aed2eab02ddb567a9bee043f91f7ede6be64ab03a993561cbb`,
  and **1,527 tests / 265 quarantined**; the added runtime file is the canonical
  parser and the existing test modules gained cases without changing registry
  IDs. Manifest/registry currentness and all six digest/pin contracts pass.
- The three production route-construction blockers and all R16 invariants are
  unchanged. No live Holo/store/owner/model/MCP/maintenance/reindex, process
  control, network, or `E:` access ran; independent verification remains
  required. (WSP 00/15/22/50/62/97)

## 2026-08-17 - R16 mandatory replica-route admission correction

- Preserved held-out RED: replica-less canonical health was admitted and a
  configured endpoint without `QueryReplicaOwnerRoute` reached health instead
  of failing before side effects. This was contract drift, not acceptable
  compatibility behavior.
- Applied WSP 97's narrow invariant fix: every Holo-dependent admission,
  start, reuse, restart, configured health, and binding proof requires one
  current route and exactly four non-empty replica fields. Missing route uses
  secret-free `HOLOINDEX_QUERY_REPLICA_REQUIRED`; partial/malformed/drifted
  routes fail closed. Existing loopback, auth, canonical freshness, dual lease,
  descriptor, private handoff, and cleanup contracts remain intact.
- WSP 15: C3 + I5 + D5 + Impact5 = 18 (P0). WSP 62 is green: all six touched
  production files are below 600 lines and all functions are at most 50 lines.
  Focused/adversarial validation is **84 passed / 1 host skip**; bounded closure
  is **182 passed / 3 host skips**; the held-out pair is **2/2**.
- Governed generation is **1,357 runtime files**, digest
  `ff8651ade766d34a17a52940b7e113d76e8443e2e610731a6b1a673b763f577b`,
  and **1,527 tests / 265 quarantined**; all six manifest/digest contracts pass.
  `INTERFACE.md` is compliant at exactly 1,000 lines but has zero WSP 62
  headroom and should be decomposed before further interface expansion.
- One-shot owner query, maintenance owner startup, and promotion owner
  verification remain blocked because they do not construct/pass the route.
  Holo retrieval was quarantined; exact Git/filesystem retrieval exposed stale
  optional-route wording. Retrieval was low-noise and Tier-0/Tier-1 ordered;
  `memory/README.md` is absent, and duplicated owner guidance carried staleness
  risk across README/INTERFACE/runbook. No live Holo/store/owner/model/MCP/maintenance,
  reindex, process control, network, or `E:` access ran. Independent
  verification remains required. (WSP 00/15/22/62/97)

## 2026-08-17 - Phase 2 verified query-replica owner routing

- Added the canonical active-descriptor verifier and retained
  `QueryReplicaOwnerRoute`. Canonical freshness/leases remain separate from the
  immutable generation used by the backend; explicit argv replaces ambient
  `HOLOINDEX_SSD_PATH`.
- Reproof occurs before spawn and health. Authenticated health and reuse require
  all four public replica fields; descriptor/generation/path drift replaces the
  owner and an active swap after spawn terminates before health. Public results
  omit absolute replica paths.
- WSP 62 is green (all touched production files below 500 lines and functions
  at most 50). Focused final-shape closure is **222 passed / 3 host skips** in
  10.57 seconds. Skips are the inapplicable Windows virtualenv redirector,
  unavailable symlink creation, and unavailable portable special-file fixture.
  Widened synthetic adjacency is **88 passed / 1 skip** in 3.51 seconds after
  correcting two stale single-lease transition fixtures. Governed closure is
  **1,357 runtime files**, digest
  `3a6577f4a1b2a7f60f004b21a6e1754f2bed376081dd403ca31df31ffcf3fb13`,
  and **1,527 tests / 265 quarantined**; its final six staged-tree contracts
  pass in 43.43 seconds.
  No live Holo/store/owner/model/MCP/maintenance/reindex or `E:` access ran.
  Operational route production, live acceptance, retention/rollback/deletion,
  and independent promotion remain open. (WSP 00/15/22/62/97)

## 2026-08-17 - R15 Windows failed-copy preservation correction

- Preserved independent R14 RED: the Phase-1 production closure still imported
  Windows handle-deletion helpers. Failed model copy called FileDisposition on
  created files/directories, contradicting the documented no-delete contract.
- Removed the disposition structure, constant, helper, both deletion APIs, and
  their exports/callers. Failed Windows copies now close every file/directory
  capability while preserving bounded partial output. Query materialization
  quarantines the containing staging root; direct copy callers retain their
  isolated partial destination for later governed disposition.
- Exact destructive-source search is empty across the Phase-1 production
  closure. Focused model/guard/query scope is **70 passed / 2 host skips**;
  bounded ten-file seam is **211 passed / 5 skips** with two known config
  warnings. Governed closure is **1,348 runtime files**, digest
  `c0d1ada803675ce926d62567266a7d77d68adc9f41d924e5197c10d03f31ce3f`,
  and **1,525 tests / 265 quarantined**. No live Holo/store, model, maintenance, reindex, publication, Git
  publication, or package action ran. Independent promotion remains required.
  (WSP 00/15/22/62/97)

## 2026-08-17 - R14 no-delete replica rollback correction

- Preserved independent verifier RED: R13 verified active identity, digest, and
  payload, then used an identity/size-only check before unlink. Same-inode,
  same-size mutation in that interval was deleted. Publication exception paths
  and staging cleanup used the same destructive policy.
- Phase 1 now performs no content deletion. Windows uses native no-replace
  rename; Linux uses `renameat2(RENAME_NOREPLACE)`; unsupported platforms fail
  closed. Failed publication temps, staging directories, and the active name
  move into a fixed owned orphan root. Collision or rename failure preserves
  the source name. Public errors expose relative orphan/unsafe paths only.
- Focused query/guard scope is **62 passed / 2 host skips**; the bounded ten-file
  seam is **209 passed / 5 skips** with two known disabled-plugin config
  warnings. Governed closure is **1,348 runtime files**, digest
  `ab4e43666520dba537c76a0431354c79ac28fb48b9c8d178ddb7120e3c775400`,
  and **1,525 tests / 265 quarantined**. No live Holo/store, query, maintenance, reindex, model, publication,
  commit, push, merge, PR, or package effect ran. Governed orphan retention and
  deletion, live owner routing, and independent promotion remain open.
  (WSP 00/15/22/62/97)

## 2026-08-17 - R13 retained dual-lease publication correction

- Independent Phase-1 verification reproduced a P0 race: point lease probes
  and the freshness-receipt context ended before active-descriptor publication,
  so an injected lease transition could still return success. This RED remains
  the reason the prior frozen tree is not promotion evidence.
- Added a noncreating existing-sentinel lease to the canonical maintenance-lock
  module. Materialization now retains authority-update then maintenance
  exclusion plus receipt proof through snapshot, copy, generation publication,
  active publication, final validation, and reverse release. Exact sentinel
  identity/bytes are revalidated without modifying canonical data.
- Sealed production dependencies, added exact publication capability cleanup,
  direct-root model markers, exact integers, and Unicode NFC/casefold/path
  alias rejection. WSP 62 split private JSON and generation publication into
  cohesive files; production files remain below 500 lines.
- WSP 15 remains `4/5/5/5 = 19` (P0). Holo was quarantined, so bounded Git and
  filesystem evidence was used. No live store/materialization, Holo/MCP query,
  maintenance, reindex, model, commit, push, merge, PR, or package effect ran.
  Owner routing, retention/rollback/orphan policy, live host validation, and
  the intentionally skipped broad suite remain open. (WSP 00/15/22/50/62/97)

## 2026-08-17 - Immutable Holo query replica materializer Phase 1

- Added `holoindex_query_replica.v1` materialization for one exact immutable
  generation. It reuses the accepted isolated-store, receipt-descriptor,
  Windows directory/file lease, POSIX descriptor, bounded copy, and atomic
  private-JSON primitives rather than creating a parallel copier.
- Extended descriptor copy proof to hash each source before/after copying and
  the destination, with exact sorted path/size/digest manifest admission.
  Added deterministic failures for source/receipt/lease races, overlap,
  links/reparse/hardlinks/special files, resource exhaustion, preexisting
  targets, copy/hash/publication failure, and cleanup containment.
- WSP 15 allocation is `4/5/5/5 = 19` (P0). Holo retrieval was explicitly
  degraded/quarantined, so filesystem/Git evidence was used; no live Holo,
  owner, MCP, maintenance, reindex, model, canonical store, commit, push, or
  promotion effect occurred. Owner routing, generation restart, retention,
  rollback, and orphan cleanup remain explicit follow-ons. Independent review
  is required. (WSP 00/3/5/6/11/15/22/34/49/50/57/62/71/83/84/97)
- Governed derived closure is current at **1,347 runtime files** with digest
  `8a24beccd17f1438e6948ea0bf10115748f055479c40a05841eb7cf90b668929`;
  the test registry is **1,525 total / 265 quarantined**. Exact manifest and
  registry validation passed **34 tests** with two expected disabled-plugin
  configuration warnings.

## 2026-08-17 - R12 canonical runbook launch-continuity alignment

- Independent R11 verification found one documentation-only blocker: the
  canonical owner runbook stopped at R9 point revalidation and omitted both the
  insufficient R10 exact-case boundary and R11 retained capability. The runbook
  now states the exact Windows handle and Linux procfd/pass-fd contracts,
  unsupported non-`/proc` POSIX fail-closure, and close-on-success/error truth.
- WSP 15 scores this promotion-blocking canonical drift `1/5/5/4 = 15` (P1).
  WSP 97 evidence remains repository-bound; Holo stayed quarantined. No source,
  runtime, test, broad-suite, live acceptance, owner, maintenance, reindex, MCP,
  model, store, commit, push, or promotion effect occurred. (WSP 15/22/97)

## 2026-08-17 - R11 retained launch-capability correction

- Independent R10 verification disproved the documented launch-continuity
  claim: the proof helper opened, validated, and closed its descriptor before
  the caller invoked `subprocess.run`. Path plus identity was therefore only a
  point proof and left a replacement interval. This was documentation and
  implementation drift, not promotion evidence.
- WSP 97 dialectic compared (A) a context-managed live process-image capability,
  (B) a native atomic-launch seam, and (C) copying the interpreter into a
  harness-owned destination. A is the smallest strong move: Windows retains the
  verified non-sharing handle across the runner; Linux executes the retained
  descriptor through `/proc/self/fd/<fd>` with `pass_fds`. B adds unnecessary
  native platform code. C duplicates a mutable runtime artifact and risks
  Python layout drift. The proof receipt remains path+identity only and is not
  serialized; a fresh capability is acquired only at the runtime-bound runner.
- Added injected-runner adversaries proving the capability is live during the
  call, closes on success and error, prevents runner invocation when reopening
  fails, and either denies Windows replacement or keeps Linux execution bound
  to the original opened object. An actual proven-interpreter subprocess smoke
  also passed. The runtime-free legacy probe is unchanged.
- WSP 15 remains `4/5/5/5 = 19` (P0). Exact nine-file acceptance is **146
  collected = 143 passed / 3 explicit symlink-capability skips**. The full six
  manifest-generator tests passed **6/6** with two disabled-plugin config
  warnings. The manifest has **1,346 runtime files**, digest
  `61a5b14f8f13dbb93ce91d7fab473bec72bccc7060fdf9250db3305037a6ee77`.
- Holo retrieval remained deliberately degraded/quarantined, so repository and
  governing-WSP evidence was used. This exposed material staleness in R9/R10
  launch-continuity prose, now corrected. The unresolved 184-second broad
  bridge timeout was not rerun and remains scale evidence, not acceptance
  evidence. No Holo query, owner, maintenance, reindex, MCP, model, store,
  commit, push, or promotion effect occurred. Independent R11 review is required.

## 2026-08-17 - R10 Windows exact-case executable correction

- R10 repository fallback retrieval was explicitly degraded because HoloIndex
  query access remained quarantined. The strict RedDog bootstrap order,
  governing WSPs, exact module Tier-0/Tier-1 docs, Git diff, and implementation
  were read instead. Noise and duplication were low because searches were
  constrained to the acceptance/process-image surfaces; ordering was bootstrap
  then protocols then module docs/code/tests. No mandatory Tier-0 artifact was
  missing. Staleness was material: R9 documentation claimed alias denial while
  a live Windows RED proved a case-only executable alias was admitted.
- WSP 97 dialectic compared three moves. Same-file/file-ID admission was
  rejected because the alias and canonical spelling intentionally share one
  identity. A separately allowlisted executable descriptor was stronger but
  duplicated the existing OS-current-image authority and narrowed the reusable
  proof seam. R10 used the validation descriptor's case-preserving final path to
  require an exact match for every non-anchor component; it did not retain that
  descriptor across the later runner call, which R11 corrects.
  Drive/UNC anchor case remains equivalent; directory and filename aliases fail
  closed without weakening link/reparse/hardlink/replacement checks.
- WSP 15 scored the blocker `4/5/5/5 = 19` (P0): the native path proof is high
  complexity and attacker-selected child execution is essential,
  non-deferrable, and systemically material. No new module or parallel path was
  created; the existing Windows acceptance primitive and process-image proof
  evolved in place per WSP 50/84.
- Dynamic RED was one failing exact Windows case-alias test. GREEN process-image
  coverage is **11 collected = 10 passed / 1 file-symlink capability skip**.
  The exact seven-file correction closure is **125 collected = 123 passed / 2
  capability skips**. The nine-file acceptance closure is **141 collected =
  138 passed / 3 capability skips**; skip reasons were unavailable file,
  receipt-file, and directory symlink creation. Collection totals and executed
  pass totals are deliberately separate.
- AST parsing passed for the three corrected Python paths. The canonical test
  registry check is current at **1,524 / 265 quarantined**. Backend-manifest
  write/check is current at **1,346 runtime files**, digest
  `e925b311f81e561bb975c073ced84b09528fabaddf9c613490e2d4465e0961d9`.
  `INTERFACE.md` is 999 lines after routing duplicate bootstrap/acceptance
  guidance back to its existing contract and runbook owners.
  The manifest generator tier then exposed both stale pinned digest consumers
  (**5 passed / 1 failed**, followed by one still-failing focused rerun); after
  updating the test and extension constant, the exact failed test passed.
  A broader full bridge-module run exceeded its 184-second shell budget without
  a captured outcome and is not acceptance evidence. No live Holo query,
  owner, maintenance, reindex, MCP, model, canonical-store, commit, push, or
  promotion effect occurred. Independent R10 verification subsequently found
  the launch-continuity gap corrected by R11.

## 2026-08-17 - R9 process-image and interactive-environment closure

- Independent R8 verification found two real REDs: mutable
  `sys._base_executable` could select `cmd.exe`, and inherited
  `PYTHONINSPECT` survived the shared child scrubber. R9 derives the interpreter
  from the OS current-process image, descriptor-proves its canonical path and
  stable identity during runtime admission, and reopens/re-proves it at a
  point immediately before spawn. R11 later closes the remaining replacement
  interval by retaining a fresh capability through the runner. The proof
  remains in memory and is absent from receipts.
- Windows reuses the acceptance handle/final-path pattern without requesting
  mutation rights on the interpreter parent. POSIX uses `/proc/self/exe` and
  `/proc/self/fd`. Raw aliases, link/junction/reparse components, nonregular or
  multiply linked files, final-path drift, and identity replacement fail before
  child launch. Mutable Python executable fields cannot select the command.
- Added `PYTHONINSPECT` to the existing shared sanitizer; no second sanitizer or
  transient retry was introduced. R9 runs no live acceptance, owner, refresh,
  reindex, model, store, canonical, promotion, or capacity effect.
- WSP 15 scores this executable-authority closure `4/5/5/5 = 19` (P0):
  cross-platform identity proof is high complexity, while attacker-selected
  child execution is essential, non-deferrable, and systemically material.
- Final bounded validation passed the strengthened hostile suite three times
  (**87 passed, 2 skipped** each), the exact adjacent tier (**271 passed,
  2 skipped**), and the adversary/runtime/sanitizer tier (**136 passed,
  3 skipped**). Registry write/write/check is current at **1,524 tests / 265
  quarantined**. Manifest write/write/check is current at **1,346 runtime
  files**, canonical digest
  `4de0e76a29dfc8d5338ee0c88251f3deb7af2820ca07afd4832655920045a663`.
  The exact generator/registry metadata tier passed **41 in 53.68s** under
  `C:\Python312\python.exe`; fast Node contract/preflight/async suites passed.
  The exhaustive extension shard runner was not run and is not claimed.

## 2026-08-17 - R8 trusted snapshot-runtime closure

- Preserved the R7 FAIL evidence unchanged: the 917.4-second run at
  `220fdd9febbac00ddde9acbf7d8673ef0888b367` made two direct queries and one
  activation query, kept canonical state unchanged, then failed semantic proof.
  Its 1,155-byte receipt has SHA-256
  `305a53b7c63b64762bb3706fb03bec76c35c3358fbc4a607c89567c7a6c1bd78`.
- Root cause was runtime drift in the fresh snapshot child: user-site ChromaDB
  1.3.0 was inherited instead of the validated runtime's ChromaDB 1.5.5. R8
  threads the already-proven site-packages path in memory, launches the base
  interpreter with `-S -B`, supplies an exact scrubbed `PYTHONPATH`, proves
  package origin/version before `PersistentClient`, and preserves allowlisted
  typed failures without adding retry.
- R8 performs no live acceptance, owner, refresh, reindex, model, store,
  canonical, promotion, or capacity effect.
- Validation froze 1,523 registry tests (265 quarantined) and a deterministic
  1,345-file backend manifest at
  `8ab41b5ebd22cdfa9fb0ec8ca736ce38f17dd233fb3ff7d9ae0fd2ef7a551941`;
  fast Node compatibility/preflight passed. The exhaustive extension shard
  runner was deferred to independent verification and is not claimed.
- WSP 15 scored the runtime-authority mismatch at
  complexity/importance/deferability/impact `5/5/5/5 = 20`, priority P0; the
  bounded closure changes runtime selection and error truth without weakening
  the semantic, freshness, generation, cleanup, or single-attempt contracts.

## 2026-08-17 - R6 receipt-continuity and session-evidence hardening

- Replaced the post-activation path reopen with one bounded, confined,
  descriptor-held freshness-receipt proof. It rejects link/reparse and hardlink
  targets, strictly parses UTF-8/JSON/schema, binds exact SSD/repository/SHA/
  generation/file digest, and re-proves identity plus digest immediately before
  and after the isolated collection probe.
- The private handoff now yields an immediate one-way session digest retained
  separately from the cleanup tuple. PASS requires the digest after cleanup;
  FAIL before owner creation remains empty, while cleanup/ownership failure
  cannot fabricate PASS or disclose URL/token/path material.
- Corrected the R5 adjacent result wording below: **273 collected = 271 passed,
  2 skipped**, not 273 passes plus two skips. R6 ran no live acceptance, owner,
  refresh, reindex, model, store, canonical, promotion, or capacity effect.
  Registry write/write/check is 1,522/265 at SHA-256
  `35d0b1b37af6b27c4929ea732a96b2846d670628cfa4015268fe8ab1bb6780b3`;
  the 1,345-file manifest is pinned at canonical digest
  `e50257c3cfcbfd45ff00d72afa20e82b9cb8aed72b54481e5429de87df4b7c8a`.
  (WSP 15/22/50/62/87/97)

## 2026-08-17 - R5 supported-wrapper activation hardening

- Added fail-before-owner canonical freshness admission to the supported
  one-shot wrapper. Repository-root receipt mismatch preserves
  `freshness_repo_root_mismatch`, reports zero owner attempts/no retry, and
  never reaches owner bootstrap or the semantic backend.
- Candidate acceptance now performs two direct private queries, atomically
  cleans and rechecks the handoff, performs one candidate-self-selected K=1
  supported-wrapper activation, and then re-proves the same SHA/root/
  generation/receipt through canonical rehydration and the existing isolated
  collection-snapshot probe. Receipts add only the activation count/digest and
  semantic-store verdict.
- Bounded forensics proved ChromaDB 1.5.5 changes only its `acquire_write`
  lifecycle table on client open; semantic tables, collection counts,
  embedding bindings, generation, and canonical receipt remain unchanged.
  This lifecycle-row growth is recorded as unresolved scale debt. The
  historical `b482fdaed4932a15b2b195c256761cfd1053f053` PASS is pre-R5 only.
- WSP 62 mechanical extraction reduced modified `query_once` to 35 lines; all
  wrapper functions are at most 35 lines and candidate functions at most 50.
  Focused wrapper/acceptance tests pass 58/58; hostile tests pass 13/13 three
  times; the base-interpreter adjacent matrix collected 273: 271 passed with
  two platform/interpreter skips. Registry remains 1,521/265 at SHA-256 `3115b7602af5e5b1e89403be218113b3f83f933ed3516539cc94701115402a55`.
  The 1,344-file backend manifest is deterministic at canonical digest
  `8929b8c0a9818dc4159e3aee7f8a394043950289331dfa075c371a25b6bda423`;
  all six generator tests and Node compatibility/preflight pass. No real
  acceptance, owner, reindex, model, canonical-store, promotion, or capacity
  effect ran.
  (WSP 15/22/34/50/62/87/97)

## 2026-08-17 - R3 live-failure acceptance hardening

- Preserved immutable evidence from the sole authorized live attempt at
  `fb72cbd99bc9499545823fa1849fc4597b8d71ec`: receipt SHA-256
  `f9b5e18ce62e63af3bbbf0e0f3d36def5614216fafadca8872703f519be43a78`,
  verdict FAIL, `NEW_PRIVATE_OWNER_HANDOFF_MISSING`, zero direct queries, and
  unchanged canonical receipt. The failed store remains evidence; it was not
  mutated or reused, and no live PASS/promotion/capacity claim was made.
- R3 RED proved the missing-handoff check masked an allowlisted primary
  `HOLOINDEX_MAINTENANCE_REFRESH_FAILED`. Startup now captures and validates a
  handoff only when present, preserves stable operational failure first, requires
  a handoff only after exact `REFRESHED` proof, and always finalizes cleanup for
  an actually captured owner.
- Added required `owner_runtime_root` / CLI `--runtime-root`. Preflight requires
  a third distinct clean non-reparse checkout sharing the source worktrees' Git
  common directory and exactly one existing checkout-local site-packages path.
  Runtime HEAD is dependency-only and never source authority. Acceptance passes
  candidate as `repo_root`, runtime as `owner_runtime_root`, and publishes only a
  SHA-256 runtime-root digest. New-store and new-receipt rules remain mandatory.
- RED/GREEN: masked error **1 failed -> 18 passed**; runtime seam **9 failed / 39
  passed -> 48 passed**; expanded code matrix **57/57**; CLI **5 failed / 1
  passed -> 6/6**. WSP 62 snapshot: candidate 578/max function 50, guards
  562/max 46, handshake 599/max 48, types 71. (WSP 15/22/50/62/87/97)
- Final affected matrix collected **238: 236 passed / 2 skipped**; Tier-0/query
  ordering passed **279**; adjacent owner/query collected **245: 243 passed / 2
  skipped**. Exact path sets and interpreter-dependent skip reasons are recorded
  in `tests/TestModLog.md`; the hostile 17-test subset passed three times.
  Registry stayed at
  **1,521/265**, SHA-256
  `3115b7602af5e5b1e89403be218113b3f83f933ed3516539cc94701115402a55`.
  Manifest stayed at **1,344 files**, canonical digest
  `67ff3d50decd13c7de233da9590f62d03c97067c48c42229bd419f5ce7b2e4a1`;
  generator/Node, static/diff/secrets, and the 980-line interface cap passed.

## 2026-08-17 - Isolated HoloIndex candidate acceptance adapter

- Added a default-inert trusted-host acceptance adapter and thin CLI for one
  clean exact-SHA candidate plus distinct detached authority worktree. Real mode
  creates only a new store, copies an already-local model under sorted explicit
  bounds, requires equal artifact digests, runs the existing maintenance
  handshake with `requested=True` and `auto_maintenance=True`, and accepts only
  exact `REFRESHED` proof.
- Bound exactly two direct owner queries (K=1 and the frozen K=12 incident
  query) to the same SHA/generation/receipt, followed by canonical freshness
  rehydration against the isolated store. No retry wrapper can mask a query.
- Hardened owner cleanup with optional atomic `expected_handoff` comparison
  under the existing lock; legacy callers retain unconditional cleanup. Added
  disjoint/reparse/TOCTOU guards, canonical receipt before/after hashing,
  environment restoration, and immutable bounded secret-free JSON publication.
- R1 RED provenance: 15 missing-guard, six missing-orchestrator, three
  missing-CLI, one missing atomic-cleanup, and two finalization contracts failed
  before production. R2 Layer C then captured four Windows/model-copy failures:
  live per-file growth, live aggregate growth, source-parent/root replacement,
  and destination-parent/root replacement. The integrated run exposed path-open
  digest verification conflicting with the proven Windows handle; digesting the
  already-held descriptors closed it without weakening sharing or identity.
- Ported the proven-handle/no-replace pattern from the existing Windows
  authority-runtime-store helper. All traversed parents and source/destination
  files remain live-handle pinned and re-proved; cleanup uses owned handles.
  WSP 62 decomposition reduced the 669-line copy file and 60/58/57-line
  functions into cohesive modules with production functions at or below 50.
- R2 Layer D RED was three failures before making non-real/malformed CLI paths
  import-inert, preserving `OWNER_PORT_NOT_AVAILABLE` across a post-check bind
  race, and rejecting an operational response without a new private handoff.
  Process and host-local session locks serialize a canonical-store/port pair;
  pre-existing listeners/handoffs are never killed or reused.
- GREEN affected acceptance/owner/CLI closure passed 82/82 in 2.21 s; the four
  import/race contracts passed 4/4 three consecutive times. No real refresh,
  owner start, model copy/download/install, canonical store/receipt mutation,
  promotion, or live acceptance occurred.
- Final cross-package collection exposed the Moltbot module's nested `scripts`
  package shadowing the repository-root namespace before the one-shot query test
  imported. The exact ordered pair failed collection before the test seam was
  bound directly to the proven root scripts directory, then passed 48/48. The
  final combined 13-file authority matrix passed 212 with two optional skips in
  19.44 s. The 17-test hostile Windows/port/handoff/session/import subset passed
  three consecutive runs in 1.90/1.81/1.81 s.
- Deterministic registry write/write/check recorded 1,521 tests/265 quarantined
  at file SHA-256 `3115b7602af5e5b1e89403be218113b3f83f933ed3516539cc94701115402a55`.
  Manifest write/write/check closed all seven acceptance runtime paths at 1,344
  files and canonical digest
  `a8e3a647abb0c5446670a31fb3ea8e160c9d4eda60c0a110a46918c03f9834b5`.
  (WSP 15/22/34/50/62/87/97)

## 2026-08-17 - WSP 62 interface remediation

- Closed the R3 verifier's sole revision: `INTERFACE.md` had reached 1,010
  lines. Compressed duplicated owner operations into concise public contracts
  linked to the existing README/runbook, preserving endpoint, request,
  response, Tier-0, error, authentication, binding, and no-index semantics.
  Final interface size is 971 lines with 29 lines of headroom.
- Corrected the roadmap's stale pre-threshold wording. Parser 47 passed in
  1.56 s; registry/manifest checks remained current; manifest generator 5
  passed in 29.29 s; two exact WSP 62 guards and Node compatibility passed.
  No code, test, generated artifact, runtime, or live owner changed.
  (WSP 15/22/50/62/87/97)

## 2026-08-16 - K-invariant Tier-0 owner classification

- Preserved three allowlisted secret-free producer failures through the owner:
  catalog unavailable, Tier-0 incomplete, and exact lookup failed. Unknown or
  forged metadata remains generic with empty raw/hit evidence.
- Removed independent top-K module inference from flattening. Only a singular,
  complete pair whose canonical `tier0_module_target`, query relation, paths,
  and `exact_metadata` provenance agree is reserved. Missing, unrelated,
  ambiguous, multi-module, partial, mixed, duplicate, and forged claims keep
  score order.
- Kept incomplete/catalog failure deterministic with no retry and exact lookup
  failure transient with one process-owned retry. HTTP mapping is 409 for
  incomplete and 503 for catalog/lookup availability failures.
- R3 Unicode RED was 8 failed/39 passed in 1.47 s; isolated GREEN was 47
  passed in 1.47 s. The exact six-file focused command including the machine
  spec passed 278 in 4.00 s; the 13-file adjacent command passed 356/1 skip in
  11.21 s. No service restart,
  reindex, network, or live-generation claim. WSP 62 disposition: the
  infrastructure threshold is a 600-line advisory; default Python hard limit
  is 1,500. Supervisor is base/candidate 688/688, class 200, `start` 50.
  Semantic proof/response are 499/248 lines with maximum functions 48/42.
  No exemption or ceiling changed.
- Regenerated the 1,337-file RedDog runtime manifest twice with canonical
  digest `8e2680eb6075c56f1528a0cbdf2f08b44076cf8c814cec0f45c5a997df723ac9`
  and bound `module_intent_snapshot.py` into its tested closure.
  The deterministic registry remains 1,517 tests/265 quarantined at SHA-256
  `0510244d701c7df08562852f02c76cdda1fccae6eb34fb387cd096aba375c675`.
  (WSP 15/22/62/97)

## 2026-08-16 - Maintenance failure diagnostic hardening

- Replaced discarded refresh stdout with a bounded 16 KiB in-memory capture;
  stderr remains discarded and no diagnostic file is written.
- Propagated only an allowlisted stable maintenance error from the child's
  final schema-validated JSON line. Detail, paths, logs, malformed/forged
  payloads, and oversized output never cross the result boundary.
- Bounded descendant-retained stdout timeout amplification on cooperative hosts:
  Windows attempts exact-PID `taskkill /T /F` before bounded direct-child fallback,
  while POSIX signals the new process group; the reader alone closes its pipe.
- Documented and tested the containment limit: failed Windows `taskkill` or a
  POSIX descendant that starts a new session may retain stdout and the daemon
  reader until that escaped descendant exits. This is not a hostile-process or
  OS-privilege guarantee, and callers must not assume the whole tree is gone.
- Documented the exact `REDDOG_HOLOINDEX_AUTHORITY_REPO_ROOT` dedicated,
  immutable authority-checkout rule and exclusive repository-writer window.
- Regenerated the 1,516-test registry and 1,336-file RedDog backend manifest;
  the compatibility digest is
  `c477253ea6fdf2748ffd9f79d72d8fd22bfa95749416b0493f8cb2ec8e91821d`.
  No freshness, lease, semantic, extension API, or package-version contract
  changed.
  (WSP 15/22/50/62/87/97)

## 2026-08-16 - Zero-limit reconciliation

- Closed the internal flattening edge where `limit=0` admitted one candidate.
- Added a direct regression while preserving positive-K Tier-0 reservation,
  global ordering, schema, freshness, and authentication behavior. (WSP 22/97)

## 2026-08-16 - Bounded Tier-0 owner-result reservation

- Added query-aware reservation for existing generation-bound module-root
  README/INTERFACE evidence after global score ordering and path projection.
- Required explicit query intent plus one uniquely evidenced module; ambiguous
  or implicit queries preserve existing score order.
- Kept reservation bounded by the caller limit, excluded nested test docs, and
  preserved response schema, authentication, receipt, admission, and service
  lifecycle contracts. (WSP 22/50/60/84/97)

## 2026-08-15 - Repository-relative Holo owner evidence

- Extended the existing owner-response normalizer so physical hit paths under
  the proven authority root become repository-relative before response and
  receipt use; absolute outside-root evidence now fails closed.
- Extracted host-independent lexical projection into the bounded
  `holo_query_path_projection` helper. It covers backend aliases plus
  `path`/`file`/`location`, rejects POSIX, rooted, drive-relative, traversal,
  foreign-root, control-character, ADS, and device-path ambiguity, and
  deep-copies backend evidence before use.
- Preserved canonical numeric and code-symbol location descriptors only when
  they bind to the same projected path; mismatched or ADS-like descriptors
  fail closed.
- Preserved the existing NAVIGATION `path[:descriptor] - annotation` producer
  grammar while discarding annotation prose from canonical path identity.
- Enforced the producer-owned executable search-result contract with explicit
  top-level,
  hit-field, scalar-type, collection, backend, and embedding-fingerprint
  allowlists. Unknown or nested fields cannot bypass path projection.
- Loaded that complete contract from the authoritative machine JSON, accepted
  the producer's finite float priorities, and content-bound the schema in the
  exact RedDog runtime manifest.
- Included work-ledger hits in global flattening and rebuilt empty semantic
  canaries as evidence-free failures rather than mutating success payloads.
- Consolidated owner responses onto the existing response builder so every
  failed query returns empty raw and flattened evidence. Stale, lexical,
  changed-generation, and malformed results cannot leak unprojected paths.
- Rejected terminal whitespace, Unicode control/format/alternate-whitespace
  characters, and cross-flavor rooted paths before lexical projection instead
  of normalizing ambiguous evidence into a valid path.
- Retained read-only query behavior with no index or repository mutation.

## 2026-08-06 - Linked-worktree owner dependency root

- Corrected the one-shot owner query to resolve the primary same-repository
  worktree for vetted Python dependencies instead of assuming every linked
  worktree carries its own `.venv`.
- Preserved the clean exact-HEAD authority checkout as the only repository
  evidence source and retained read-only/no-reindex query behavior.
- Real acceptance moved from `SEMANTIC_BACKEND_UNAVAILABLE` to a generation-
  bound `CURRENT` result against the post-merge authority receipt.

## 2026-08-01 - Authority-worktree owner runtime binding

- Bound the one-shot semantic owner to the selected clean authority checkout
  for repository bytes while retaining the calling workspace as the validated
  checkout-local Python dependency root.
- Added regressions for both dirty-workspace authority selection and clean
  workspace operation. This closes the authority checkout's
  `SEMANTIC_BACKEND_UNAVAILABLE` failure without weakening generation binding.

## 2026-08-01 - Global owner-hit ranking for retrieval evaluation

- Flattened typed semantic hit buckets into one deterministic descending-score
  order before applying the result limit. Missing/non-finite scores retain
  stable bucket and source-position ordering.
- Deduplication now occurs after global ordering, so the strongest occurrence
  of a path is retained for Recall@K, MRR, and nDCG@K evaluation.
- Reused the extracted response normalizer from the legacy service wrapper and
  added cross-bucket score/dedup regression coverage.

## 2026-07-30 - Canonical Holo runtime dependency binding

- OBSERVED: the auto-owned query service stayed alive but returned authenticated
  `SEMANTIC_BACKEND_UNAVAILABLE`; its sanitized base-interpreter child could not
  import dependencies installed only in the canonical workspace virtualenv.
  The supervisor discarded HTTP 503 and retried until its 300-second deadline.
- Nonsealed trusted-host maintenance and owner startup now share one validated
  checkout-local `.venv/Lib/site-packages` binding. Validation covers
  containment, `pyvenv.cfg`, base interpreter, Python major/minor, and disabled
  system-site packages. User-site and inherited Python import overrides remain
  disabled.
- Sealed runtime startup remains bound to its separately bridge-validated
  dependency path and does not trust the workspace virtualenv. The manifest
  authenticates runtime source/bootstrap bytes, not every dependency file.
- Authenticated terminal health failures, including semantic backend
  unavailability, now fail immediately. Owner reuse also binds the runtime root
  so a changed dependency authority replaces the retained owner.
- Real-process validation produced exact-generation `READY` in about 14
  seconds; the same child without the dependency binding returned
  `SEMANTIC_BACKEND_UNAVAILABLE` in about one second instead of timing out.

## 2026-07-29 - Cold semantic owner startup probe alignment

- OBSERVED: one automatic startup exhausted its 300-second lifecycle deadline;
  a subsequent in-process exact-generation owner returned semantic `CURRENT`
  in about 35 seconds. The owner contract allowed 270 seconds for that cold
  canary while the supervisor abandoned each exchange after 30 seconds. This
  mismatch is corrected without claiming it was the only factor in the earlier
  startup failure.
- Startup health exchanges now inherit the owner's existing 270-second cold
  warmup allowance while remaining bounded by the unchanged total startup
  deadline. Ordinary post-start health probes remain capped at 30 seconds.
- The readiness loop is isolated from process ownership. A real authenticated
  HTTP regression proves a scaled cold response succeeds only under the
  startup budget, while the ordinary probe times out; one process is spawned
  and cleanup is bounded. The touched supervisor class and `start()` now meet
  WSP 62 limits, and inherited module debt is reduced from 688 to 675 lines.
- Authentication, exact repository/generation binding, no-reindex authority,
  owner poisoning, and cleanup behavior are unchanged.

## 2026-07-29 - Sealed RedDog Holo process boundary

- RedDog-owned Holo maintenance and query-owner processes now execute from the
  backend-manifest source copy through the verified Python bootstrap instead of
  importing executable code from the audited live checkout; repository reads
  remain bound to the separately validated exact-HEAD target checkout.
- Child environments remove provider credentials, RedDog authority values, and
  Python import overrides. Legacy non-RedDog callers retain their prior command
  path; an invalid runtime or bootstrap digest fails before process creation.

## 2026-07-29 - Windows virtualenv owner launch correction

- OBSERVED: RedDog's repository virtualenv launched the HoloIndex owner through
  a transient Windows redirector, so the real service process did not have the
  supervisor as its direct parent and the fail-closed watchdog exited before
  semantic health could complete.
- The supervisor now launches the base interpreter as its direct child only
  for the current Windows virtualenv and explicitly carries that virtualenv's
  approved site-packages path.
- Exact parent-process monitoring, authenticated loopback health, generation
  binding, and no-reindex authority are unchanged.

## 2026-07-27 - Promotion-time HoloIndex owner binding

- Added a read-only exact-binding verifier for RedDog promotion gates.
- The verifier accepts only an already-running owned or configured query owner
  that proves the expected repository root, HEAD, generation, and on-disk
  freshness-receipt digest.
- No owner startup, HoloIndex mutation, re-index, or query authority was added.

## 2026-07-26 - HoloIndex authority update transaction

- Added a distinct cross-process authority-update lease around exact-SHA,
  non-rewind detached worktree updates.
- Re-derives the queued authority-root digest and shared Git identity inside
  that lease before any fetch, switch, owner, or index effect.
- Reused the existing trusted maintenance handshake and `MaintenanceSession`
  for SSD mutation and atomic freshness publication.
- Added fail-closed supersession cleanup so a newly stale owner is stopped and
  no completion is published for an obsolete SHA.
- Added a durable authority blocker marker when both newer-HEAD advancement
  and canonical receipt invalidation fail.

## 2026-07-26 - HoloIndex exact-binding startup proof consolidation

- OBSERVED: exact-HEAD maintenance succeeded, but automatic owner bootstrap
  intermittently failed because it ran a second semantic health canary after
  the supervisor had already proved readiness; the duplicate five-second
  probe passed only 7/10 repeated live starts.
- The supervisor startup loop now proves the requested repository HEAD,
  repository-root digest, generation, and freshness-receipt digest in one
  authoritative authenticated health exchange and retains the actual returned
  binding with the live process.
- The process-private handoff validates process liveness, endpoint/token
  shape, and the retained exact binding without issuing a duplicate semantic
  query. Ten repeated live starts passed after the correction. Query-time
  pre/post freshness proof, authentication, loopback restriction, and
  no-reindex authority remain unchanged.
- An authenticated ready owner proving a different binding is now a terminal
  startup rejection instead of consuming the full retry window.

## 2026-07-25 - HoloIndex parent-process lifecycle correction

- OBSERVED: the blocking stdin watchdog introduced in v0.4.19 allowed the HTTP socket to listen but prevented semantic health from completing beyond 120 seconds on Windows; the same owner without that reader returned CURRENT in about 12 seconds.
- Replaced the stdin reader with an exact parent-process watcher: Windows waits on a process handle, POSIX observes the original parent relationship, and failed binding exits closed.
- Restored child stdin to `DEVNULL`; tokens remain environment-only and no query/index authority changed.

## 2026-07-25 - HoloIndex auto-owner semantic probe budget

- Raised only the auto-owner health-probe socket window from one to 30 seconds after an observed 11.22-second semantic canary repeatedly exhausted the legacy probe.
- Kept the 300-second total startup budget and all semantic, freshness, generation, authentication, cleanup, and no-reindex requirements unchanged.

## 2026-07-25 - HoloIndex owner lifecycle hardening

- Added a bounded pre-spawn port-availability gate before expensive semantic owner initialization.
- Added a private stdin parent-liveness watchdog so abruptly terminated supervisors do not leave orphaned loopback owners.
- Kept tokens process-private and made no change to query, index, repository, or network authority.

## 2026-07-25 - HoloIndex owner repository-root binding

- Added the canonical repository-root digest to freshness snapshots and owner responses.
- Owner queries now accept an expected root digest and reject a configured service rooted at a different worktree before semantic retrieval.
- No owner indexing or repository mutation authority was added.

## 2026-07-24 - HoloIndex neutral freshness authority compatibility

**WSP Protocol**: WSP 00, 15, 22, 50, 62, 97
**Phase**: Dependency inversion
**Agent**: 0102 worker

- Replaced the bridge-owned freshness implementation with an exact
  compatibility re-export from `holo_index.query_freshness_gate`.
- Preserved owner imports and public behavior while removing the lower-level
  HoloIndex admission dependency on this infrastructure module.
- No transport, lifecycle, store, receipt, model/provider, or timeout behavior
  changed.

## 2026-07-19 - RedDog HoloIndex owner binding probe

- OBSERVED: a canonical seven-collection HoloIndex receipt and owner health
  payload were both CURRENT at the exact repository HEAD, but the post-start
  binding probe failed because the semantic health canary took 1.016 seconds
  against a fixed 1.0-second socket timeout.
- Increased only the authenticated loopback health/binding response window to
  a bounded five seconds. Query deadlines, startup budget, receipt binding,
  token secrecy, loopback restriction, and fail-closed health checks remain
  unchanged.
- Added a regression proving a semantic health response just above one second
  is accepted without making unbounded or unauthenticated probes.

## 2026-07-18 - HoloIndex private query owner and host supervisor POC

**WSP Protocol**: WSP 00, 05, 06, 15, 22, 49, 50, 62, 87, 96, 97
**Phase**: POC implementation; focused validation/PR evidence pending
**Agent**: 0102 architect for 012 with delegated audit/test workers

**Changes**:

- Added a query/health-only HoloIndex owner with bearer authentication,
  literal-127.0.0.1 binding, bounded payloads/results/timeouts, serialized semantic
  backend access, exact clean-HEAD proof, and complete baseline freshness
  validation.
- Added stdlib HTTP transport with optional FastAPI adapter; neither surface
  exposes indexing.
- Added fail-closed maintenance probing and permanent owner poisoning after a
  backend timeout.
- Added HoloQueryServiceSupervisor: hidden argv-only owner process, ephemeral
  48-byte token, authenticated semantic readiness, bounded termination/kill,
  child environment handoff, and secret-free errors.
- Added the host bootstrap boundary, process-private authenticated handoff,
  poisoned-owner replacement, and operator runbook. Automatic credentials are
  never written to the parent environment.
- Added a trusted-host semantic maintenance handshake: clean exact HEAD, owned-owner
  stop policy, sanitized argv-only index-all, complete canonical seven-scope
  proof, recheck, and generation-bound restart.
- Health now requires repository/generation binding and a non-empty semantic
  canary; query success re-proves repository state after backend return.
- Bound CURRENT to an exact per-collection embedding-space fingerprint for all
  seven baseline collections. Blank legacy fingerprints now require canonical
  maintenance, and owner semantic proof compares receipt, runtime, and response
  maps.
- Forced the resident owner to authoritative sentence_transformers, added
  complete Hugging Face snapshot-cache discovery, and disabled the
  generation-unbound legacy SearchCache.
- Separated the first-health 270-second cold warmup, <=30-second owner queries,
  and 300-second supervisor startup. Response-body reads have an absolute
  deadline; stdlib connect/header progress retains the documented
  trusted/cooperative-loopback POC assumption.
- Model-backed cross-lane direct reads now receive clean exact-HEAD proof after
  reading and again immediately before report acceptance.

**Impact**: The infrastructure module supplies one supervised query process and
one separately authorized trusted-host maintenance handshake for the migrated
RedDog operational consumers. The supported adapter has no write surface, but
this is not proof of OS privilege isolation or migration of legacy
`src/holo_tools.py` direct-store access. Full refresh still assumes an
exclusive writer window, and abrupt host death can orphan the owner.
The HTTP boundary also assumes no hostile same-user loopback port squatter or
deliberate header trickle; connect/header parsing is inactivity-bounded even
though owner work and response-body reads are deadline-bounded.

**WSP Compliance**: Focused infrastructure thresholds and split-test gates will
be recorded after validation, including any architect exemptions. ROADMAP.md
records historical WSP_62 debt; no global compliance claim is made.

## 2026-05-08 - S64: S1 / S2 federation-scope request parity

**Author**: 0102 (Worker W1)
**WSP**: 97 (Truth Boundaries), 96 (MCP Governance — Annex A.2)
**Slice**: `S64_S1_S2_FOUNDUP_SCOPE_REQUEST_PARITY_PHASE1`
**Closes (MCPA6 audit drift)**: D7, D8, D14, D15 (cross-surface parity portion); D19 fully

### Why

S63 added `foundup_id` / `include_shared` to S2, and S62 did the same for S1.
Both surfaces emitted truthful "tenant scoping not yet enforced" warnings,
but the warning text was duplicated as separate string literals. Per WSP 97,
contract consumers should be able to match a single canonical phrase rather
than two near-identical strings that could drift over time. This slice
extracts the warning into a shared template constant on each side and adds
parity tests that fail if either side drifts.

### Changes (S2 side)

- `src/holo_tools.py`:
  - Added `FEDERATION_SCOPE_WARNING_TEMPLATE` constant (byte-identical to
    the S1 mirror in `foundups-mcp-p1/servers/holo_index/canonical_search.py`).
  - Added `federation_scope_warning(surface)` formatter.
  - `holo_search` now emits `federation_scope_warning(S2_SURFACE_ID)` instead
    of an inline string literal.

- `tests/test_mcp_bridge.py`:
  - Added `TestS64FederationScopeParity` class (8 tests): S2 template token
    presence, canonical phrasing fragments, `federation_scope_warning("S2")`
    shape, no-foundup-id-echoes-null pair (with and without explicit
    `include_shared`), with-foundup-id echo + warning emission, byte-for-byte
    template match in the runtime warning, and a cross-surface parity test
    that imports S1's template and asserts byte equality.

### Behavior boundaries (what did NOT change)

- No federation auth implementation (still deferred to MCPA1 Slice 6).
- Envelope shape from S63 unchanged.
- The runtime warning text is byte-identical to what S63 emitted — only
  the source of the string changed (template constant instead of inline
  literal).
- S3 (pavs_mcp) and MCP Manager untouched.

### Tests

```
PYTHONPATH=. python -m pytest \
  modules/infrastructure/foundups_mcp_bridge/tests/test_mcp_bridge.py \
  -k "holo_search or AnnexAConformance or FederationScopeParity" -q
-> 34 passed (26 from S63 + 8 new S64 parity tests)
```

---

## 2026-05-08 - S63: S2 holo_search → WSP 96 Annex A request/meta conformance

**Author**: 0102 (Worker W1)
**WSP**: 97 (Truth Boundaries), 96 (MCP Governance — Annex A.2/A.3)
**Slice**: `S63_S2_ANNEX_A_RENAME_AND_META_PHASE1`
**Closes (MCPA6 audit drift)**: D12, D13, D14, D15, D16, D17, D18

### Why

Per MCPA6 conformance audit (`docs/audits/mcp_system/MCPA6_MCP_CONFORMANCE_AUDIT.md`),
S2 was the closest of the three `holo_search` surfaces to the WSP 96 Annex A
canonical contract — but still drifted on field naming (`scope` vs
`doc_type_filter`, `top_k` vs `limit`), lacked the federation request fields
(`foundup_id`, `include_shared`), did not tag responses with `meta.surface`,
returned a flat string error instead of the canonical `error.code` object,
and used a hardcoded `0.5` relevance for ripgrep fallback instead of the
Annex A.3 0.6 cap policy. This slice closes those gaps without rewriting
S2 architecture.

### Changes

- `src/holo_tools.py`:
  - Added module-level constants `S2_SURFACE_ID`, `ANNEX_A_LIMIT_MAX`,
    `ANNEX_A_LIMIT_DEFAULT`, `ANNEX_A_FALLBACK_RELEVANCE_CAP`.
  - Added `_build_s2_error_envelope()` helper producing the Annex A.3
    `{code, message, details?}` error shape (the generic `error_response()`
    keeps returning a flat string for the other tools — no cross-tool drift).
  - Added `_build_s2_ok_envelope()` helper producing the canonical Annex A.3
    ok envelope with `data.metadata.retrieval_mode`, `data.metadata.warnings`,
    `meta.surface = "S2"`, etc.
  - Rewrote `holo_search` signature to accept the five canonical Annex A.2
    request fields (`query`, `limit`, `doc_type_filter`, `foundup_id`,
    `include_shared`). Legacy `scope` and `top_k` retained as deprecated
    aliases; canonical names win when both are supplied.
  - Empty-query rejection now returns `error.code = "EMPTY_QUERY"` with a
    truthful message naming Annex A.2.
  - Limit is clamped to Annex A.2 [1..50] with a truthful warning when the
    clamp applies; invalid types fall back to default 10 with a warning.
  - Lexical fallback path now caps every hit's `relevance` at
    `ANNEX_A_FALLBACK_RELEVANCE_CAP = 0.6` per Annex A.3.
  - `data.metadata` block now always carries `retrieval_mode`,
    `engine_version`, `collections_searched`, and `warnings`. Engine
    metadata is merged in without overriding canonical keys.
  - `meta.surface = "S2"` and `meta.tool = "holo_search"` emitted on both
    ok and error responses.
  - Federation field acceptance is truthful: `foundup_id` is echoed but
    surfaces an Annex A.2/Slice-6 "tenant scoping not yet enforced" warning;
    `include_shared` is echoed as `None` when `foundup_id` is null so callers
    cannot infer a scope decision was made.
  - Imports `MCPResponse` from `response_schema` (was importing
    `ok_response`/`error_response` only).

- `tests/test_mcp_bridge.py`:
  - Updated `test_holo_search_empty_query_error` to assert the canonical
    `error.code = "EMPTY_QUERY"` shape and `meta.surface = "S2"`.
  - Added `TestS2HoloSearchAnnexAConformance` class with 22 focused tests
    covering: canonical field names accepted, foundup_id/include_shared
    echo semantics, legacy aliases (`scope`, `top_k`) still work with
    truthful warnings, canonical wins over alias when both supplied,
    Annex A.2 limit bounds (clamp warnings), `meta.surface`, `meta.tool`,
    `meta.source` truthfulness, `data.metadata` canonical keys, empty-query
    canonical error, whitespace-query rejection, foundup_id unenforced
    warning, fallback relevance ≤ 0.6 cap, BACKEND_UNAVAILABLE error
    envelope, and direct `holo_tools.holo_search()` invocation.

- `ModLog.md` (NEW): this entry.

### Behavior boundaries (what did NOT change)

- S1 (`foundups-mcp-p1/servers/holo_index/server.py`) untouched.
- S3 (`pavs_mcp/src/server.py`) untouched.
- MCP Manager untouched.
- `error_response()` and `ok_response()` helpers in `response_schema.py`
  unchanged — only `holo_search` builds the canonical structured error.
  Other bridge tools keep the legacy flat-string error shape.
- Other tools in `holo_tools.py` (`holo_related`, `holo_failure_memory`,
  `holo_pattern_search`, `holo_task_packet`) are untouched per slice scope
  (deferred until they have a canonical Annex A entry of their own).
- No federation auth implementation. `foundup_id` is accepted and echoed
  but tenant scoping is NOT enforced — explicitly tracked as MCPA1 Slice 6.
- No real-relevance computation change in the semantic path — Annex A's
  `1/(1+distance)` rule was already approximated by `_parse_similarity`
  which converts "85.1%" → 0.851. Only the fallback path needed the cap.

### Tests

```
PYTHONPATH=. python -m pytest \
  modules/infrastructure/foundups_mcp_bridge/tests/test_mcp_bridge.py \
  -k "holo_search or AnnexAConformance" -q
-> 26 passed, 87 deselected
```

### Tracked follow-ups

- MCPA1 Slice 6 (`MCP_FEDERATION_AUTH_AND_SCOPE_PHASE1`) — actually
  enforce `foundup_id` tenant scoping. The truthful "not yet enforced"
  warning surfaced by this slice will flip to a real authority check.
- MCPA6 Slice 6.2 — bring S1 (`semantic_code_search`) into the same
  envelope conformance applied here to S2.
- The four other holo_* tools in this module (`holo_related`,
  `holo_failure_memory`, `holo_pattern_search`, `holo_task_packet`)
  remain on the legacy `ok_response` envelope. WSP 96 Annex A only
  defines `holo_search` today; those tools get their own annex when
  they have a canonical contract.
