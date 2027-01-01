# Social Media Orchestrator

The [one-shot video campaign route](docs/VIDEO_CAMPAIGN.md) extends the existing
SOCIAL dispatcher with inert preview, exact host admission, official YouTube
long-form upload and durable source/account deduplication. A separately
approved `confirm_disclosure` operation can recover missing write evidence
for one existing private, unscheduled video without uploading again. Separate
approvals can attach English WebVTT and a JPEG thumbnail to that verified
video. If the owner has already made it public, use `attach_public_captions`
or `attach_public_thumbnail` with a separately approved current snapshot.
Keep the original private upload manifest. Use `reconcile_assets` to check
receipts without another write. Verify the served image separately. Other destinations
remain individually held until their transport and permissions are qualified.

## `012` Digital Twin Video Release Announcer (`LinkedIn`, `X`, `Facebook`) — 2026-12-26

`src.facebook_anti_detection_poster`, `src.unified_facebook_interface`, `src.social_tab_adapters`, and `src.video_social_announcer` (wired into `scripts.launch.SocialMediaDAE.run`) announce new YouTube DAE / Video Lab releases across `LinkedIn`, `X` (`Twitter`), and `Facebook` using `012` Digital Twin voice (`WSP 73`) and `HumanBehavior` (`Bezier` curves + `012` burst-cadence typing):

- **Tab-isolated browser safety**: Opens and closes temporary browser tabs (`isolated_browser_tab`) so YouTube Studio's active tab on Chrome `:9222` is never navigated away or closed.
- **LinkedIn & X repairs**: Honors per-call numeric LinkedIn `company_id` (`UnDaoDu = 68706058`, `Move2Japan = 104834798`, `FoundUps = 1263645` in `config/channels_config.json` and `config/channel_routing.json`) and avoids legacy Python 3 binary `encoding="utf-8"` crashes while preferring `publish_verified_x` when X API credentials exist.
- **Facebook Page support (`enable_facebook: true`)**: Supports official Meta Graph Page API (`/{page_id}/feed`) when `FACEBOOK_PAGE_ID_*` / `FACEBOOK_PAGE_TOKEN_*` are configured, falling back to tab-isolated `012` `HumanBehavior` browser posting with centralized duplicate protection (`memory/unified_facebook_history.json`).
- **Release-time announcement queue (`memory/video_social_announcements.json`)**: Queues scheduled video releases until `release_at_iso <= now_utc` (gated by `YT_SOCIAL_ANNOUNCE_LIVE_ENABLED`) so links only go out once public.

The [reusable editorial review cycle](docs/EDITORIAL_REVIEW.md) adds bounded
source/audience/writing/image review and an existing-harness benchmark task
projection. Discover it through `review-publishing`. This local prototype does
not execute critics, schedule posts, publish or demonstrate transferable RSI.

## Publication receipt reconciliation — 2026-11-16

