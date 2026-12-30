# -*- coding: utf-8 -*-
"""Unified Facebook Interface — WSP 3 / WSP 17 Centralized Facebook Page Posting (S11).

Mirrors ``UnifiedLinkedInInterface`` and ``UnifiedXInterface`` with centralized
duplicate prevention (``memory/unified_facebook_history.json``) and delegation to
``AntiDetectionFacebook`` (Meta Graph Page API + tab-isolated ``012`` ``HumanBehavior``).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import json
import logging
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from .facebook_anti_detection_poster import AntiDetectionFacebook

logger = logging.getLogger(__name__)
REPO_ROOT = Path(__file__).resolve().parents[4]


class FacebookContentType(Enum):
    """Types of content posted to Facebook Pages."""

    STREAM_NOTIFICATION = "stream_notification"
    VIDEO_RELEASE = "video_release"
    GIT_COMMIT = "git_commit"
    DEVELOPMENT_UPDATE = "development_update"
    GENERAL_POST = "general_post"


class FacebookPage(Enum):
    """Declarative Facebook Page keys."""

    FOUNDUPS = "foundups"
    UNDAODU = "undaodu"
    MOVE2JAPAN = "move2japan"
    ANTIFAFM = "antifafm"
    HORNETHUNTER = "hornethunter"


@dataclass
class FacebookPostRequest:
    """Unified request structure for Facebook Page posting."""

    content: str
    content_type: FacebookContentType = FacebookContentType.VIDEO_RELEASE
    page: FacebookPage = FacebookPage.FOUNDUPS
    link_url: Optional[str] = None
    duplicate_check_key: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class FacebookPostResult:
    """Result from a unified Facebook Page posting attempt."""

    success: bool
    status: str
    message: str
    timestamp: datetime
    content_type: FacebookContentType
    page: FacebookPage
    transport: str = "none"
    post_url: Optional[str] = None
    duplicate_prevented: bool = False


class UnifiedFacebookInterface:
    """Centralized Facebook Page posting coordinator with durable duplicate protection."""

    def __init__(
        self,
        *,
        history_file: Optional[str | Path] = None,
        poster_factory: Optional[Callable[[str], AntiDetectionFacebook]] = None,
    ) -> None:
        self.history_path = Path(
            history_file or (REPO_ROOT / "memory" / "unified_facebook_history.json")
        ).resolve()
        self._poster_factory = poster_factory or (lambda page_key: AntiDetectionFacebook(page_key=page_key))
        self.posted_content: Dict[str, Any] = {}
        self._load_history()

    def _load_history(self) -> None:
        if not self.history_path.is_file():
            self.posted_content = {}
            return
        try:
            data = json.loads(self.history_path.read_text(encoding="utf-8"))
            self.posted_content = data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            self.posted_content = {}

    def _save_history(self) -> None:
        self.history_path.parent.mkdir(parents=True, exist_ok=True)
        self.history_path.write_text(
            json.dumps(self.posted_content, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def _dup_key(self, request: FacebookPostRequest) -> Optional[str]:
        if not request.duplicate_check_key:
            return None
        return f"{request.content_type.value}_{request.page.value}_{request.duplicate_check_key}"

    def check_duplicate(self, request: FacebookPostRequest) -> bool:
        key = self._dup_key(request)
        if not key:
            return False
        return bool((self.posted_content.get(key) or {}).get("success"))

    def mark_as_posted(self, request: FacebookPostRequest, *, post_url: Optional[str], transport: str) -> None:
        key = self._dup_key(request)
        if not key:
            return
        self.posted_content[key] = {
            "timestamp": datetime.now().isoformat(),
            "content_type": request.content_type.value,
            "page": request.page.value,
            "transport": transport,
            "post_url": post_url,
            "content_length": len(request.content),
            "success": True,
        }
        self._save_history()

    async def post_to_facebook(self, request: FacebookPostRequest) -> FacebookPostResult:
        if not str(request.content or "").strip():
            return FacebookPostResult(
                success=False,
                status="empty_content",
                message="Facebook post content cannot be empty",
                timestamp=datetime.now(),
                content_type=request.content_type,
                page=request.page,
            )

        if self.check_duplicate(request):
            return FacebookPostResult(
                success=False,
                status="duplicate_prevented",
                message="Content already posted to Facebook (duplicate prevented)",
                timestamp=datetime.now(),
                content_type=request.content_type,
                page=request.page,
                duplicate_prevented=True,
            )

        poster = self._poster_factory(request.page.value)
        outcome = poster.post_to_facebook(request.content, link_url=request.link_url)
        ok = bool(outcome.get("success"))
        status = str(outcome.get("status") or ("posted" if ok else "failed"))
        transport = str(outcome.get("transport") or "unknown")
        post_url = outcome.get("post_url")
        if ok:
            self.mark_as_posted(request, post_url=post_url, transport=transport)
        return FacebookPostResult(
            success=ok,
            status=status,
            message=f"Facebook {status} via {transport}",
            timestamp=datetime.now(),
            content_type=request.content_type,
            page=request.page,
            transport=transport,
            post_url=post_url,
        )
