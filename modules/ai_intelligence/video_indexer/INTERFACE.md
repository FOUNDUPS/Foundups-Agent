# Video Indexer Interface

## Reusable 8-Step UI-TARS Studio Ask / SEO / Insights / Clips Workflow (`src/studio_ask_uitars_contract.py`, `src/studio_ask_uitars_workflow.py`) — 2027-01-01

- **`order_channels_by_seo_priority(channels)`**: Orders channel entries by canonical `Move2Japan -> UnDaoDu -> Antifa FM` priority while locking `FoundUps` owner-edited public titles against automatic overwrite.
- **`validate_public_ask_prompt_and_copy(text)` & `build_channel_studio_ask_prompt(...)`**: Enforces public-source-only Ask Studio prompts and approved `foundups.com` CTA destinations, hard-rejecting `move2japan.com` (`disallowed_domain_move2japan_com`) and internal/email/credential strings (`private_context_rejected`).
- **`stage_description_hashtag_append(...)`**: Verifies zero concurrent owner edit against Step 2 baseline (`owner_concurrent_edit_detected`), deduplicates 3–5 hashtags across title + description, and stages append-only `\n\n#hashtags` (`stage="draft"`) preserving body prose, chapters, visibility, and alpha/non-investment disclosures.
- **`normalize_studio_insights_observation(...)` & `compare_matched_channel_cohort(...)`**: Preserves Studio Insights `"Not enough data"` metrics as `None` (`zero_imputed=False`) and compares strictly within matched `(channel_id, content_format, age_window)` cohorts (`causal_claim_permitted=False`).
- **`parse_vtt_cues(vtt_text)`, `verify_vtt_source_provenance(...)` & `validate_ask_clip_proposals(...)`**: Cryptographically binds approved VTT caption text (`yt_approved_vtt_provenance.v1`: `approved_source=True`, exact `channel_id`, `source_video_id`, `vtt_sha256`), validates Ask Studio clip timecodes against provenance-bound VTT cues (holding 3-line caption truncation and cue gaps), media duration, local audio rights (`narration_only` or `authorized_original_local_music`), and consumed lineages (`publish_authorized=False`). Any unbound VTT (`vtt_provenance_unbound`) or rejected clip (`clip_proposals_rejected`) fails the workflow closed.
- **`qualify_scoped_metadata_save_policy(...)`, `settle_scoped_metadata_save_policy(...)`, `StudioAskUITarsWorkflowRunner` & `run_studio_ask_uitars_workflow(driver, ...)`**: Executes the bounded 8-step Studio workflow on an attached authenticated browser (`cli --channel <key> --video-id <id> --uitars-8step` and `studio_ask_seo.execute_skill(action="run_uitars_8step_workflow")`), defaulting to `draft_only`. Caller `--authorize-hashtag-save` (`authorized_save=True`) is opt-in intent only—never standalone authority—and fails closed through the existing `automation_gates` (`require_public_gate`) + `OperatorCommandQueue` `video_policy` spine (`EditSession`, `read_policy(..., surface="metadata")` requiring active scoped `matched_command_ids` with `description_mode in {"auto", "replace"}`, `claim_save`, and post-readback `verify_metadata_save`). All baseline fields (`channel_id`, `video_id`/URL, `title`, `description`, `visibility`, `made_for_kids`, `prompt_open`, `save_disabled`) are atomically re-verified inside the same browser JS turn immediately before both DOM textbox staging and Save click, and Step 8 verifies return-to-Details navigation before concluding.

## `StudioAskIndexer` Modular Decomposition (`src/studio_ask_parsing.py`, `src/studio_ask_reframe_runner.py`, `src/studio_indexing_cycle.py`) — 2026-12-29

