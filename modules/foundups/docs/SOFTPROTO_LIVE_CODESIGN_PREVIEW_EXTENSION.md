# SoftProto live co-design and responsive preview extension

Date: 2026-11-14 UTC / 2026-11-15 JST
Status: proposed bounded extension; documentation only, not a deployed editor
Evidence baseline: main `0be2ae582020eab66b3aa8a1ab2deef802bebfeb`

## Preserved 012 intent

012 calls this "soft Proto": talk with 0102 while watching and interacting with
an evolving design, then switch desktop, tablet, mobile and full-browser views.
The interface should be reusable for any FoundUp, not hardcoded to 012 or one
publication. Preserve the work in the FoundUps development cycle. The reference
is an attached Substack preview photo (Library `libfile_ca5bec8653688191b43862c288efbca3`).
This audit received its metadata/caption, not inspectable image pixels. These
requirements come from 012's words; no pixel-fidelity finding is claimed.
The spoken "bill/build" domain is unresolved. No hostname, DNS or new public
route is selected by this document. Existing `/member/` is an integration
candidate, not a verified deployment destination.

## Reuse and ownership decision

Extend [SoftProto foundation](SOFTPROTO_FOUNDATION_ARCHITECTURE_2026-04-01.md)
and its [rollout](SOFTPROTO_ROLLOUT_PLAN_2026-04-01.md), not a parallel builder.
The existing decision is a Svelte/custom-element spike coexisting with the
static `public/member/` shell. This note does not claim that spike shipped.

| Concern | Existing owner / boundary |
|---|---|
| Editable UI schema, registry, preferences | SoftProto foundation and contracts in this directory |
| AI and direct-manipulation commands | [Shared command paths](SOFTPROTO_COMMAND_PATH_AND_PROTECTED_MODULE_CONTRACT.md); user editing takes precedence over AI commands |
| Escape, reset, protected modules | [Interior guardrails](SOFTPROTO_FOUNDUP_INTERIOR_GUARDRAIL_CONTRACT.md); preserve Mall navigation |
| Responsive/accessibility design | [WSP 102](../../../WSP_framework/src/WSP_102_FoundUps_Web_Design_Protocol.md) |
| Task admission, claims, execution, review, activation | Existing WRE/AgentDB path, not a new scheduler in the UI |
| Agent activity visualization | Audit `public/js/foundup-cube.js` and current Tertia work before changes; the inspected cube is a deterministic lifecycle animation with simulator integration, not proof of live workers |
| Reusable review procedure | Existing [interactive experience review](../eduit/skillz/interactive_experience_review/SKILLz.md), currently prototype; keep product-specific evidence in its owner |
| Skill placement / promotion | [WSP 95](../../../WSP_framework/src/WSP_95_WRE_SKILLz_Wardrobe_Protocol.md), not a product skill embedded in WSP 97 |
| Completion / RSI claims | WSP 97 exact-revision acceptance; WSP 48 requires measured later reuse |

WSP 00 remains unchanged: it already supplies bootstrap, retrieval, role and
lifecycle obligations. A product co-design feature belongs here, with execution
following WSP 97, not in the identity/bootstrap protocol.

## Smallest implementation packet

First prove a **read-only responsive preview surface** for one existing admitted
FoundUp. Do not rewrite the Mall, create a new chat backend, or activate WRE.

1. Select one source-bound candidate artifact using the existing task/PR record.
2. Embed its actual rendered candidate in an isolated preview context. Desktop,
   tablet and mobile presets change the content viewport (CSS layout width), not
   merely scale a screenshot. Full-browser view opens the same revision.
3. Keep conversation/task status adjacent to the preview through the existing
   concierge/session integration. An absent transport must show unavailable,
   not a fake transcript or simulated agent activity.
4. Bind feedback to FoundUp ID, candidate revision, viewport, target command path
   and existing task ID. A click/annotation can propose a patch; it is not a
   publish instruction. Reuse existing work records instead of another queue.
5. Only after this packet is independently accepted, add shared AI/UI command
   edits, collaboration recovery and launch integration in separate packets.

