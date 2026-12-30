# pfMALL Discovery Interface

## Public API

### youtube_discovery.py

#### `search_youtube(youtube_service, query, max_results=25, search_type="video", raise_on_error=False)`

Search YouTube for videos or channels.

**Parameters:**
- `youtube_service`: Authenticated googleapiclient YouTube service
- `query`: Search query string
- `max_results`: Maximum results (default 25)
- `search_type`: "video" or "channel"
- `raise_on_error`: optional strict callers receive a sanitized RuntimeError instead of an empty/partial result on provider failure. Exception URLs and credentials are never logged. HPC uses strict mode; discovery/admission remains proposals-only.

**Returns:** `List[DiscoveryProposal]`

#### `search_by_topic(youtube_service, topic, include_videos=True, include_channels=False, max_results=25)`

Search by topic with optional channel inclusion.

**Returns:** `List[DiscoveryProposal]`

### foundup_matcher.py

#### `load_catalog_targets(catalog_path=None)`

Load YouTube-backed FoundUps from catalog.

**Returns:** `List[CatalogTarget]`

#### `match_to_foundup(channel_id, title, description, targets)`

Match discovered content to existing FoundUp with disambiguation.

**Matching Policy (priority order):**
1. Exact channel_id match (confidence: 1.0)
2. Ambiguous shared-topic match (confidence: 0.3-0.5, returns candidates)
3. Single tag overlap match (confidence: 0.3-0.7)
4. Category match (confidence: 0.2)
5. Unmatched (confidence: 0.0)

**Returns:** `Tuple[Optional[str], str, float, List[str]]` - (foundup_id, reason, confidence, ambiguous_candidates)