- `studio_ask_indexer.py` (`2,487` LOC) re-exports `AskResult`, `StudioAskParsingMixin`, `execute_highlight_metadata_repair`, `execute_no_ad_reframe_and_appeal`, `run_video_indexing_cycle`, and `run_indexing_daemon` across `studio_ask_parsing.py` (`695` LOC), `studio_ask_reframe_runner.py` (`449` LOC), and `studio_indexing_cycle.py` (`586` LOC) with zero breaking changes to callers or `studio_ask_indexer` monkeypatch targets.

## `studio_ask_seo` Skill & SEO Copy Helpers — 2026-12-24

`modules.ai_intelligence.video_indexer.skillz.studio_ask_seo.seo_engine` (re-exporting canonical pure helpers from `src.copy_review`):
- `audit_video_seo(title, description, *, video_id="", content_type="short", index=None) -> list[str]`: flags `seo_title_filename_or_stub`, `seo_title_weak_topic_alignment`, `seo_description_thin`, `seo_chapters_missing` (Long-Form `upload`), and `seo_creation_fields_missing` alongside `metadata_audit_issues`.
- `build_seo_ask_prompt(title, video_id, *, content_type="short", channel_entry=None, winning_topics=()) -> str`: single-line, video-pinned Ask Studio JSON prompt enriched with format rules, channel voice (`made_for_kids`), and `_rsi_view_cohort.json` winning themes.
- `compose_seo_copy(title, description, payload, video_id, *, content_type="short", seo_issues=()) -> tuple[str, str]`: upgrades weak/RSI titles, enriches thin descriptions while preserving authored URLs/hashtags, and appends `0:00`-anchored YouTube `Chapters:` on Long-Form `upload` videos.
- `select_related_longform_video(channel_key, short_video_id, short_index, *, short_title="") -> dict | None`: selects highest-overlap same-channel Long-Form Video (`upload` / `>= 180s`) for YouTube Studio Short `Related video` linking.
- `await execute_skill(action="audit" | "build_prompt" | "compose_copy" | "select_related" | "ask_title_desc_question" | "build_channel_public_prompt" | "stage_hashtag_append_draft" | "normalize_studio_insights" | "validate_ask_clip_proposals" | "run_uitars_8step_workflow", ...) -> dict`.

## Studio review and archival evidence — 2026-12-24

The transcript_ask adapter exposes assess_editor for an already verified editor. It stores normalized digests in studio_copy_review. The scheduler may use an exact current match to request review. A digest or a notice alone never authorizes a Save.

archive_discovery.record_public_views stores dated reach observations. index_clip_candidates binds timed evidence. review_indexed_clip accepts a reviewed excerpt and validates its source, duration, destination, evidence and reviewer. find_clip_reviews filters within one source channel by topic, publication date, destination and optional visible video IDs. The clip_editorial_v1 review is immutable and rights remain unverified. An unresolved source or conflicting review requires investigation.

**WSP Compliance**: WSP 11 (Interface Protocol), WSP 49 (Module Structure)

## CLI Interface (Agent-Callable)

```bash
# Index all videos for a channel
python -m modules.ai_intelligence.video_indexer.cli --channel undaodu

# One resumable cycle across Move2Japan, UnDaoDu, and FoundUps
python -m modules.ai_intelligence.video_indexer.cli --portfolio --batch-size 10

# Run bounded daemon cycles for one channel
python -m modules.ai_intelligence.video_indexer.cli --channel undaodu --daemon --cycles 3

# Index specific video
python -m modules.ai_intelligence.video_indexer.cli --channel move2japan --video-id abc123

# Check indexing status
python -m modules.ai_intelligence.video_indexer.cli --status

# List indexed videos for channel
python -m modules.ai_intelligence.video_indexer.cli --channel undaodu --list

# Force reindex (ignore existing)
python -m modules.ai_intelligence.video_indexer.cli --channel move2japan --reindex
```

### CLI Arguments

