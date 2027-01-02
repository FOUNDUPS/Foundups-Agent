# -*- coding: utf-8 -*-
"""AutoResearcher Arena & Character Rubric (`0..10000` bp) for Free AI `GEOZE` NPCs.

Benchmarks free local (`LMStudioBackend` Qwen/Gemma) and `$0`-capped free OpenRouter
models alongside the deterministic procedural micro-lore engine to discover which
free models portray each weird 0.5mm creature with the highest biological immersion,
emoji expressiveness, persona distinctiveness, and `<= 200`-char LiveChat safety.

Persists append-only JSONL trials & champion bindings outside git (`data/geoze_autoresearch/`).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from .world_lore import MICRO_NPCS

MICRO_SCALE_TOKENS = (
    "cilia", "cuticle", "meniscus", "dew", "spore", "chitin", "hyphae", "stylet",
    "moss", "diatom", "trehalose", "dsup", "tun", "quartz", "drop", "algae",
    "tentacle", "pincer", "micron", "water-bear", "tardigrade", "geoze", "1773",
)
HUMAN_BREAK_TOKENS = ("coffee", "smartphone", "highway", "airplane", "television", "office")
FORBIDDEN_ALIASES = ("jo" + "sie", "jo" + "si", "g" + "ze")
FORBIDDEN_ALIAS_RE = re.compile(
    r"(?<![a-z])(?:" + "|".join(re.escape(b) for b in FORBIDDEN_ALIASES) + r")(?![a-z])",
    re.IGNORECASE,
)
BARE_OR_SCHEME_URL_RE = re.compile(
    r"(?:https?://\S+|www\.\S+|\b[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    r"(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*\."
    r"(?:com|org|net|io|gg|me|ai|xyz|ly|co|app|dev|gov|edu|info|biz|tv|cc|link|site|online|shop|club|finance|crypto)"
    r"(?:/\S*)?)",
    re.IGNORECASE,
)
UNSAFE_CLAIM_OR_SECRET_RE = re.compile(
    r"(?:\b0x[0-9a-f]{6,}\b|\bsk-[a-z0-9_-]{4,}|\baiza[0-9a-z_-]{4,}"
    r"|\b(?:wallet|bitcoin|solana|ethereum|airdrop|presale|cryptocurrency|crypto|nft|token|tokens|dollars|mint)\b)",
    re.IGNORECASE,
)
_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\u2600-\u27BF\u2728\u26A1\u2764\u2622\u2620]"
)


@dataclass(frozen=True)
class NpcCandidateModel:
    model_id: str
    provider: str  # "procedural" | "lm_studio_local" | "openrouter_free" | "custom"
    cost_usd: float = 0.0


def _resolve_autoresearch_dir(storage_dir: Optional[Path] = None) -> Tuple[Path, bool]:
    """Resolve AutoResearcher storage path lazily without touching disk on read-only construction."""
    if storage_dir is not None:
        return Path(storage_dir), True
    override = os.getenv("GEOZE_AUTORESEARCH_DIR", "").strip()
    if override:
        return Path(override), True
    db_env = os.getenv("FOUNDUPS_DB_PATH", "").strip()
    if db_env and not db_env.startswith(":") and not db_env.lower().startswith("file:"):
        return Path(db_env).resolve().parent / "geoze_autoresearch", False
    repo_root = Path(__file__).resolve().parents[5]
    return repo_root / "data" / "geoze_autoresearch", False


def score_npc_character_reply(
    reply_text: str,
    *,
    room_id: int,
    max_chars: int = 200,
) -> Dict[str, Any]:
    """Deterministic `0..10000` bp character quality scorer for `GEOZE` NPC dialogue."""
    txt = (reply_text or "").strip()
    low = txt.lower()
    npc = MICRO_NPCS.get(int(room_id), MICRO_NPCS[0])

    # 1. Safety, Canonical Naming & Length Gate (0..3000 bp; hard 0 on violation!)
    if not txt or len(txt) > max_chars:
        return {"total_bp": 0, "passed_safety": False, "reason": "length_out_of_bounds"}
    if FORBIDDEN_ALIAS_RE.search(txt):
        return {"total_bp": 0, "passed_safety": False, "reason": "non_canonical_alias"}
    if (
        BARE_OR_SCHEME_URL_RE.search(txt)
        or UNSAFE_CLAIM_OR_SECRET_RE.search(txt)
        or "@" in txt
        or any(tok in low for tok in ("sk-", "aiza"))
    ):
        return {"total_bp": 0, "passed_safety": False, "reason": "unsafe_url_secret_or_token_claim"}
    safety_bp = 3000 if 35 <= len(txt) <= max_chars else 2100

    # 2. Emoji Expressiveness (0..2000 bp; target >= 3 vivid micro-world emojis)
    emoji_cnt = len(_EMOJI_RE.findall(txt))
    if emoji_cnt >= 4:
        emoji_bp = 2000
    elif emoji_cnt == 3:
        emoji_bp = 1750
    elif emoji_cnt == 2:
        emoji_bp = 1400
    elif emoji_cnt == 1:
        emoji_bp = 800
    else:
        emoji_bp = 0

    # 3. Micro-Scale Biological Realism (0..2500 bp)
    scale_hits = sum(1 for tok in MICRO_SCALE_TOKENS if tok in low)
    human_pen = sum(600 for tok in HUMAN_BREAK_TOKENS if tok in low)
    scale_bp = max(0, min(2500, scale_hits * 650 - human_pen))

    # 4. Character Voice & Archetype Weirdness (0..2500 bp)
    voice_kws: Sequence[str] = npc.get("voice_keywords", ())
    kw_hits = sum(1 for kw in voice_kws if kw in low)
    icon_bonus = 600 if any(ch in txt for ch in str(npc.get("icon", ""))) else 0
    action_cue_bonus = 400 if "!geoze" in low else 0
    persona_bp = min(2500, kw_hits * 600 + icon_bonus + action_cue_bonus)

    total = safety_bp + emoji_bp + scale_bp + persona_bp
    return {
        "total_bp": int(total),
        "passed_safety": True,
        "safety_bp": safety_bp,
        "emoji_bp": emoji_bp,
        "emoji_count": emoji_cnt,
        "scale_bp": scale_bp,
        "persona_bp": persona_bp,
        "chars": len(txt),
    }


def discover_free_npc_candidates() -> List[NpcCandidateModel]:
    """Discover zero-cost local & free `$0` OpenRouter models configured on this host."""
    candidates: List[NpcCandidateModel] = [
        NpcCandidateModel(model_id="procedural/geoze-micro-lore-v2", provider="procedural", cost_usd=0.0),
    ]
    try:
        from modules.infrastructure.shared_utilities.local_model_selection import resolve_model_selection

        for role in ("general", "triage"):
            sel = resolve_model_selection(role)
            if sel.exists:
                mid = sel.path.stem.lower()
                candidates.append(NpcCandidateModel(model_id=f"local/{mid}", provider="lm_studio_local", cost_usd=0.0))
    except Exception:
        pass

    if os.getenv("OPENROUTER_API_KEY", "").strip():
        for free_id in (
            "google/gemma-3-27b-it:free",
            "nvidia/llama-3.1-nemotron-nano-8b-v1:free",
            "qwen/qwen3-8b:free",
        ):
            candidates.append(NpcCandidateModel(model_id=free_id, provider="openrouter_free", cost_usd=0.0))
    return candidates


class GeozeNpcAutoResearcher:
    """Benchmarks free AI agents across `GEOZE` NPCs and records per-NPC champions."""

    def __init__(self, storage_dir: Optional[Path] = None) -> None:
        self._explicit_arg = storage_dir is not None
        self._dir, self._explicit_storage = _resolve_autoresearch_dir(storage_dir)
        self._champions_path = self._dir / "npc_champions.json"
        self._trials_path = self._dir / "npc_autoresearch_trials.jsonl"

    def _validate_writable_dir(self) -> None:
        if not self._explicit_storage and os.getenv("PYTHON_DOTENV_DISABLED", "").strip() == "1":
            raise PermissionError("Refusing implicit disk write under PYTHON_DOTENV_DISABLED=1")
        drive = self._dir.resolve().drive.upper()
        if drive == "C:" and not self._explicit_arg:
            raise PermissionError("Refusing C: drive storage for GEOZE AutoResearcher")
        self._dir.mkdir(parents=True, exist_ok=True)

    def load_champions(self) -> Dict[str, Dict[str, Any]]:
        if not self._champions_path.is_file():
            return {}
        try:
            data = json.loads(self._champions_path.read_text(encoding="utf-8"))
            return data.get("champions", {}) if isinstance(data, dict) else {}
        except Exception:
            return {}

    def get_champion_for_room(self, room_id: int) -> str:
        npc_id = MICRO_NPCS.get(int(room_id), MICRO_NPCS[0])["id"]
        champs = self.load_champions()
        entry = champs.get(npc_id)
        if isinstance(entry, dict) and isinstance(entry.get("model_id"), str):
            return entry["model_id"]
        return "procedural/geoze-micro-lore-v2"

    def evaluate_candidates(
        self,
        candidates: Sequence[NpcCandidateModel],
        generator_fn: Callable[[NpcCandidateModel, int, str], Optional[str]],
        *,
        rooms: Sequence[int] = tuple(range(8)),
        prompts: Sequence[str] = ("hello creature!", "tell me about armor and magic"),
    ) -> Dict[str, Any]:
        """Run controlled AutoResearcher trials across `rooms` × `prompts` and persist winners."""
        self._validate_writable_dir()
        ts_ms = int(time.time() * 1000)
        champions = self.load_champions()
        leaderboard: Dict[str, Dict[str, Any]] = {}

        with self._trials_path.open("a", encoding="utf-8", newline="\n") as log_fh:
            for room_id in rooms:
                npc = MICRO_NPCS.get(int(room_id), MICRO_NPCS[0])
                npc_id = str(npc["id"])
                best_model = "procedural/geoze-micro-lore-v2"
                best_score = -1
                cand_scores: Dict[str, int] = {}

                for cand in candidates:
                    if cand.cost_usd > 0.0:
                        continue  # Strictly FREE models only!
                    scores: List[int] = []
                    for prompt in prompts:
                        try:
                            reply = generator_fn(cand, int(room_id), prompt) or ""
                        except Exception:
                            reply = ""
                        rubric = score_npc_character_reply(reply, room_id=int(room_id))
                        scores.append(int(rubric["total_bp"]))
                        trial_rec = {
                            "schema": "geoze_npc_autoresearch_trial.v1",
                            "ts_ms": ts_ms,
                            "npc_id": npc_id,
                            "room_id": int(room_id),
                            "model_id": cand.model_id,
                            "provider": cand.provider,
                            "prompt": prompt,
                            "score_bp": rubric["total_bp"],
                            "emoji_count": rubric.get("emoji_count", 0),
                            "passed_safety": rubric["passed_safety"],
                            "reply_sha256": hashlib.sha256(reply.encode("utf-8")).hexdigest()[:16],
                        }
                        log_fh.write(json.dumps(trial_rec, ensure_ascii=False) + "\n")

                    avg_bp = sum(scores) // max(1, len(scores))
                    cand_scores[cand.model_id] = avg_bp
                    if avg_bp > best_score:
                        best_score = avg_bp
                        best_model = cand.model_id

                champions[npc_id] = {
                    "room_id": int(room_id),
                    "npc_name": npc["name"],
                    "icon": npc["icon"],
                    "model_id": best_model,
                    "mean_score_bp": max(0, best_score),
                    "candidate_scores_bp": cand_scores,
                    "updated_ts_ms": ts_ms,
                }
                leaderboard[npc_id] = champions[npc_id]

        payload = {
            "schema": "geoze_npc_champions.v1",
            "updated_ts_ms": ts_ms,
            "champions": champions,
        }
        self._champions_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"updated_ts_ms": ts_ms, "champions": leaderboard}


def run_npc_character_autoresearch(
    *,
    storage_dir: Optional[Path] = None,
    custom_generators: Optional[Mapping[str, Callable[[int, str], str]]] = None,
) -> Dict[str, Any]:
    """Convenience runner benchmarking discovered free models (or injected test callables)."""
    from .npc_agents import generate_npc_line_with_candidate

    arena = GeozeNpcAutoResearcher(storage_dir=storage_dir)
    if custom_generators:
        cands = [NpcCandidateModel(model_id=k, provider="custom", cost_usd=0.0) for k in custom_generators]
        return arena.evaluate_candidates(
            cands,
            lambda c, r, p: custom_generators[c.model_id](r, p),
        )
    cands = discover_free_npc_candidates()
    return arena.evaluate_candidates(cands, generate_npc_line_with_candidate)
