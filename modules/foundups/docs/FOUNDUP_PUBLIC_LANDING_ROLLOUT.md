# Public FoundUp landing rollout

**Status:** Candidate presentation and onboarding contract. Does not establish publication, automatic release, a new social identity, or membership.

## One shell, many front doors

The public landing is `/f/{foundup_id}`. A tenant app or deep link is a separate governed route; the landing is not a replacement runtime. Use the existing [registry](../foundup_registry.json), [public projector](../public_catalog_projector/README.md), and [shared renderer](../../../public/f/index.html). Apply the current [onboarding protocol](FOUNDUP_ONBOARDING_PROTOCOL_PHASE1.md), [web design protocol](../../../WSP_framework/src/WSP_102_FoundUps_Web_Design_Protocol.md), and [namespace contract](../../../WSP_framework/src/WSP_104_FoundUp_Route_Namespace_and_Tenant_Isolation_Protocol.md). Do not add root routes or consume any member catalog.

A Class Action-style page has a distinctive headline, a short problem or promise, an honest stage, and at most one prominent Enter action with a known destination. Shared secondary paths: [Join the community](https://foundups.org/), [FoundUps GitHub Wiki](https://github.com/FOUNDUPS/Foundups-Agent/wiki), [FoundUps LinkedIn](https://www.linkedin.com/company/foundups/), and the [Fractal Mall paper](https://github.com/FOUNDUPS/fractal-mall). Use an approved FoundUp repository when one exists, without replacing the shared Wiki. Keep all contribution actions behind the existing admission and authorization checks. Companies interested in partnership use a distinct route when published; neither community access nor filling a form grants membership.

## Release gates

| State | Landing and Enter |
| --- | --- |
| Approved public read surface | Show approved public copy. Link to an existing authorized read or app entry only after signed-out verification. |
| Public test with invite/admission | Label it a test and preserve the current gate. Do not substitute a raw runtime origin. |
| Public project information, no verified app | Link to the project or public paper. Do not imply that a PWA is installable. |
| Not in the public projection, draft, hidden, unsafe or no verified destination | Keep the page or registration in review; no index entry, production URL cutover, or invented Enter link. |

For an already live PWA where the vanity domain should become the front door, review the canonical domain, existing ingress, app/deep paths, manifest ID/start URL, service-worker scope, signed-in return, existing Home Screen relaunch and rollback before proposing the switch. Preserve installed launches. Do not create a second app or cross-origin redirect by default.

## Inside the Mall: proposal, not implemented here

Use a per-FoundUp, versioned welcome shown on the first deliberate tile selection. Dismiss or Enter resumes the exact selected FoundUp and preserves Back, Dock, saved clip position, reading state, and focus. Later ordinary tile selections open the product directly. Keep an About action for rediscovery; direct links, auth callbacks and Home Screen restores must not be intercepted. Prefer browser-local preference without account markers or tracking; missing storage never blocks entry. Keep this owned by the shared navigation contract, not the public catalog or each skin.

## Social and Wiki path

Use FoundUps' existing LinkedIn Page by default. [Showcase Pages](https://www.linkedin.com/help/linkedin/answer/a566157) make an ongoing initiative followable but do not support employee association. For a genuinely separate organization, review a regular Page and [LinkedIn affiliation](https://www.linkedin.com/help/linkedin/answer/a545807) instead of assuming it is a sub-profile. Contributors can list an actual role on the parent Page with the initiative in their description; followers and community participants are not employees. Reuse the existing FoundUps LinkedIn operator and verify parent authority, name, link and owner before proposing creation. Keep Discord access and LinkedIn following separate from membership.

In the [existing launch Wiki page](https://github.com/FOUNDUPS/Foundups-Agent/wiki/How-to-Launch-a-FoundUp), add a short portal checklist that points back to this canonical runbook rather than copying the registry or publishing private deployment evidence. The [landing skill](../public_catalog_projector/skillz/foundup_public_landing/SKILLz.md) reuses this checklist.

## Verification receipt

Pin the source and target release. Verify at desktop and two phone widths: correct heading; readable page while signed out; community, wiki, and LinkedIn targets; Enter label and safe destination; Back and focus; no broken links or private data. For a live-origin change additionally test real device, real sign-in when authorized, old and new deep links, existing installed PWA and rollback. Match the served revision and confirm expected signed-out behavior. A committed roster, a mockup and a passing browser harness do not establish live release.
