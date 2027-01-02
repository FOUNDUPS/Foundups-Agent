# -*- coding: utf-8 -*-
"""FoundUps Member (Standard Moderator) & Delegate (Managing Moderator) Dossier Owner.

Implements 012's two-tier moderator/stakeholder taxonomy and scoped per-person logging:
  - Managing Moderators -> `foundups_role="delegate"` (`studio_role="managing_moderator"`),
    synced from YouTube Studio `Settings -> Community moderation -> Managing moderators -> ⋮ -> Copy`.
  - Standard Moderators -> `foundups_role="foundups_member"` (`studio_role="standard_moderator"`),
    seeded with 012's verified 54 Channel IDs and extendable via Studio `Settings -> Community moderation`.

Per-person logs (`.data/foundup_members/logs/<channel_id>.jsonl`):
  - ONLY verified Delegates and FoundUps Members have individual dossier logs.
  - Captures ONLY their livechat messages and YouTube video comments (+ DAE replies).
  - Never joins participants by display name alone (WSP 73 / youtube-conversation-stewardship).
  - Never writes to C: drive or during sealed `PYTHON_DOTENV_DISABLED=1` offline CI unless an
    explicit `log_dir` / `YT_FOUNDUP_MEMBER_LOG_DIR` test path is supplied.

WSP Compliance: WSP 3, WSP 60, WSP 62 (<500 LOC), WSP 71, WSP 73, WSP 91.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import re
from typing import Any, Dict, Iterable, List, Optional, Set

logger = logging.getLogger(__name__)

_CHANNEL_ID_RE = re.compile(r"\b(UC[A-Za-z0-9_-]{22})\b")
_REPO_ROOT = Path(__file__).resolve().parents[4]

# 012-verified Standard Moderators = FoundUps Members (54 canonical YouTube Channel IDs)
DEFAULT_FOUNDUPS_MEMBER_MOD_IDS: frozenset[str] = frozenset({
    "UC1deOGo-Z5hTh9bMiMmJniw",
    "UCV3Ze1N0bIqaJSAkOlf1hIA",
    "UCAbBti_zW-Zbwa7thtOYbFQ",
    "UCn780dmNBoWgnbDY6KUTOPw",
    "UCQNL6RV8ZjKS3zeEgG1LblA",
    "UCVSmg5aOhP4tnQ9KFUg97qA",
    "UCNUPtS7sGwKmZfSyOFxLjcw",
    "UCntC7wnl11tyfD_e2Z9p8iw",
    "UC_2AskvFe9uqp9maCS6bohg",
    "UCnGKs2abGXFMukZA2o9bmAg",
    "UCGUAXs7QfCmLIOvLTprvF1w",
    "UC9RVDhajRLVogGutepsaMjA",
    "UCcFIui8aazgfapOH7QwS66w",
    "UCC004dFJxX9C7V9iUaSES7g",
    "UC0uLYmEWLlPTO4gSkmIIV5A",
    "UCgQ3G5HPGZPbBqtzXmhfFeQ",
    "UCBjCu_KKlf2hNqPrJ7F6aBw",
    "UC5A8RmJ9VSqB9ctcuTsxZ1g",
    "UCvcf3XSz547VG6i22fQwcbg",
    "UC5RmgU1vMaR7ZgGGq8erWEw",
    "UCw8nafc7JYSy7X6653dp7Hw",
    "UCh_DiiFT2ExzSIJkiFJG6dA",
    "UC_lY08knSkEV5FCZj9Xf37A",
    "UCQX4SePgkGAksFaZSxFRy5A",
    "UCfHM9Fw9HD-NwiS0seD_oIA",
    "UCpms9HCT2hXaO_WXcieYAFQ",
    "UC6TJ36UEQ3e1q9PuNpphj8w",
    "UCxNnyyGoIsJmWFxMGmCgP6Q",
    "UC1lpY240tgfR_ZpbILMO0eg",
    "UCq6zrUtm6I-KCiMNhDd_TNg",
    "UCAKVy1K57KXLG-UY1_eS-Qg",
    "UC-7CnEAixxv_jl7jh7HpcCw",
    "UCu9k5yrD67Mx3zAp2bLTtfQ",
    "UCfcP9Tmu3FzSsRvvsJRIflQ",
    "UCfsJTI8LpLSJzO6EvYd3v1A",
    "UCn9DPWi2q8tC9f7QdXpZm4A",
    "UC3EFxXI0ne-TA7Ddj_fSaew",
    "UC99a5bqC4Uc634yB-72VRbw",
    "UC4sbsQh-3FWxPeFxGvQR_6w",
    "UC0K7NNYWJRdpJm_kJCd31Cw",
    "UC729zsnjCZ63kYklZOflVUQ",
    "UC0C6T5g4ABtPbvUd8eq0a7Q",
    "UCE5sYIndn0taYEbYtet7CSg",
    "UCiwNmREe5JqUswxC-YOJyyA",
    "UCSNTUXjAgpd4sgWYP0xoJgw",
    "UCaAwu3N6stFCUQfD4bGgbSg",
    "UCLSnpw7GygTBFqgmC_zvLhg",
    "UCBKs3q9pE1JPtWCbduzHF9w",
    "UCA-hhOwM7m2jc0HW9R8Bv-g",
    "UCfC_dRI7BisqBRp671rcOIA",
    "UCt_XgIOj1dNCENAZrvNmIFg",
    "UCNw6ejaZk0mfTtjexeWcJbQ",
    "UCemO3CFg9lcbNeLITvK0YiA",
    "UCGuHb9H1Xe-ZrKvixoD9J1w",
})


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _resolve_member_base_dir(base_dir: Optional[Path] = None) -> Optional[Path]:
    if base_dir is not None:
        resolved = Path(base_dir).resolve()
    else:
        env_dir = os.getenv("YT_FOUNDUP_MEMBER_LOG_DIR", "").strip()
        if env_dir:
            resolved = Path(env_dir).resolve()
        elif os.getenv("PYTHON_DOTENV_DISABLED") == "1" or "PYTEST_CURRENT_TEST" in os.environ:
            return None
        else:
            resolved = (_REPO_ROOT / ".data" / "foundup_members").resolve()
    drive = resolved.drive.upper()
    if drive == "C:":
        allow_pytest_tmp = False
        if "PYTEST_CURRENT_TEST" in os.environ and (
            base_dir is not None or bool(os.getenv("YT_FOUNDUP_MEMBER_LOG_DIR", "").strip())
        ):
            import tempfile
            try:
                allow_pytest_tmp = resolved.is_relative_to(Path(tempfile.gettempdir()).resolve())
            except Exception:
                allow_pytest_tmp = False
        if not allow_pytest_tmp:
            logger.warning("[MEMBER-DOSSIER] Refusing C: drive path (%s); C: is strictly blocked", resolved)
            return None
    return resolved


def parse_copied_studio_mod_channels(raw_text: Optional[str]) -> List[str]:
    """Extract deduplicated `UC...` channel IDs from Studio 'Copy channel URLs' / comma lists."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        return []
    seen: Set[str] = set()
    ordered: List[str] = []
    for cid in _CHANNEL_ID_RE.findall(raw_text):
        if cid not in seen:
            seen.add(cid)
            ordered.append(cid)
    return ordered