**Match Reasons:**
- `channel_id_match`: Exact channel identity match
- `ambiguous_shared_topic`: Multiple FoundUps share tag space (e.g., #FFCPLN)
- `tag_overlap:N.NN`: Single FoundUp tag match with score
- `category_match`: Category-based match
- `no_match`: No viable match found

#### `match_proposals(proposals, targets=None)`

Batch match proposals to FoundUps.

**Returns:** `List[DiscoveryProposal]` with match fields populated

#### `load_all_video_lane_targets(catalog_path=None) -> List[CatalogTarget]`

Load both `youtube_channel` and `derived` lanes from `public/member/mall-video-catalog.json`.

#### `match_indexed_video_to_foundups(channel_id, title, description="", *, channel_key="", topics=(), visual_tags=(), catalog_path=None) -> Dict[str, Any]`

Map an indexed video or cutaway clip to `primary_foundup_id`, `related_foundup_ids`, and typed `A_rel` `a_rel_tile_targets` (`tile:investor:*`, `tile:opus:*`, `tile:market:*`, `tile:stream:lane.*`).

### fractal_video_facets.py

#### `extract_fractal_mall_video_facets(*, video_id, channel_key, channel_id="", title="", description="", content_type="upload", duration_sec=None, playlists=(), visibility="unlisted", index_doc=None, min_standalone_upload_duration_sec=60.0, clips_playlist_names=("clips", "Clips"), rights_state="RIGHTS_VERIFIED", is_transduced_derivative=False, catalog_path=None) -> Dict[str, Any]`

Derive `fractal_mall_video_facets.v1` metadata:
- `asset_role`: `"cutaway_clip" | "short" | "standalone_upload" | "livestream_archive" | "transduced_derivative"`
- `visibility_scope`: `"principal_only"` for `Unlisted` / `"clips"` cutaways (never leaked into `public_mall`); `"public"` only for verified public catalog videos
- `visual_cues`: `shot_type`, `gaze_or_action` (e.g. `character_looking`, `pov_walking`, `water_motion`, `rain_atmosphere`), `environment`, `mood`, `audio_profile`
- `reuse_affordances`: `cutaway_broll`, `reaction_insert`, `mashup_segment`, `chapter_anchor`, `twin_lora_training`
- `decomposed_intervals`: Fractal Mall Paper §4 `T_decompose` timestamped sub-anchors (`&t=<sec>s`)
- `foundup_mappings`: `A_rel` cross-branch links

#### `build_fractal_mall_ask_prompt(title, video_id, *, content_type="upload", duration_sec=None, in_clips_playlist=False, channel_entry=None, winning_topics=()) -> str`

Single-line Ask Studio JSON prompt backward-compatible with `video_indexer.src.ask_answer.answer_summary` that captures `asset_role`, `visual_cues`, and `reuse_affordances`.

### fractal_video_index_projector.py

#### `project_indexed_videos_into_fractal_graph(base_graph, *, index_root=None, cutaway_inventory_path=None, mall_video_catalog_path=None, max_public_videos_per_lane=25) -> Dict[str, Any]`

Return an enriched `012_architect` Fractal Tile Graph (`validate_tile_graph == []`, `scan_wsp71_leaks == []`):
- Projects `Unlisted` `"clips"` cutaways under `tile:clips:root` -> `tile:clips:<channel_key>` -> `tile:clip:<channel_key>.<video_id>` (`visibility_scope="principal_only"`, `reusable_candidates -> tile:mod:communication.headless_video_orchestrator`) so `project_public_tile_graph` omits `100%` of private/unlisted cutaways from `public_mall`.
- Enriches verified public `mall-video-catalog.json` lanes with `tile:video:<foundup_id>.<video_id>` children carrying `video_indexer` topics, `T_decompose` intervals, and `A_rel` cross-links.

### proposal_generator.py

#### `generate_discovery_proposals(youtube_service, query, search_type="video", max_results=25, include_channels=False)`

Generate complete proposal report.

**Returns:** Proposal report dict:
```python
{
    "generated_at": "2026-04-13T...",
    "query": "FFCPLN music",
    "search_type": "video",
    "summary": {
        "total_proposals": 25,
        "matched_to_foundup": 5,
        "unmatched": 20,
        "catalog_targets": 4,
    },
    "proposals": [...]
}
```

#### `write_proposal_artifact(report, output_path=None)`

Write proposal to JSON file.

**Returns:** Path written to

#### `format_proposal_summary(report)`

Format report for terminal display.

**Returns:** Formatted string

## Data Structures

### DiscoveryProposal

```python
@dataclass
class DiscoveryProposal:
    query: str
    candidate_type: str  # "video" or "channel"
    video_id: Optional[str] = None
    channel_id: str = ""
    channel_title: str = ""
    title: str = ""
    description: str = ""
    thumbnail_url: str = ""
    embed_url: str = ""
    source_url: str = ""
    published_at: str = ""
    # Matching results
    matched_foundup_id: Optional[str] = None
    match_reason: str = ""
    confidence: float = 0.0
    ambiguous_candidates: List[str] = []  # FoundUp IDs when ambiguous
    review_status: str = "proposed"
```

**Ambiguity Handling:**
When `match_reason == "ambiguous_shared_topic"`:
- `matched_foundup_id` is `None` (no single match)
- `ambiguous_candidates` contains all viable FoundUp IDs
- `confidence` is reduced (0.3-0.5) to reflect uncertainty

### CatalogTarget

```python
@dataclass
class CatalogTarget:
    foundup_id: str
    source_id: str  # YouTube channel ID
    source_handle: str
    tags: List[str]
    category: str
```

## CLI Interface

```bash
python -m modules.ai_intelligence.pfmall_discovery.src.discovery_cli [OPTIONS]
```

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--query` | str | required | Search query |
| `--type` | str | video | "video" or "channel" |
| `--max-results` | int | 25 | Max results |
| `--include-channels` | flag | false | Also search channels |
| `--output` | path | auto | Output path |

## Dependencies

- `youtube_auth`: For `get_authenticated_service()`
- `googleapiclient`: YouTube Data API v3
