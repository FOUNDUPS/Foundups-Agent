"""Tests for mall-video-catalog.json manifest shape.

Worker E acceptance criteria:
- real demo content exists in stable manifest form
- shape is test-covered
- no flattening of all 012 presence into one creator tile
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

CATALOG_PATH = Path(__file__).parent.parent.parent.parent.parent / "public" / "member" / "mall-video-catalog.json"


@pytest.fixture
def catalog() -> list[dict]:
    """Load the video catalog."""
    assert CATALOG_PATH.exists(), f"Catalog not found at {CATALOG_PATH}"
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def test_hpc_catalog_rebuild_is_isolated_and_idempotent(catalog):
    from scripts.refresh_mall_catalog import project_public_video_lanes

    rebuilt, scoped = project_public_video_lanes(catalog)
    assert rebuilt == catalog
    assert scoped == json.loads(
        CATALOG_PATH.with_name("mall-public-video-catalog.json").read_text(encoding="utf-8")
    )
    assert list(scoped) == ["hpc"]
    projection = scoped["hpc"]
    lane = projection["lane"]
    discovery = next(item for item in catalog if item["foundup_id"] == "hpc")
    assert discovery["videos"] == []
    assert discovery["public_poc_url"] == "https://hpc.foundups.com/"
    assert lane["parent_channels"] == ["move2japan"]
    assert lane["source_id"] == "UC-LSSlOZwpGIRIYihaz8zCw"
    assert projection["voice_resource_url"] == "https://vote.mtrout.com/contact#hpc"
    assert projection["topic"] == "#SchumerOUT"
    assert lane["video_count"] == len(lane["videos"]) >= 9
    target = next(video for video in lane["videos"] if video["video_id"] == "8qO3908bKAM")
    assert target["source_url"] == "https://www.youtube.com/watch?v=8qO3908bKAM"
    assert target["duration_seconds"] == 5990
    for video in lane["videos"]:
        video_id = video["video_id"]
        assert video["embed_url"] == f"https://www.youtube.com/embed/{video_id}"
        assert video["source_url"] in {f"https://www.youtube.com/shorts/{video_id}", f"https://www.youtube.com/watch?v={video_id}"}
        assert video["thumbnail_url"] in {f"https://i.ytimg.com/vi/{video_id}/oardefault.jpg", f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"}
        assert video["source_label"] == "Move2Japan"
        assert video["editorial_label"] in {"Opinion", "Commentary", "Satire"}


def test_vote_member_cards_keep_local_art_unknown_scores_and_separate_hpc_scope(catalog):
    web = CATALOG_PATH.parents[2] / "modules" / "foundups" / "voteballots" / "web"
    projection = json.loads((web / "congressional-cards.json").read_text(encoding="utf-8"))
    assert set(projection) == {"voteballots"}
    lane = projection["voteballots"]["lane"]
    assert lane["foundup_id"] == "voteballots"
    records = lane["videos"]
    assert lane["video_count"] == len(records) == 2
    expected = {
        "chuck-schumer": ("Chuck Schumer", "U.S. Senate", "New York", "#SchumerOUT", "https://www.schumer.senate.gov/"),
        "hakeem-jeffries": ("Hakeem Jeffries", "U.S. House", "New York · District 8", "#JeffriesOUT", "https://jeffries.house.gov/about/"),
    }
    assert {record["video_id"] for record in records} == set(expected)
    for record in records:
        # This public record contains artwork and office identity, never visitor data or invented scores.
        assert set(record) == {
            "video_id", "title", "thumbnail_url", "poster_url", "source_url", "duration_seconds", "member_card",
        }
        member = record["member_card"]
        assert set(member) == {
            "name", "chamber", "constituency", "hashtag", "still_url", "animation_url", "official_url",
            "udp_score", "cu_score",
        }
        name, chamber, constituency, hashtag, official_url = expected[record["video_id"]]
        assert (record["title"], member["name"], member["chamber"], member["constituency"], member["hashtag"]) == (
            name, name, chamber, constituency, hashtag,
        )
        assert member["udp_score"] is None and member["cu_score"] is None
        assert member["official_url"] == official_url
        assert record["duration_seconds"] == 4
        assert record["thumbnail_url"] == member["animation_url"]
        assert record["poster_url"] == member["still_url"]
        slug = {"chuck-schumer": "schumer", "hakeem-jeffries": "jeffries"}[record["video_id"]]
        for value, filename in [
            (record["source_url"], "loop.mp4"),
            (member["animation_url"], "loop.webp"),
            (member["still_url"], "still.webp"),
        ]:
            # Exact reviewed paths also reject schemes, queries, fragments and traversal.
            assert value == f"/member/vote/comics/{slug}-card-{filename}"
            relative = Path(value).relative_to("/member/vote")
            path = (web / relative).resolve()
            assert path.is_relative_to((web / "comics").resolve())
            assert path.is_file() and path.stat().st_size > 0

    scoped = json.loads(CATALOG_PATH.with_name("mall-public-video-catalog.json").read_text(encoding="utf-8"))
    assert set(scoped) == {"hpc"}
    assert all("member_card" not in video for video in scoped["hpc"]["lane"]["videos"])
    existing_ids = {video["video_id"] for entry in catalog for video in entry["videos"]}
    assert set(expected).isdisjoint(existing_ids)


def test_scoped_source_audit_paginates_uploads_and_batches_all_metadata():
    from scripts.refresh_mall_catalog import audit_scoped_youtube_source

    channel_id = "UC-source"
    ids = [f"vid{i:08d}" for i in range(54)]
    calls = []

    class Endpoint:
        def __init__(self, method):
            self.method = method

        def list(self, **params):
            self.params = params
            calls.append((self.method, params))
            return self

        def execute(self):
            if self.method == "channels":
                return {"items": [{
                    "contentDetails": {"relatedPlaylists": {"uploads": "UU-source"}},
                    "statistics": {"videoCount": "56"},
                }]}
            if self.method == "playlistItems":
                first = "pageToken" not in self.params
                return {
                    "items": [{"contentDetails": {"videoId": v}} for v in
                              (ids[:50] if first else ids[49:])],
                    **({"nextPageToken": "next"} if first else {}),
                }
            return {"items": [{
                "id": v,
                "snippet": {
                    "channelId": channel_id, "publishedAt": "2026-11-10T00:00:00Z",
                    "title": "#SCHUMEROUT" if v == ids[0] else "Other",
                    "description": "Schumer  out" if v == ids[50] else "",
                    "tags": ["SchumerOut"] if v == ids[52] else [],
                },
                "status": {"privacyStatus": "public", "embeddable": v != ids[50]},
                "contentDetails": {"duration": "PT30S"},
            } for v in self.params["id"].split(",") if v != ids[-1]]}

    class YouTube:
        def channels(self):
            return Endpoint("channels")

        def playlistItems(self):
            return Endpoint("playlistItems")

        def videos(self):
            return Endpoint("videos")

    result = audit_scoped_youtube_source(YouTube(), channel_id)
    assert result["pages"] == 2
    assert result["playlist_items"] == 55 and result["unique_ids"] == 54
    assert result["channel_video_count"] == 56
    assert result["duplicate_ids"] == [ids[49]]
    assert result["missing_metadata_ids"] == [ids[-1]]
    assert [len(params["id"].split(",")) for method, params in calls if method == "videos"] == [50, 4]
    by_id = {item["video_id"]: item for item in result["candidates"]}
    assert {v: item["matched_fields"] for v, item in by_id.items()} == {
        ids[0]: ["title"], ids[50]: ["description"], ids[52]: ["tags"],
    }
    assert by_id[ids[50]]["embeddable"] is False


def test_hpc_registry_parent_is_registered_and_acyclic():
    path = CATALOG_PATH.parents[2] / "modules" / "foundups" / "foundup_registry.json"
    registry = json.loads(path.read_text(encoding="utf-8"))
    entities = {entry["foundup_id"]: entry for entry in registry["entities"]}
    assert entities["hpc"]["parent_foundup_id"] == "voteballots"
    for foundup_id, entry in entities.items():
        visited = {foundup_id}
        parent_id = entry.get("parent_foundup_id")
        while parent_id:
            assert parent_id in entities, f"{foundup_id}: unknown parent {parent_id}"
            assert parent_id not in visited, f"{foundup_id}: parent cycle at {parent_id}"
            visited.add(parent_id)
            parent_id = entities[parent_id].get("parent_foundup_id")


class TestCatalogStructure:
    """Test overall catalog structure."""

    def test_catalog_is_list(self, catalog: list[dict]):
        assert isinstance(catalog, list)
        assert len(catalog) > 0

    def test_catalog_has_multiple_foundups(self, catalog: list[dict]):
        """012 presence must NOT be flattened into one creator tile."""
        assert len(catalog) >= 4, "Expected at least 4 distinct FoundUp lanes"

    def test_each_entry_has_distinct_foundup_id(self, catalog: list[dict]):
        ids = [entry["foundup_id"] for entry in catalog]
        assert len(ids) == len(set(ids)), "Duplicate foundup_id found"


class TestFoundUpEntryShape:
    """Test individual FoundUp entry shape per spec."""

    REQUIRED_FIELDS = [
        "foundup_id",
        "title",
        "creator",
        "entity",
        "source_type",
        "category",
        "tags",
        "status",
        "video_count",
        "videos",
    ]

    OPTIONAL_FIELDS = [
        "source_id",
        "source_handle",
        "geo",
        "poster_url",
    ]

    def test_all_entries_have_required_fields(self, catalog: list[dict]):
        for entry in catalog:
            for field in self.REQUIRED_FIELDS:
                assert field in entry, f"Missing required field '{field}' in {entry.get('foundup_id', 'unknown')}"

    def test_foundup_id_format(self, catalog: list[dict]):
        for entry in catalog:
            fid = entry["foundup_id"]
            assert isinstance(fid, str)
            assert len(fid) > 0
            assert fid == fid.lower().replace(" ", "_"), f"foundup_id should be lowercase snake_case: {fid}"

    def test_source_type_values(self, catalog: list[dict]):
        valid_types = {
            "youtube_channel", "linkedin_profile", "x_profile",
            "tiktok_profile", "instagram_profile", "derived",
            "github_repo", "external_app", "internal_app", "internal_service",
        }
        for entry in catalog:
            if entry["source_type"] == "project_candidate":
                assert entry["discovery_kind"] == "candidate"
                assert entry["canonical_foundup_id"] is None
                assert entry["launch_readiness"] == "planning_only"
                assert entry["videos"] == [] and entry["video_count"] == 0
                continue
            assert entry["source_type"] in valid_types, f"Invalid source_type: {entry['source_type']}"

    def test_status_values(self, catalog: list[dict]):
        valid_statuses = {"active", "placeholder", "archived", "pending"}
        for entry in catalog:
            if entry["status"] == "incubating":
                assert entry["source_type"] == "internal_app"
                assert entry["canonical_foundup_id"] == entry["foundup_id"]
                assert entry["lifecycle_stage"] == "incubating"
                assert entry["launch_readiness"] == "discoverable_only"
                assert entry["videos"] == [] and entry["video_count"] == 0
                continue
            if entry["status"] == "specified":
                assert entry["source_type"] == "project_candidate"
                assert entry["canonical_foundup_id"] is None
                assert entry["lifecycle_stage"] == "Specified"
                assert entry["launch_readiness"] == "planning_only"
                continue
            assert entry["status"] in valid_statuses, f"Invalid status: {entry['status']}"

    def test_tags_is_list(self, catalog: list[dict]):
        for entry in catalog:
            assert isinstance(entry["tags"], list)
            assert all(isinstance(tag, str) for tag in entry["tags"])

    def test_video_count_matches_videos_array(self, catalog: list[dict]):
        for entry in catalog:
            assert entry["video_count"] == len(entry["videos"]), (
                f"video_count mismatch in {entry['foundup_id']}: "
                f"count={entry['video_count']}, actual={len(entry['videos'])}"
            )


class TestVideoEntryShape:
    """Test individual video entry shape per spec."""

    REQUIRED_VIDEO_FIELDS = [
        "video_id",
        "title",
        "timestamp",
        "duration_seconds",
    ]

    OPTIONAL_VIDEO_FIELDS = [
        "thumbnail_url",
        "embed_url",
        "source_url",
        "poster_url",
        "is_live",
    ]

    def test_all_videos_have_required_fields(self, catalog: list[dict]):
        for entry in catalog:
            for video in entry["videos"]:
                for field in self.REQUIRED_VIDEO_FIELDS:
                    assert field in video, (
                        f"Missing required field '{field}' in video {video.get('video_id', 'unknown')} "
                        f"of {entry['foundup_id']}"
                    )

    def test_video_id_unique_within_foundup(self, catalog: list[dict]):
        for entry in catalog:
            ids = [v["video_id"] for v in entry["videos"]]
            assert len(ids) == len(set(ids)), f"Duplicate video_id in {entry['foundup_id']}"

    def test_timestamp_is_iso_format(self, catalog: list[dict]):
        import re
        iso_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        for entry in catalog:
            for video in entry["videos"]:
                ts = video["timestamp"]
                assert iso_pattern.match(ts), f"Invalid timestamp format: {ts}"

    def test_duration_is_non_negative(self, catalog: list[dict]):
        for entry in catalog:
            for video in entry["videos"]:
                assert video["duration_seconds"] >= 0


class TestExpectedFoundUps:
    """Test that expected 012 lanes are present."""

    EXPECTED_LANES = [
        "move2japan",
        "antifafm",
        "foundups_main",
        "undaodu",
    ]

    def test_core_youtube_lanes_present(self, catalog: list[dict]):
        ids = {entry["foundup_id"] for entry in catalog}
        for lane in self.EXPECTED_LANES:
            assert lane in ids, f"Expected lane '{lane}' not found in catalog"

    def test_lanes_are_distinct_entities(self, catalog: list[dict]):
        """Each lane should have its own entity, not all collapsed to '012'."""
        entities = {entry["entity"] for entry in catalog}
        assert len(entities) > 1, "All lanes collapsed to same entity"

    def test_youtube_lanes_have_source_ids(self, catalog: list[dict]):
        youtube_entries = [e for e in catalog if e["source_type"] == "youtube_channel"]
        for entry in youtube_entries:
            assert entry.get("source_id"), f"YouTube lane {entry['foundup_id']} missing source_id"
            assert entry["source_id"].startswith("UC"), f"Invalid YouTube channel ID: {entry['source_id']}"


class TestCategoryDiversity:
    """Test that catalog has category diversity."""

    def test_multiple_categories(self, catalog: list[dict]):
        categories = {entry["category"] for entry in catalog}
        assert len(categories) >= 3, f"Expected at least 3 categories, got: {categories}"

    def test_expected_categories_present(self, catalog: list[dict]):
        categories = {entry["category"] for entry in catalog}
        expected = {"travel", "media", "music"}
        for cat in expected:
            assert cat in categories, f"Expected category '{cat}' not found"


class TestProjectionMetadata:
    """Test projection-ready enrichment fields (Phase 2)."""

    PROJECTION_FIELDS = [
        "creator_id",
        "creator_display",
        "topic_family",
        "related_lanes",
        "display_order",
    ]

    def test_all_entries_have_projection_fields(self, catalog: list[dict]):
        """All lanes must have projection metadata for Red Dog filtering."""
        for entry in catalog:
            for field in self.PROJECTION_FIELDS:
                assert field in entry, (
                    f"Missing projection field '{field}' in {entry['foundup_id']}"
                )

    def test_creator_id_is_consistent(self, catalog: list[dict]):
        """All 012 lanes should share same creator_id."""
        creator_ids = {entry["creator_id"] for entry in catalog}
        assert "012" in creator_ids, "Expected creator_id '012' in catalog"

    def test_topic_family_values(self, catalog: list[dict]):
        """topic_family must be one of defined values."""
        valid_families = {
            "life", "consciousness", "startup", "resistance",
            "ai-education", "science", "media", "commerce", "infrastructure",
        }
        for entry in catalog:
            assert entry["topic_family"] in valid_families, (
                f"Invalid topic_family '{entry['topic_family']}' in {entry['foundup_id']}"
            )

    def test_related_lanes_are_valid_refs(self, catalog: list[dict]):
        """related_lanes must reference existing foundup_ids."""
        all_ids = {entry["foundup_id"] for entry in catalog}
        for entry in catalog:
            for ref in entry["related_lanes"]:
                assert ref in all_ids, (
                    f"Invalid related_lane '{ref}' in {entry['foundup_id']} - not in catalog"
                )

    def test_display_order_is_unique(self, catalog: list[dict]):
        """display_order must be unique across all lanes."""
        orders = [entry["display_order"] for entry in catalog]
        assert len(orders) == len(set(orders)), "Duplicate display_order found"

    def test_geo_is_filled(self, catalog: list[dict]):
        """All lanes must have non-null geo for location projection."""
        for entry in catalog:
            assert entry.get("geo") is not None, (
                f"Missing geo in {entry['foundup_id']}"
            )

    def test_all_tags_include_012_lane(self, catalog: list[dict]):
        """All 012 lanes should have '012-lane' tag for filtering."""
        for entry in catalog:
            assert "012-lane" in entry["tags"], (
                f"Missing '012-lane' tag in {entry['foundup_id']}"
            )


class TestNonVideoFoundUps:
    """Test non-video FoundUp types (github_repo, external_app, internal_app, internal_service)."""

    NON_VIDEO_SOURCE_TYPES = {"github_repo", "external_app", "internal_app", "internal_service"}

    def test_external_url_present_for_non_video_types(self, catalog: list[dict]):
        """Launched destinations need URLs; unfinished apps retain a gated door."""
        for entry in catalog:
            if entry["source_type"] in self.NON_VIDEO_SOURCE_TYPES:
                if entry["source_type"] == "internal_app" and entry.get("launch_readiness") == "discoverable_only":
                    assert entry["canonical_foundup_id"] == entry["foundup_id"]
                    assert entry["routing_prefix"] == "/f/" + entry["canonical_foundup_id"]
                    assert entry["entry_copy"].strip(), "Unfinished app must explain its limits"
                    assert entry["entry_url"] == ""
                    assert entry["videos"] == [] and entry["video_count"] == 0
                    continue
                assert "external_url" in entry and entry["external_url"], (
                    f"Missing external_url in {entry['foundup_id']} "
                    f"(source_type={entry['source_type']})"
                )

    def test_external_url_is_https(self, catalog: list[dict]):
        """external_url must be a valid https URL."""
        for entry in catalog:
            url = entry.get("external_url")
            if url:
                assert url.startswith("https://"), (
                    f"external_url must be https in {entry['foundup_id']}: {url}"
                )


class TestDiscoveryCardIdentity:
    """Explicit identities prevent creator lanes and plans becoming fake FoundUps."""

    def test_canonical_identity_maps_registered_foundups_only(self, catalog):
        registry_path = CATALOG_PATH.parents[2] / "modules/foundups/foundup_registry.json"
        registry = json.loads(registry_path.read_text(encoding="utf-8"))["entities"]
        registered = {item["foundup_id"] for item in registry}
        for item in catalog:
            assert "canonical_foundup_id" in item
            canonical = item["canonical_foundup_id"]
            assert canonical is None or canonical in registered
        by_id = {item["foundup_id"]: item for item in catalog}
        assert by_id["antifafm"]["canonical_foundup_id"] == "antifafm_001"
        assert by_id["science_swarm"]["canonical_foundup_id"] == "science_swarm_hub"
        assert len(catalog) == 18
        assert sum(item["canonical_foundup_id"] is not None for item in catalog) == 15
        assert len(by_id) == len(catalog), "Root cards must have unique identities"
        assert sum(item["foundup_id"] == "classaction" for item in catalog) == 1
        assert sum(item["foundup_id"] == "classaction" for item in registry) == 1
        assert by_id["classaction"]["canonical_foundup_id"] == "classaction"
        assert by_id["classaction"]["routing_prefix"] == "/f/classaction"
        assert not any(identifier.startswith("classaction_") for identifier in by_id)
        hidden = {item["foundup_id"] for item in registry if item.get("public_surface_status") == "hidden"}
        assert not hidden.intersection(item["canonical_foundup_id"] for item in catalog)
        assert by_id["kids_episodes"]["canonical_foundup_id"] == "kids_episodes"
        for identifier in ("undaodu", "foundups_main"):
            assert by_id[identifier]["canonical_foundup_id"] is None
        assert not any(identifier.startswith("linkedin_") for identifier in by_id)
        approved_linkedin = {
            "undaodu": "https://www.linkedin.com/in/openstartup/",
            "foundups_main": "https://www.linkedin.com/company/foundups/",
            "esingularity_001": "https://www.linkedin.com/company/esingularity/",
        }
        assert {identifier: item["linkedin_url"] for identifier, item in by_id.items()
                if item.get("linkedin_url")} == approved_linkedin

    def test_house_is_planning_only_without_member_admission(self, catalog):
        house = next(item for item in catalog if item["foundup_id"] == "foundups_house_project")
        assert house["canonical_foundup_id"] is None
        assert house["discovery_kind"] == "candidate"
        assert house["source_type"] == "project_candidate"
        assert house["launch_readiness"] == "planning_only"
        assert house["entry_url"] == ""
        assert not house.get("routing_prefix") and not house.get("data_namespace")
        assert house["videos"] == [] and house["video_count"] == 0
        assert house["public_plan_url"] == (
            "https://github.com/FOUNDUPS/Foundups-Agent/blob/72a3182c70974f0523be91d5ce4bd32808d824bc/"
            "modules/foundups/docs/PFMALL_OPPORTUNITY_INSTANCE_MODEL.md"
        )

class TestDerivedLanes:
    """Test derived lane conditional fields."""

    def test_derived_lanes_have_parent_channels(self, catalog: list[dict]):
        """Derived lanes must declare parent_channels."""
        for entry in catalog:
            if entry["source_type"] == "derived":
                assert "parent_channels" in entry, (
                    f"Missing parent_channels in derived lane {entry['foundup_id']}"
                )
                assert isinstance(entry["parent_channels"], list), (
                    f"parent_channels must be a list in {entry['foundup_id']}"
                )
                assert len(entry["parent_channels"]) > 0, (
                    f"parent_channels must not be empty in {entry['foundup_id']}"
                )

    def test_derived_lanes_have_derivation_method(self, catalog: list[dict]):
        """Derived lanes must declare derivation_method."""
        valid_methods = {"manual_curation", "topic_tag", "ai_classification"}
        for entry in catalog:
            if entry["source_type"] == "derived":
                assert "derivation_method" in entry, (
                    f"Missing derivation_method in derived lane {entry['foundup_id']}"
                )
                assert entry["derivation_method"] in valid_methods, (
                    f"Invalid derivation_method '{entry['derivation_method']}' "
                    f"in {entry['foundup_id']}"
                )

    def test_parent_channels_reference_valid_lanes(self, catalog: list[dict]):
        """parent_channels must reference existing foundup_ids."""
        all_ids = {entry["foundup_id"] for entry in catalog}
        for entry in catalog:
            if entry["source_type"] == "derived" and "parent_channels" in entry:
                for ref in entry["parent_channels"]:
                    assert ref in all_ids, (
                        f"Invalid parent_channel '{ref}' in {entry['foundup_id']}"
                    )
