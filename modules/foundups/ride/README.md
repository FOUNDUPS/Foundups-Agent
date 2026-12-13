# Ride

Ride is an incubating FoundUp for local passenger coordination. A member can propose a neighborhood service in their Fractal Mall. The proposed hostname is `ride.foundups.com` and the project ticker is `RIDE`.

## Offline pickup preview

Open [Arrange a pickup](preview/index.html) locally. Choose a passenger ride, a GotJunk item or an optional Shop delivery. The query parameter `source` accepts `ride`, `gotjunk` or `shop`. A refresh clears the fictional job and bids.

For GotJunk, the owner approves sharing a sample chair image and its district. A mover can quote transport while the owner keeps the chair, or propose taking ownership on handoff. A transfer quote records two independent whole-yen amounts: a hauling fee from the owner to the operator, and an item price from the operator to the owner. A gift has both amounts set to zero. The requester selects one quote, the selected operator confirms pickup, and the requester confirms completion. The receipt repeats the accepted terms and records zero charged. For Shop, keeping self-pickup creates no delivery request.

The browser page uses synthetic identities and an in-memory state machine. It has no authenticated roles, durable receipts, live orders, uploaded photographs or precise addresses. Before live work, the source must authorize the order, pickup photo, owner, audience and handoff. Implement authenticated role checks, durable concurrency, incident handling and applicable passenger or goods approvals in their owning services.

Run `node --test modules/foundups/ride/tests/pickup.test.cjs` from the repository root.

## Member journey

A rider requests a pickup and can ask a trusted helper or dispatcher to book. A locally approved operator accepts the request. The rider receives driver and vehicle details and can confirm the pickup, cancel, or report a problem. Availability, service area, accessibility requirements and time of request govern matching. Tipping history, willingness to pay and payment amounts have no effect on visibility, priority or future service.

## First pilot

Use fictional trips and simulated operators. The first pilot assumes free rides with tipping disabled. Test cancellation, missed pickup, accessible-vehicle matching, capacity limits, incident escalation and deletion of trip details. FoundUps membership establishes access to the planning tools. Local approvals govern drivers, vehicles and real rides.

Before carrying passengers in Japan, the organizer needs a written operating classification for the local service and confirmation of driver eligibility, vehicle use and insurance. Review voluntary gifts, suggested amounts, cost reimbursement, sponsorship, subscriptions and token rewards as distinct funding arrangements. Check which expenses and calculations the local authority accepts. Any authorized reimbursements need receipts, payer attribution and a duplicate-payment check. See [MLIT guidance](https://www.mlit.go.jp/sogoseisaku/transport/content/001880928.pdf#page=48) and [MLIT passenger transport procedures](https://www.mlit.go.jp/jidosha/jidosha_tk3_000044.html).

## Interfaces and release

Ride owns passenger and item pickup coordination and the transport consent state. GetK owns vehicle-marketplace intake. Shop owns goods orders and the decision to request transport. GotJunk owns listing approval and item ownership. Use the [manifest](foundup_manifest.json) for build gates. A release requires operator approval, insurance evidence, privacy and accessibility review, funded support and an exercised incident procedure.

## Route Namespace

The manifest reserves `/f/ride` for future Mall integration.

## App Mount

The incubating service has no app mount. The introductory document is available in the project Kitchen.

## AI Capability Hooks

The manifest declares empty capability and agent-route lists. Document driver consent and simulated dispatch outcomes.

## DAEmon Outputs

The design phase produces synthetic pilot evidence. Real-time operator or merchant telemetry requires a separate implementation review.

## Data / Telemetry Namespace

The manifest reserves `idb_ride`. Keep synthetic fixtures free of direct identifiers.

## WSP References

WSP 91 governs runtime observability. WSP 104 governs route and data namespaces. The [FoundUp surface contract](../docs/FOUNDUP_AI_HOOKS_AND_DAEMON_SURFACE_CONTRACT.md) defines the integration review.
