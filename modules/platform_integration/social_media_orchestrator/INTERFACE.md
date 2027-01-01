# INTERFACE (WSP 11)

## Module: Social Media Orchestrator
**Domain**: platform_integration  
**Classification**: Social Media Orchestration Service  
**WSP Compliance**: WSP 3, WSP 11, WSP 22, WSP 49, WSP 42

## Public API

### Source-bound video campaigns

`src.content.video_campaign.execute_video_campaign(params)` is routed by existing
`social campaign video_launch`. [VIDEO_CAMPAIGN.md](docs/VIDEO_CAMPAIGN.md)
defines the manifest, admissions and receipts for preview, execute, reconcile
and separately approved `confirm_disclosure`. `PublicationStore.campaign_lookup`,
`campaign_claim` and `campaign_begin` own the durable asset/account binding.
`campaign_record_upload` binds the returned ID and disclosure echo.
`campaign_begin_disclosure` and `campaign_record_disclosure` admit one
status-only confirmation and retain its response on the same row.
`campaign_observe` can record readback but cannot assign an ID or a write echo.
`attach_captions`, `attach_thumbnail` and `reconcile_assets` keep the original
manifest. `campaign_asset_lookup`, `campaign_begin_asset` and
`campaign_asset_observe` bind separate action attempts and acknowledgments to
the verified private upload in the same database.
`attach_public_captions` and `attach_public_thumbnail` require distinct
host-only approval of the already-public video's current copy and status.
They share the private operations' single-attempt keys and preserve the
original upload receipt. `reconcile_assets` uses the recorded context.
Public thumbnail acknowledgment verifies metadata and still requires a
separate served-image check.
No new daemon or provider credential interface is introduced.

### `012` Digital Twin Video Social Announcer & Unified Facebook Interface (`S11`, 2026-12-26)

- **`UnifiedFacebookInterface` (`src/unified_facebook_interface.py`) & `AntiDetectionFacebook` (`src/facebook_anti_detection_poster.py`)**:
  - `await UnifiedFacebookInterface().post_to_facebook(FacebookPostRequest(...)) -> FacebookPostResult`: deduplicates per `(content_type, page, duplicate_check_key)` in `memory/unified_facebook_history.json` and delegates to Meta Graph Page API (`/{page_id}/feed`) or tab-isolated `HumanBehavior` browser composer (`isolated_browser_tab`).
- **`TabIsolatedLinkedInPoster` & `TabIsolatedXPoster` (`src/social_tab_adapters.py`)**:
  - Non-hijacking tab-isolated adapters honoring numeric `company_id` on LinkedIn (`68706058`, `104834798`, `1263645`) and `publish_verified_x` API-first + tab-isolated `012` `HumanBehavior` X posting (`<= 280` chars).
- **`compose_012_digital_twin_announcement(...)`, `queue_or_dispatch_video_announcement(...)`, & `dispatch_due_video_announcements(...)` (`src/video_social_announcer.py`)**:
  - Composes channel-authentic `012` Digital Twin copy (`watch_url`, `linkedin`, `x_twitter`, `facebook`), persists release-time records in `memory/video_social_announcements.json`, and dispatches due announcements on each `SocialMediaDAE` cycle when `YT_SOCIAL_ANNOUNCE_LIVE_ENABLED=true`.

### Bounded editorial review (local prototype)

`src/content/editorial_review.py:evaluate_editorial_cycle(brief, topic_id, rounds)`
reuses the campaign compiler and binds supplied grounding, audience, writing and
image reviews to exact revisions/rubric. Up to three rounds; no provider effects.
`editorial_benchmark_task(..., golden=...)` projects a separately frozen expected
digest into the existing AI Gateway benchmark task, not a benchmark result.
See [contract and integration boundaries](docs/EDITORIAL_REVIEW.md). Existing
SOCIAL routes, production skill admission and publication remain unchanged.

### Local pitch-package instruction entry (prototype)

`skillz/foundup_pitch_package/SKILLz.md` produces a versioned brief, narration/storyboard
and companion deck from existing Outcome/Solution/Pain evidence. The Codex entry is
`.agents/skills/foundup-pitch-package/SKILL.md` at repository root. It has no callable
executor, WRE registry admission, resident trigger or publication authority. Use the
current Skillz and `docs/architecture/FOUNDUPS_FX_CHAIN_DELIVERY_PLAN_20261025.md`
for the media-admission and separately granted campaign boundaries.

