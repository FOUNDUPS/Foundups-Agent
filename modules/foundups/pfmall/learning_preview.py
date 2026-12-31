"""Offline RedDog learning preview. The host supplies public lessons and an
authenticated Kitchen transport. This adapter has no HTTP listener or provider.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LearningObject:
    key: str
    title: str
    text: str


def foundups_orientation() -> list[LearningObject]:
    """Use the public introductions from the checkout's three-paper index."""
    papers = Path(__file__).resolve().parents[3] / "WSP_knowledge/docs/Papers"
    lessons = []
    for key, filename in (("mall", "Fractal_Mall.md"), ("reddog", "Red_Dog.md"),
                          ("ecosystem", "FoundUps_Ecosystem.md")):
        heading, introduction, *_ = (papers / filename).read_text(encoding="utf-8").split("\n\n")
        lessons.append(LearningObject(key, heading.removeprefix("# "), introduction))
    return lessons


def request_learning_preview(
    request: str,
    *,
    public_courses: Mapping[str, Sequence[LearningObject]],
    ticket_id: str,
    idempotency_key: str,
    post_command: Callable[[dict], dict],
) -> dict:
    """Process 'Teach me <subject>' against host-selected, public lesson text.

    post_command must submit to the existing authenticated WAVE Kitchen command
    handler and raise on denial. The host owns ticket and retry identity. A
    direction records intent only. The preview uses no private ticket content.
    """
    from engine.contracts import GRAPH_SCHEMA_VERSION, ROOT_TILE_ID
    from engine.registry import EngineRegistry
    from engine.wave.contracts import WaveletName

    prefix = "Teach me "
    if not isinstance(request, str) or len(request) > 168 or not request.casefold().startswith(prefix.lower()):
        raise ValueError("Expected 'Teach me <subject>'")
    subject = request[len(prefix):].strip()
    matches = [name for name in public_courses if name.casefold() == subject.casefold()]
    if len(matches) != 1 or not subject or len(subject) > 160:
        raise ValueError("No unique public course for this subject")
    title = matches[0]
    lessons = public_courses[title]
    if not 1 <= len(lessons) <= 64:
        raise ValueError("Expected 1 to 64 learning objects")

    # One ephemeral host package, regardless of the subject. Lessons are
    # resources inside it. No tenant, FoundUp or catalog entry is registered.
    owner = "learning_preview"
    root = f"tile:{owner}:root"
    resources = [{
        "tile_id": root,
        "parent_tile_id": ROOT_TILE_ID,
        "tile_kind": "system_cube",
        "display_name": title,
        "visibility_scope": "public",
    }]
    for lesson in lessons:
        if not isinstance(lesson.text, str) or not lesson.text.strip() or len(lesson.text) > 4096:
            raise ValueError("Expected bounded nonempty lesson text")
        resources.append({
            "tile_id": f"tile:{owner}:{lesson.key}",
            "parent_tile_id": root,
            "tile_kind": "module",
            "display_name": lesson.title,
            "text": lesson.text,
            "visibility_scope": "public",
            "surfaces": ["document"],
        })
    registry = EngineRegistry()
    manifest = {"foundup_id": owner, "name": title, "version": "1", "tier": "F0_DAE", "lifecycle_stage": "poc"}
    registry.add_package((manifest, {"schema_version": GRAPH_SCHEMA_VERSION, "resources": resources}))

    uri = WaveletName("kitchen", ticket_id, "steward", "main").uri
    command = {
        "command": "create_direction",
        "ticket_id": ticket_id,
        "expected_revision": 0,
        "idempotency_key": idempotency_key,
        "payload": {"wavelet_uri": uri, "direction_text": prefix + title},
    }
    result = post_command(command)
    receipt = result["receipt"]
    if (result.get("status") != "DIRECTED" or receipt.get("command") != "create_direction"
            or receipt.get("ticket_id") != ticket_id or receipt.get("wavelet_uri") != uri
            or receipt.get("direction_text") != command["payload"]["direction_text"]
            or receipt.get("idempotency_key") != idempotency_key):
        raise ValueError("Kitchen direction receipt does not match the request")
    return {"graph": registry.project_public(), "focus": root}
