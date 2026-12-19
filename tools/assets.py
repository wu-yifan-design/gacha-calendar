"""Download each source once. Only reviewed, digest-pinned PNGs can be treated as sheets."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

from sources.http_client import media
from tools import artwork

ROOT = Path(__file__).resolve().parents[1]
CAL = ROOT / "calendar"
OUT = ROOT / "tideform" / "art"


def generate(posters, events):
    jobs = defaultdict(list)
    for key, item in posters.items():
        crop = item.get("crop")
        focal = (crop[0] + crop[2] / 2, crop[1] + crop[3] / 2) if crop else None
        jobs[(item["url"], None)].append((key, None, focal))
    for row in events:
        if row.get("image"):
            jobs[(row["image"], row.get("digest"))].append((row["id"], row.get("box"), None))
    output = {}

    def fetch(key):
        try:
            return media(*key)
        except Exception as exc:
            print(f"[WARN] {key[0]}: {exc}", file=sys.stderr)

    with ThreadPoolExecutor(max_workers=5) as pool:
        for (url, digest), data in zip(jobs, pool.map(fetch, jobs)):
            if not data:
                continue
            try:
                image = artwork._decode(data, sheet=bool(digest))
                for name, box, focal in jobs[(url, digest)]:
                    tile = artwork.region(image, box) if digest else image
                    result = artwork.render(tile, OUT, focal)
                    output[name] = {**result, "hero": "art/" + result["hero"], "thumb": "art/" + result["thumb"]}
            except (OSError, ValueError) as exc:
                print(f"[WARN] {url}: {exc}", file=sys.stderr)
    return output


if __name__ == "__main__":
    posters = json.loads((CAL / "posters.json").read_text(encoding="utf-8"))
    snapshot = json.loads((CAL / "events.json").read_text(encoding="utf-8"))
    print(json.dumps(generate(posters, snapshot["events"])))
