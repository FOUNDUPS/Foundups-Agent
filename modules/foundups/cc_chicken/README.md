# Chuck Chuck Chickens

Can one neighborhood cover the full cost of a weekly egg route? This proposed
FoundUp pools recorded eggs from small coops and offers hosts half-price cartons.
The example uses three hens per coop as a scenario limit, not a legal entitlement.
A low price can hide the cost of volunteers, supplies or delivery.

Run `python -m modules.foundups.cc_chicken` from the repository root.
The synthetic route sells two regular cartons at $6 and one host carton at $3.
Five costs total $14.50, leaving $0.50 before any unmodeled expenses.
This is a calculation, not evidence of stores, sales or customer demand.

Use anonymous demo labels. No accounts, payments, personal records, live care
assignments or token issuance. See [contracts](INTERFACE.md) and [gates](ROADMAP.md).

Serve public/ on localhost and open /overview/ for the project card. The ten-slide story lives under /overview/chuck-chuck-chickens/ and the local planner under app/. The planner rounds fractional cents up. Reloading clears activity. Verified costs and a reviewed pilot are still required.

## Route Namespace

The manifest reserves `/f/cc_chicken` under WSP 104 (`routing_prefix`). Landing `/f/cc_chicken` and app mount `/f/cc_chicken/app` remain declarative reservations while the local static preview lives at `/overview/chuck-chuck-chickens/` and `/overview/chuck-chuck-chickens/app/`.

## App Mount

Declared shell mount is `/f/cc_chicken/app` (`entry_url`: `/overview/chuck-chuck-chickens/app/`). Shared Fractal Mall runtime registration remains disabled (`launch_readiness`: `discoverable_only`, `build_ready`: `false`).

## AI Capability Hooks

The manifest declares `capabilities: ["offline"]` and `agent_routes: ["openclaw_query"]`. Minimum semantic hooks (`get_status`, `get_context`, `navigate`, `launch_capability`, shell handoff/return) are planned / not implemented; dry-run simulation runs via `python -m modules.foundups.cc_chicken`.

## DAEmon Outputs

The local simulation emits synthetic JSON snapshots (`demo`, `loose_eggs`, `rotation`, `ledger`) without live daemon telemetry. Runtime health status, last action, error state, recommended next action, queue state, and scoped telemetry follow WSP 91 once admitted.

## Data / Telemetry Namespace

The manifest reserves `idb_cc_chicken` under WSP 104 tenant isolation. Synthetic fixtures and offline planner state use no accounts, PII, or cross-tenant storage.

## WSP References

WSP 91 governs runtime observability. WSP 104 governs route and data namespaces. See [FOUNDUP_AI_HOOKS_AND_DAEMON_SURFACE_CONTRACT.md](../docs/FOUNDUP_AI_HOOKS_AND_DAEMON_SURFACE_CONTRACT.md) for the FoundUp-local surface contract.
