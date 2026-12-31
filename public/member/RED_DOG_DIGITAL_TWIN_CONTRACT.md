# Red Dog Digital Twin Contract

**Version**: 1.2.0
**Status**: Active identity and surface contract; authenticated PFMall transport is specified, not implemented
**Last updated**: 2026-11-20 (bounded public guest prototype; authenticated transport status unchanged)

**Vision:** `docs/REDDOG_OUTCOME_VISION.md` defines the Red Dog north-star outcome. This contract defines current identity, authority, surface, and implementation truth; where the two differ, the difference is roadmap work rather than license to overstate current capability.

## 1. Canonical identity

RedDog is the lightweight, low-latency interaction, exchange, and attention
surface through which 012 communicates with a principal-scoped 0102 Digital
Twin. RedDog is not 0102. RedDog owns conversational immediacy and presentation;
0102 owns deep cognition, retrieval, reasoning, and orchestration. They form
one continuous relationship without becoming competing assistants or one
identity. RedDog services may host the relationship's runtime, and a
principal-scoped OpenClaw runtime may supervise admitted execution behind it.
This preserves the original personal-agent direction without claiming that the
browser shell is the runtime or that one OpenClaw process owns identity or
policy.

| Component | Canonical responsibility |
|---|---|
| RedDog | Fast human-facing interaction, exchange, and attention surface; no deep-worker or effect authority. |
| 0102 | Principal-scoped Digital Twin for deep cognition, reasoning, retrieval, and orchestration intent; no sovereign or implicit effect authority. |
| RedDog services | Authenticated conversation, session, model, memory-adapter, transport, and receipt hosts. A service is not the complete RedDog identity. |
| PFMall shell | Thin presentation client for RedDog. It may emit authenticated requests and display replies or receipts after the resident adapter exists. |
| OpenClaw | Principal-scoped 0102 execution/runtime layer, channel gateway, and work supervisor behind RedDog. It does not independently widen RedDog policy or effect authority. |
| WRE | Work decomposition, repository/process authority, verification, and recursive learning for admitted work orders. |
| Hermes | Bounded delegated leaf-worker/scaffolding runtime. It is not policy, repository, or conversation authority. |
| AgentDB | Durable conversation/event ordering, proposal provenance, replay protection, and receipt references. Browser storage is never authoritative for these records. |

RedDog remains a companion-facing product, but personality cannot expand its
authority. 012 remains sovereign. Model output is untrusted text and cannot
authorize work.

## 2. Current PFMall implementation truth

