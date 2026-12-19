"""Merge official schedules in descending source priority, always within one game."""
from datetime import datetime, timedelta
import re
from .http_client import allowed, MEDIA_HOSTS

HOSTS = {"wuwa": "mc.kurogames.com", "genshin": "ys.mihoyo.com"}


def validate(rows, game):
    seen = set()
    for row in rows:
        if (row["game"] != game or not row["id"].startswith(game + ":")
                or row["id"] in seen or not row["title"].strip()
                or row["kind"] not in {"update", "banner", "gift", "event"}):
            raise ValueError(f"{game} 日程字段或标识异常")
        host = "t.bilibili.com" if row.get("origin") == "bilibili" else HOSTS[game]
        if not allowed(row["source"], {host}):
            raise ValueError("公告来源异常")
        if row.get("image") and not allowed(row["image"], MEDIA_HOSTS):
            row.pop("image")
        start, end = (datetime.fromisoformat(row[key]) for key in ("start", "end"))
        if start.utcoffset() != timedelta(hours=8) or end.utcoffset() != start.utcoffset() or end <= start:
            raise ValueError(f"{row['id']} 时间范围异常")
        seen.add(row["id"])
    return rows


def identity(event):
    subject = event.get("characters") or event.get("weapons")
    title = "|".join(sorted(subject)) if subject else event["title"].split("」活动")[0]
    return re.sub(r"[\s·・「」【】\[\]]", "", title)


def merge(base, additions):
    """Text wins over verified sheets, then social. Never combine unrelated reruns."""
    rows = [dict(e) for e in base]
    conflicts = []
    for new in additions:
        match = None
        for row in rows:
            if row["game"] != new["game"]:
                continue
            if row["id"] == new["id"]:
                match = row
                break
            if row["kind"] != new["kind"] or row.get("pool") != new.get("pool"):
                continue
            if max(row["start"], new["start"]) >= min(row["end"], new["end"]):
                continue
            if identity(row) == identity(new) or row["title"] == new["title"]:
                match = row
                break
        if not match:
            rows.append(dict(new))
        elif (match["start"], match["end"]) != (new["start"], new["end"]):
            conflicts.append({"id": match["id"], "kept": match["source"], "ignored": new["source"]})
        else:
            if not match.get("image") and new.get("image"):
                for key in ("image", "box", "digest", "artSource"):
                    if key in new:
                        match[key] = new[key]
            for key in ("pool", "characters", "weapons"):
                if key in new and key not in match:
                    match[key] = new[key]
            if new["source"] != match["source"]:
                match["also"] = sorted(set(match.get("also", [])) | {new["source"]})
    return rows, conflicts