Configurable inputs: FoundUp identity, admitted artifact reference, revision,
viewport presets, allowed origin and session/task references. Do not store
account credentials in preview manifests. Never put arbitrary untrusted URLs
into a privileged same-origin editor; enforce the host's origin/CSP policy and
explicit message origins. Blocked embedding stays blocked or opens the approved
candidate separately; do not disable browser protections.

## Collaboration and truth contract

- Show candidate revision and evidence timestamp; distinguish draft, rendering,
  preview-ready, stale, failed, reviewed and published. Preview-ready is not live.
- Keep viewport and preview navigation state separate from persisted app layout.
  Switching devices must not silently save edits, reload a draft into production,
  reset the conversation or steal focus from an active form.
- Bind mutations to expected revision and actor. Reject stale writes rather than
  overwrite a newer user edit. Queue AI commands during a user drag as the
  existing command contract requires; preserve escape/cancel/reset routes.
- Reconnect fetches authoritative current state. Replay/deduplicate only the
  affected command IDs; do not replay a publish operation on reconnection.
- A watcher/3D block is a projection of authenticated job/claim/result evidence.
  Distinguish queued, claimed, running, failed, cancelled and verified. No timer
  animation may be labeled a real swarm heartbeat or successful execution.
- Preview hosting follows WSP 71 build/security and WSP 91 bounded lifecycle:
  owner, deadline or lease, heartbeat, stop and descendant cleanup. No detached
  preview service was started for this documentation packet.
- Public launch remains a separate authorized action with exact source, checks,
  independent review, deployment receipt and live verification.

## Mandatory SoftProto-to-live crosswalk

See the [versioned candidate and offline checks](../pfmall/softproto/README.md).
This proposed requirement applies to the test handoff only until approved.

