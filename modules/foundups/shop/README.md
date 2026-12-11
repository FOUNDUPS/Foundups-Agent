# Shop

Shop is the shopping destination in the Fractal Mall. A shopper can browse a member’s item, a neighbor’s GotJunk offer and a local merchant’s products. Members can also build storefronts for merchants. Its project ticker is `SHOP` and its proposed hostname is `shop.foundups.com`. The Kosei local-business study supplies a pilot, and AutoPost supplies candidate merchant and product content for owner review.

## Member journey

A builder proposes a storefront, obtains merchant approval, confirms ownership and pricing, and chooses whether to offer pickup or delivery. The customer selects products, specifies acceptable substitutions and approves the total. A trusted helper may assist with ordering through an accessible phone or web flow. A member may repeat the process in another region with local merchant consent.

## How the earlier Shop work fits

The October 8 Shop Items trial grouped clothing by subtype and showed GetK vehicles through a separate filter in the same Mall. Selecting an item and going back restored the list, filter and scroll position. The local trial at commit `640a702bac` used five synthetic clothing records and one synthetic vehicle. Its files live on `agent/shop-pfmall-trial-20261008` under `public/member/js/mall-items.js` and `public/member/tests/test_mall_items.js`.

The [October AutoPost handoff](../pfmall/AUTOPOST_ITEM_CAPTURE_HANDOFF.md) covers photographing clothing and grouping multiple images into a private item draft. The [GotJunk discovery contract](../pfmall/GOTJUNK_LISTING_READ_SLICE.md) covers evidence required to show an eligible listing. Shop brings these paths into one browse experience.

| What the person wants to do | Who owns the item | What Shop shows |
| --- | --- | --- |
| Offer a jacket photographed with AutoPost | The member confirms the item, terms and intended audience | An approved item with its photos, category and offer terms |
| Give away a chair or offer it for sale from GotJunk | GotJunk retains the offer, availability and pickup workflow | One offer attributed to GotJunk, with the original listing reference |
| Sell a merchant’s groceries or products | The merchant approves products, prices and fulfillment | A storefront and products eligible for pickup or optional delivery |

Reuse the source FoundUp ID and listing ID together as the item identity. If a chair appears in both the GotJunk collection and a Shop search, opening either result should lead to the same offer. Withdrawal, collection or sale should update its availability in both views. Exclude private drafts, pickup addresses and dumping reports from discovery. Public browsing and repeat views generate zero commission. A giveaway has zero merchandise commission. Qualifying settled sales follow the disclosed terms for that offer.

For the first combined fixture, browse a merchant item and a free GotJunk chair, filter for the chair, open it and return to the same position. Withdraw the source offer and verify it disappears from Shop. Repeat with an unapproved photo and a dumping report and verify neither appears. Keep the current GotJunk app and its offline captures available during the trial. Production interoperability is pending.

Try [the prepared-order pickup preview](../ride/preview/index.html?source=shop). Self-pickup keeps the order in Shop. The delivery choice requires requester consent before Ride accepts a transport proposal. The source order ID accompanies the synthetic receipt.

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