| Argument | Type | Default | Description |
|----------|------|---------|-------------|
| `--channel`, `-c` | str | required | Channel: move2japan, undaodu, foundups, ravingantifa |
| `--portfolio` | flag | - | Index Move2Japan, UnDaoDu, and FoundUps in browser-isolated batches |
| `--daemon` | flag | - | Run bounded daemon cycles for `--channel` |
| `--cycles` | int | 1 | Number of bounded daemon cycles |
| `--video-id`, `-v` | str | - | Specific video ID to index |
| `--batch-size`, `-b` | int | 10 | Videos per batch |
| `--status`, `-s` | flag | - | Show indexing status |
| `--list`, `-l` | flag | - | List indexed videos |
| `--reindex` | flag | - | Force reindex existing |
| `--skip-holoindex` | flag | - | Skip ChromaDB (JSON only) |
| `--uitars-8step` | flag | - | Run bounded 8-step UI-TARS Studio Ask/SEO/Insights/Editor/Clips workflow (`--channel` + `--video-id`) |
| `--authorize-hashtag-save` | flag | - | Request narrow append-only description hashtag Save (requires verified `--owner-save-approval-file`) |
| `--owner-save-approval-file` | str | - | Verified `012` owner approval JSON receipt (`yt_studio_hashtag_save_approval.v1`) bound to live baseline digest |
| `--vtt-file` | str | - | Approved VTT caption file for Step 8 clip timecode validation (requires `--vtt-provenance-file`) |
| `--vtt-provenance-file` | str | - | Provenance JSON receipt (`yt_approved_vtt_provenance.v1`) binding `--vtt-file` to exact channel/video/SHA-256 |
| `--media-duration-sec` | float | `0.0` | Source media duration in seconds for Step 8 clip bounds validation |
| `--receipt-dir` | str | - | Directory for append-only JSONL 8-step workflow receipts |
| `--verbose` | flag | - | Verbose logging |

---

## Public API

### VideoIndexer (Main Orchestrator)

```python
from modules.ai_intelligence.video_indexer.src.video_indexer import VideoIndexer

class VideoIndexer:
    """
    Main orchestrator for video content indexing.

    Coordinates audio, visual, and multimodal analysis pipelines.
    """

    def __init__(
        self,
        channel: str,                    # "move2japan" | "undaodu" | "foundups"
        chroma_path: str = None,         # ChromaDB path (default: holo_index/chroma_store)
        artifact_path: str = None,       # JSON output path (default: video_index/)
        auto_launch: bool = True         # Auto-launch browser if not running
    ):
        """Initialize indexer for specific channel."""

    def index_video(
        self,
        video_id: str,                   # YouTube video ID
        include_visual: bool = True,     # Process visual frames
        include_clips: bool = True,      # Generate clip candidates
        force_reindex: bool = False      # Re-process even if exists
    ) -> IndexResult:
        """Index single video across all modalities."""

    def index_channel(
        self,
        max_videos: int = 50,            # Limit videos to process
        filter_type: str = "shorts",     # "shorts" | "videos" | "all"
        since_date: str = None           # Only videos after date
    ) -> List[IndexResult]:
        """Index multiple videos from channel."""

    def search(
        self,
        query: str,                      # Natural language query
        modality: str = "all",           # "audio" | "visual" | "all"
        top_k: int = 10,                 # Number of results
        min_relevance: float = 0.7       # Minimum similarity score
    ) -> List[SearchResult]:
        """Search indexed content across modalities."""
```

### AudioAnalyzer

When `AudioAnalyzer(..., language=...)` omits language, English-only `.en`
models retain `"en"`; multilingual models use automatic detection. Explicit
`None` requests detection, and `language="ja"` selects Japanese. The batch
factory rejects explicit `None` or non-English language with `.en` models.
This setting reaches both batch and local-file transcription. Video transcript
labels come from batch evidence:
one language code, `mixed` for multiple reported languages, or `unknown` when
unavailable. Chunk `timestamp_sec` is retained as segment `start_time`.
The batch factory also receives the configured output directory.

