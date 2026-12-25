"""
pfMALL YouTube Discovery - AI hook for exploratory video/channel discovery
and Indexing-to-Fractal-Mall video/cutaway projection.

WSP References:
- WSP 3: AI Intelligence domain
- WSP 97: Truthful discovery (no fake claims)
"""

from modules.ai_intelligence.pfmall_discovery.src.foundup_matcher import (
    load_all_video_lane_targets,
    load_catalog_targets,
    match_indexed_video_to_foundups,
    match_to_foundup,
)
from modules.ai_intelligence.pfmall_discovery.src.fractal_video_facets import (
    FACET_SCHEMA_VERSION,
    build_fractal_mall_ask_prompt,
    extract_fractal_mall_video_facets,
    parse_timestamp_seconds,
)
from modules.ai_intelligence.pfmall_discovery.src.fractal_video_index_projector import (
    CLIPS_ROOT_TILE_ID,
    project_indexed_videos_into_fractal_graph,
)
from modules.ai_intelligence.pfmall_discovery.src.proposal_generator import (
    generate_discovery_proposals,
    write_proposal_artifact,
)
from modules.ai_intelligence.pfmall_discovery.src.youtube_discovery import (
    DiscoveryProposal,
    search_youtube,
)

__all__ = [
    "CLIPS_ROOT_TILE_ID",
    "DiscoveryProposal",
    "FACET_SCHEMA_VERSION",
    "build_fractal_mall_ask_prompt",
    "extract_fractal_mall_video_facets",
    "generate_discovery_proposals",
    "load_all_video_lane_targets",
    "load_catalog_targets",
    "match_indexed_video_to_foundups",
    "match_to_foundup",
    "parse_timestamp_seconds",
    "project_indexed_videos_into_fractal_graph",
    "search_youtube",
    "write_proposal_artifact",
]