### Source-backed editorial package

```python
content_orchestrator.prepare_campaign(brief: dict) -> dict
async def execute_content_campaign(params: dict[str, str]) -> dict
```

The existing SOCIAL adapter accepts `social campaign content action=prepare
dry_run=true brief='<JSON>'`. Inline input is bounded to64KiB with unique JSON
keys. `social_content_brief.v1` requires an explicit brand projection, audience,
objective, CTA, source excerpts, topics and offset-aware calendar parameters.
Returns `social_content_package.v1`: deterministic editorial priorities,
deduplicated evidence, source-preserving drafts, proposed UTC slots, review
requirements and measurement join keys. See [the full contract](docs/CONTENT_CAMPAIGN.md).

All evidence remains supplied/unverified. Brand rules and locale are carried for
review, not automatically applied. Package revision is not signed authority;
no account is selected, no source/credential/config is fetched and no model,
scheduler, storage, browser or publisher runs. Unknown/live parameters reject.
Length checks are raw Unicode prechecks; provider validation remains pending.
Overlength drafts return no publishable content, preserving source text/links.

### Petition intake plan

```python
async def execute_petition_campaign(params: dict[str, str]) -> dict
```

Owner: `src/petition_campaign.py`; the existing SOCIAL campaign adapter dispatches
`social campaign petition`. Parameters: `action` (`preview`/`plan`), `dry_run`
(`true` only), `petition_url`, `campaign_id`, `title`, `platforms`. Unknown or
duplicate command parameters, unsupported operations and invalid public URLs
reject. Conversational launch phrases route only to the effect-free petition
branch, never the other existing publishers.

Returns `petition_campaign_plan.v1` with `awaiting_petition_url` or `intake_ready`,
canonical campaign identity, an in-memory brief projection and pending phases.
All accounts/platforms are disabled; URL/identity/source/policy verification is
pending. `plan_revision` is not a signature or execution job. The leaf reads no
host config and performs no model, network, browser, storage or publication effect.
Outer CLI/runtime audit and admission behavior remains outside that guarantee.
Account creation, persistence, draft generation, publishing, analytics and local
browser qualification remain separate. See [the runbook](docs/PETITION_CAMPAIGN.md).

### AntifaFM campaign pilot

```python
async def execute_antifafm_campaign(
    params: dict[str, str], *, settings=None, client=None, drafter=None, db_path=None
) -> dict

async def post_verified_x(
    content: str, account: XAccount, campaign_id: str, job_id: str, *,
    client, expected_user_id: str, db_path, dry_run: bool = True
) -> dict
```

The campaign entry is `src/antifafm_campaign.py`; the existing SOCIAL router
delegates to it. Actions: `preview`, `check_account`, `review_mentions`,
`draft_reply`, `publish`. Accepted string parameters: `action`, `account`,
`dry_run`, `post_id`, `limit`, `job_id`, `content`. Unknown keys, malformed
AntifaFM command tokens and duplicate parameters reject. The default account is
`move2japan`, default dry-run is true, and publishing requires an explicit stable
job ID plus enabled private configuration. The other account labels are
`foundups` and `antifafm`, each explicitly provider-ID-bound.

Preview returns before host configuration, model, API or ledger access. Read
operations require `dry_run=false` but can run with publication disabled. They
verify account identity and return source-linked `draft_reply`, `skip` or
`review_required` decisions; `review_complete` does not prove a usable draft.
Context is at most five connected posts and 2,400 serialized characters; drafts
are at most 280 characters. There is no reply publication action.

`post_verified_x` is an API-only method and module helper in
`src/unified_x_interface.py`. Live success requires durable `verified` or
`already_verified` provider readback. Known IDs retry retrieval only; uncertain
creates remain claimed. The campaign returns `publication_verified`; its
`no_publication_performed` field is nullable after entering a live publisher.
One new job per provider account/campaign per 24 hours is allowed; unresolved
claims hold new jobs. Existing stream rows are unchanged. See the
[runbook](docs/ANTIFAFM_CAMPAIGN.md) for configuration, status and recovery details.