```python
from modules.ai_intelligence.video_indexer.src.audio_analyzer import AudioAnalyzer

class AudioAnalyzer:
    """
    Audio content analysis: ASR, diarization, NLP extraction.

    Extends batch_transcriber.py with speaker identification.
    """

    def __init__(
        self,
        whisper_model: str = "base",     # Whisper model size
        enable_diarization: bool = True  # Speaker identification
    ):
        """Initialize audio analyzer."""

    def transcribe(
        self,
        audio_path: str                  # Path to audio file
    ) -> TranscriptResult:
        """Transcribe audio with timestamps."""

    def extract_quotes(
        self,
        transcript: TranscriptResult,
        min_length: int = 10,            # Minimum quote words
        max_length: int = 50             # Maximum quote words
    ) -> List[Quote]:
        """Extract notable quotes from transcript."""

    def identify_topics(
        self,
        transcript: TranscriptResult
    ) -> List[Topic]:
        """Extract topics using NLP."""
```

### VisualAnalyzer

```python
from modules.ai_intelligence.video_indexer.src.visual_analyzer import VisualAnalyzer

class VisualAnalyzer:
    """
    Visual content analysis: shots, faces, objects.
    """

    def __init__(
        self,
        frame_interval: float = 1.0,     # Seconds between frame samples
        enable_face_detection: bool = True
    ):
        """Initialize visual analyzer."""

    def extract_keyframes(
        self,
        video_path: str
    ) -> List[Keyframe]:
        """Extract representative frames from video."""

    def detect_shots(
        self,
        video_path: str,
        threshold: float = 0.3           # Scene change threshold
    ) -> List[Shot]:
        """Detect shot boundaries."""

    def analyze_frame(
        self,
        frame: np.ndarray
    ) -> FrameAnalysis:
        """Analyze single frame for faces, objects, text."""
```

### MultimodalAligner

```python
from modules.ai_intelligence.video_indexer.src.multimodal_aligner import MultimodalAligner

class MultimodalAligner:
    """
    Cross-modal alignment: sync audio moments with visual content.
    """

    def align_moments(
        self,
        audio_analysis: AudioAnalysis,
        visual_analysis: VisualAnalysis
    ) -> List[Moment]:
        """Align audio and visual moments."""

    def detect_highlights(
        self,
        moments: List[Moment],
        min_score: float = 0.8           # Highlight threshold
    ) -> List[Highlight]:
        """Detect high-engagement moments."""
```

### ClipGenerator

```python
from modules.ai_intelligence.video_indexer.src.clip_generator import ClipGenerator

class ClipGenerator:
    """
    Generate clip candidates for short-form content.
    """

    def generate_candidates(
        self,
        moments: List[Moment],
        min_duration: float = 15.0,      # Minimum clip seconds
        max_duration: float = 60.0       # Maximum clip seconds
    ) -> List[ClipCandidate]:
        """Generate clip candidates from moments."""

    def score_virality(
        self,
        clip: ClipCandidate
    ) -> float:
        """Score clip for viral potential (0-1)."""
```

### VideoIndexStore

```python
from modules.ai_intelligence.video_indexer.src.video_index_store import VideoIndexStore

class VideoIndexStore:
    """
    JSON artifact storage for video index data.
    """

    def __init__(
        self,
        base_path: str = "video_index"   # Output directory
    ):
        """Initialize store."""

    def save_index(
        self,
        video_id: str,
        index_data: IndexData
    ) -> str:
        """Save index to JSON, update metadata catalog, return path."""

    def load_index(
        self,
        video_id: str
    ) -> Optional[IndexData]:
        """Load existing index if available."""

    def list_indexed(
        self,
        channel: str = None              # Filter by channel
    ) -> List[str]:
        """List all indexed video IDs."""
```

### StudioAskIndexer (Browser-Based)