**High priority under [WSP 102 §8](../../../WSP_framework/src/WSP_102_FoundUps_Web_Design_Protocol.md#8-softproto-direction).**
For every mocked user-visible action, keep one row in the handoff attached to
the existing Kitchen order. Include disabled controls, dismissal, gestures,
keyboard alternatives and failures. Start the row with the first mock. A
visual iteration may carry open questions. An action cannot enter live
integration with an unidentified owner, unresolved contract or missing test.
This is a documentation requirement. No editor, endpoint or automated gate
is installed here.

### From private edit to release

1. **Iterate privately.** Record one interface writer, the capable model and
   workspace, owner-only access check and exact recoverable source revision.
   Verify the source and asset digests against the rendered candidate before
   editing. Keep a durable copy and a last-good restore point across sessions.
   Stop on source drift, competing edits or exposure. For each reversible
   change, reload the affected viewport, try the action and its return,
   check layout and access, then read back the new revision. Capture feedback
   against that revision. Private visual edits need no integration PR or
   public release approval. They grant no service or data access.
2. **Freeze by confirmation.** The owner explicitly accepts an exact
   candidate, its views and the intended behaviors. Pin the source, assets,
   viewport, task, annotated feedback and unresolved issues. Record which
   visual controls remain inert. A changed candidate needs a new decision
   on the affected behavior. A screenshot alone cannot recover the source.
3. **Integrate and verify separately.** Reconcile the frozen rows against
   current main, other claims and overlapping changes before wiring. Preserve
   the approved source. Require independent nonauthor review of the actual
   diff, passing checks, negative permission tests and physical device
   evidence for affected journeys before live merge. Record device, input,
   orientation, build, result and recovery. Keep modeled, browser and device
   observations separate. Release still needs its own authority, rollback
   check and live readback. A private preview never authorizes deployment.

### Required handoff fields

Use the same task and revision across the following fields. A single shared
header may supply common values. Each action row must identify its overrides.

| Field | What the next owner must be able to verify |
|---|---|
| Identity | Order, candidate revision, asset digest, viewport, actor scope, stable object and caller IDs, initial selection, focus, scroll and mode. |
| Source | Pinned architecture section, roadmap item and diagram node or edge. Name the current owning module, file, symbol, event and input/output shape. Mark absent mappings as gaps. |
| Behavior | Trigger and target, expected transition, visible result, direct return, empty, denied, offline and retry behavior. Identify every read, write, persistence or external effect and the permission and privacy boundary. |
| Wiring | Label each part **visual only**, **proposed contract**, **source verified** or **wired and tested**. Record backend owner and status separately. A matching symbol proves neither event delivery nor service availability. |
| Dependencies | Shared handlers, state, schema, other work and ordering. Name the writer and reviewer, mismatches, blocked actions and required decisions. |
| Proof and recovery | Exact fixture, steps, assertions, test path or manual procedure, observed result and revision. Record feedback, issue, disposition, resolution revision and retest. Include rollback owner, restore command or procedure, source location and digest, and the post-restore check. |

### Worked Mall handoff

Source snapshot `2bfa052c48dffd2c5748614b8df87cb850d73611`. Use the
[architecture and funnel diagram](FOUNDUPS_MASTER_ARCHITECTURE.md#2-five-layer-funnel)
(Discovery and Interior, with Gate enforced for protected actions), the
[shared player roadmap](../pfmall/ROADMAP.md#2026-12-02--qualify-one-player-across-foundup-entry-points)
and [navigation contract](PFMALL_MALL_NAVIGATION_CONTRACT.md) §§4, 13–15.
These are proposed acceptance cases. The linked source symbols are existing
integration points. The mock events below are examples, not registered APIs.

- **Field** means [the shared player](../../../public/member/js/mall-tile-field.js).
  Its `getFractalState()` exposes `scope`, `rootTileId`, `currentFocusTileId`,
  `selectedTileId` and `elementMode`. Snapshot caller, focus and scroll
  separately. Check persistence through `notifyFractalStateChanged` and
  [state restore](../../../public/member/js/mall-state-restore.js) `save`.
- **Graph** means [the graph client](../../../public/member/js/mall-tile-graph-client.js).
  [The server projection](../pfmall/fractal_tile_graph.py)
  `project_public_tile_graph` covers public content. Client filtering cannot
  authorize private reads. Recheck grants on open and restore. Filter before
  ordering, counting and matching. Expose no withheld titles, IDs or gaps.
- **Fixture.** Use permitted modules A and B with readings A1, A2 and B2.
  Add visible C without a second reading and a restricted module between A
  and B. Enter from both the Mall and a scoped route. Start at A2 with a
  known caller, focus and scroll. For each row record
  `{action, scope, tileId, callerId, mode, revision}` and compare the resulting
  selection and visible state. Unless specified, use local preview state only.
  On denial or loss of transport, show unavailable, preserve permitted context
  and send nothing. Retry against fresh authority without replaying writes.

| Action and architecture owner | Source boundary and gap | Acceptance procedure |
|---|---|---|
| Up / Home · FMA-02/03 | Field `parent_tile_id`, `navigateHome` and `navigateBack`. Explicit parent traversal is proposed. History can have a different caller. | Open A2 from B. Up selects A even when the caller was B. Repeat to root, then disable Up. Home selects the permitted root directly. Verify Back separately. |
| Down · FMA-02/05 | Field `explodeTile(tileId, opts)` and `openLeafSurface(tileId, opts)`. The pad binding needs proof. | Select A, enter its children, select A2 and enter the reader. Close to A2. With no selection disable entry. Revoke access and confirm no content opens. |
| Left / Right · FMA-02 | Graph `getChildTileIds` and Field `syncFractalSelectionHighlight`. Sibling buttons are proposed. | Left from A2 selects A1. Right returns to A2 without changing module. Disable unavailable neighbors. Test a singleton. |
| Jump − / + · FMA-02/05 | Proposed adapter adds `{axis, role, ordinal, nestedPath}` to the example event. Graph `getVisibleTileMap` alone supplies no correspondence service. | Jump + from A2 reaches B2. Report C's visible gap, wrap to A2 and reverse to B2. Reject ambiguous matches. Stop after one circuit and disable when no other match exists. Never reveal the restricted module. |
| Contextual modes · FMA-03/04 | Graph `deriveElementModes` and Field `setFractalElementMode` are source references. Verify each mode's actual renderer and provider separately. | Switch a reading to its permitted video and back. Retain one stage and dock, reading position, clip time and caller. An absent mode must not substitute unrelated content. |
| Info / direct Close · FMA-03/04 | Field `renderFractalCardBack`, `closeLeafSurface` and `restoreFractalNavigationState` do not prove a direct Info return. | Open Info for A2, close once without consuming history and verify A2 focus and scroll. Repeat with keyboard and zoom. If A2 disappears, focus the nearest permitted container. |
| Rate / dismiss · FMA-04/05 | Visual only. A local `{tileId, choice, revision}` has no verified rating service here. Keep design annotations distinct from product votes. | Open Rate, inspect seven mock responses, choose one and dismiss. Repeat, cancel and reopen. Check focus, no HUD overlap and zero network writes, votes or rewards. |

For example, record a failed Info return against the frozen revision and
viewport if Close sends focus to the document body. Assign the Field owner,
link the failing keyboard steps and block that row. Retest on the repair
revision and on the restored last-good source. Preserve the result of each
run. This is an example failure, not an observed defect.

### Issues to resolve before wiring

Keep these findings in the same order. Escalate competing meanings to 012
with the affected control, source revision and observed difference. Record
the decision and rerun the affected row before closing it.

- **Up versus history and gestures.** Use parent traversal consistently
  for the explicit Up control. Preserve Back and existing field keys.
  FMA-04 assigns upward gestures by starting surface, including Search
  and Red Dog. Do not remap those gestures implicitly.
- **Card geometry.** Follow WSP 102 for content, reach and pointer cost.
  In the proposed opened-card layout, place Rate at top right with a
  thumb-reachable response sheet and dismissal above the persistent HUD.
  Keep the closed tile's top-right child count passive. Do not stack two
  targets there. Test reach on both hands and avoid stretching shared tiles.
- **Feedback authority.** Before enabling any submission, assign a backend
  owner and verify authorization, duplicate suppression, privacy, trust,
  aggregation and recovery after failure. No weights or thresholds follow
  from the mock. A visual interaction proves no 3V, RSI or reward outcome.

## Frozen acceptance for the next implementation packet

| Case | Required observable result |
|---|---|
| Device presets | Rendered CSS viewport matches configured dimensions; media-query layout changes; labels accessible and keyboard operable |
| Same candidate | Every preset and full-browser view identify the same source revision |
| Repeated switches | No lost form/annotation state, duplicate listeners or background previews |
| Interrupted work | Cancel, Escape, Back/Forward, hidden tab, offline/reconnect and failed embed retain safe recovery |
| Concurrent change | A newer revision is visibly stale until explicitly reselected; older feedback cannot overwrite it |
| Access boundary | Wrong origin, unauthorized candidate and malformed messages are rejected |
| Agent status | Real events or explicit unavailable state; no invented workers |
| Cleanup | Preview close/cancel stops owned resources without killing unrelated processes |
| Verification | Focused automated tests plus actual Chrome rendering; native phone/tablet QA recorded separately from viewport emulation |

A source-string assertion is not visual QA. A passing test is not proof of
publication, persistent runtime or RSI transfer. Preserve unknown device gates.

## Handoff, priority and audit receipt

012's sequencing remains: preserve/integrate branch work, qualify RSI/WRE, then
front-facing improvements. This documentation preserves the design now without
contending with Tertia's active lifecycle/runtime/observability lanes. Before
implementation, reconcile current lane owner, exact head and claimed files;
route one preview packet through existing task admission. Do not assume a shared
0102 identity is a shared write lease or claim Tertia has received this note.

Native WSP 00 awakening and strict tracker passed during this audit. Initial
Holo owner query failed `HOLOINDEX_AUTHORITY_ROOT_HEAD_MISMATCH`; lexical fallback
is explicitly UNKNOWN freshness/index gap, not semantic-current evidence.
Direct reads at the recorded main revision grounded this note. Primary checkout
was dirty and preserved; this packet uses an isolated docs worktree. No runtime,
UI, permission, schema, DNS, public publishing or WSP 00 behavior changed.

Carry-forward: reconcile existing SoftProto spike/current owners; materialize
and inspect the reference photo; select the first existing product and approve
its frozen preview acceptance. Repository merge and runtime acceptance remain
separate receipts.
