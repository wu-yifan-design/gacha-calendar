"""Public posts only, no cookies. Do not use reposts, video titles or pub_ts as evidence."""
import re
from datetime import datetime
from . import genshin
from .http_client import MEDIA_HOSTS, allowed

ACCOUNTS = {"wuwa": (1955897084, "鸣潮"), "genshin": (401742377, "原神")}
FEED = "https://api.bilibili.com/x/polymer/web-dynamic/v1/feed/space?host_mid="
_TITLE = re.compile(r"[【\[「]([^】\]」\n]{1,48})[】\]」]\s*(角色活动唤取|武器活动唤取|限时活动|签到活动|活动)")
_RANGE = re.compile(
    r"(?:活动|唤取)时间\s*[：:]\s*(\d{4})[年/](\d{1,2})[月/](\d{1,2})日?\s*(\d{1,2}:\d\d)"
    r"\s*[~～至]\s*(\d{4})[年/](\d{1,2})[月/](\d{1,2})日?\s*(\d{1,2}:\d\d)"
)
_UP = re.compile(r"(?:5星|五星)(?:共鸣者|角色|武器)「([^」]+)」")


def parse(game, item, windows):
    uid, name = ACCOUNTS[game]
    modules = item["modules"]
    author = modules["module_author"]
    post = str(item.get("id_str", ""))
    if (author.get("mid") != uid or author.get("name") != name or item.get("orig")
            or item.get("type") not in {"DYNAMIC_TYPE_DRAW", "DYNAMIC_TYPE_WORD"}
            or not re.fullmatch(r"[1-9]\d+", post)):
        return []
    dynamic = modules["module_dynamic"]
    text = (dynamic.get("desc") or {}).get("text", "")
    if (any(term in text for term in ("国际服", "海外服", "测试服", "延期", "招募", "抽奖"))
            or re.search(r"(?:UTC|GMT)\s*(?!\+0?8\b)[+-]\d", text, re.I)):
        return []
    source = "https://t.bilibili.com/" + post
    pictures = ((dynamic.get("major") or {}).get("draw") or {}).get("items", [])
    image = pictures[0].get("src") if len(pictures) == 1 else None
    if image and not allowed(image, MEDIA_HOSTS):
        image = None

    if game == "genshin" and "祈愿预告" in text and len(genshin._WISH.findall(text)) == 1:
        heading = next(line for line in text.splitlines() if "祈愿预告" in line)
        event = genshin._from_detail({"iInfoId": int(post), "sTitle": heading, "sContent": text}, windows)
        if not event:
            return []
        rows = genshin.wishes(event)
    else:
        headings = _TITLE.findall(text)
        ranges = _RANGE.findall(text)
        if len(headings) != 1 or len(ranges) != 1:
            return []
        title, kind = headings[0]
        year, month, day, clock, y2, m2, d2, t2 = ranges[0]
        start = genshin._when(f"{year}/{month}/{day}", clock)
        end = genshin._when(f"{y2}/{m2}/{d2}", t2)
        if end <= start:
            return []
        event = {"game": game, "title": title, "kind": "gift" if "签到" in kind else "event",
                 "start": start.isoformat(), "end": end.isoformat(), "summary": text[:240]}
        if "唤取" in kind:
            if game != "wuwa":
                return []
            field = "characters" if "角色" in kind else "weapons"
            event.update(kind="banner", pool=kind.replace("活动", ""))
            names = _UP.findall(text)
            if len(names) == 1:
                event[field] = names
        rows = [event]
    for event in rows:
        suffix = ":weapons" if event.get("id", "").endswith(":weapons") else ""
        event.update(origin="bilibili", source=source, id=f"{game}:bili:{post}{suffix}")
        if image:
            event["image"] = image
    return rows


def fetch(game, get_json, rows):
    data = get_json(FEED + str(ACCOUNTS[game][0]))
    if data.get("code") != 0:
        raise ValueError(f"B站动态接口返回 {data.get('code')}")
    windows = {}
    if game == "genshin":
        for event in rows:
            version = re.search(r"(\d+\.\d+)版本", event["title"])
            if version and event.get("update"):
                windows[version[1]] = datetime.fromisoformat(event["start"])
    result = []
    for item in data["data"]["items"]:
        try:
            result.extend(parse(game, item, windows))
        except (ValueError, KeyError, TypeError):
            # A malformed or ambiguous supplemental post cannot invalidate the others.
            continue
    return result