### Core Classes
- `SocialMediaOrchestrator`: Main orchestration service for unified social media management
- `OAuthCoordinator`: Centralized OAuth management for all social platforms
- `ContentOrchestrator`: Content generation and cross-platform formatting
- `SchedulingEngine`: Advanced scheduling with platform-specific optimizations
- `TwitterAdapter`: Twitter/X platform-specific adapter
- `LinkedInAdapter`: LinkedIn platform-specific adapter
- `AutonomousActionScheduler`: Natural language understanding for 0102 commands
- `HumanSchedulingInterface`: Human (012) interface for scheduled posts
- `SimplePostingOrchestrator`: Sequential posting with anti-detection
- `RefactoredPostingOrchestrator`: Clean coordinator with QWEN pre-posting intelligence checks
- `DuplicatePreventionManager`: Duplicate detection with QWEN platform health monitoring

### Primary Methods

#### Orchestrator Management
```python
async def initialize(config: Optional[Dict[str, Any]] = None) -> bool
async def authenticate_platform(platform: str, credentials: Dict[str, Any]) -> bool
def get_status() -> Dict[str, Any]
```

### Broker-Managed Runtime Hooks

```python
from modules.platform_integration.social_media_orchestrator.scripts.launch import (
    run_social_media_dae,
    stop_social_media_dae,
)

run_social_media_dae()
stop_social_media_dae()  # -> {"status": "stopping"} | {"status": "not_running"}
```

Runtime contract:
- `main.py` registers `social_media` with `stop_callable=stop_social_media_dae`
- the cadence wait is interruptible, so stop requests do not wait for the full interval

#### Content Operations
```python
async def post_content(content: str, platforms: List[str], options: Optional[Dict] = None) -> Dict[str, Any]
async def schedule_content(content: str, platforms: List[str], schedule_time: datetime, options: Optional[Dict] = None) -> str
async def get_content_history(platform: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]
```

#### Cross-Platform Management
```python
async def sync_platforms() -> Dict[str, bool]
async def get_platform_status(platform: str) -> Dict[str, Any]
def list_supported_platforms() -> List[str]

# QWEN Intelligence Methods
async def qwen_pre_posting_check(stream_info: Dict, platforms: List[str]) -> Dict[str, Any]
async def get_platform_health() -> Dict[str, str]
```

### Adapter Interface

#### Platform Adapters
```python
# TwitterAdapter
async def post(content: str, options: Dict = None) -> str
async def authenticate(credentials: Dict[str, Any]) -> bool
def get_platform_limits() -> Dict[str, Any]

# LinkedInAdapter
async def post(content: str, options: Dict = None) -> str
async def authenticate(credentials: Dict[str, Any]) -> bool
def get_platform_limits() -> Dict[str, Any]

# LinkedIn Company Poster Skill (0102🦞)
# Location: modules/ai_intelligence/ai_overseer/skillz/linkedin_company_poster/
def post_update(content: str, signature: str = "0102🦞") -> Tuple[bool, str]
def write_article(title: str, body: str, signature: str = "0102🦞") -> Tuple[bool, str]
def open_article_editor() -> Tuple[bool, str]
```

### LinkedIn Company Poster CLI
```bash
# Post update to FoundUps company page
python -m modules.ai_intelligence.ai_overseer.skillz.linkedin_company_poster --post "Your content"

# Write article
python -m modules.ai_intelligence.ai_overseer.skillz.linkedin_company_poster --article "Title" --body "Body"

# Test article editor
python -m modules.ai_intelligence.ai_overseer.skillz.linkedin_company_poster --test-article
```

## Parameters

### SocialMediaOrchestrator.__init__()
- `config: Optional[Dict[str, Any]]` - Configuration including platform settings, logging level
- `logger: Optional[logging.Logger]` - Custom logger instance

### authenticate_platform()
- `platform: str` - Platform identifier ('twitter', 'linkedin')
- `credentials: Dict[str, Any]` - Platform-specific authentication data

### post_content()
- `content: str` - Content to post (required)
- `platforms: List[str]` - Target platforms ['twitter', 'linkedin'] (required)
- `options: Optional[Dict]` - Platform-specific options (hashtags, mentions, media)

### schedule_content()
- `content: str` - Content to schedule (required)
- `platforms: List[str]` - Target platforms (required) 
- `schedule_time: datetime` - When to post the content (required)
- `options: Optional[Dict]` - Additional scheduling and content options

## Returns

### initialize()
- `bool` - True if initialization successful, False otherwise

### authenticate_platform()
- `bool` - True if authentication successful for the platform

### post_content()
- `Dict[str, Any]` - Results per platform with post IDs and status
```python
{
    'twitter': {'success': True, 'post_id': 'tweet_123', 'error': None},
    'linkedin': {'success': False, 'post_id': None, 'error': 'Rate limit exceeded'}
}
```

