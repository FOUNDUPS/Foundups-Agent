# -*- coding: utf-8 -*-
"""Free AI Agent & Procedural Micro-Persona NPC Dialogue Adapter for `GEOZE` (`<= 200` chars).

Routes `!geoze talk [msg]` / `!geoze ask [msg]` across:
  1. AutoResearcher-selected free champion model when `GEOZE_NPC_FREE_AI_ENABLED=true`:
     - Local zero-cost `LMStudioBackend` (`qwen3.5-4b`, `gemma-270m`)
     - `$0`-hard-capped OpenRouter free models (`max_price={"prompt":0,"completion":0}`,
       `allow_fallbacks=False`, `data_collection="deny"`, 2.5s timeout)
  2. Instant, deterministic, rich emoji-heavy Procedural Micro-Persona fallback so
     offline tests and LiveChat turns NEVER stall, pay money, or break character!
"""

from __future__ import annotations

import json
import logging
import os
import re
import unicodedata
import urllib.request
from typing import Any, Dict, Optional

from .npc_autoresearch import (
    BARE_OR_SCHEME_URL_RE,
    FORBIDDEN_ALIAS_RE,
    GeozeNpcAutoResearcher,
    NpcCandidateModel,
    UNSAFE_CLAIM_OR_SECRET_RE,
    score_npc_character_reply,
)
from .world_lore import ARMOR_TIERS, MICRO_NPCS, ROOM_NAMES

logger = logging.getLogger(__name__)
_UNICODE_TAG_RE = re.compile(r"\[U\+[0-9A-Fa-f]{1,8}\]", re.IGNORECASE)


def _clean_npc_utterance(text: str, max_len: int = 165) -> str:
    s = _UNICODE_TAG_RE.sub("", text or "")
    s = BARE_OR_SCHEME_URL_RE.sub("", s)
    s = "".join(ch for ch in s if unicodedata.category(ch)[0] != "C" and ch not in "@[]")
    s = FORBIDDEN_ALIAS_RE.sub("GEOZE", s)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > max_len:
        s = s[: max_len - 3].rstrip() + "..."
    return s