def load_member_delegate_roster(base_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Load `delegates` (Managing Moderators), `foundups_members` (Standard Moderators), and `known_handles`."""
    delegates: Set[str] = set(
        parse_copied_studio_mod_channels(os.getenv("YT_MANAGING_MODERATOR_IDS", ""))
    )
    members: Set[str] = set(DEFAULT_FOUNDUPS_MEMBER_MOD_IDS) | set(
        parse_copied_studio_mod_channels(os.getenv("YT_STANDARD_MODERATOR_IDS", ""))
    )
    known_handles: Dict[str, str] = {}
    root = _resolve_member_base_dir(base_dir)
    roster_file = (root / "roster.json") if root is not None else None
    if roster_file is not None and roster_file.is_file():
        try:
            data = json.loads(roster_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                delegates.update(
                    parse_copied_studio_mod_channels(" ".join(str(x) for x in (data.get("managing_moderators") or ())))
                )
                members.update(
                    parse_copied_studio_mod_channels(" ".join(str(x) for x in (data.get("standard_moderators") or ())))
                )
                raw_handles = data.get("known_handles")
                if isinstance(raw_handles, dict):
                    for h_key, h_cid in raw_handles.items():
                        cid_str = str(h_cid or "").strip()
                        norm_h = str(h_key or "").strip().lstrip("@").strip().lower()
                        if norm_h and _CHANNEL_ID_RE.fullmatch(cid_str):
                            known_handles[norm_h] = cid_str
        except (OSError, ValueError) as exc:
            logger.debug("[MEMBER-DOSSIER] Roster load skipped: %s", exc)
    all_members = members | delegates
    known_handles = {k: v for k, v in known_handles.items() if v in all_members}
    return {"delegates": delegates, "foundups_members": all_members, "known_handles": known_handles}


def save_member_delegate_roster(
    *,
    managing_moderators: Iterable[str] = (),
    standard_moderators: Iterable[str] = (),
    known_handles: Optional[Dict[str, str]] = None,
    source: str = "studio_settings_community_moderation",
    base_dir: Optional[Path] = None,
) -> Optional[Path]:
    """Persist updated Managing Moderators (Delegates) and Standard Moderators (FoundUps Members)."""
    root = _resolve_member_base_dir(base_dir)
    if root is None:
        return None
    current = load_member_delegate_roster(base_dir=root)
    delegates = sorted(
        current["delegates"] | set(parse_copied_studio_mod_channels(" ".join(str(x) for x in managing_moderators)))
    )
    std_mods = sorted(
        current["foundups_members"]
        | set(parse_copied_studio_mod_channels(" ".join(str(x) for x in standard_moderators)))
    )
    merged_handles = dict(current.get("known_handles") or {})
    if isinstance(known_handles, dict):
        allowed = set(std_mods) | set(delegates)
        for h_key, h_cid in known_handles.items():
            norm_h = str(h_key or "").strip().lstrip("@").strip().lower()
            cid_str = str(h_cid or "").strip()
            if norm_h and cid_str in allowed:
                merged_handles[norm_h] = cid_str
    root.mkdir(parents=True, exist_ok=True)
    roster_file = root / "roster.json"
    payload = {
        "schema": "foundup_member_roster.v1",
        "updated_at_utc": _utc_now_iso(),
        "source": source,
        "managing_moderators": delegates,
        "standard_moderators": std_mods,
        "known_handles": dict(sorted(merged_handles.items())),
    }
    roster_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return roster_file


def resolve_member_channel_id(
    channel_id: Optional[str] = None,
    *,
    author_handle: Optional[str] = None,
    chat_db_paths: Iterable[Path] = (),
    base_dir: Optional[Path] = None,
) -> Optional[str]:
    """Resolve a verified Member/Delegate `UC...` ID directly or unambiguously from known livechat handle."""
    if isinstance(channel_id, str) and _CHANNEL_ID_RE.fullmatch(channel_id.strip()):
        cid = channel_id.strip()
        if classify_foundup_member_or_delegate(cid, base_dir=base_dir) is not None:
            return cid
    norm = str(author_handle or "").strip().lstrip("@").strip().lower()
    if len(norm) < 2 or norm in {"unknown", "n/a", "none"}:
        return None
    roster = load_member_delegate_roster(base_dir=base_dir)
    member_ids: Set[str] = roster["foundups_members"]
    known_cid = (roster.get("known_handles") or {}).get(norm)
    if known_cid and known_cid in member_ids:
        return known_cid
    import sqlite3
    compact = norm.replace(" ", "")
    candidates: Set[str] = set()
    from modules.communication.video_comments.src.m2j_comment_triage import resolve_worktree_memory_roots
    roots = resolve_worktree_memory_roots(_REPO_ROOT)
    dbs = list(chat_db_paths) or [
        r / sub for r in roots for sub in ("memory/chat_logs.db", "modules/communication/livechat/memory/chat_logs.db")
    ]
    for db_p in dbs:
        if not Path(db_p).is_file():
            continue
        try:
            with sqlite3.connect(f"file:{Path(db_p).resolve().as_posix()}?mode=ro", uri=True, timeout=1.0) as conn:
                rows = conn.execute(
                    "SELECT DISTINCT user_id FROM chat_messages "
                    "WHERE user_id LIKE 'UC%' AND ("
                    "LOWER(TRIM(REPLACE(username, '@', ''))) = ? "
                    "OR REPLACE(LOWER(TRIM(REPLACE(username, '@', ''))), ' ', '') = ?)",
                    (norm, compact),
                ).fetchall()
                for (uid,) in rows:
                    uid_s = str(uid or "").strip()
                    if uid_s in member_ids:
                        candidates.add(uid_s)
        except Exception:
            continue
    return next(iter(candidates)) if len(candidates) == 1 else None


def classify_foundup_member_or_delegate(
    channel_id: Optional[str], *, base_dir: Optional[Path] = None
) -> Optional[Dict[str, str]]:
    """Classify a verified `UC...` YouTube Channel ID as `delegate` or `foundups_member` (else None)."""
    if not isinstance(channel_id, str):
        return None
    cid = channel_id.strip()
    if not _CHANNEL_ID_RE.fullmatch(cid):
        return None
    roster = load_member_delegate_roster(base_dir=base_dir)
    if cid in roster["delegates"]:
        return {
            "channel_id": cid,
            "foundups_role": "delegate",
            "studio_role": "managing_moderator",
        }
    if cid in roster["foundups_members"]:
        return {
            "channel_id": cid,
            "foundups_role": "foundups_member",
            "studio_role": "standard_moderator",
        }
    return None


def is_registered_mod_or_delegate(channel_id: Optional[str], *, base_dir: Optional[Path] = None) -> bool:
    """Return True if `channel_id` is an authorized Managing Moderator (Delegate) or Standard Moderator (Member)."""
    return classify_foundup_member_or_delegate(channel_id, base_dir=base_dir) is not None


def _cache_verified_member_handle(root: Path, cid: str, author_name: Optional[str]) -> None:
    norm_h = str(author_name or "").strip().lstrip("@").strip().lower()
    if len(norm_h) < 2 or norm_h in {"unknown", "n/a", "none"}:
        return
    roster = load_member_delegate_roster(base_dir=root)
    if (roster.get("known_handles") or {}).get(norm_h) != cid:
        save_member_delegate_roster(known_handles={norm_h: cid}, source="observed_verified_event", base_dir=root)


def _append_member_dossier_entry(
    *, author_channel_id: Optional[str], author_name: Optional[str], surface: str, text: str,
    target_channel_id: Optional[str] = None, video_id: Optional[str] = None, session_id: Optional[str] = None,
    dae_reply: Optional[str] = None, liked: Optional[bool] = None, hearted: Optional[bool] = None,
    base_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Append event to `.data/foundup_members/logs/<channel_id>.jsonl` ONLY for verified Delegates/Members."""
    from modules.communication.video_comments.src.m2j_comment_triage import allow_comment_dossier_capture
    reject = allow_comment_dossier_capture(surface, author_channel_id, target_channel_id, author_name, text)
    if reject:
        return {"captured": False, "reason": reject}
    membership = classify_foundup_member_or_delegate(author_channel_id, base_dir=base_dir)
    if membership is None:
        return {"captured": False, "reason": "not_delegate_or_foundup_member"}
    root = _resolve_member_base_dir(base_dir)
    if root is None:
        return {"captured": False, "reason": "persistence_disabled_in_test_or_c_drive", **membership}
    cid = membership["channel_id"]
    log_path = root / "logs" / f"{cid}.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "schema": "foundup_member_event.v1", "timestamp_utc": _utc_now_iso(), "member_channel_id": cid,
        "author_name": str(author_name or "").strip()[:120], "foundups_role": membership["foundups_role"],
        "studio_role": membership["studio_role"], "surface": surface,
        "target_channel_id": str(target_channel_id or "").strip() or None,
        "video_id": str(video_id or "").strip() or None, "session_id": str(session_id or "").strip() or None,
        "text": str(text or "")[:1000],
        "dae_reply": str(dae_reply)[:1000] if isinstance(dae_reply, str) and dae_reply.strip() else None,
        "liked": liked if isinstance(liked, bool) else None, "hearted": hearted if isinstance(hearted, bool) else None,
    }
    try:
        with open(log_path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        _cache_verified_member_handle(root, cid, author_name)
        return {"captured": True, "log_path": str(log_path), **membership}
    except OSError as exc:
        logger.warning("[MEMBER-DOSSIER] Log write failed for %s: %s", cid, exc)
        return {"captured": False, "reason": "io_error", **membership}


def record_member_livechat_event(
    *,
    author_channel_id: Optional[str],
    author_name: Optional[str],
    message_text: str,
    session_id: Optional[str] = None,
    target_channel_id: Optional[str] = None,
    video_id: Optional[str] = None,
    base_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Capture livechat message ONLY when speaker is a verified Delegate or FoundUps Member."""
    return _append_member_dossier_entry(
        author_channel_id=author_channel_id,
        author_name=author_name,
        surface="livechat",
        text=message_text,
        target_channel_id=target_channel_id,
        video_id=video_id,
        session_id=session_id,
        base_dir=base_dir,
    )


def record_member_comment_event(
    *,
    author_channel_id: Optional[str],
    author_name: Optional[str],
    comment_text: str,
    dae_reply: Optional[str] = None,
    liked: Optional[bool] = None,
    hearted: Optional[bool] = None,
    target_channel_id: Optional[str] = None,
    video_id: Optional[str] = None,
    session_id: Optional[str] = None,
    base_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Capture YouTube comment (+ DAE reply) ONLY when author is a verified Delegate or FoundUps Member."""
    return _append_member_dossier_entry(
        author_channel_id=author_channel_id,
        author_name=author_name,
        surface="video_comment",
        text=comment_text,
        target_channel_id=target_channel_id,
        video_id=video_id,
        session_id=session_id,
        dae_reply=dae_reply,
        liked=liked,
        hearted=hearted,
        base_dir=base_dir,
    )


def extract_studio_community_moderation_dom(driver: Any) -> Dict[str, Any]:
    """Read Managing Moderators (Delegates) & Standard Moderators (Members) from Studio Settings -> Community moderation."""
    script = r"""
    function walkAll(root, selector) {
        if (!root) return [];
        const out = Array.from(root.querySelectorAll ? root.querySelectorAll(selector) : []);
        const nodes = root.querySelectorAll ? root.querySelectorAll('*') : [];
        for (const n of nodes) {
            if (n.shadowRoot) out.push(...walkAll(n.shadowRoot, selector));
        }
        return out;
    }
    const dialog = walkAll(document, 'ytcp-settings-dialog, ytcp-community-settings')[0];
    if (!dialog) return {dialog_open: false, managing: [], standard: []};
    const sections = walkAll(dialog, 'ytcp-form-input-container, .moderator-section, section, div');
    const managing = new Set();
    const standard = new Set();
    for (const sec of sections) {
        const label = ((sec.getAttribute && (sec.getAttribute('label') || sec.getAttribute('aria-label'))) || sec.innerText || '').toLowerCase();
        const links = walkAll(sec, 'a[href*="/channel/UC"]');
        if (!links.length) continue;
        const isManaging = label.includes('managing moderator');
        const isStandard = label.includes('standard moderator');
        if (!isManaging && !isStandard) continue;
        for (const a of links) {
            const m = (a.getAttribute('href') || '').match(/\/channel\/(UC[A-Za-z0-9_-]{22})/);
            if (m) {
                if (isManaging && !isStandard) managing.add(m[1]);
                else if (isStandard && !isManaging) standard.add(m[1]);
            }
        }
    }
    return {
        dialog_open: true,
        managing: Array.from(managing),
        standard: Array.from(standard)
    };
    """
    try:
        res = driver.execute_script(script) or {}
        managing = parse_copied_studio_mod_channels(" ".join(res.get("managing") or ()))
        standard = parse_copied_studio_mod_channels(" ".join(res.get("standard") or ()))
        return {
            "dialog_open": bool(res.get("dialog_open")),
            "managing_moderators": managing,
            "standard_moderators": standard,
        }
    except Exception as exc:
        return {"dialog_open": False, "managing_moderators": [], "standard_moderators": [], "error": type(exc).__name__}