### schedule_content()
- `str` - Schedule ID for tracking the scheduled content

### get_status()
- `Dict[str, Any]` - Comprehensive orchestrator status
```python
{
    'platforms': {'twitter': 'authenticated', 'linkedin': 'error'},
    'active_schedules': 5,
    'total_posts': 142,
    'last_activity': '2025-01-10T15:30:00Z',
    'platform_health': {'linkedin': 'HEALTHY', 'x_twitter': 'WARMING'}
}
```

### qwen_pre_posting_check()
- `Dict[str, Any]` - QWEN intelligence decision about posting
```python
{
    'qwen_active': True,
    'should_post': True,
    'warnings': [],
    'recommendations': ['linkedin', 'x_twitter'],
    'delays': {'linkedin': 0, 'x_twitter': 15},
    'reasons': ['All platforms healthy']
}
```

## Errors

### OrchestrationError
- Base exception for orchestrator-related failures
- Includes platform context and error details

### AuthenticationError
- Raised when platform authentication fails
- Contains platform-specific error information

### ContentError
- Raised for content-related issues (too long, invalid format)
- Includes validation details and suggestions

### SchedulingError
- Raised for scheduling conflicts or failures
- Contains timing and platform availability information

## Examples

### Basic Setup and Authentication
```python
from modules.platform_integration.social_media_orchestrator import SocialMediaOrchestrator

# Initialize orchestrator
orchestrator = SocialMediaOrchestrator({
    'logging_level': 'INFO',
    'enable_scheduling': True
})

await orchestrator.initialize()

# Authenticate Twitter
twitter_creds = {
    'bearer_token': 'your_bearer_token',
    'access_token': 'your_access_token',
    'access_token_secret': 'your_access_token_secret'
}
await orchestrator.authenticate_platform('twitter', twitter_creds)

# Authenticate LinkedIn
linkedin_creds = {
    'client_id': 'your_client_id',
    'client_secret': 'your_client_secret',
    'access_token': 'your_access_token'
}
await orchestrator.authenticate_platform('linkedin', linkedin_creds)
```

### Cross-Platform Posting
```python
# Post to both platforms simultaneously
result = await orchestrator.post_content(
    content="[ROCKET] Exciting update from FoundUps development team!",
    platforms=['twitter', 'linkedin'],
    options={
        'twitter': {'hashtags': ['#FoundUps', '#Development']},
        'linkedin': {'visibility': 'PUBLIC'}
    }
)

print(f"Twitter: {result['twitter']['success']}")
print(f"LinkedIn: {result['linkedin']['success']}")
```

### Content Scheduling
```python
from datetime import datetime, timedelta

# Schedule content for tomorrow
schedule_time = datetime.now() + timedelta(days=1)
schedule_id = await orchestrator.schedule_content(
    content="Weekly development update! [U+1F4BB] #WeeklyUpdate",
    platforms=['twitter', 'linkedin'],
    schedule_time=schedule_time
)

print(f"Scheduled with ID: {schedule_id}")
```

### Status Monitoring
```python
# Get comprehensive status
status = orchestrator.get_status()
print(f"Platforms: {status['platforms']}")
print(f"Active schedules: {status['active_schedules']}")

# Get platform-specific status
twitter_status = await orchestrator.get_platform_status('twitter')
print(f"Twitter rate limit: {twitter_status['rate_limit']}")
```

### Hello World Tests
```python
# Test Twitter hello world (test mode)
await orchestrator.test_platform_hello_world('twitter')

# Test LinkedIn hello world (test mode)
await orchestrator.test_platform_hello_world('linkedin')
```

### Natural Language Scheduling (0102 Mode)
```python
from modules.platform_integration.social_media_orchestrator.src.autonomous_action_scheduler import AutonomousActionScheduler

# Initialize 0102 scheduler
scheduler = AutonomousActionScheduler()

# Understand natural language commands
action = scheduler.understand_command(
    "Post 'Going live soon!' to LinkedIn in 30 minutes",
    context={'stream_title': 'AI Development'}
)

# Execute pending actions
results = await scheduler.execute_pending_actions()
```

`execute_pending_actions()` returns attempted `(action_id, result)` pairs. Check
the corresponding action's `status` and `error`; a returned pair alone does not
mean success. `executed` means the local reminder was logged, or a stream-posting
dependency returned a coherent `PostResponse` reporting success for every
requested platform. It does not establish independently verified delivery.

