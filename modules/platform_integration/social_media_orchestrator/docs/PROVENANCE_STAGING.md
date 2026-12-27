# Local provenance staging decision — 2026-12-27

Baseline: `8b2e5f674d8c3295820c33d38b27dc55f7247f6a`.
Scope: offline implementation candidate; no provider, editorial or rollout admission.

## Existing owners and reuse

| Source | Observed contract and decision |
|---|---|
| `scripts/launch.py`, `SocialMediaDAE.run` | Existing social cadence; append one injected, lowest-priority local stage after announcements/skills. No second resident loop. |
| `src/video_social_announcer.py` | Existing release-time JSON queue and outward LinkedIn/X/Facebook dispatcher. Its low-level single dispatcher has no live-flag guard. New staging never calls it. |
| `src/core/publication_store.py` | Existing SQLite X publication receipts and unknown-outcome fence. Preserve that owner; the new table records local drafts, not X publication or approval. |
| `src/social_tab_adapters.py` | Real tab-isolated LinkedIn/X paths. Reuse only after separately qualified transport admission; tab isolation does not prove idle or authority. |
| `skillz/foundup_campaign_operator/references/community-newsletter-workflow.md` | Reddit/Substack instruction and handoff only. No qualified Reddit/Substack transport exists in this candidate. |
| `src/content/publication_reconciliation.py` | Advisory evidence reconciliation, not authenticated provider readback or publication authority. |
| `livechat/src/auto_moderator_dae.py` | Comments-first depends on `YT_WSP15_COMMENTS_FIRST` (default false); scheduling must settle before indexing. Do not claim unconditional comment priority. |
| `youtube_shorts_scheduler/src/video_lab_daily_feeder.py` | Default-off feeder with separate eligibility/quota lineage. Unchanged. |
| `livechat/src/multi_channel_coordinator.py` | Parallel legacy orchestration, unchanged. Its rotation breadcrumb is not an idle lease. |
| `foundups_selenium/src/human_behavior.py`, `get_012_behavior` | Existing interaction-cadence alias, not identity, approval or idle proof. No browser opened here. |

Paths in the last four rows are relative to `modules/communication` or
`modules/platform_integration` as named. Actual runtime owners and existing
YouTube work remain unchanged. This candidate modifies only the social owner.

## Implemented offline contracts

`PublicSanitizer` rejects rather than redacts. It checks keys and values,
normalizes bounded encodings, rejects controls, contacts, private source hosts,
known private identifiers, unsupported HTML/schemes and links outside an exact
canonical HTTPS allowlist. Error codes contain no rejected input. This is an
admission filter, not a proof that prose is true or that every identifier is
public: supply the private identifier deny set and obtain editorial review.

`synthesize` deterministically formats supplied evidence into Substack and Reddit
review derivatives. All three epistemic classes, monetary-system qualifier,
rebuttal and causality boundary are mandatory. The packet digest binds the exact
canonical input. A label supplied by a caller is not independent verification.
Synthetic fixtures contain no actual historical correspondence or assets.

`PublishingRotation` stages only local SQLite JSON. A destination plus content
digest has an atomic uniqueness fence. Unknown downstream outcomes remain HELD;
there is no provider create or approval/publish transition method. Local staging
caps and cooldowns are not provider quotas. `provider_url` stays null.

The environment switch `REDDOG_PUBLISHING_ROTATION` is off by default. Even when
true, absent injected dependencies return HELD. A staging attempt requires fresh
(up to five seconds), exact `youtube_studio` resource/owner proof with explicit
false P0/comments/scheduling/indexing, plus no STOP_SOCIAL_AUTOMATION or cancel.
It rechecks after formatting, between platforms and before commit; a newly busy
signal rolls back the whole local bundle. A ten-second elapsed bound prevents
late commits, but cannot interrupt arbitrary blocking callbacks. Inject only
bounded effect-free jobs/probes; no production activity adapter is qualified.

## Remaining gates

- Private working copy is HELD for source, rights and exact-copy editorial review;
  the supplied figure has not been exported or included.
- No Reddit/Substack API, ToS, subreddit rules, identity or transport qualification.
- No production P0 activity lease, asynchronous cancellation settlement or live
  provider timeout is established by synchronous synthetic tests.
- Exact principal editorial signoff, destination-specific permission/rules,
  unchanged approved copy and no current hold are necessary future gates. This
  candidate exposes no live executor, regardless of flags or ledger state.
- Independent exact-candidate review, hosted CI, full secret scan and any exact
  manifest digest-binding renewal remain separate release requirements.

## Verification

Run the synthetic selection documented in `tests/README.md`. It denies application
socket connections and provider resolution; Windows asyncio's own private local
control socket is initialized before the guard. The entrypoint fixture replaces
old announcement dispatch before lazy import and bypasses the real trigger
constructor. No resident process, browser, capture, provider or external draft is
started. Fixed `youtube_repair_offline.py` selections separately test unchanged
YouTube priority contracts in credential-free child processes.

## Provider-effect separation (source checked 2026-12-27)

Substack autosaves editor drafts remotely; default publication also sends email
and app inbox notifications. A local file is the only draft effect admitted by
this candidate. Provider draft creation, web publication and subscriber delivery
are three separate future effects. Subscriber send remains independently denied.
See [Substack official editor contract](https://support.substack.com/hc/en-us/articles/360037831771-How-do-I-publish-a-new-post-on-Substack).

Reddit requires transparent registered apps and explicit approved access/use.
Use Devvit or an expressly approved outside use case; do not use browser bypass,
deceptive behavior simulation or duplicate cross-subreddit automation. Existing
HumanBehavior reuse is not an exemption. See the [Responsible Builder Policy](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy).

Any future transport admission must bind exact destination, content hash, effect
type, approval revision and provider authorization. Edits or destination changes
invalidate it; unknown effects permit readback only. These bindings are deferred,
not claimed implemented by a local state enum. This candidate has no provider
adapter, authenticated editor or approval-to-execution caller. No production flag
can enable remote drafts, web publication or subscriber notification through it.

The backend manifest generator --write/--check reproduces the unchanged 1528-file
bridge closure and its canonical digest. SocialMediaDAE launch is outside that
bridge closure; no manifest or compatibility constant change is required here.
The canonical test registry adds only the new synthetic program.
