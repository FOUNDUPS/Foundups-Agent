"""Read publication facts for one YouTube video on the server."""

from dataclasses import dataclass, field
import re

import httpx


class ReactionProviderUnavailable(RuntimeError):
    """The provider did not return an authoritative observation."""


@dataclass(frozen=True)
class VideoObservation:
    exists: bool
    privacy: str
    embeddable: bool
    processed: bool
    duration_ms: int


@dataclass(frozen=True)
class YouTubeReactionVerifier:
    api_key: str = field(repr=False)

    def __call__(self, video_id: str) -> VideoObservation:
        try:
            response = httpx.get(
                "https://youtube.googleapis.com/youtube/v3/videos",
                params={"id": video_id, "part": "status,contentDetails",
                        "fields": "items(id,status(privacyStatus,embeddable,uploadStatus),contentDetails/duration)"},
                headers={"X-Goog-Api-Key": self.api_key},
                timeout=5.0, follow_redirects=False,
            )
            response.raise_for_status()
            items = response.json()["items"]
            if items == []:
                return VideoObservation(False, "unavailable", False, False, 0)
            if len(items) != 1 or items[0]["id"] != video_id:
                raise ValueError
            status = items[0]["status"]
            duration = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)(?:\.(\d{1,3}))?S)?",
                                    items[0]["contentDetails"]["duration"])
            if not duration or not any(duration.groups()):
                raise ValueError
            hours, minutes, seconds, fraction = duration.groups()
            milliseconds = (int(hours or 0) * 3600 + int(minutes or 0) * 60 + int(seconds or 0)) * 1000
            milliseconds += int((fraction or "0").ljust(3, "0"))
            if type(status["embeddable"]) is not bool or not isinstance(status["privacyStatus"], str):
                raise ValueError
            return VideoObservation(True, status["privacyStatus"], status["embeddable"],
                                    status["uploadStatus"] == "processed", milliseconds)
        except (httpx.HTTPError, IndexError, KeyError, TypeError, ValueError):
            raise ReactionProviderUnavailable("provider_verification_unavailable") from None
