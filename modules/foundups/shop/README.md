# Shop

Shop lets FoundUps members build merchant storefronts in their Fractal Mall. Its project ticker is `SHOP` and its proposed hostname is `shop.foundups.com`. The Kosei local-business study supplies a pilot, and AutoPost supplies candidate merchant and product content for owner review.

## Member journey

A builder proposes a storefront, obtains merchant approval, confirms ownership and pricing, and chooses whether to offer pickup or delivery. The customer selects products, specifies acceptable substitutions and approves the total. A trusted helper may assist with ordering through an accessible phone or web flow. A member may repeat the process in another region with local merchant consent.

## First pilot

Use a fictitious merchant, catalog, checkout, courier and payment receipt. Begin with store-prepared pickup. Model grocery delivery separately, including failed handoff, substitution refusal, cancellation, duplicate callbacks and refund of unused authorization. Show the delivery price and operator compensation before confirmation. Protect order and delivery addresses. Review food handling, merchant terms, payment authorization, refunds and courier coverage before enabling a real order.

## Economics and ownership

One proposed plan charges a one-time setup fee and a 20% commission on settled store sales. An illustrative 80/20 split of that commission gives the builder 16 and FoundUps 4 per 100 of qualifying sales, before costs. Record processing, refunds, setup, support, delivery receipts and operator costs separately. Lifetime support obligations and the allocation of payment processing remain open. Locale, capacity, terms and funded unit economics need validation before launch.

Shop reuses Fractal Mall commerce and owner-approved AutoPost drafts. Kosei retains its local modernization work. Ride owns passenger transportation. Use the [manifest](foundup_manifest.json) for declarative build gates.

## Route Namespace

The manifest reserves `/f/shop` for future Mall integration.

## App Mount

The incubating service has no app mount. The introductory document is available in the project Kitchen.

## AI Capability Hooks

The manifest declares empty capability and agent-route lists. Document merchant approval and simulated checkout outcomes.

## DAEmon Outputs

The design phase produces synthetic pilot evidence. Real-time operator or merchant telemetry requires a separate implementation review.

## Data / Telemetry Namespace

The manifest reserves `idb_shop`. Keep synthetic fixtures free of direct identifiers.

## WSP References

WSP 91 governs runtime observability. WSP 104 governs route and data namespaces. The [FoundUp surface contract](../docs/FOUNDUP_AI_HOOKS_AND_DAEMON_SURFACE_CONTRACT.md) defines the integration review.
