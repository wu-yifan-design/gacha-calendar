"""Reviewed transcriptions of official WuWa infographics. No date inference."""
import json
import re
from hashlib import sha256
from pathlib import Path
from . import wuwa
from .http_client import KURO, download, get_json as fetch_json, media

NOTES = Path(__file__).with_name("notes")


def guides(menu):
    result = {}
    for entry in menu["article"]:
        match = wuwa._GUIDE.search(entry["articleTitle"])
        if match and type(entry["articleId"]) is int:
            result.setdefault(match[1], entry["articleId"])
    return result


def images(version, article_id, get_json):
    article = get_json(f"{wuwa._API}/article/{article_id}.json")
    match = wuwa._GUIDE.search(article["articleTitle"])
    if (article["articleId"] != article_id or article["gameId"] != "G152"
            or not match or match[1] != version):
        raise ValueError("版本资讯与官网索引不符")
    body = wuwa._Article()
    body.feed(article["articleContent"])
    body.close()
    return body.images


def read(version, article_id, rows, get_json, get_media=media):
    spec = json.loads((NOTES / f"{version}.json").read_text(encoding="utf-8"))
    if spec["article"] != article_id:
        raise ValueError(f"{version} 资讯编号变化，需重新核对")
    attachments = images(version, article_id, get_json)
    source = f"https://mc.kurogames.com/main/news/detail/{article_id}"
    existing = {e["title"]: e for e in rows if e.get("version") == version}
    maintenance = next(e for e in existing.values() if e["kind"] == "update")
    events, illustrations = [], {}
    for sheet in spec["sheets"]:
        urls = [url for url in attachments if url.endswith("/" + sheet["file"])]
        if len(urls) != 1:
            raise ValueError(f"{version} 长图缺失或重复")
        url = urls[0]
        if not re.fullmatch(r"[a-f0-9]{64}", sheet["sha256"]):
            raise ValueError("缺少有效的已审核长图指纹")
        get_media(url, sheet["sha256"], refresh=True)
        art = {"image": url, "digest": sheet["sha256"], "artSource": source}
        for title, box in sheet.get("illustrations", {}).items():
            if title in existing:
                illustrations[existing[title]["id"]] = {**art, "box": box}
        for period in sheet["periods"]:
            after = period["start"] == "update"
            start = maintenance["end"] if after else period["start"]
            for item in period["items"]:
                title = item["title"]
                event = {
                    "game": "wuwa", "version": version, "id": wuwa.event_id(version, title),
                    "kind": "banner", "start": start, "end": period["end"],
                    "source": source, "origin": "notes", **art, **item,
                }
                if after:
                    event["update"] = True
                if event["kind"] == "banner":
                    event.setdefault("pool", "角色唤取" if "characters" in item else "武器唤取")
                    names = item.get("characters") or item.get("weapons")
                    event["summary"] = (f"「{title}」{event['pool']}期间，{'、'.join(names)}的获取概率提升。"
                                        if names else f"{version} 版本{event['pool']}，可选范围见官方版本资讯。")
                events.append(event)
    return events, illustrations


def inspect(version):
    """Report links and checksums for review. Never write a schedule or approve timestamps."""
    guide = guides(fetch_json(wuwa._API + "/MainMenu.json"))
    if version not in guide:
        raise SystemExit("未找到版本资讯，可用版本：" + "、".join(guide))
    article_id = guide[version]
    print(f"https://mc.kurogames.com/main/news/detail/{article_id}")
    for url in images(version, article_id, fetch_json):
        digest = sha256(download(url, {KURO}, 24 * 1024**2)).hexdigest()
        print(url, digest)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=inspect.__doc__)
    parser.add_argument("version")
    inspect(parser.parse_args().version)
