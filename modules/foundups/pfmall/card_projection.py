"""Offline decorations only. Never enumerates a folder or publishes source assets."""
import hashlib
import json
from pathlib import Path
import re

from modules.foundups.public_catalog_projector.src.projector import is_public_catalog_eligible


def unique(rows):
    result = {}
    for row in rows:
        key = row["foundup_id"]
        if not re.fullmatch(r"[a-z0-9_-]+", key) or key in result:
            raise ValueError("invalid or duplicate card identity")
        result[key] = row
    return result


def project(registry, catalog, scores=None, approvals=(), read_asset=None):
    """Trusted inputs: committed public catalog,  owner-reviewed
    public subset of artwork. read_asset receives only the approved SHA-256.
    Never pass client-supplied approvals or infer membership from this output.
    """
    if catalog.get("projection") != "public_catalog":
        raise ValueError("wrong audience")
    eligible = unique(registry["entities"])
    visible = unique(catalog["entities"])
    art = unique(approvals)
    if art.keys() - visible.keys():
        raise ValueError("art outside approved catalog")
    result = {}
    for key in visible:
        if not is_public_catalog_eligible(eligible.get(key, {})):
            raise ValueError("catalog no longer authorized")
        # Only reviewed public destinations, bound to the catalog identity.
        # Ignore the legacy scores argument even for previously assessed rows.
        card = {"capability": {
            "gotjunk_001": "Coordinate a pickup",
            "kosei": "Plan social content",
            "holoindex_prod_01": "Search code and modules",
            "esingularity_001": "Explore community reuse",
            "move2japan": "Compare Fukui homes",
            "hpc": "Explore satirical commentary",
        }.get(key, "View details")}
        entity = visible[key]
        for fid, field, url, title in (
            ("hpc", "poc_url", "https://hpc.foundups.com/", "hpc.foundups.com"),
            ("esingularity_001", "website_url", "https://esingularity.ai/", "esingularity.ai"),
        ):
            if key == fid and entity.get(field) == eligible[key].get(field) == url:
                card["domain"] = title
        if key in art:
            item = art[key]
            digest = item["sha256"]
            alt = item["alt"]
            if (item.get("approval") != "public" or not re.fullmatch("[0-9a-f]{64}", digest)
                    or not isinstance(alt, str) or not alt.strip() or len(alt) > 180
                    or re.search(r"https?:|www\.|[<>]", alt, re.I)):
                raise ValueError("invalid art binding")
            raw = read_asset(digest)
            if (hashlib.sha256(raw).hexdigest() != digest or raw[:4] != b"RIFF"
                    or raw[8:12] != b"WEBP"):
                raise ValueError("art integrity")
            card["art"] = {"sha256": digest, "alt": alt}
        result[key] = card
    return result


def public_cards(root):
    inputs = ("modules/foundups/foundup_registry.json", "public/f/public_catalog.json")
    return project(*(json.loads((root / path).read_text(encoding="utf-8")) for path in inputs),
                   approvals=json.loads((root / "modules/foundups/pfmall/public_card_art.json").read_text(encoding="utf-8")),
                   read_asset=lambda digest: (root / "public/f/art" / (digest + ".webp")).read_bytes())


if __name__ == "__main__":
    rows = public_cards(Path(__file__).resolve().parents[3])
    print(json.dumps(rows, indent=2, sort_keys=True, allow_nan=False))