The existing SOCIAL content route accepts `action=reconcile dry_run=true` for
bounded supplied-evidence stage reconciliation. It preserves open releases,
binds source/archive/build/live/channel receipts and emits review plus proposed
memory only. See the [contract](docs/CONTENT_CAMPAIGN.md#publication-reconciliation--2026-11-16).
No publisher, scheduler, service or memory sink is activated by this extension.

## Community/newsletter coordination — 2026-11-15 JST

The existing [campaign skill](skillz/foundup_campaign_operator/SKILLz.md) includes
a reusable [Reddit/Substack workflow](skillz/foundup_campaign_operator/references/community-newsletter-workflow.md).
It reuses the current LinkedIn editorial/ROC and YouTube-index evidence owners.
Develop one manuscript with 012, then track audience-specific derivatives and
separate approval/delivery evidence for LinkedIn, X, YouTube, Reddit, Substack
and other qualified channels. Identity, FoundUp, publication/community and
authority are per-task inputs,
not hardcoded personal values. This is instruction groundwork only: provider
transports, native admission and live publishing remain unqualified. It creates
no second scheduler or database and does not modify the WSP 97 protocol.

The same instruction maps existing Gemini-index evidence to a private,
revision-verified Drive edit, then separately reviewed social/Substack and Mall
handoffs. Two-or-three daily posts is a cap, not a target; actual queue/timezone
and provider state remain required. Private Drive assets never become public
catalog inputs by default, and no Substack transport or automation is activated.

## Source-backed editorial packages — 2026-10-27

`content_orchestrator.prepare_campaign(brief)` and the existing SOCIAL campaign
route now prepare FoundUp-scoped, source-preserving X/LinkedIn drafts and dated
calendar proposals. No publication or scheduler effects are performed. See the
[contract/example](docs/CONTENT_CAMPAIGN.md) and
[Soro comparison and remaining build sequence](docs/audits/SORO_SOCIAL_DAE_AUDIT_20261027.md).

**Domain**: platform_integration  
**Classification**: Social Media Orchestration Service  
**WSP Compliance**: WSP 3, WSP 11, WSP 22, WSP 49

## Purpose

Unified orchestration layer for social media platforms (X/Twitter and LinkedIn) that eliminates redundancy and provides a cohesive interface for cross-platform content management, OAuth coordination, and scheduling.

**Digital Twin POC**: This is the execution layer for the 012 Digital Twin comment pipeline (LinkedIn-first), including comment scheduling and cross-platform routing.

## AntifaFM contextual pilot

The existing SOCIAL route accepts `social campaign antifafm ...` for account
verification, context-aware listener drafts and verified own-account X updates.
The default preview loads no model, credentials, provider or publication ledger;
the outer CLI retains its existing audit behavior. The station drafter reuses
Digital Twin's local model, with explicit draft/skip/review outcomes and no mock
fallback. Replies are draft-only. The prototype starts no service or schedule.
See [the host runbook](docs/ANTIFAFM_CAMPAIGN.md) and
[the API contract](INTERFACE.md#antifafm-campaign-pilot).

## Supervised petitions

The existing [campaign owner](skillz/foundup_campaign_operator/SKILLz.md) includes
a [petition workflow](skillz/foundup_campaign_operator/references/petition-workflow.md),
discoverable as `launch-petition` through Claude/Codex and OpenClaw workspace skills.
It covers evidence, human authentication, platform drafts, consent, email and
distribution receipts. The [petition intake route](docs/PETITION_CAMPAIGN.md)
returns effect-free preview/plans for an existing Change.org or Action Network
public link. Conversation entry supports "RedDog, let's launch a petition ...".
No petition account/publication executor or resident cadence is registered.
Keep campaign-specific copy and personal-trauma evidence in the approved private
campaign record. The [session audit](docs/audits/PETITION_SESSION_AUDIT_20261027.md)
separates merged instruction groundwork, planning and unfinished live integration.

## FoundUp pitch package

The [pitch package instruction](skillz/foundup_pitch_package/SKILLz.md) turns
existing Outcome, Solution and Pain evidence into narration and a matching deck.
Solution retains PoC, Prototype and MVP stages. Canonical Claude discovery and its
generated Codex mirror route to this owner. This local draft skill has no executor,
resident trigger or provider grant; missing audio/video stays explicitly pending.
The [FX delivery plan](../../../docs/architecture/FOUNDUPS_FX_CHAIN_DELIVERY_PLAN_20261025.md)
tracks its publication and the remaining automation dependencies.

## Rotation Flow (YouTube → Scheduling → LinkedIn)

This module sits in the post-YouTube rotation:
1. **YouTube Live Chat**: reply loop completes.
2. **YouTube Studio Comments**: inbox engagement complete.
3. **YouTube Scheduling**: verify all scheduled posts complete.
4. **LinkedIn Digital Twin**: run L0–L3 flow (comment → identity likes → scheduled repost).

This keeps the DAE rotation minimal and deterministic for POC validation.

## Key Features

- **Unified OAuth Management**: Single coordinator for all platform authentication
- **Cross-Platform Content Distribution**: Consistent content formatting across platforms
- **Multi-Stream Handling**: Orchestrates posting for multiple detected streams with priority sequencing
- **Intelligent Scheduling**: Advanced scheduling engine with platform-specific optimizations
- **Natural Language Understanding**: 0102 understands commands like "post in 2 hours" (NEW)
- **Human Scheduling Interface**: 012 can schedule posts for future execution (NEW)
- **Anti-Detection Posting**: Browser automation with human-like behavior
- **Browser Selection**: Automatic browser selection (Chrome for Move2Japan/UnDaoDu, Edge for FoundUps)
- **Channel-to-Platform Mapping**: Maps YouTube channels to correct LinkedIn pages and X accounts
- **Platform Adapters**: Clean abstraction layer for platform-specific implementations
- **WSP Compliance**: Full adherence to WSP standards for modular architecture
- **QWEN Intelligence Integration**: Platform health monitoring and intelligent posting decisions (NEW)
- **Heat Level Management**: Automatic rate limit tracking and cooling periods
- **Pattern Learning**: Learns from successful posts and platform responses
- **Digital Twin Routing**: Accepts Digital Twin drafts/decisions and routes to LinkedIn execution and scheduling

## Scheduler persistence boundary

The existing autonomous scheduler archives typed posting results to JSON and
serializes the complete schedule before shared atomic publication. Save errors
remain logged without caller acknowledgement; restart retry safety and external
delivery are not established. See [the scheduling contract](INTERFACE.md#natural-language-scheduling-0102-mode)
and [the fixed hosted acceptance](tests/README.md#caller-acknowledgement-and-reload-characterization--2026-09-28).

## Architecture

### Refactored Modular Architecture (V021)
The module has been refactored from a monolithic 996-line file into focused, single-responsibility components:

**Core Components** (in `src/core/`):
- `DuplicatePreventionManager`: Duplicate detection with QWEN platform health monitoring and intelligent decisions
- `LiveStatusVerifier`: Stream status verification with 5-minute caching to reduce API calls
- `ChannelConfigurationManager`: Channel configuration and platform account mapping
- `PlatformPostingService`: Platform-specific posting (LinkedIn + X/Twitter) with browser configuration
- `RefactoredPostingOrchestrator`: Clean coordinator with QWEN pre-posting intelligence checks

**Migration Support**:
- `orchestrator_migration.py`: Backward compatibility bridge (drop-in replacement)
- Migration bridge ensures zero breaking changes to existing code

**Legacy Components** (being phased out):
- `SimplePostingOrchestrator`: Original monolithic implementation (996 lines)
- Will be removed once migration is complete

### Integration Points
- X/Twitter module: `modules/platform_integration/x_twitter/`
- LinkedIn modules: Replaces fragmented linkedin_agent, linkedin_scheduler, linkedin_proxy
- AI Intelligence: Content generation via banter_engine
- Infrastructure: OAuth management, logging, compliance

## Dependencies

- Python 3.8+
- asyncio support
- Platform-specific APIs (tweepy, linkedin-api)
- WRE integration for autonomous operations

## Usage

### New Refactored API (Recommended)
```python
from modules.platform_integration.social_media_orchestrator.src.refactored_posting_orchestrator import get_orchestrator

# Get orchestrator instance
orchestrator = get_orchestrator()

# Handle single stream detection event
result = orchestrator.handle_stream_detected(
    video_id='VIDEO_123',
    title='My Live Stream',
    url='https://youtube.com/watch?v=VIDEO_123',
    channel_name='@FoundUps'
)

# Handle multiple streams detected (NEW - WSP 3 compliant)
detected_streams = [
    {'video_id': 'VIDEO_1', 'channel_id': 'UCklMTNnu5POwRmQsg5JJumA', 'channel_name': 'Move2Japan'},
    {'video_id': 'VIDEO_2', 'channel_id': 'UC-LSSlOZwpGIRIYihaz8zCw', 'channel_name': 'UnDaoDu'},
    {'video_id': 'VIDEO_3', 'channel_id': 'UCSNTUXjAgpd4sgWYP0xoJgw', 'channel_name': 'FoundUps'}
]
result = orchestrator.handle_multiple_streams_detected(detected_streams)
# Automatically sorts by priority and handles sequencing
```

### Migration Bridge (Zero Changes Needed)
```python
from modules.platform_integration.social_media_orchestrator.src.orchestrator_migration import handle_stream_detected

# Drop-in replacement - no code changes needed!
result = handle_stream_detected('VIDEO_123', 'My Live Stream', 'https://youtube.com/...', '@FoundUps')
```

### Individual Core Components
```python
from modules.platform_integration.social_media_orchestrator.src.core import (
    DuplicatePreventionManager,
    PlatformPostingService,
    ChannelConfigurationManager
)

# Use components independently
duplicate_mgr = DuplicatePreventionManager()
posting_service = PlatformPostingService()
```

## Refactoring Benefits (V021)

### Before vs After
- **Before**: 996 lines in single monolithic file
- **After**: 1,539 lines across 6 focused modules (better organized + enhanced docs/logging)

### Architecture Improvements
- [OK] **Single Responsibility**: Each module has one clear purpose
- [OK] **Testability**: Easy to write focused unit tests (23+ tests created)
- [OK] **Maintainability**: Changes isolated to specific modules
- [OK] **Reusability**: Components work independently
- [OK] **Debugging**: Issues traced to specific modules
- [OK] **Performance**: 5-minute caching reduces API calls
- [OK] **Browser Config**: Edge for @Foundups, Chrome for @GeozeAi
- [OK] **Migration**: Zero breaking changes with migration bridge

### Enhanced Features
- Duplicate prevention with visual logging indicators and QWEN intelligence
- Live status verification with intelligent caching
- Channel configuration with JSON persistence
- Platform-specific posting with proper browser assignment
- Multi-stream orchestration with priority sequencing
- Automatic channel-to-platform mapping
- Comprehensive error handling and validation
- QWEN platform health monitoring (HEALTHY -> WARMING -> HOT -> OVERHEATED)
- Intelligent posting decisions based on platform heat levels
- Pattern learning from successful posts and rate limits

### Channel-to-Platform Mapping
The orchestrator automatically maps YouTube channels to the correct social media accounts:

| YouTube Channel | Channel ID | LinkedIn Page | X Account | Browser |
|-----------------|------------|---------------|-----------|---------|
| Move2Japan | UCklMTNnu5POwRmQsg5JJumA | GeoZai (104834798) | @Move2Japan | Chrome |
| UnDaoDu | UC-LSSlOZwpGIRIYihaz8zCw | UnDaoDu (165749317) | @Move2Japan | Chrome |
| FoundUps | UCSNTUXjAgpd4sgWYP0xoJgw | FoundUps (1263645) | @Foundups | Edge |

**Posting Priority**: Move2Japan -> UnDaoDu -> FoundUps (15-second delays between posts)

## Documentation

For detailed technical architecture documentation:
- [Duplicate Prevention Database Architecture](docs/DUPLICATE_PREVENTION_DATABASE_ARCHITECTURE.md) - Complete analysis of write-through cache pattern and database integration
- [Vision Enhancement Proposal](docs/VISION_ENHANCEMENT_PROPOSAL.md)
- [Posting Scenarios Map](docs/POSTING_SCENARIOS_MAP.md)
- [LinkedIn URL Fix](docs/LINKEDIN_URL_FIX.md)

## WSP Compliance

- **WSP 3**: Proper domain placement in platform_integration
- **WSP 11**: Complete interface documentation
- **WSP 22**: Comprehensive ModLog maintenance
- **WSP 49**: Full directory structure compliance
- **WSP 50**: Pre-action verification in all operations
- **WSP 72**: Block independence achieved through modularization
- **WSP 87**: HoloIndex navigation entries for all components
## Runtime Control (2026-03-18)
- main.py now registers social_media as a broker-managed runtime with a real stop hook.
- stop social media dae maps to stop_social_media_dae() instead of returning stop_unsupported.
- The cadence wait is interruptible, so stop requests do not sit behind the full sleep interval.