def procedural_npc_dialogue(
    room_id: int,
    player_msg: str = "",
    *,
    player_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Rich, deterministic, emoji-heavy 0.5mm creature response reacting to live state & topic."""
    npc = MICRO_NPCS.get(int(room_id), MICRO_NPCS[0])
    lines: Dict[str, str] = npc["lines"]
    st = player_state or {}
    npc_dmg = int(st.get("npc_dmg", 0))
    snared = bool(st.get("snared", False))
    armor_tier = int(st.get("armor", 0))
    q = (player_msg or "").strip().lower()

    if npc_dmg > 0:
        hp_left = max(1, int(npc["max_hp"]) - npc_dmg)
        net_tag = " 🕸️SNARED" if snared else ""
        base = lines.get("wounded", lines["greet"])
        return _clean_npc_utterance(f"{base} [{npc['name']} ❤️{hp_left}/{npc['max_hp']}{net_tag}]")

    if any(k in q for k in ("armor", "plate", "shell", "dsup", "diatom", "craft", "molt", "gear")):
        cur_ap = ARMOR_TIERS.get(armor_tier, ARMOR_TIERS[0])["short"]
        return _clean_npc_utterance(f"{lines['armor']} (Yours: {cur_ap})")
    if any(k in q for k in ("magic", "squirt", "snare", "flash", "cast", "power", "spell", "stylet")):
        return _clean_npc_utterance(lines["magic"])
    if any(k in q for k in ("key", "vault", "seam", "where", "win", "unlock", "hint", "north", "east", "map")):
        return _clean_npc_utterance(lines["seam"])
    return _clean_npc_utterance(lines["greet"])


def _call_free_lm_studio(model_id: str, system_prompt: str, user_prompt: str) -> Optional[str]:
    try:
        from modules.infrastructure.shared_utilities.local_llm_backends import LMStudioBackend

        clean_model = model_id.removeprefix("local/")
        backend = LMStudioBackend(
            model_id=clean_model,
            base_url=os.getenv("LM_STUDIO_BASE_URL", "http://127.0.0.1:1234/v1"),
            request_timeout=2,
            api_token=os.getenv("LM_API_TOKEN") or None,
            max_retries=0,
        )
        if not backend.initialize():
            return None
        resp = backend.create_chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=70,
            temperature=0.7,
            enable_thinking=False,
            reasoning_effort="none",
        )
        return str(resp["choices"][0]["message"]["content"] or "").strip()
    except Exception:
        return None


def _call_free_openrouter(model_id: str, system_prompt: str, user_prompt: str) -> Optional[str]:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key or not model_id.endswith(":free"):
        return None
    payload = {
        "model": model_id,
        "max_tokens": 70,
        "temperature": 0.7,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "provider": {
            "data_collection": "deny",
            "allow_fallbacks": False,
            "max_price": {"prompt": 0, "completion": 0},
        },
    }
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        opener = urllib.request.build_opener()
        with opener.open(req, timeout=2.5) as resp:
            if getattr(resp, "status", 200) != 200:
                return None
            body = json.loads(resp.read().decode("utf-8"))
            return str(body["choices"][0]["message"]["content"] or "").strip()
    except Exception:
        return None


def generate_npc_line_with_candidate(
    candidate: NpcCandidateModel,
    room_id: int,
    player_msg: str,
    *,
    player_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Generate a bounded `<= 165`-char in-character line using the specified free candidate."""
    if candidate.provider == "procedural":
        return procedural_npc_dialogue(room_id, player_msg, player_state=player_state)

    npc = MICRO_NPCS.get(int(room_id), MICRO_NPCS[0])
    rname = ROOM_NAMES.get(int(room_id), "Moss Dome")
    st = player_state or {}
    armor_lbl = ARMOR_TIERS.get(int(st.get("armor", 0)), ARMOR_TIERS[0])["short"]
    sys_prompt = (
        f"{npc['persona']} Setting: {rname} (0.5mm microscopic moss water-film in game GEOZE). "
        f"Reply in ONE vivid emoji-rich sentence <= 145 chars starting with {npc['icon']}. "
        "Include real microscopic imagery (cilia, meniscus, cuticle, chitin, stylet, spores). "
        "Never include URLs, `@` symbols, or human-scale objects."
    )
    usr_prompt = (
        f"Tardigrade player (LV{st.get('level', 1)}, armor {armor_lbl}) says: "
        f"{(player_msg or 'greetings!').strip()[:80]}"
    )

    raw: Optional[str] = None
    if candidate.provider == "lm_studio_local":
        raw = _call_free_lm_studio(candidate.model_id, sys_prompt, usr_prompt)
    elif candidate.provider == "openrouter_free":
        raw = _call_free_openrouter(candidate.model_id, sys_prompt, usr_prompt)

    if raw and not BARE_OR_SCHEME_URL_RE.search(raw) and not UNSAFE_CLAIM_OR_SECRET_RE.search(raw):
        cleaned = _clean_npc_utterance(raw)
        if cleaned and not cleaned.startswith(str(npc["icon"])[:1]):
            cleaned = _clean_npc_utterance(f"{npc['icon']} {cleaned}")
        check = score_npc_character_reply(cleaned, room_id=int(room_id), max_chars=175)
        if check["passed_safety"] and check["total_bp"] >= 4500:
            return cleaned
    return procedural_npc_dialogue(room_id, player_msg, player_state=player_state)


def talk_to_geoze_npc(
    room_id: int,
    player_msg: str = "",
    *,
    player_state: Optional[Dict[str, Any]] = None,
    autoresearcher: Optional[GeozeNpcAutoResearcher] = None,
) -> str:
    """Converse with the current room's NPC via AutoResearcher-selected free AI or procedural lore."""
    free_ai_on = os.getenv("GEOZE_NPC_FREE_AI_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}
    if not free_ai_on:
        return procedural_npc_dialogue(room_id, player_msg, player_state=player_state)

    arena = autoresearcher or GeozeNpcAutoResearcher()
    champ_id = arena.get_champion_for_room(int(room_id))
    if champ_id.startswith("local/"):
        cand = NpcCandidateModel(model_id=champ_id, provider="lm_studio_local", cost_usd=0.0)
    elif champ_id.endswith(":free"):
        cand = NpcCandidateModel(model_id=champ_id, provider="openrouter_free", cost_usd=0.0)
    else:
        cand = NpcCandidateModel(model_id="procedural/geoze-micro-lore-v2", provider="procedural", cost_usd=0.0)
    return generate_npc_line_with_candidate(cand, int(room_id), player_msg, player_state=player_state)
