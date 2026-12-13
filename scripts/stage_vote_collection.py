"""Stage the approved Vote collection in a Firebase Hosting build."""
from pathlib import Path
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "modules/foundups/voteballots/web"


def stage(public: Path) -> None:
    catalog = SOURCE / "congressional-cards.json"
    data = json.loads(catalog.read_text(encoding="utf-8"))
    cards = data["voteballots"]["lane"]["videos"]
    assets = {card[key] for card in cards for key in ("thumbnail_url", "poster_url", "source_url")}
    approved = {
        f"/member/vote/comics/{name}-card-{suffix}"
        for name in ("schumer", "jeffries")
        for suffix in ("loop.mp4", "loop.webp", "still.webp")
    }
    if len(cards) != 2 or assets != approved:
        raise ValueError("Review the Vote catalog before changing its release set")
    target = public / "member/vote"
    (target / "comics").mkdir(parents=True, exist_ok=True)
    for url in sorted(assets):
        relative = url.removeprefix("/member/vote/")
        shutil.copyfile(SOURCE / relative, target / relative)
    shutil.copyfile(catalog, target / catalog.name)


if __name__ == "__main__":
    stage(ROOT / "public")
