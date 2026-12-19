#!/usr/bin/env python3
"""Fetch official WuWa and Genshin schedules into calendar/events.json."""

import json
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sources import genshin, wuwa

OUT = ROOT / "calendar" / "events.json"
HOSTS = {
    "media-cdn-mingchao.kurogame.com",
    "act-api-takumi-static.mihoyo.com",
}
UA = "TideformCalendar/1.0 (+https://github.com/wu-yifan-design/gacha-calendar)"


def get_json(url: str) -> dict:
    host = urllib.request.urlparse(url).hostname
    if host not in HOSTS:
        raise ValueError(f"拒绝访问未列出的主机: {host}")
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.load(resp)
        except Exception as exc:
            last = exc
            time.sleep(1.2 * (attempt + 1))
    raise last


def load_previous():
    if not OUT.exists():
        return {"events": []}
    return json.loads(OUT.read_text())


def main():
    previous = load_previous()
    kept = {game: [e for e in previous.get("events", []) if e.get("game") == game] for game in ("wuwa", "genshin")}
    status = {}
    events = []
    for game, adapter in (("wuwa", wuwa.fetch), ("genshin", genshin.fetch)):
        try:
            rows = adapter(get_json)
            if not rows:
                raise ValueError("官网没有返回可核对的日程")
            status[game] = {"ok": True, "count": len(rows)}
            events.extend(rows)
        except Exception as exc:
            status[game] = {"ok": False, "error": str(exc), "kept": len(kept[game])}
            events.extend(kept[game])
            print(f"[WARN] {game}: {exc}", file=sys.stderr)
    events = sorted(events, key=lambda item: (item["start"], item["id"]))
    unchanged = previous.get("events") == events and previous.get("status") == status
    payload = {
        "updated": previous.get("updated") if unchanged and previous.get("updated") else datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
        "status": status,
        "events": events,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(OUT)
    print(json.dumps({"events": len(payload["events"]), "status": status}, ensure_ascii=False))
    if not any(item.get("ok") for item in status.values()) and not events:
        sys.exit(1)


if __name__ == "__main__":
    main()