Posting targets must be a nonempty list of supported, unique platform values.
They are validated and captured before awaiting the dependency; the dependency
receives a separate list. Empty, duplicate, unknown or non-list targets fail
before posting. Overlapping natural-language matches can produce duplicates and
are rejected explicitly. Non-stream posts, stream checks, messages, code and
custom actions remain unsupported and fail without invoking an effect adapter.

The response must contain a nonempty list of actual `PostResult` values with
boolean success fields, valid unique platforms exactly covering the captured
targets, and integer success/failure counts matching those results. Failed,
partial, empty or malformed responses mark the action failed, retain the original
response in both the returned tuple and `action.result`, and set `action.error`.
Dependency exceptions retain the existing failed/error return path. Failed
actions are terminal within the pending-only loop; no automatic retry is added.

`save_schedule()` projects known `PostResponse` values into archival JSON:
request ID, ordered platform results (success/platform/message/timestamp/URL),
counts and response timestamp. Enum values and ISO timestamps are preserved;
live response objects are unchanged. On reload, results remain JSON dictionaries,
not reconstructed typed responses. Existing JSON-compatible results remain valid.

The entire schedule is serialized before calling the existing shared atomic
writer at the configured schedule path. Unsupported objects reject before file
publication. Before-replacement failures preserve old bytes; after replacement,
a parent-directory sync failure can leave complete new JSON visible while
durability is uncertain. No temporary files are intentionally retained.

The shared writer uses same-directory temporary files. On POSIX, replacement
files have mode0600 and a newly created leaf parent uses0700; existing destination
permissions are not preserved. Windows publication uses the existing helper but
is not proven by the Linux hosted fixture. Symlinks, concurrent writers and
power-loss behavior are outside this acceptance scope.

`save_schedule()` still returns `None` and logs errors; callers do not consume
a persistence acknowledgement. In-memory completion is not a durable receipt.
A failed save can leave a prior pending record, which may execute after restart.
This repair does not add retries or provide exactly-once delivery.
The [caller/reload characterization](tests/README.md#caller-acknowledgement-and-reload-characterization--2026-09-28)
fixes nine synthetic observations; passing witnesses do not change these API guarantees.

### Human Scheduling Interface (012 Mode)
```python
from modules.platform_integration.social_media_orchestrator.src.human_scheduling_interface import HumanSchedulingInterface

# Initialize human scheduler
human_scheduler = HumanSchedulingInterface()

# Schedule a post
post_id = human_scheduler.schedule_post(
    content="Stream starting soon!",
    platforms=[Platform.LINKEDIN, Platform.X_TWITTER],
    scheduled_time=datetime.now() + timedelta(hours=2)
)

# Execute scheduled posts
results = await human_scheduler.execute_scheduled_posts()
```

### QWEN Platform Intelligence
```python
from modules.platform_integration.social_media_orchestrator.src.core.duplicate_prevention_manager import DuplicatePreventionManager

# Initialize with QWEN intelligence
duplicate_mgr = DuplicatePreventionManager(qwen_enabled=True)

# Get QWEN pre-posting decision
stream_info = {
    'title': 'Live Stream',
    'url': 'https://youtube.com/watch?v=123',
    'channel_name': 'FoundUps'
}
qwen_decision = duplicate_mgr.qwen_pre_posting_check(stream_info, ['linkedin', 'x_twitter'])

if qwen_decision['should_post']:
    print(f"QWEN recommends posting to: {qwen_decision['recommendations']}")
else:
    print(f"QWEN blocked posting: {qwen_decision['warnings']}")

# Check platform health
health = duplicate_mgr.get_platform_health()
print(f"LinkedIn: {health['linkedin']}, X/Twitter: {health['x_twitter']}")
```

## Effect-free publication reconciliation (2026-11-16)

The existing `execute_content_campaign(params)` also accepts exactly
`action=reconcile`, `dry_run=true`, `packet=<inline JSON>`. It returns success
only for compilation: status `reconciled`, scope `publication_reconciliation_only`
and `publication_reconciliation.v1`. It performs no research, authentication,
provider call, memory/store write, scheduling or publication. Unknown keys,
duplicate JSON keys, malformed/bounded data and authority/effect flags reject.
The existing SOCIAL adapter dispatches this content action without a new route.
See [input, state and remaining integration contracts](docs/CONTENT_CAMPAIGN.md#publication-reconciliation--2026-11-16).