```python
from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import (
    run_video_indexing_cycle,
    run_indexing_daemon,
)

async def run_video_indexing_cycle(
    driver=None,
    channels: Optional[List[str]] = None,
    max_videos_per_channel: int = 3,
    browser: str = "chrome",
) -> Dict[str, Any]:
    """Run a single Ask-Gemini indexing cycle with progress telemetry."""

async def run_indexing_daemon(
    channels: Optional[List[str]] = None,
    max_videos_per_channel: int = 3,
    browser: str = "chrome",
    interval_minutes: int = 60,
    max_cycles: Optional[int] = None,
) -> Dict[str, Any]:
    """Run continuous indexing cycles with STOP/REINDEX signals."""
```

### Action Surface (typed SKILLz/ACTION SURFACE)

A typed, reusable capability surface so the CLI menu, OpenClaw/WRE, Hermes, or
any 0102 agent invoke the SAME governed indexing capability by action ID
instead of a one-off helper.

```python
from modules.ai_intelligence.video_indexer.src.action_surface import (
    VideoIndexAction,            # typed action IDs (string constants)
    StudioAskSingleVideoInput,   # typed input dataclass
    StudioAskSingleVideoOutput,  # typed output dataclass
    run_action,                  # dispatcher: run_action(action_id, **kwargs)
    run_studio_ask_single_video, # direct entry for the single_video action
    parse_video_id,              # raw ID or URL -> bare video ID
    port_for_browser,            # 'chrome'->9222, 'edge'->9223
    BROWSER_PORTS,
    ALL_ACTION_IDS,
    IMPLEMENTED_ACTION_IDS,
    REGISTERED_ONLY_ACTION_IDS,
)

# Action IDs
#   IMPLEMENTED:
#     VideoIndexAction.STUDIO_ASK_SINGLE_VIDEO = "video_index.studio_ask.single_video"
#     STUDIO_ASK_CHANNEL_CYCLE = "video_index.studio_ask.channel_cycle"
#     STUDIO_ASK_DAEMON_CYCLE  = "video_index.studio_ask.daemon_cycle"
#     STUDIO_ASK_PORTFOLIO_CYCLE = "video_index.studio_ask.portfolio_cycle"
#   REGISTERED ONLY (returns 'not_implemented'):
#     GEMINI_API_SINGLE_VIDEO  = "video_index.gemini_api.single_video"
#     WHISPER_LOCAL_TRANSCRIPT = "video_index.whisper.local_transcript"
#     SHORTS_SCHEDULER_CONSUME = "shorts_scheduler.consume_video_index"

@dataclass
class StudioAskSingleVideoInput:
    video_id: str               # raw ID OR a URL (parsed to bare ID)
    browser: str = "chrome"     # 'chrome' (9222) | 'edge' (9223)
    channel_id: Optional[str] = None
    persist: bool = True        # write memory/video_index/{channel}/{video_id}.json

@dataclass
class StudioAskSingleVideoOutput:
    success: bool
    video_id: str
    browser: str
    provider: str = "studio_ask"
    response_text_length: int = 0
    topics_count: int = 0
    saved_path: Optional[str] = None
    error: Optional[str] = None

@dataclass
class StudioAskChannelCycleInput:
    channel_id: str
    browser: str = "chrome"
    max_videos: int = 10
    force_reindex: bool = False

@dataclass
class StudioAskPortfolioCycleInput:
    channel_keys: Optional[List[str]] = None  # defaults to the three primary channels
    max_videos_per_channel: int = 10
    force_reindex: bool = False

async def run_studio_ask_single_video(
    inp: StudioAskSingleVideoInput,
) -> StudioAskSingleVideoOutput:
    """Bounded single-video Studio Ask index. Routes ONLY to
    StudioAskIndexer.ask_about_video (navigate + DOM scrape). NEVER calls the
    Gemini API, the Shorts Scheduler, or any publish/schedule/metadata-mutation
    path. Attaches to an already-authenticated browser session (no credentials).
    Fail-closed on error.

    STUDIO_ASK_CHANNEL_CONTEXT_PHASE1: the existing channel_id input is now
    REQUIRED for the single-video path (the worker sets the OWNING-channel
    context before asking). The action ID and the output schema are UNCHANGED;
    only new typed error VALUES are added to the existing 'error' field:
      - 'channel_unresolved'        - channel_id missing/blank/unknown
      - 'studio_target_unavailable' - no usable Studio/normal browser target
                                      (e.g. only a chrome://glic / Gemini side
                                      panel was open and no normal tab could be
                                      opened via the existing driver)
      - 'wrong_channel_context'     - the owning-channel edit surface did not
                                      load (permission/not-found/sign-in/Oops or
                                      absent title field after the timeout)
    On any of these the result is success=False and NOTHING is persisted."""

async def run_action(action_id: str, **kwargs) -> Any:
    """Route by typed action ID. Studio Ask single/channel/portfolio/daemon
    IDs run real work; registered-only IDs return `not_implemented`."""
```

