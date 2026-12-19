#!/usr/bin/env python3
"""Refresh both national-server schedules, without changing content timestamps on no-op runs."""
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import json
from pathlib import Path
import sys
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sources import bilibili, genshin, notes, wuwa
from sources.http_client import get_json
from sources.schedule import merge, validate

OUT = ROOT / "calendar" / "events.json"
CHECKS = OUT.with_name(".checks.json")
GAMES = {"wuwa": wuwa.fetch, "genshin": genshin.fetch}
TZ = timezone(timedelta(hours=8))


def load_previous(path=OUT):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"events": []}


def warn(label, exc):
    reason = f"HTTP {exc.code}" if isinstance(exc, HTTPError) else str(exc)
    print(f"[WARN] {label}: {reason}", file=sys.stderr)
    return reason


def collect(game, adapter, get, previous, now):
    old = [row for row in previous["events"] if row["game"] == game]
    try:
        base = validate(adapter(get), game)
        if not base:
            raise ValueError("官网未返回可核对的日程")
        lost = [row["title"] for row in old if not row.get("origin") and row["end"] > now
                and not any(e["id"] == row["id"] for e in base)]
        if lost:
            raise ValueError("未结束日程意外消失：" + "、".join(lost))
    except Exception as exc:
        return old, {"ok": False, "error": warn(game, exc), "kept": len(old)}

    status = {"ok": True, "official": len(base)}
    additions = []
    if game == "wuwa":
        guides = notes.guides(get(wuwa._API + "/MainMenu.json"))
        for maintenance in [e for e in base if e["kind"] == "update"]:
            version = maintenance["version"]
            aid = guides.get(version)
            if not aid and maintenance["start"] > now:
                continue
            try:
                if not aid or not (notes.NOTES / f"{version}.json").exists():
                    raise ValueError(f"{version} 版本资讯待核对（{aid or '未找到公告'}）")
                extra, art = notes.read(version, aid, base, get)
                additions.extend(validate(extra, game))
                for row in base:
                    row.update(art.get(row["id"], {}))
            except Exception as exc:
                status.setdefault("review", []).append(warn(f"wuwa {version}", exc))
                # Connectivity failures may reuse previously verified data. Changed evidence may not.
                if isinstance(exc, OSError):
                    additions.extend(row for row in old if row.get("origin") == "notes"
                                     and row.get("version") == version)
                    by_id = {row["id"]: row for row in old if row.get("digest")}
                    for row in base:
                        if row["id"] in by_id:
                            row.update({k: by_id[row["id"]][k] for k in ("image", "box", "digest", "artSource")})
        status["notes"] = len(additions)

    try:
        posts = validate(bilibili.fetch(game, get, base), game)
        status["bilibili"] = {"ok": True, "count": len(posts)}
    except Exception as exc:
        posts = []
        status["bilibili"] = {"ok": False, "error": warn(f"{game} B站", exc)}
    # Pinned or newer posts can push an active event off the public feed.
    seen = {e["id"] for e in posts}
    posts.extend(e for e in old if e.get("origin") == "bilibili" and e["id"] not in seen and e["end"] > now)
    rows, conflicts = merge(base, additions + posts)
    if conflicts:
        status["conflicts"] = conflicts
        warn(game, conflicts)
    status["count"] = len(rows)
    return validate(rows, game), status


def refresh(previous, now, get=get_json):
    cached = lru_cache(maxsize=None)(get)
    events, status = [], {}
    for game, adapter in GAMES.items():
        rows, status[game] = collect(game, adapter, cached, previous, now)
        events.extend(rows)
    events.sort(key=lambda row: (row["start"], row["id"]))
    unchanged = previous["events"] == events and previous.get("status") == status
    return {"updated": previous["updated"] if unchanged else now, "status": status, "events": events}


def write(path, data):
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def main():
    now = datetime.now(TZ).isoformat(timespec="seconds")
    previous = load_previous()
    result = refresh(previous, now)
    status = result["status"]
    if not any(item["ok"] for item in status.values()):
        sys.exit("两个官网都不可用，保留上一次发布")
    if result != previous:
        write(OUT, result)
    checks = load_previous(CHECKS) if CHECKS.exists() else {}
    checks.update({game: now for game, row in status.items() if row["ok"]})
    write(CHECKS, checks)
    print(json.dumps(status, ensure_ascii=False))


if __name__ == "__main__":
    main()
