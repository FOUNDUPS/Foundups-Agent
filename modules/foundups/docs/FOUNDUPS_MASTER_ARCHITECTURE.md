# FoundUps Master Architecture

**Version**: 1.6.2

**Updated**: 2026-12-09 (interactive tiles, EDUIT release and project boundaries)

**Status**: Canonical lifecycle and surface contract

**Owner**: 012

## 1. Outcome

Use the [three-paper index](../../../WSP_knowledge/docs/Papers/README.md#foundups-architecture-and-research-papers) to trace the interface, agent permissions and benefit model to their source documents.

FoundUps replaces the startup as the unit for turning a problem, contribution,
and desired outcome into a progressively autonomous, openly discoverable
venture. People should be able to discover a FoundUp, understand it, join its
community, contribute work, and enter governed economic participation without
needing prior knowledge of the FoundUps codebase. See [why FoundUps exists](../../../docs/foundups_vision.md#why-foundups-exists)
for the intended beneficiaries and the evidence needed to evaluate this design.

RedDog is the interaction surface through which a person works with their
principal-scoped 0102 Digital Twin. p.fMALL is the discovery and
interaction shell. OpenClaw, WRE, Hermes, and FoundUp DAEs operate behind
separately authenticated authority boundaries; they are not browser features.

### Play FoundUps product vocabulary and runtime invariant

**Play FoundUps Mall (p.fMALL)** names the PWA store/discovery shell. **Play FoundUps** names what a person does when interacting with a FoundUp. A FoundUp is a separately identified, manifest-declared experience/venture, not a mandate to duplicate the app runtime or backend.

The target is a reusable shell and governed services with per-FoundUp skins, task-specific AI context, entry routes, capabilities and isolated namespaces. Reuse gestures (touch/swipe/pinch/zoom), navigation, accessibility and shared platform adapters; backend agent, memory, RSI/WRE and optional blockchain services remain permissioned and server-side. Manifest capability declarations are requests/contracts, not proof of authorization. Existing separate PWAs and sites may remain independent deployments while the unified runtime is built; never claim universal composition is implemented.

FoundUps may connect through explicit, consented, versioned context and capability contracts while preserving separate identity and authorization. Refer to [manifest schema](PFMALL_FOUNDUP_MANIFEST_SCHEMA.md) and [Mall runtime](../pfmall/README.md).

**Shared interaction requirement, PFDOCK-20261121:** every FoundUp and fractal
view consumes the same floating Search Dock and player-preference contract,
including Play and HPC. The dock's `+` exposes the AI list first, then Video
settings. With no valid saved tile choice, deliberate video-tile tap uses
WikiTube at width≥900px with hover and a fine pointer, Floating otherwise.
Preserve valid saved Floating/WikiTube/Fullscreen destinations and the separate
configurable expansion/return gestures.
Rotation restores the originating Floating presentation; rotation lock is an
open proposal. The [shared navigation contract, section 14](PFMALL_MALL_NAVIGATION_CONTRACT.md#14-shared-search-dock-and-video-preferences)
owns the exact decisions, unresolved defaults, state/provider boundaries and
acceptance. HPC qualifies this common behavior first; current v26 work is
partial, and universal integration or cross-origin settings sync is not proved.

### One Fractal Mall player

All existing and future FoundUps compose into the p.fMALL player. Play opens
the Mall root. Registered product hostnames open a scoped collection in the
same runtime. Within the player, changing FoundUps selects another graph
scope. One stage, one tile field and one dock serve the active view. Separate
repositories and origin-specific admission remain compatible with this rule.
The governing interface protocol is [WSP 102 §8A](../../../WSP_framework/src/WSP_102_FoundUps_Web_Design_Protocol.md#8a-mall--foundup-runtime-boundary).

| Entry or selection | Target in the player | Owner |
| --- | --- | --- |
| `play.foundups.com` | Mall root and permitted FoundUp tiles | p.fMALL registry, router and shell |
| `hpc.foundups.com` | HPC collection and scoped video queue | HPC curates content. p.fMALL renders the field and player. |
| `vote.foundups.com` | Vote/Ballots collection and typed cards | Vote owns cards and the Dispatch, guide and contact destinations. p.fMALL renders the collection. |
| ClassAction or a future FoundUp | Registered FoundUp root, then its child spaces and supported leaves | The FoundUp provides the content, skin and permitted actions. p.fMALL resolves the tiles and renders them. |

**Content selection (target).** Open the HUD from the idle Search Dock field or its labeled control. Choose All, Video, Audio/Podcast,
Images, Canvas, Tools or Modules to filter the current collection in place.
ClassAction can label Canvas as Documents and add Cases. A tap on the field
focuses search. The `+` action menu stays separate. Selecting a type preserves
the FoundUp, navigation depth and layout. Selecting an item then opens its
container or leaf. Tools and Modules are future choices. Verify available
types in each build: the HPC v26 Queue preview showed Video, Image and Podcast
in its picker. The shared Canvas reader and the selector-to-Canvas journey
require separate evidence. The [Mall roadmap](../pfmall/ROADMAP.md) owns
delivery and the [shared Dock contract](PFMALL_MALL_NAVIGATION_CONTRACT.md#14-shared-search-dock-and-video-preferences)
owns the interaction.

**Canvas mapping.** A container replaces the field's child set. Selecting a
document or image opens its renderer in the common stage. Selecting Videos
on a document changes the stage and deck to the media related to that document
in the current FoundUp and case. A reaction retains its own identity, the
source tile and the source revision. Entering from a video can open that same
source. Back restores the caller's lens, selection, focus and scroll or reading
anchor. Docked WikiTube leaves the child deck independently scrollable below
the stage. Floating, tucked and fullscreen use the same stage lifecycle.

**Access and release.** A host alias selects presentation. Each resolver
checks content, media and action permissions at the owning service. Keep
unlisted contributions out of general discovery and static public catalogs.
Verify the actual hosted root and scoped entries, including direct links,
tile selection, view changes and return. Repeat the checks with an additional
manifest-driven FoundUp to prove reuse. Existing public sites can retain
bookmarked resources during migration. Verify the shell handoff before
recording that site's integration. [Fractal Tile Elements architecture](../../../WSP_knowledge/docs/Papers/PFMALL_Fractal_Tile_Elements_Architecture.md) · [Mall navigation](PFMALL_MALL_NAVIGATION_CONTRACT.md#13-fractal-work-navigation)

### Fractal Mall consolidation — 5 December 2026

Design contract; this dated section supersedes overlapping earlier interface defaults.
The [navigation acceptance](PFMALL_MALL_NAVIGATION_CONTRACT.md#15-fractal-mall-consolidation-acceptance--5-december-2026)
and [dated source/drift record](../../../docs/audits/architecture/PFMALL_FRACTAL_DOCUMENTATION_AUDIT_20261119.md#5-december-2026--drivegithub-consolidation)
retain verification, primary renderer sources and open gates.

#### FMA-01 — Authority and public entry
The live Mall architecture and PoC acceptance tabs are the readable FoundUps design authority. GitHub owns executable contracts, schemas and reviewed documentation; a Drive decision becomes repository truth only at its verified commit. Record disagreements rather than silently treating either copy as synchronized.
Specify a visible Play FoundUps tile on foundups.com linking to play.foundups.com. Play opens all eligible public FoundUps by default, without an invitation or wallet for browsing. “All” means the full approved inventory through pagination, not a six-card cap and not private, hidden, unlisted or draft entities. The landing tile and root behavior require separate implementation and hosted verification.
At the Mall root, the same HUD switches among approved public FoundUps, README/Overview, vision, roadmap, papers and other explicitly approved top-level resources. These are scoped collections or filters in the same field, not new apps or navigation depth. Keep source repository/path or approved canonical URL, exact edition, publication disposition and provenance reachable. Public GitHub documentation stays readable; a private original, team record or action retains its own authorization.

##### Public FoundUps Mall and Personal Mall

The **public FoundUps Mall** is the discovery projection for every FoundUp approved for public release. Completeness means a visitor can reach the full approved set, including later pages. Each entry exposes only its released fields and relationships. The **FoundUps Drive tree** is the private working documentation counterpart. Filing a draft or moving it into a release-candidate folder leaves the publication decision with the release owner.

The **Personal Mall (My Mall)** is an owner-private view of the signed-in principal's projects and source material in an authorized interface. A personal project can itself be navigated as a Mall. A creator may explicitly publish a showcase or grant a member access to selected resources. Each projection keeps its own audience, and the original retains its source permissions.

Both Malls use **one Fractal Mall Engine** for navigation and rendering. The **Kitchen** is their shared work process. The owner records the order and scope, a worker claims that work, an independent reviewer checks the result, and the owner keeps the decision and receipts in the authorized record. A claim permits only the assigned work. A reviewed public result can cross the boundary through the existing release process. The order, private evidence and review history retain their source audiences. [RedDog Operations](../../communication/moltbot_bridge/skillz/reddog_operations/SKILLz.md#operating-loop) describes the worker and reviewer roles.

Before deriving a tile, title, count, relationship edge, search result, preview, cache, export, WAVE room or agent context, check the current principal, tenant, resource, action and source ACL. Navigation and membership alone grant no access. On Back, reload, account change or revocation, recheck the actual caller. Restore its selection and position only while authorized. Otherwise discard inaccessible state and return to a permitted neutral view.

**Implementation status.** The private Drive working tree and Kitchen process are in use. The shared-engine projection and return rules above are design requirements. The existing [ClassAction reader and Add Document control](../../../public/member/js/mall-tile-field.js) expose two distinct paths. The reader displays [approved public articles pinned to source revisions](../../../public/member/discovery/docs/classaction.public.json). Add Document opens a contextual gate. In a synthetic sign-in check, the continuation stopped before navigation.

**Proposed Google Docs gateway.** In **Add Document**, an authorized publisher selects a FoundUp tile and pastes one Google Docs or Drive document link. The form accepts links only. The server checks publisher authority for that tenant and tile, parses a supported HTTPS link and looks up the file ID through the authenticated Drive API. It never fetches the pasted URL. It verifies the source owner, approved folder, file type and permissions, including the target of any shortcut.

The server derives the edition and digest, then rechecks the source version before registration. The publisher confirms the audience and preview. Retrying the same registration returns the same receipt and stable Mall URL for that tenant, tile, document and edition. A public Wiki may show that URL and approved metadata only. The provider address stays private. Registration grants no reading rights.

For a restricted edition, the guest sees **Sign in for access.** Sign-in preserves the requested edition. Before showing private metadata or content, the server checks the current principal, tenant, membership, edition grant and source ACL. Red Dog can route an eligible access request to the existing authority. On revocation, expiry or account change, discard inaccessible previews and recheck the caller before restoring its position. Hosted registration, access decisions and caller return remain unverified.

The [portable Fractal Mall repository](https://github.com/FOUNDUPS/fractal-mall) owns its interfaces, fixtures and local build. Foundups-Agent owns [Mall host integration and its roadmap](../pfmall/ROADMAP.md). Qualify each at its own revision.

#### FMA-02 — Containment and shared relationships
Use one canonical resource identity and an acyclic primary containment tree for browse ancestry. Add typed shared relationships across that tree. A shared tool, document or component retains one identity and source revision when reached from multiple callers.
The complete shared relationship graph need not be acyclic. Reciprocal links, citations and real dependency cycles are valid evidence; assess them by type and owner. Only a specifically governed projection, such as schedulable prerequisites or causal revision ancestry, may require a DAG. Reuse accepted graph fields; an unsupported relation remains an explicit design or audit item until its schema and validator are extended. Traversal records the actual caller rather than inventing a second containment parent.

#### FMA-03 — One session, separate workspace and media
One shell owns one stage, tile field, Dock and navigation stack. It maintains independent workspace/reader state and media state within the same session. These are state domains, not two viewers, backends or playback sessions.
Keep HPC’s canonical host entry at https://hpc.foundups.com/. Opening that host creates a new document/provider; host handoff and serialized restoration require separate acceptance and do not promise uninterrupted playback or the same provider instance. The continuous-media contract applies to an explicit in-shell collection transition that keeps the current document and provider mounted. Preserve the canonical host action and distinguish the in-shell action visibly; even a same-origin URL reload is not an in-shell transition.
Workspace state binds FoundUp, actual traversal path, collection, effective audience, filter/query/order/page, selected resource and revision, rail/focus and reading chapter/paragraph/scroll. Media state separately binds source FoundUp, resource/revision, provider instance, queue and index, playback time, playing-or-manually-paused state, presentation, captions and any timed text/image cue.
Float an HPC clip while reading ClassAction without changing the media source or claiming the document belongs to HPC. Expand Canvas across the app canvas; return to the same clip and observed time without refresh or provider reconstruction. Returning from media restores the same permitted document edition and reading anchor. Show workspace scope and media source independently; choose the destination explicitly before replying.
Scoped navigation and mutation events retain opaque IDs, source revision, caller, outcome and required idempotency key. Reuse the existing history and canonical event/memory owners. Playback ticks, typing and scroll update the current frame; they do not create a Back step per event. An event log is evidence, not permission or a new all-purpose database. A stale or revoked anchor returns to the nearest permitted location with an explanation and no cached disclosure.

#### FMA-04 — Shared HUD and Search Dock
Keep the same look and feel from Play through every FoundUp and fractal depth: spacing, typography, tile geometry, Dock, rail, stage, focus and Back. App fullscreen keeps the HUD and exit reachable. Native provider fullscreen may own the screen; restore the same HUD on exit and record the actual fullscreen mechanism.
For deliberate video-tile entry with no valid saved tile-tap choice, use WikiTube when (min-width: 900px), (hover: hover) and (pointer: fine) all match; use Floating otherwise. Preserve a valid saved Floating, WikiTube or Fullscreen choice. This is the existing Play responsive candidate default, separate from canonical FoundUp-host entry and from the frame-action preference. Do not change the active presentation or rebuild its provider merely because the viewport changes. Phone-only HPC qualification does not establish a desktop default override.
The six content destinations are Video, Audio/Podcasts, Images, Canvas, Tools and Modules. Show all six on the grid, omit the active destination inside a mode, and label unavailable capabilities truthfully. Canvas in a selected HPC clip opens that clip’s About; Video returns to that clip. ClassAction Documents uses the shared Canvas reader and need not have its own video. Tools and Modules remain later capabilities.
Search-field Up opens the content HUD; Red Dog Up opens WAVE. Gesture ownership locks to its starting control. Keep visible tap controls for HUD, WAVE, Back and settings as the dependable PoC route. Icons rise from the Dock’s top edge, give press feedback and retract when idle, with reduced-motion equivalents. The separate plus menu keeps its existing action/settings owner; opening either sheet sends nothing.
On the resting Search Dock, an accepted right swipe selects the first eligible video if none is selected, then exactly one next permitted clip per accepted swipe. A canceled gesture advances nothing. This binding belongs to the Dock’s starting surface; it does not replace floating-player tuck, embedded-provider controls or rail scrolling.
Use the latest WikiTube direction: remove redundant app toolbar above the clip, move app Back/Share to the HUD and title/metadata to About, and use smaller bottom thumbnails behind the floating Dock with an exposed swipe strip. Preserve provider controls. Camera toggles AutoPost and consumes one saved return destination; the capture orb stays separate. Preserve unsaved-take and pending-upload recovery. Swipe customization and mirroring follow only after the basic tap and continuity gates pass.

#### FMA-05 — One effective search scope
Apply audience and action authorization, then effective Mall/FoundUp/path scope, collection membership, ranking and finally result limits. Root searches eligible public resources across FoundUps; inside ClassAction searches ClassAction unless a deliberate, visible scope change is selected. “Papers” and “all papers” resolve approved paper membership in that same scope, including approved non-Markdown editions, rather than broad title matching.
Deduplicate canonical editions and retain provenance. A zero is correct when no approved paper belongs in scope. Compare approved, emitted and visible ID sets at the exact build; stored graph counts and successful function calls do not prove hosted coverage. Direct reads, search, counts, exports, caches and agent retrieval must apply the same audience boundary. Clearing search and Back restore the previous collection, query, rail and focus.

#### FMA-06 — WAVE at every fractal level
The HUD exposes WAVE at L0, each FoundUp, nested case/module/cube and leaf. Use a logical room identity bound to tenant/FoundUp (or the public Mall root), canonical context resource, audience/policy namespace and explicit thread. Display the context and reply target; navigation depth or a display name alone is not room identity.
Preserve a room-specific unsent draft and the reader/media positions when WAVE closes. Moving FoundUps must never carry a draft, private history or capability into the new room. Shared resources can link rooms by authorized reference; they do not merge room membership. Opening a room is a read request; sending requires a separate explicit action.
Guests see only approved public discussion or a clear unavailable/join explanation. Membership, payment, participation scores, provider credentials and compute supply do not grant a write or private read. The server verifies principal, room membership, source grant, requested action and current revocation for direct reads, writes, search, exports and subscriptions. Recheck on return/reconnect. Revocation closes affected streams, removes inaccessible cached content/drafts from view and falls back to public context without leaking titles, counts or text.
Reuse the authorized AgentDB/Breadcrumb/Mosh Pit projection and existing source/write owners. The Wave-style reader is LOCAL_GATED_READER / HOST_NOT_WIRED; the browser concierge and a local read-only adapter do not prove a live WAVE backend. The retired Apache Wave fork is an interaction/provenance reference, not a mandate to revive its server or create another history database.

#### FMA-07 — Renderer decision
Reuse the existing shared HTML/Markdown/About Canvas in the common stage for this delivery. Preserve source links, edition, headings, normal scrolling, text zoom and keyboard/assistive navigation. No graph editor dependency is required to store containment, crosslinks or the two state domains.
Mermaid is the MIT diagram option for reviewed architecture illustrations, not the runtime viewer, media owner or permission system. Mirador remains a later, bounded adapter trial for an approved scanned multipage/deep-zoom source; FoundUps must still own HUD, page/zoom return and media switching. No renderer fork is required by this decision.
React Flow’s MIT core is a possible future graph-authoring option; Excalidraw’s MIT editor is a possible sketching option. JSON Canvas is an MIT interchange specification, not a license for Obsidian’s renderer. Current tldraw SDK terms require an active production license; historical MIT assumptions do not establish current rights. No package adoption, license clearance of the combined application or production qualification is claimed.

#### FMA-08 — Review disposition and implementation truth
Accept TERTIA-F03’s separation of containment, shared relations, workspace/media state and scoped event history, with the relationship-cycle correction above. Accept F02’s five primitives as a useful explanatory grouping, not a replacement schema. Accept F04’s tap-first PoC sequencing while retaining the requested gesture target design. Accept F05’s direct-read tenant checks, F08’s unified scope pipeline and F07’s requirement to distinguish execution guards from demonstrated RSI.
Use plain public labels Venture, Capability and Artifact, and named access roles. Historical UN/DAO/DU, participant activity and semantic triplets need their own rubric and evidence; no score grants permission. Broader VSIX, provider routing and RSI claims in F01/F07/F09/F10 remain with their existing owners and require independent current evidence.
These are SPECIFIED_NOT_IMPLEMENTED contracts except where an exact source or bounded observation is separately cited. PR #2513’s documentation merge, historical CleanHUD browser counts and earlier ClassAction source/return trials do not qualify the current combined build, live WAVE, physical phone, cold launch or production. Keep P1–P4 open until the existing implementation and independent QA owners provide the required evidence.

### Fractal views of the same work

**Design contract, reconciled 2026-11-19.** The fractal is a recursive navigation
and composition model: open an entity to inspect its parts, follow a relationship
to another entity, or open a leaf's permitted artifact. The same interaction
repeats at different scales. It does not promise unlimited depth in memory,
infinite resources, or a working implementation of every proposed view.

#### Identity, composition and relationships

A stable tile ID identifies a logical subject. Names, locations, implementations
and evidence can change while that identity remains. A report issue, an adapter,
a FoundUp and a WSP_80 orchestration cube can each have a tile. A visual cube or
container alone has no orchestration authority; only a scoped orchestration
cube carries the contract in [WSP_80](../../../WSP_framework/src/WSP_80_Cube_Level_DAE_Orchestration_Protocol.md).
Manifest registration remains owned by the FoundUp registry. Inventorying a
candidate does not register, deploy or activate it.

The primary containment relation supplies an acyclic browse hierarchy and
direct-entry ancestry. Other relationships cross that hierarchy. A shared
component has one ID even when multiple FoundUps or views refer to it.
Containment does not transfer ownership, execution authority or economic rights.
Real dependency cycles must be recorded and assessed by their owner, not
discarded solely to make a display tree.

| Relationship | Meaning and evidence requirement |
|---|---|
| Contains / member of | Structural placement or declared cube/FoundUp membership; identify the declaring owner. |
| Calls / reads from / depends on | Trace the actual caller, registration, route, data contract or other integration; mark inference and unknowns. |
| Reuses / overlaps | Identify compatible capability and behavior; independent review is needed before recommending consolidation. |
| Runs through / evaluates | Distinguish scaffold, model, harness and evaluator; a declared route is not an observed execution. |
| Produces receipt / verified by | Link the exact run, evidence and verifier, including disagreements and limits. |
| Lifecycle / descendant / economic | Link separately owned stage gates or economic records; no transition or payment is inferred from a tile edge. |

These are semantic requirements, not a new JSON schema. Use the existing
[Fractal Tile Graph schema](../pfmall/schemas/fractal_tile_graph.schema.json),
[projector](../pfmall/fractal_tile_graph.py) and [contract tests](../pfmall/tests/test_fractal_tile_graph.py)
to check which relations a given revision supports. Reuse supported fields and aliases; preserve an
unsupported relation in the audit ledger rather than inventing an accepted API.

#### Inventory and evidence

Account for every discovered candidate, including partial, unintegrated,
documented-only, proposed, archived and inaccessible items. Preserve the
enumeration denominator, exclusions and unresolved identity associations.
The three audit questions are purpose; evidence of functionality and integration;
and use, reuse or overlap. These assessments have separate fields:

| Assessment | What it establishes |
|---|---|
| Functionality | Behavior supported by implementation, a test outcome or an observation in a named environment. |
| Integration | Actual callers, adapters and dependencies, with separate evidence for an observed connection. |
| Availability and execution | Installed, configured, callable, tested, observed running, fixture-only, inaccessible or proposed; statuses may coexist for different environments. |
| Maturity | Venture lifecycle evidence and approved gates; a working module alone does not establish a paying-customer MVP. |
| Priority | Canonical [WSP_15](../../../WSP_framework/src/WSP_15_Module_Prioritization_Scoring_System.md) dimensions and 4–20 score/P0–P4 band. Completeness and any optional Mall rescue ranking are separate. |

A test file proves that a test exists, not that it passed. A passing receipt
is bound to its source and environment, not every later revision. Zero static
imports creates an orphan candidate; dynamic registration, standalone entrypoints
and external consumers still require investigation. Color is a presentation
summary with a legend, not a substitute for these independent assessments or an
access-control decision.

#### Views and work observations

The target 3D build view, 2D Mall field and supported 0102 conversation project
the same identified entities. Co-building, community spaces such as HPC,
portfolio/licensing research, domain markets such as Akiya and WikiTube/media
are views over those entities. An All Mall overview adds a view, not a sixth
independent engine. A view does not prove licensing readiness, property status,
live playback or a worker's availability.

Each artifact reference binds its repository, path and exact source revision,
or a base revision plus recorded overlay digest. The graph/projection revision
identifies the inventory snapshot and stays distinct from source revisions.
A work ID identifies an occurrence; a tile identifies its subject. Their
many-to-many association requires a permitted work order, source change,
receipt or equivalent evidence. A worker label, lease, animation or aggregate
progress count alone cannot identify the changed component.

Pass only permitted focus, actual caller history, work reference and graph
revision to the concierge. Navigation restores the caller across shared edges.
Simulated, stale, unmapped and restricted observations retain those labels.
Public discovery exposes only the permitted published projection; architect
views can expose authorized source, tests, private receipts and roadmap gaps.
Private paths and receipt content must not enter public exports, public search
or history, or unauthorized agent context. Selection and camera motion are navigation. Approved graph
changes require a separate authenticated, revision-checked write path.

The first visualization acceptance path is
`Tools → Benchmark → harness/evaluator → supported module or model/scaffold configuration → run receipt → pinned test/source → Back`.
Use real IDs where evidence exists and expose missing owners/adapters as gaps.
The complementary builder path follows an observed work record to its component
and pinned evidence. The [navigation contract](PFMALL_MALL_NAVIGATION_CONTRACT.md#13-fractal-work-navigation),
[Mall roadmap](../pfmall/ROADMAP.md#fractal-tile-graph-and-agent-work-navigation)
and [Simulator roadmap](../simulator/ROADMAP.md#linking-observed-work-to-mall-tiles)
own acceptance and sequencing.

#### Historical implementation snapshot, 19 November 2026

| Evidence class | Bounded conclusion |
|---|---|
| Inspected repository source | Main `7432d31e5a68544d2bbab6715f02f64b0b5b6f85` contains existing catalog, navigation and cube/work-observation owners. Presence does not establish a live PC route. |
| Reported local work | Carbon's report names commit `121c5066687c5ab7571ef52382e5d9c68494cc36`, a Fractal Tile Graph and local HPC → AutoPost → Back checks. This documentation audit could not retrieve that commit or independently replay its private receipts. |
| Target / specified | Full 2D/3D/conversation graph navigation, evidence-bound builder drill-down, the Tools branch and later authorized co-building. Local media/voice fixtures are not live playback or live Simulator wiring. |

The [documentation audit](https://github.com/FOUNDUPS/Foundups-Agent/blob/dc7c34aa6444aa1fc37de1217f99f0e75e4d2f0b/docs/audits/architecture/PFMALL_FRACTAL_DOCUMENTATION_AUDIT_20261119.md)
retains the source provenance, count discrepancies and next evidence needed.

## 2. Five-layer funnel

```text
DISCOVERY -> WELCOME -> COMMUNITY -> GATE -> INTERIOR
```

| Layer | Surface | Gated? | Wallet needed? | Current maturity |
|---|---|---:|---:|---|
| 1. Discovery | p.fMALL | No | No | Implemented shell/catalog baseline |
| 2. Welcome | FoundUp public surface/PWA | No | No | Per-FoundUp; not universal |
| 3. Community | Discord category + GitHub repository | No | No | Operational pattern |
| 4. Gate | FoundUp PWA + sentinel + wallet proof | Yes | Yes | Target; not implemented generally |
| 5. Interior | FoundUp governed stakeholder surface | Yes | Yes | Target; not implemented generally |

The gate sits between Community and Interior. Discovery, public explanation,
and ordinary community contribution remain open. Economic participation,
governance, privileged data, and protected work require current entitlement.

## 3. Layer definitions

### 3.1 Discovery: p.fMALL

p.fMALL is the mall: a shared Progressive Web App shell for media, FoundUp
catalog discovery, navigation, and bounded presentation controls.

- **Public Play entry.** The target at `play.foundups.com` opens the public Mall
  root. The HPC hostname opens its scoped collection. [Play PR #2483](https://github.com/FOUNDUPS/Foundups-Agent/pull/2483)
  carries the guest-entry candidate. Confirm the final URL and signed-out
  render on the host before recording production acceptance.
- **Access and return.** Guests can browse approved public sources at any
  depth. The owning service checks membership and the requested contribution
  separately. Reading private team material requires both the appropriate
  FoundUp/site team grant and current permission at the source. A gate may
  retain the requested action and return location for the user to review.
  Signing in never submits that action. See the
  [entitlement matrix](FOUNDUPS_ENTITLEMENT_TIERS.md) and
  [navigation contract](PFMALL_MALL_NAVIGATION_CONTRACT.md#13-fractal-work-navigation).
- No wallet is needed for public discovery.
- A visible `Enter FoundUp` affordance is required; gestures are enhancements,
  not the only path.
- The current Red Dog browser plane is a shell-local concierge/presentation
  hook. It is not an authenticated RedDog conversation or worker transport.
- The future resident adapter must leave the browser untrusted and keep model,
  memory, policy, wallet, and execution credentials server-side.

### 3.2 Welcome: public FoundUp surface

The front door explains the mission, current evidence, stage, people, public
content, contribution paths, and community links. A FoundUp may currently use
a dedicated PWA, a public web page, or a truthful GitHub/community fallback.
The architecture does not claim that every FoundUp already has the target PWA.

### 3.3 Community: Discord and GitHub

- GitHub is canonical for code, issues, pull requests, and releases.
- Discord is coordination, discussion, onboarding, and notification.
- Community participation does not prove economic entitlement.
- Human and governed agent contributions are welcome under the same evidence
  and review contracts.

Discord is never the authoritative wallet gate or repository action surface.

### 3.4 Gate: sentinel and wallet proof

The target gate verifies current entitlement before economic participation,
governance, privileged work, or protected data.

- The sentinel greets, explains, routes, and enforces transitions.
- Wallet verification occurs through an authenticated FoundUp service/PWA, not
  through Discord roles or browser-local assertions.
- Denial degrades to the highest public/community capability with a clear path
  forward.
- Any mirrored Discord role follows authoritative entitlement state; it never
  creates that state.

No general production sentinel or stake-gate implementation is claimed today.

### 3.5 Interior: stakeholder operation

The target interior hosts current-stake governance, economic participation,
work assignments, and privileged dashboards. Access is continuously derived
from current authority and is revocable. A FoundUp must not mock or infer these
capabilities from UI state.

## 4. RedDog and the Progressive Web Agent direction

### FoundUps.com member entry and the Fractal Kitchen

The browser and installed PWA open the same FoundUps.com member application.
The VS Code extension is a separate client. Each client can reuse the conversation,
routing and permission contracts while keeping its own UI and session. The
three papers assign navigation and return to the Mall, encounter continuity
to RedDog, and classification and benefit evidence to the Ecosystem. Lick
can restore encounter context within consent. Admission, work claims and
benefit decisions each require their own evidence. [Paper index](../../../WSP_knowledge/docs/Papers/README.md#foundups-architecture-and-research-papers) · [Lick contract](../../../extensions/reddog/docs/REDDOG_LICK_CONNECTION_HANDSHAKE.md)

**Private alpha.** The required sequence for every protected operation is Clerk
session verification, server evidence of invitation redemption and current active
membership, then authorization for the tenant, resource and operation. Additional
participants enter individually. Agent delegation needs a separate scoped grant.
Installation, Lick, an account, a browser flag or a subscription cannot grant
Kitchen access. A future public free tier needs its own admitted capabilities.
Unauthenticated public discovery already has a separate owner. [Member contract](../../../public/member/RED_DOG_DIGITAL_TWIN_CONTRACT.md)

**Host boundary.** Play FoundUps Mall is the alpha consumer of the portable
Fractal Mall Engine. A Kitchen direction records intent. A builder claims work,
returns a revision and evidence, and a separate reviewer checks it before
integration. Only a separately reviewed public artifact can feed the public
player. Private orders and conversation history stay in their source audience.
The [Cloud Run WAVE host](../pfmall/wave_host.py) exposes the Kitchen command
handler with SQLite and PostgreSQL adapters. [Firebase Hosting](../../../firebase.json)
serves the web shell. Neither configuration establishes a running private
Kitchen, a production membership store or an installed-device acceptance result.
The [host roadmap](../pfmall/ROADMAP.md) tracks those gates.

**Local integration.** In the development harness, entering “Teach me …” in
RedDog's Mall search can record a direction through the real WAVE command
handler and open one card per host-supplied public learning object. An
in-memory engine registry validates and projects the package. The existing
Mall grid and document reader render it. A FoundUps.com orientation and a school
subject use the same contract. This preview creates no FoundUp and issues no
worker claim. The test supplies the transport and synthetic identity. [Preview contract](../pfmall/INTERFACE.md#local-reddog-learning-preview)

**Compute.** An authored card can open without inference. For a request that
needs inference, the proposed member service selects a permitted route through
the internal AI Gateway. The service owns credentials, model selection and
budget reservation. No provider key is required in either member client.
The [compute-access specification](../agent_market/docs/COMPUTE_ACCESS_PAYWALL_SPEC.md#reddog-member-compute) defines reset, upgrade, exhaustion and the price hypothesis.

**Target topology.** Each arrow represents a separately scoped interface.

```text
p.fMALL / FoundUp PWA / phone / VSIX
                 |
                 v
RedDog interaction surface
                 |
                 | authenticated request
                 v
Principal-scoped 0102 Digital Twin
                 |
                 +-- scoped Memex and HoloIndex retrieval
                 +-- AI Gateway model selection
                 |
                 | separately authorized work promotion
                 v
OpenClaw supervisor -> WRE work authority -> Hermes / FoundUp DAE workers
```

A Progressive Web App is the installable surface. A **Progressive Web Agent**
is the target composite experience formed when that surface connects to scoped
memory, reasoning, governance, and bounded workers. A manifest, service worker,
or chat widget alone does not make a FoundUp autonomous.

RedDog presents the interaction. The principal-scoped 0102 Digital Twin owns
retrieval, reasoning and orchestration intent. The [dual-loop design](../../../docs/architecture/REDDOG_DUAL_LOOP_COGNITION_ARCHITECTURE.md)
explains their shared context. The [RedDog documentation map](../../../docs/REDDOG_DOCUMENTATION_MAP.md)
identifies the extension interfaces and evidence. An authenticated adapter is
required before the phone Mall can hand a request to a resident service.
Authenticated Mall conversation, durable backend memory and worker dispatch
remain open in the [digital twin contract](../../../public/member/RED_DOG_DIGITAL_TWIN_CONTRACT.md#2-current-pfmall-implementation-truth).
WSP 98 defines the later mesh target. Durable ordering, tenant isolation,
revocation and effect authorization still apply.

### 4.1 One person across independently governed FoundUps

**Target architecture.** A visitor pauses a clip in one FoundUp and asks
whether a paragraph in another supports the speaker's claim. The person can
keep one conversation while each FoundUp controls access to its evidence.
The answer should cite both editions, or explain which comparison could not
be made without disclosing restricted material.

| Owner | Responsibility | Boundary |
|---|---|---|
| Play FoundUps | Display the selected object, HUD, player and return location | Navigation state supplies context only |
| RedDog | Receive the request and present the result to the principal | A visible control grants no execution rights |
| 0102 | Resolve intent, retrieve permitted evidence and plan the comparison | Reasoning depth cannot expand a grant |
| Each FoundUp DAE | Own the venture's context, declared capabilities and verification evidence | A shared worker receives separate assignments for separate scopes |
| OpenClaw and WRE | Supervise admitted intent, then decompose and verify permitted work | A proposed action requires its own admission |
| Overseers and Sentinels | Report system health or a specific boundary decision with evidence | A finding cannot authorize its own repair |

The [Red Dog contract](../../../public/member/RED_DOG_DIGITAL_TWIN_CONTRACT.md)
defines the surface and its current limits. The Mall concierge supports
navigation. Authenticated Mall dispatch and durable continuity across devices
remain implementation work. See [WSP 73](../../../WSP_framework/src/WSP_73_012_Digital_Twin_Architecture.md)
for the principal's Digital Twin and worker boundary. The [WSP 29 Memex addendum](../../../WSP_framework/src/WSP_29_CABR_MEMEX_AUTHORITY_ADDENDUM.md)
binds durable attribution and revocation to the principal-scoped 0102 key.
RedDog identifies the interaction surface in the product contract.

### 4.2 What each FoundUp supplies

[WSP 27](../../../WSP_framework/src/WSP_27_pArtifact_DAE_Architecture.md)
defines the FoundUp as a Decentralized Autonomous Entity (DAE).
[WSP 80](../../../WSP_framework/src/WSP_80_Cube_Level_DAE_Orchestration_Protocol.md)
allows a cube to implement one capability or the whole venture. A DAE brings
together the scoped modules, interfaces, memory, skills, admitted workers,
verification and receipts. A shared host can serve many FoundUps. A tile
does not require a dedicated model or process.

Onboard each FoundUp through its existing manifest and README. Apply the
[FoundUp AI hooks and DAEmon contract](FOUNDUP_AI_HOOKS_AND_DAEMON_SURFACE_CONTRACT.md)
instead of creating a second registry. For each row, record the owner,
permitted inputs and outputs, failure behavior, implementation status and
the evidence for the named revision.

| Existing hook | Question for the owner |
|---|---|
| `get_status` | Which health and readiness facts may this visitor see? |
| `get_context` | Which source, edition and excerpt can this FoundUp provide now? |
| `navigate` | Which local destination and caller position should the shell retain? |
| `launch_capability` | Which declared action is requested, who admits it and how is the outcome verified? |
| Shell handoff and return | How does the result reach the original caller after a switch or interruption? |

Keep the principal's history separate from each FoundUp's Memex. HoloIndex
can locate candidate sources. The source owner determines current access.
A DAEmon reports operational events and health. A status event alone cannot
prove completion of a requested effect.

### 4.3 Cross-FoundUp handoff and oversight

1. Preserve the request, caller, active FoundUp, and each referenced source
   with its revision and anchor. Floating media can have a different owner
   from the open document. Display the destination before a write.
2. Resolve each source under its own current grant. Apply scope before
   ranking or paging. Distinguish a request for a collection from broad text
   search and a filter on the current player queue. If access changed,
   omit the protected content and explain the limit.
3. Return the comparison with source links. Treat a later request to publish
   as a distinct action. Verify its destination, authorization and outcome.
   Reconcile an uncertain receipt before retrying.
4. Restore the permitted view, chapter or clip position. Keep the original
   task identity across a retry. A saved position cannot restore revoked access.

The [overseer design](../../../docs/architecture/FOUNDUPS_AGI_SCHEMA_OVERVIEW.md#overseers-and-sentinels)
assigns monitoring and review to the AI Overseer and specialized Sentinels.
**Proposed governance invariant:** a worker cannot widen its own authority,
change the rules judging its current assignment or approve its own exception.
A policy revision needs a separate accountable decision, reviewable version,
effective date and rollback path. An unresolved conflict holds the affected
action. [WSP 48](../../../WSP_framework/src/WSP_48_Recursive_Self_Improvement_Protocol.md)
describes a future consensus gate. Record current independent review under
[WSP 97](../../../WSP_framework/src/WSP_97_System_Execution_Prompting_Protocol.md)
and the owning workflow.

[WSP 98](../../../WSP_framework/src/WSP_98_FoundUps_Mesh_Native_Architecture_Protocol.md)
describes a future communication mesh.
[WSP 107](../../../WSP_framework/src/WSP_107_Intelligent_Internet_Orchestration_Vision.md)
treats Intelligent Internet (II) as an optional source of compute-benefit
receipts. Neither transport nor receipt grants control over a FoundUp.

### 4.4 Acceptance before claiming integration

Use two synthetic FoundUps, one shared worker and distinct grants. Verify a
permitted comparison and exact return to both sources. Revoke one grant and
repeat from a saved view. Require no restricted excerpt, title or cached
result. Reject a worker's attempt to approve its own exception. Interrupt an
authorized action and replay the request. Verify at most one effect and an
accurate receipt or explicit unknown outcome. Repeat without II evidence.

Record the build, source revisions, permitted scope, expected and observed
results, and independent verifier. Keep source inspection, fixture replay,
hosted behavior and physical-device evidence separate. These are proposed
acceptance checks.

## 5. Entitlement tiers

| Tier | Access | Admission |
|---|---|---|
| Guest | Browse p.fMALL and public media | None |
| Visitor | Enter a public FoundUp surface | Navigation only |
| Community | Join public coordination and contribute | Surface-specific identity |
| Stakeholder | Enter governed economic/interior capabilities | Current wallet/stake proof |
| Operator/Core | Bounded elevated controls | Explicit assigned authority |

Agent participation follows the same scope and receipt rules. Operator-held
wallets remain the current assumption until an agent-native wallet protocol is
separately specified and verified.

## 6. Target repeating unit

Each production FoundUp should eventually compose these seven capabilities:

| Capability | Target |
|---|---|
| p.fMALL listing | Admitted catalog identity and entry route |
| Public surface/PWA | Welcome and public evidence |
| Community | Discord/GitHub contribution path |
| Source authority | Canonical GitHub repository and release lineage |
| Sentinel | Boundary explanation and routing |
| Stake gate | Authenticated entitlement verification |
| Interior | Revocable stakeholder capabilities |

This is a target capability set, not a claim that every FoundUp currently has
seven deployed components. Scale is `NEEDS_VERIFICATION`: tenancy, catalog,
identity, event ordering, wallet, storage, moderation, and worker capacity must
be measured under named deployments. No fixed instance count is guaranteed by
this document.

## 7. Canonical terminology

- **FoundUp:** the venture/outcome unit and, when agentic, the complete DAE
  ecosystem rather than one repository or UI.
- **DAE:** Decentralized or Distributed Autonomous Entity/Ecosystem under WSP
  27. Digital describes its software embodiment; distributive describes the
  intended spreading of agency and benefit.
- **RedDog:** the operator-facing name/persona/surface of the principal-scoped
  0102 Digital Twin.
- **Red God:** the long-horizon metaphor for many RedDogs coordinating through
  governed protocols; it is not a privileged superuser or central authority.
- **p.fMALL:** the shared discovery/interaction platform layer, not itself a
  FoundUp or OpenClaw instance.
- **PWA:** Progressive Web App when describing web technology. Spell out
  Progressive Web Agent when describing the target agentic product.

## 8. Current truth and non-claims

| Claim | State |
|---|---|
| p.fMALL/member PWA discovery shell | Implemented |
| GotJunk and selected FoundUps have PWA-shaped surfaces | Implemented per project, not universal |
| Public/community GitHub and Discord pattern | Operational architecture |
| RedDog VSIX conversation and governed model surface | Implemented, with durable cross-surface continuity still missing |
| Authenticated p.fMALL/phone RedDog adapter | Specified, not implemented |
| General FoundUp sentinel and stake gate | Not implemented |
| General stakeholder interior | Not implemented |
| Universal Progressive Web Agent scaffold | Target, not implemented |
| WSP 98 mesh-native/zero-server deployment | Target, not implemented |
| Fractal graph at reported local `121c50666` | Reported local candidate; not present in inspected main and not independently replayed in this audit |
| Unified 2D/3D/voice graph and Tools → Benchmark walkthrough | Specified; navigation, artifact binding and live execution need separate acceptance |

### 8.1 Interactive tiles and the EDUIT release (9 December 2026)

[EDUIT](https://eduit.org/) now opens a Games catalog. Storytime and Sumo
Phonics are siblings. Storytime offers a narrated story and a rescue activity.
Sumo Phonics asks a child to match a spoken sound to a letter. Both return to
Games. The [release record](../eduit/docs/HISTORY.md#sumo-phonics) links the
original demonstrations and distinguishes the hosted build from this repository.

An **interactive tile** needs to keep a turn in progress. A video can show a
lesson, but the game must wait for a response before deciding what comes next.
For a shared-player implementation, use these acceptance criteria:

1. Open the selected activity in the Mall's single stage. The shell retains
   navigation, history, focus and the parent selection.
2. Present one cue. Let the player replay it, answer by touch or keyboard,
   or use a visual alternative. Retry the same turn on a mismatch.
3. On success, advance once. Allow a restart after completion. Stop pending
   speech and media on exit and restore focus to the selected game.
4. Keep play state local and transient by default. The child needs no account,
   microphone or camera. Keep external explanations in the grown-up area.

The hosted catalog demonstrates this pattern independently. Shared renderer
support, registry admission and return behavior inside the Mall still need
verification under [the shell contract](PFMALL_SHELL_CONTRACT.md). Reuse the
existing Storytime publishing and Kids Episodes production lineage. Check for
an existing identity before registering Sumo Phonics.

### 8.2 Project records and delivery

Each project keeps its own decisions, architecture, review, evidence and
receipts. A child links to its parent. One root queue owns work status. A
worker claims a scoped ticket, checks the source, delivers the change and
records what was actually tested. The root outcome links to that evidence.
A new integration step gets a linked ticket rather than a second project queue.
Keep private records out of web assets and public Git history.

For discovery, distinguish the educational singularity idea from the
data-centre project associated with eSingularity.ai and Yumori.info. Treat
Yumori.me as the Guardian community with local chapters. Its proposed tiles
cover finding a chapter, reviewing local evidence and starting a chapter.
Fukui is the first chapter reference. This mapping does not establish DNS
equivalence, public chapter launches or registry approval.

## 9. Failure modes

- **Community-to-stake gap:** contribution must have a visible, public path to
  entitlement; it cannot be explained only after the gate.
- **Sentinel drift:** the sentinel must route and explain without becoming the
  wallet, policy, repository, or sovereign authority.
- **Browser authority drift:** localStorage, UI state, `postMessage`, and chat
  text cannot create durable identity or effects.
- **FoundUp coupling:** shared p.fMALL/RedDog services must not absorb tenant
  business logic or data ownership.
- **Scale theatre:** target diagrams and user counts are not capacity evidence.
- **Autonomy theatre:** a PWA or AI response is not proof of a DAE capable of
  governed work.

## 10. Document map

| Document | Purpose |
|---|---|
| `FOUNDUPS_MASTER_ARCHITECTURE.md` | Lifecycle, surfaces, identity, and truth boundary |
| [Founder’s Historical Record](FOUNDER_HISTORICAL_RECORD.md) | Founder timeline, former Annex name, public sources and authorized Drive lookup |
| [Mall navigation](PFMALL_MALL_NAVIGATION_CONTRACT.md#13-fractal-work-navigation) | Stable-target drill-down, caller restoration and revision-bound evidence |
| [Mall roadmap](../pfmall/ROADMAP.md#fractal-tile-graph-and-agent-work-navigation) | Census, parallel benchmark sampling, visualization and later reconciliation |
| [Audit benchmark dispatch](../../../docs/operations/RSI_SWARM_DISPATCH.md#fractal-census-and-bounded-comparison--2026-11-19) | Existing scaffold/model/research owners and bounded comparison contracts |
| [Fractal documentation audit](https://github.com/FOUNDUPS/Foundups-Agent/blob/dc7c34aa6444aa1fc37de1217f99f0e75e4d2f0b/docs/audits/architecture/PFMALL_FRACTAL_DOCUMENTATION_AUDIT_20261119.md) | Dated provenance, owner coverage, corrections and unresolved evidence |
| [Discord blueprint](FOUNDUPS_DISCORD_BLUEPRINT.md) | Community server structure |
| [Entitlement tiers](FOUNDUPS_ENTITLEMENT_TIERS.md) | Per-surface entitlement matrix |
| [FoundUp template](FOUNDUP_TEMPLATE.md) | Adding a FoundUp |
| [Mall shell contract](PFMALL_SHELL_CONTRACT.md) | p.fMALL platform boundary |
| [`../pfmall/AUTOPOST_ITEM_CAPTURE_HANDOFF.md`](../pfmall/AUTOPOST_ITEM_CAPTURE_HANDOFF.md) | AutoPost original photos, private item grouping and shared Mall attachment; specification and implementation gates |
| [RedDog Digital Twin contract](../../../public/member/RED_DOG_DIGITAL_TWIN_CONTRACT.md) | RedDog thin-client and authority contract |
| [WSP 73](../../../WSP_framework/src/WSP_73_012_Digital_Twin_Architecture.md) | RedDog/0102 protocol |
| [WSP 98](../../../WSP_framework/src/WSP_98_FoundUps_Mesh_Native_Architecture_Protocol.md) | Federated/mesh target gates |

This document is the canonical FoundUps lifecycle and surface map. Protocols
own governance; module interfaces own current implementation; ModLogs own
history.