FoundUps.com in the browser and its installed PWA share one member shell.
The VS Code extension remains a separate host. For the private alpha, Clerk
authentication must be followed by server-verified invitation redemption,
active membership and a resource-scoped grant on protected requests. The
future public allowance and a paid upgrade buy compute only. See the
[architecture and access decision](../../modules/foundups/docs/FOUNDUPS_MASTER_ARCHITECTURE.md#foundupscom-member-entry-and-the-fractal-kitchen).

At the audited revision, [member entry](index.html) reads a Firestore profile
for presentation. The [WAVE host](../../modules/foundups/pfmall/wave_host.py)
verifies a Clerk session and looks up a principal role in server policy.
Neither observation proves atomic invitation redemption or current membership
on every protected operation. Hosted acceptance needs a redeemed active
member admitted and a registered account without redemption, an invalid or
replayed invitation, a revoked member and a foreign tenant all denied.
Run those cases for both browser and installed entry with the same backend.

The [local learning preview](../../modules/foundups/pfmall/INTERFACE.md#local-reddog-learning-preview)
connects the existing Mall search input to the Kitchen command handler and
the portable player graph in an explicitly bound development harness.
The hosted member shell still needs its admitted transport.

The current member shell implements one unified Red Dog/account concierge
surface through `account-concierge.js` and `window.redDog`. It provides shell
navigation, identity display, FoundUp context, invites, search, and
recommendations.

The following are **not currently implemented** in PFMall:

- an authenticated RedDog conversation transport;
- authenticated backend inference or durable conversation memory;
- OpenClaw, WRE, or Hermes dispatch;
- compute accounting, wallet authority, or capability tiers;
- action authorization or execution.

The existing `reddog:command` browser event is a presentation hook only. It is
not an authenticated AI transport and must not be upgraded into one by adding
secrets, authority, or durable state to the browser.

The specified [fractal navigation contract](../../modules/foundups/docs/PFMALL_MALL_NAVIGATION_CONTRACT.md#13-fractal-work-navigation)
adds a permitted tile focus, caller history, graph revision and optional
work/artifact binding to future contextual navigation. Those fields describe
the required context; they do not establish an installed voice adapter,
automatic synchronization between separate chats, or authority to dispatch
OpenClaw/Hermes/WRE. The [dated audit](../../docs/audits/architecture/PFMALL_FRACTAL_DOCUMENTATION_AUDIT_20261119.md)
separates copied PC reports from independently observed behavior.

### HPC prototype and hosting evidence (2026-11-20)

HPC is the first Mall context for this prototype. A visitor should be able to
ask about the selected FoundUp, see the guest limit and find the existing
account entry. Membership can unlock member presentation after verification.
The member account, any future paid compute allowance, and a signed work order
are three separate decisions. Buying more turns cannot authorize an edit.

The Mall hosts the [RedDog extension's focus component](../../extensions/reddog/ARCHITECTURE.md#fractal-mall-focus-front)
inside its existing guest dialog. The editor and Mall render the same code,
not two copies of conversational state. Staging a question does not send it
and does not establish a graph revision or permission to perform work.

The FoundUps.com landing page served a chat widget targeting
`https://chat-3wqfxfmvuq-uc.a.run.app` on November 20. Its source sends
`message` and a browser-generated `sessionId`. Firebase Hosting serves the
`foundupscom` site. There is no RedDog API rewrite in the tracked
[hosting configuration](../../firebase.json). The public page establishes the
client destination only. A read-only Firebase inventory on November 20 also
confirmed an ACTIVE Functions v2 `chat` function (Node.js 20, us-central1)
in project `gen-lang-client-0061781628`. This identifies an existing cloud
host, not the model serving that widget or a deployment of the new guest gate.

Build and test the new guest conversation through the existing
[public admission suite](../../modules/communication/moltbot_bridge/tests/public_surface/README.md).
For a cloud staging deployment, use a separately addressable service in the
existing Firebase/Cloud Run environment. Route only the guest API through a
[Hosting rewrite](https://firebase.google.com/docs/hosting/cloud-run) after
the deployment owner verifies its revision, server-held OpenRouter configuration,
trusted ingress, and shared budget store. Cloud Run's writable container
filesystem is ephemeral. A SQLite file on each instance would reset allowances
on restart and multiply them across replicas. The existing AgentDB gate needs
durable, transactional accounting and verified host fencing before that cutover.
See the [public host contract](../../extensions/reddog/docs/REDDOG_PUBLIC_SURFACE_ADMISSION.md)
and the [Cloud Run runtime contract](https://docs.cloud.google.com/run/docs/container-contract#filesystem).

Only public catalog information for the selected tile can enter guest context.
The graph owner controls publication of the public projection. Architect tiles,
private socket metadata, principal Memex records and unpublished local graphs
are outside the guest scope. The [navigation contract](../../modules/foundups/docs/PFMALL_MALL_NAVIGATION_CONTRACT.md#13-fractal-work-navigation)
owns graph identity and caller restoration.

Listening should be quiet by default. Spoken acknowledgments require an explicit
presentation preference. Silence while someone speaks, microphone capture,
search dictation and delivery of a substantive reply are independent. A listening
indicator requires an actual input event. Ending voice leaves the written work
thread available wherever a verified conversation binding exists.

## 3. Target hybrid topology

```text
PFMall / phone / VSIX thin clients
              |
              | authenticated request + session/event id
              v
Resident RedDog surface + 0102 cognition services
              |
              | proposal-only boundary
              v
OpenClaw resident work supervisor
              |
              v
WRE execution/effect authority
              |
              v
Hermes / FoundUp DAE workers
```

The phone emits to the resident hub; it does not need to host OpenClaw or the
full RedDog runtime. Optional on-device inference may later handle disposable,
zero-authority presentation tasks, but it cannot become the source of memory,
policy, receipts, or execution authority.

## 4. Conversation and effect contract

Every turn has three independent axes:

- interaction intent: `CHAT`, `RESEARCH`, `PROPOSE`, `AUTHORIZE`, `STATUS`, or
  `CANCEL`;
- reasoning depth: `FAST`, `CRITIC`, or `PANEL`;
- effect ceiling: `NONE`, `READ_ONLY`, `PROPOSAL`, or, only outside the
  conversation classifier, separately authorized bounded execution.

Unknown or ambiguous text defaults to `CHAT / FAST / NONE`. Risk may increase
reasoning depth, never effect authority. Chat remains foreground and must not
depend on HoloIndex health. Authorization and cancellation require a fresh
authenticated authority bound to an existing proposal or job; conversational
phrases such as "do it" do not create that binding.

## 5. Scale and durability

The first deployment may use one resident RedDog host. The client and worker
contracts must nevertheless remain stateless so they can scale horizontally
behind the same authenticated adapter. AgentDB owns compare-and-swap event
ordering, idempotency, proposal provenance, replay protection, and receipt
references. A future multi-host deployment may replace its physical store
with PostgreSQL or another shared event store without changing the client
contract.

Isolation is logical per principal, session, FoundUp, and workspace; it does
not require one physical OpenClaw process per person. WSP 98's mesh/zero-server
direction remains a target architecture, not a claim about this resident-hub
phase. A mesh deployment must first reconcile shared ordering and authority
proof rather than moving them into clients.

Raw conversation history, credentials, private model context, and work
authority must not be persisted in `localStorage`. Shell-local UI preferences
and non-sensitive navigation state may continue using browser storage under
their existing contracts.

## 6. Capability progression

Capability labels such as dormant, awake, active, or empowered are product
presentation concepts only until backed by authenticated compute and policy
receipts. They must not be mocked as real authority.

| Capability | Admission requirement |
|---|---|
| Conversation | Authenticated resident adapter and zero-authority foreground response. |
| Read-only research | Explicit read-only ceiling, bounded retrieval, and evidence receipt. |
| Proposal | Durable proposal provenance and no execution side effect. |
| Action | Separate authenticated authorization, current policy admission, bounded work order, and execution receipt. |

Voice, durable personalized memory, compute economics, wallet operations, and
PFMall action execution remain future transactions with their own threat model
and acceptance gates.

## 7. Surface requirements

- Mall and FoundUp entry reuse one RedDog surface and one principal-scoped conversation relationship.
- Reconnects resume only from server-authoritative event order; the browser
  cannot invent or reorder acknowledged work.
- Replies distinguish chat, research evidence, proposal, authorization state,
  and execution receipts.
- A disconnected or unhealthy hub leaves shell browsing usable and reports the
  RedDog capability as unavailable; it never silently falls back to browser
  authority.
- OpenClaw and Hermes implementation names may appear in audit details, while
  RedDog remains the continuous fast surface and 0102 remains the deep Digital
  Twin behind it.

## 8. Phase gates

1. **Implemented in the RedDog VSIX**: deterministic conversation-plane policy,
   zero-effect foreground chat, shared Python/JavaScript vectors, governed
   model routing, and session-local presentation. Raw provider history is
   discarded; durable cross-session continuity is not implemented.
2. **Specified, not implemented in PFMall**: authenticated thin-client adapter,
   durable session/event continuity, and resident reply streaming.
3. **Blocked pending separate proof**: durable personalized memory, voice,
   automatic async research dispatch, and any action promotion or execution.

The detailed Phase 1 authority and scaling decision is maintained in
`docs/audits/architecture/REDDOG_DIGITAL_TWIN_CONVERSATION_PLANE_PHASE1.md`.

**RedDog barks `O!F`, but a bark is never an authorization receipt.**