### Manifest integrity and training boundary

- Every Studio Ask prompt carries the requested video ID. A mismatched returned
  `source_video_id` fails closed and is not persisted.
- A response hash is stored per manifest; the same Gemini response cannot be
  persisted under two different video IDs in the same channel.
- Gemini/Ask Studio segments are semantic retrieval data, not verified speech.
  They are marked `training_eligible: false` and rejected by `DatasetBuilder`.
- `DatasetBuilder(require_speaker_attribution=True, require_verified_speaker=False)`
  and `src/transcript_admission_guard.py` enforce fail-closed validation in
  `inspect_record_eligibility(data)` and `_extract_segments(data)`:
  1. **Cross-layer consistency**: Contradictions across `data`, `metadata`,
     `provenance`, and `audio` (`training_eligible`, `consent`, `video_id`,
     `identity_verified=False`, `channel`, `transcript_source`, `indexer`,
     `provider`, `extraction_method`, or verbatim claim paired with summary
     provenance) fail closed as `"contradictory_metadata"`.
  2. **Eligibility & provenance vetoes**: Explicit `training_eligible=False`,
     `consent=False`, music-channel exclusions, and disallowed summary provenance
     veto records **before** inspecting `youtube_transcript` or `whisper_transcript`;
     raw lists and unlabeled legacy dicts fail closed (`"unlabeled_raw_list"`,
     `"missing_verbatim_provenance"`).
  3. **Mislabeled-summary rejection**: Verbatim claims carrying `gemini*` model
     names, `gemini_summary` / `transcript_summary` payloads, summary-only segment
     schemas (`{"time", "summary"}` without `"text"`), or 3rd-person narrator
     framing fail closed as `"mislabeled_summary_as_transcript"`.
  4. **Strict & monotonic timestamps**: `NaN`, `Inf`, `bool`, negative numbers,
     out-of-range `MM:SS` / `HH:MM:SS` (`sec >= 60`, `min >= 60`), `t_end < t_start`,
     and dangling `t_start=None, t_end!=None` reject as `"invalid_timestamps"`;
     regressing timestamps reject as `"nonmonotonic_timestamps"`.
  5. **Honest speaker attribution (zero `"012"` invention)**: Missing/blank/null
     speakers remain `"unknown"` (`speaker_status="unknown"`), never defaulting to
     `"012"`. Default `require_speaker_attribution=True` rejects unattributed
     records (`"missing_speaker_attribution"`); guest and unknown-speaker turns
     are excluded from target utterances and `VoiceClip`s while honest labels
     (`"unknown"` when blank) remain in `input.context_speakers` and
     `has_mixed_speakers` metadata. `process_folder()` returns explicit
     `files_scanned`, `videos_processed`, `videos_rejected`, `videos_failed`,
     `rejection_reasons`, and `errors` counters.

### LocalArchiveRetrievalPilot (Bounded Offline Retrieval, `<= 10` Records)

