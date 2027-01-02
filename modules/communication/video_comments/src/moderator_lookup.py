"""
Moderator Lookup - Query existing auto_moderator.db for mod status

Module: communication/video_comments
WSP Reference: WSP 72 (Module Independence - reuse existing database)
Status: Production

This module provides read-only access to the existing auto_moderator.db
database maintained by the livechat module. NO schema modifications.
"""

import os
import sqlite3
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Optional, Dict, List, Tuple

logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parents[4]


def _normalize_lookup_handle(value: Optional[str]) -> str:
    """Normalize a display name or @handle for case-insensitive lookup."""
    if not isinstance(value, str):
        return ""
    cleaned = value.strip().lstrip("@").strip().lower()
    if not cleaned or cleaned in {"unknown", "n/a", "none"}:
        return ""
    return " ".join(cleaned.split())


class ModeratorLookup:
    """
    Query existing auto_moderator.db without modifying schema.

    Database Location: modules/communication/livechat/memory/auto_moderator.db
    Schema: Managed by livechat/AutoModeratorDAE
    Access: READ-ONLY

    Tables Used:
        users (user_id, username, role, last_seen, message_count)
    """

    def __init__(
        self,
        db_path: Optional[Path] = None,
        chat_db_path: Optional[Path] = None,
        conversation_dir: Optional[Path] = None,
    ):
        """
        Initialize moderator & livechat memory lookup.

        Args:
            db_path: Override default auto_moderator.db path (for testing)
            chat_db_path: Override default memory/chat_logs.db path (for testing)
            conversation_dir: Override default memory/conversation dir (for testing)
        """
        if db_path is None:
            rel = Path("modules/communication/livechat/memory/auto_moderator.db")
            self.db_path = rel if rel.exists() else (_REPO_ROOT / rel)
        else:
            self.db_path = Path(db_path)

        env_chat = os.getenv("YT_LIVECHAT_DB_PATH", "").strip()
        if chat_db_path is not None:
            self.chat_db_paths = [Path(chat_db_path)]
        elif env_chat:
            self.chat_db_paths = [Path(env_chat)]
        else:
            self.chat_db_paths = [
                _REPO_ROOT / "memory" / "chat_logs.db",
                _REPO_ROOT / "modules" / "communication" / "livechat" / "memory" / "chat_logs.db",
            ]

        env_conv = os.getenv("YT_CONVERSATION_LOG_DIR", "").strip()
        if conversation_dir is not None:
            self.conversation_dirs = [Path(conversation_dir)]
        elif env_conv:
            self.conversation_dirs = [Path(env_conv)]
        else:
            self.conversation_dirs = [
                _REPO_ROOT / "memory" / "conversation",
                _REPO_ROOT / "modules" / "communication" / "livechat" / "memory" / "conversation",
            ]

        self.mod_db_exists = self.db_path.exists()
        self.chat_db_exists = any(p.exists() for p in self.chat_db_paths)
        self.conv_dir_exists = any(d.exists() for d in self.conversation_dirs)
        self.db_available = bool(self.mod_db_exists or self.chat_db_exists or self.conv_dir_exists)
        if not self.db_available:
            logger.warning(f"[MOD-LOOKUP] No moderator/chat memory stores found (primary: {self.db_path})")
        else:
            logger.info(
                f"[MOD-LOOKUP] Memory ready (auto_mod={self.mod_db_exists}, chat_logs={self.chat_db_exists}, session_logs={self.conv_dir_exists})"
            )

    def get_user_info(self, user_id: str) -> Optional[Dict]:
        """
        Query user by YouTube channel ID in auto_moderator.db.
        """
        if not self.mod_db_exists or not user_id:
            return None

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute(
                "SELECT user_id, username, role, last_seen, message_count "
                "FROM users WHERE user_id = ?",
                (user_id,)
            )

            row = cursor.fetchone()
            conn.close()

            if not row:
                logger.debug(f"[MOD-LOOKUP] User not found: {user_id}")
                return None

            user = {'user_id': row[0], 'username': row[1], 'role': row[2],
                    'last_seen': datetime.fromisoformat(row[3]) if row[3] else None, 'message_count': row[4]}
            logger.debug(f"[MOD-LOOKUP] Found user: {user['username']} (Role: {user['role']})")
            return user
        except Exception as e:
            logger.debug(f"[MOD-LOOKUP] Database query skipped/failed: {e}")
            return None

    def _find_mod_in_auto_moderator_by_name(self, norm_name: str) -> Optional[str]:
        if not self.mod_db_exists or len(norm_name) < 2:
            return None
        try:
            conn = sqlite3.connect(self.db_path)
            try:
                rows = conn.execute(
                    "SELECT username, role FROM users WHERE role IN ('MOD', 'OWNER')"
                ).fetchall()
            finally:
                conn.close()
            for uname, _role in rows:
                if _normalize_lookup_handle(uname) == norm_name:
                    return uname
                compact_db = _normalize_lookup_handle(uname).replace(" ", "")
                compact_q = norm_name.replace(" ", "")
                if len(compact_q) >= 3 and compact_db == compact_q:
                    return uname
        except Exception as exc:
            logger.debug(f"[MOD-LOOKUP] Name query in auto_moderator.db skipped: {exc}")
        return None

    def _find_mod_in_chat_logs(self, user_id: Optional[str], norm_name: str) -> Optional[str]:
        for chat_db in self.chat_db_paths:
            if not chat_db.exists():
                continue
            try:
                conn = sqlite3.connect(chat_db)
                try:
                    if user_id and user_id.startswith("UC"):
                        row = conn.execute(
                            "SELECT username FROM chat_messages "
                            "WHERE user_id = ? AND role IN ('MOD', 'OWNER') "
                            "ORDER BY id DESC LIMIT 1",
                            (user_id,),
                        ).fetchone()
                        if row and row[0]:
                            return str(row[0])
                    if len(norm_name) >= 2:
                        compact = norm_name.replace(" ", "")
                        if len(compact) >= 3:
                            row = conn.execute(
                                "SELECT username FROM chat_messages "
                                "WHERE role IN ('MOD', 'OWNER') "
                                "AND (LOWER(TRIM(REPLACE(username, '@', ''))) = ? "
                                "OR REPLACE(LOWER(TRIM(REPLACE(username, '@', ''))), ' ', '') = ?) "
                                "ORDER BY id DESC LIMIT 1",
                                (norm_name, compact),
                            ).fetchone()
                        else:
                            row = conn.execute(
                                "SELECT username FROM chat_messages "
                                "WHERE role IN ('MOD', 'OWNER') "
                                "AND LOWER(TRIM(REPLACE(username, '@', ''))) = ? "
                                "ORDER BY id DESC LIMIT 1",
                                (norm_name,),
                            ).fetchone()
                        if row and row[0]:
                            return str(row[0])
                finally:
                    conn.close()
            except Exception as exc:
                logger.debug(f"[MOD-LOOKUP] chat_logs.db moderator check skipped: {exc}")
        return None

    def _find_mod_session_lines(self, norm_name: str, max_lines: int = 3) -> Tuple[Optional[str], List[str]]:
        if len(norm_name) < 2:
            return (None, [])
        compact_q = norm_name.replace(" ", "")
        matched_speaker: Optional[str] = None
        collected: List[str] = []
        seen_lines: set = set()
        for conv_dir in self.conversation_dirs:
            if not conv_dir.exists():
                continue
            try:
                session_dirs = sorted(
                    (p for p in conv_dir.glob("session_*") if p.is_dir()),
                    reverse=True,
                )[:10]
                for sdir in session_dirs:
                    mod_file = sdir / "mod_messages.txt"
                    if not mod_file.exists():
                        continue
                    text = mod_file.read_text(encoding="utf-8", errors="ignore")
                    for raw_line in reversed(text.splitlines()):
                        if ": " not in raw_line:
                            continue
                        speaker, words = raw_line.split(": ", 1)
                        norm_sp = _normalize_lookup_handle(speaker)
                        if not norm_sp:
                            continue
                        is_match = (norm_sp == norm_name) or (
                            len(compact_q) >= 3 and norm_sp.replace(" ", "") == compact_q
                        )
                        if not is_match:
                            continue
                        matched_speaker = matched_speaker or speaker.strip()
                        clean_words = " ".join(words.strip().split())
                        if clean_words and clean_words not in seen_lines:
                            seen_lines.add(clean_words)
                            collected.append(clean_words[:180])
                            if len(collected) >= max_lines:
                                collected.reverse()
                                return (matched_speaker, collected)
            except Exception as exc:
                logger.debug(f"[MOD-LOOKUP] mod_messages.txt scan skipped: {exc}")
        collected.reverse()
        return (matched_speaker, collected)

    def is_moderator(
        self, user_id: Optional[str] = None, username: Optional[str] = None,
    ) -> Tuple[bool, Optional[str]]:
        """Check moderator/delegate status via FoundUps Member Dossier, auto_moderator.db, chat_logs.db, and session logs."""
        if user_id and str(user_id).strip().startswith("UC"):
            try:
                from .foundup_member_dossier import classify_foundup_member_or_delegate
                dossier = classify_foundup_member_or_delegate(user_id)
                if dossier is not None:
                    label = str(username or user_id).strip()
                    logger.info("[MOD-LOOKUP] ✅ %s (%s): %s", dossier["foundups_role"].upper(), dossier["studio_role"], label)
                    return (True, label)
            except Exception:
                pass
        if not self.db_available:
            return (False, None)

        if user_id:
            user = self.get_user_info(user_id)
            if user and user.get('role') in ('MOD', 'OWNER'):
                logger.info(f"[MOD-LOOKUP] ✅ MODERATOR (by ID): {user['username']} (role: {user['role']})")
                return (True, user['username'])

        candidate_name = username or (user_id if user_id and not str(user_id).startswith("UC") else None)
        norm_name = _normalize_lookup_handle(candidate_name)

        matched = self._find_mod_in_auto_moderator_by_name(norm_name)
        if matched:
            logger.info(f"[MOD-LOOKUP] ✅ MODERATOR (auto_moderator.db): {matched}")
            return (True, matched)

        matched = self._find_mod_in_chat_logs(user_id, norm_name)
        if matched:
            logger.info(f"[MOD-LOOKUP] ✅ MODERATOR (chat_logs.db): {matched}")
            return (True, matched)

        speaker, _ = self._find_mod_session_lines(norm_name, max_lines=1)
        if speaker:
            logger.info(f"[MOD-LOOKUP] ✅ MODERATOR (session mod_messages.txt): {speaker}")
            return (True, speaker)

        return (False, None)

    def is_active_moderator(
        self,
        user_id: Optional[str] = None,
        activity_window_minutes: int = 10,
        username: Optional[str] = None,
    ) -> Tuple[bool, Optional[str]]:
        """Backward-compatible alias for is_moderator(user_id, username=username)."""
        return self.is_moderator(user_id, username=username)

    def get_user_recent_activity(
        self,
        *,
        author_name: Optional[str] = None,
        author_channel_id: Optional[str] = None,
        max_chat_messages: int = 5,
        max_mod_lines: int = 3,
    ) -> Dict[str, Any]:
        """
        Retrieve bounded recent livechat messages and stripped moderator session words
        for personalizing Studio comment replies.
        """
        norm_name = _normalize_lookup_handle(author_name)
        chat_rows: List[Dict[str, str]] = []
        matched_by = None

        for chat_db in self.chat_db_paths:
            if not chat_db.exists():
                continue
            try:
                conn = sqlite3.connect(chat_db)
                try:
                    rows = []
                    if author_channel_id and str(author_channel_id).startswith("UC"):
                        rows = conn.execute(
                            "SELECT message_text, role, created_at FROM chat_messages "
                            "WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                            (author_channel_id, max_chat_messages * 2),
                        ).fetchall()
                        if rows:
                            matched_by = "channel_id"
                    if not rows and len(norm_name) >= 2:
                        compact = norm_name.replace(" ", "")
                        if len(compact) >= 3:
                            rows = conn.execute(
                                "SELECT message_text, role, created_at FROM chat_messages "
                                "WHERE LOWER(TRIM(REPLACE(username, '@', ''))) = ? "
                                "OR REPLACE(LOWER(TRIM(REPLACE(username, '@', ''))), ' ', '') = ? "
                                "ORDER BY id DESC LIMIT ?",
                                (norm_name, compact, max_chat_messages * 2),
                            ).fetchall()
                        else:
                            rows = conn.execute(
                                "SELECT message_text, role, created_at FROM chat_messages "
                                "WHERE LOWER(TRIM(REPLACE(username, '@', ''))) = ? "
                                "ORDER BY id DESC LIMIT ?",
                                (norm_name, max_chat_messages * 2),
                            ).fetchall()
                        if rows:
                            matched_by = "handle"
                    seen_texts: set = set()
                    for msg_text, role, created_at in rows:
                        clean = " ".join(str(msg_text or "").strip().split())
                        if not clean or clean in seen_texts:
                            continue
                        seen_texts.add(clean)
                        chat_rows.append({
                            "text": clean[:180],
                            "role": str(role or "USER").strip() or "USER",
                            "created_at": str(created_at or ""),
                        })
                        if len(chat_rows) >= max_chat_messages:
                            break
                finally:
                    conn.close()
                if chat_rows:
                    break
            except Exception as exc:
                logger.debug(f"[MOD-LOOKUP] chat_logs.db activity lookup skipped: {exc}")

        chat_rows.reverse()
        mod_speaker, mod_lines = self._find_mod_session_lines(norm_name, max_lines=max_mod_lines)
        is_mod_flag, mod_name = self.is_moderator(author_channel_id, username=author_name)
        return {
            "is_moderator": is_mod_flag,
            "moderator_name": mod_name or mod_speaker,
            "matched_by": matched_by or ("session_log" if mod_lines else None),
            "chat_messages": chat_rows,
            "mod_session_words": mod_lines,
        }

    def format_personalization_lines(
        self,
        *,
        author_name: Optional[str] = None,
        author_channel_id: Optional[str] = None,
        max_chat_messages: int = 5,
        max_mod_lines: int = 3,
        include_role_badge: bool = True,
    ) -> List[str]:
        """Format bounded livechat + moderator session words for reply prompt grounding."""
        activity = self.get_user_recent_activity(
            author_name=author_name,
            author_channel_id=author_channel_id,
            max_chat_messages=max_chat_messages,
            max_mod_lines=max_mod_lines,
        )
        lines: List[str] = []
        if include_role_badge and activity.get("is_moderator"):
            lines.append(
                f"Community role: Recognized channel moderator ({activity.get('moderator_name') or author_name})."
            )
        chat_messages = activity.get("chat_messages") or []
        if chat_messages:
            scope_note = (
                "by channel ID"
                if activity.get("matched_by") == "channel_id"
                else f"under handle @{str(author_name or '').lstrip('@')}"
            )
            lines.append(f"Recent live chat messages {scope_note} (oldest to newest, quoted context):")
            for msg in chat_messages:
                if include_role_badge:
                    lines.append(f"- [{msg['role']}] {msg['text']}")
                else:
                    lines.append(f"- \"{msg['text']}\"")
        mod_words = activity.get("mod_session_words") or []
        if mod_words:
            header = (
                "Moderator live session words (stripped session log, oldest to newest):"
                if include_role_badge
                else "Prior live session remarks by this commenter (oldest to newest):"
            )
            lines.append(header)
            for w in mod_words:
                lines.append(f"- \"{w}\"")
        return lines

    def sync_moderators_from_api(
        self,
        youtube_service,
        live_chat_id: str
    ) -> int:
        """
        Pull moderator list from YouTube API and sync to database.

        USER INSIGHT (2025-12-24): Research YouTube API - pull channel mods directly
        instead of relying on chat activity to populate database.

        API: GET https://www.googleapis.com/youtube/v3/liveChat/moderators
        Required: liveChatId, part=snippet
        Quota: Unknown (likely 1-5 units)

        Args:
            youtube_service: Authenticated YouTube API service
            live_chat_id: Live chat ID to pull moderators from

        Returns:
            Number of moderators synced to database

        Example:
            >>> from modules.platform_integration.youtube_auth import get_youtube_service
            >>> service = get_youtube_service()
            >>> lookup = ModeratorLookup()
            >>> count = lookup.sync_moderators_from_api(service, live_chat_id)
            >>> print(f"Synced {count} moderators")
        """
        if not self.db_available:
            logger.error("[MOD-LOOKUP] Database unavailable - cannot sync")
            return 0

        try:
            # Call YouTube API liveChatModerators.list
            request = youtube_service.liveChatModerators().list(
                liveChatId=live_chat_id,
                part="snippet",
                maxResults=50  # Max allowed per page
            )

            moderators_synced = 0
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            while request is not None:
                response = request.execute()

                for item in response.get('items', []):
                    snippet = item.get('snippet', {})
                    moderator_details = snippet.get('moderatorDetails', {})

                    channel_id = moderator_details.get('channelId')
                    display_name = moderator_details.get('displayName')

                    if not channel_id or not display_name:
                        continue

                    # Insert or update in database
                    cursor.execute('''
                        INSERT OR REPLACE INTO users (user_id, username, role, last_seen, message_count)
                        VALUES (?, ?, 'MOD', ?, COALESCE((SELECT message_count FROM users WHERE user_id = ?), 0))
                    ''', (channel_id, display_name, datetime.now().isoformat(), channel_id))

                    moderators_synced += 1
                    logger.info(f"[MOD-LOOKUP] Synced moderator: {display_name} ({channel_id})")

                # Handle pagination
                request = youtube_service.liveChatModerators().list_next(request, response)

            conn.commit()
            conn.close()

            logger.info(f"[MOD-LOOKUP] ✅ Synced {moderators_synced} moderators from YouTube API")
            return moderators_synced

        except Exception as e:
            logger.error(f"[MOD-LOOKUP] Failed to sync from API: {e}")
            return 0

    def get_all_active_moderators(
        self,
        activity_window_minutes: int = 10
    ) -> list[Dict]:
        """
        Get all moderators active within last N minutes.

        Returns:
            [
                {'user_id': str, 'username': str, 'role': str, 'last_seen': datetime},
                ...
            ]
        """
        if not self.db_available:
            return []

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cutoff = datetime.now() - timedelta(minutes=activity_window_minutes)
            cutoff_str = cutoff.isoformat()

            cursor.execute(
                "SELECT user_id, username, role, last_seen "
                "FROM users "
                "WHERE role IN ('MOD', 'OWNER') AND last_seen >= ?",
                (cutoff_str,)
            )

            rows = cursor.fetchall()
            conn.close()

            active_mods = []
            for row in rows:
                active_mods.append({
                    'user_id': row[0],
                    'username': row[1],
                    'role': row[2],
                    'last_seen': datetime.fromisoformat(row[3]) if row[3] else None
                })

            logger.info(f"[MOD-LOOKUP] Found {len(active_mods)} active moderators")
            return active_mods

        except Exception as e:
            logger.error(f"[MOD-LOOKUP] Failed to get active moderators: {e}")
            return []


# CLI test interface
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    lookup = ModeratorLookup()

    # Test 1: Query specific user
    print("\n=== Test 1: Query specific moderator ===")
    is_mod, name = lookup.is_active_moderator("UC_2AskvFe9uqp9maCS6bohg", activity_window_minutes=10080)  # 1 week
    print(f"Result: is_mod={is_mod}, name={name}")

    # Test 2: Get all active mods
    print("\n=== Test 2: All active moderators ===")
    active = lookup.get_all_active_moderators(activity_window_minutes=10080)  # 1 week
    for mod in active:
        print(f"  {mod['username']} ({mod['role']}) - last seen: {mod['last_seen']}")

    # Test 3: Query regular user
    print("\n=== Test 3: Query regular user ===")
    is_mod, name = lookup.is_active_moderator("UCJ-uCjcvW4sDNVE1WDp8tpQ", activity_window_minutes=10080)
    print(f"Result: is_mod={is_mod}, name={name}")