```python
from modules.ai_intelligence.video_indexer.src.local_archive_retrieval import (
    MAX_PILOT_RECORDS,           # Hard ceiling = 10
    SPEAKER_VERIFIED,
    SPEAKER_UNVERIFIED_LABEL,
    SPEAKER_UNKNOWN,
    TIMESTAMP_GENUINE,
    TIMESTAMP_PARTIAL_START_ONLY,
    TIMESTAMP_ABSENT,
    TIMESTAMP_INVALID,
    TIMESTAMP_NONMONOTONIC,
    LocalArchiveRetrievalPilot,
    PilotRecordStatus,
    PilotSegment,
    PilotQueryHit,
    PilotQueryResponse,
    run_local_archive_pilot,
)

pilot = LocalArchiveRetrievalPilot(
    max_records=10,              # ValueError if < 1 or > 10
    min_score=0.12,
    include_semantic_summaries=True,
)
summary = pilot.load_records(paths, reject_over_cap=True)  # ValueError if len(paths) > max_records
response = pilot.query("topic keywords", top_k=5, verbatim_only=False)
```

- **Read-only & offline**: Zero external API calls, zero model downloads, zero
  ChromaDB/FAISS cold init, zero ffmpeg/Whisper/media decoding.
- **Missing-transcript honesty**: Metadata-only `.info.json`, `scheduler_stub`
  artifacts, empty caption files, and untranscribed media files are classified
  as `status="BLOCKED_MISSING_TRANSCRIPT"` without fabricating text or invoking ASR.
- **Provenance conflict & mislabeled-summary downgrading**: Cross-layer metadata
  conflicts (`provenance_conflict=True, transcript_source="unknown_conflict"`)
  and disguised summaries (`mislabeled_summary_suspected=True, transcript_source="mislabeled_summary"`)
  automatically force `is_verbatim=False` and `training_eligible=False` so
  `verbatim_only=True` never leaks non-verbatim text.
- **Speaker & timestamp honesty**: Hits surface `speaker` (`None` when absent,
  never invented `"012"`) and `speaker_status` (`"verified"`, `"unverified_label"`,
  `"unknown"`), while `PilotRecordStatus` tracks `has_mixed_speakers` and
  `has_unknown_speakers`. Genuine timestamps populate `t_start`/`t_end`;
  untimed, placeholder `0..0`, malformed (`TIMESTAMP_INVALID`), or regressing
  (`TIMESTAMP_NONMONOTONIC`) timestamps set `t_start=None, t_end=None, has_genuine_timestamps=False, deep_link=None`.
- **CLI entry**:
  `python -m modules.ai_intelligence.video_indexer.cli --local-pilot-manifest <manifest.json> --local-pilot-query "<query>"`

## Data Classes

```python
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime

@dataclass
class IndexResult:
    video_id: str
    channel: str
    title: str
    duration: float
    indexed_at: datetime
    audio_segments: int
    visual_frames: int
    clip_candidates: int
    success: bool
    error: Optional[str] = None

@dataclass
class SearchResult:
    video_id: str
    timestamp: float
    content: str
    modality: str          # "audio" | "visual" | "multimodal"
    relevance: float
    context: str           # Surrounding content

@dataclass
class Quote:
    text: str
    start_time: float
    end_time: float
    speaker: Optional[str]
    sentiment: float       # -1 to 1

@dataclass
class Moment:
    start_time: float
    end_time: float
    audio_content: str
    visual_description: str
    engagement_score: float

@dataclass
class ClipCandidate:
    start_time: float
    end_time: float
    title_suggestion: str
    hook: str              # Opening line
    virality_score: float
    moments: List[Moment]
```

## Error Handling

```python
class VideoIndexerError(Exception):
    """Base exception for video indexer."""

class VideoNotFoundError(VideoIndexerError):
    """Video ID not found on YouTube."""

class TranscriptionError(VideoIndexerError):
    """Audio transcription failed."""

class BrowserConnectionError(VideoIndexerError):
    """Could not connect to browser (Chrome/Edge)."""
```

## Event Hooks

```python
# Progress callbacks for long-running operations
indexer.on_progress = lambda pct, msg: print(f"{pct}%: {msg}")
indexer.on_video_complete = lambda result: log_result(result)
indexer.on_error = lambda error: handle_error(error)
```
