"""原神国服官网：只收录公告正文里写明起止时间的祈愿和活动。"""

import json
import re
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser

_APP = "16471662a82d418a"
_LIST = (
    "https://act-api-takumi-static.mihoyo.com/content_v2_user/app/"
    f"{_APP}/getContentList?iAppId=43&iChanId={{channel}}&iPageSize=20&iPage={{page}}&sLangKey=zh-cn"
)
_DETAIL = (
    "https://act-api-takumi-static.mihoyo.com/content_v2_user/app/"
    f"{_APP}/getContent?iAppId=43&iInfoId={{info}}&sLangKey=zh-cn"
)
_TZ = timezone(timedelta(hours=8))
_SKIP = ("生日", "招募", "创作", "超话", "摄影", "激励", "预抽卡", "周边")
_STAMP = re.compile(r"(\d{4})/(\d{1,2})/(\d{1,2})\s+(\d{1,2}):(\d{2})")
_WISH = re.compile(
    r"本期活动祈愿时间为\s*"
    r"(?:(\d{4}/\d{1,2}/\d{1,2})\s+)?"
    r"(?:(\d{1,2}:\d{2})|(\d+\.\d+)版本更新后)"
    r"\s*[~～]\s*"
    r"(\d{4}/\d{1,2}/\d{1,2})\s+(\d{1,2}:\d{2})"
)
_RANGE = re.compile(
    r"(?:(\d{4}/\d{1,2}/\d{1,2})\s+(\d{1,2}:\d{2})|(\d+\.\d+)版本更新后)"
    r"\s*[~～]\s*"
    r"(\d{4}/\d{1,2}/\d{1,2})\s+(\d{1,2}:\d{2})"
)
_UPDATE = re.compile(r"(\d{4}/\d{1,2}/\d{1,2})\s+(\d{1,2}:\d{2})\s*开始")


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("p", "div", "br", "li"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("p", "div", "li"):
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def _plain(html):
    parser = _Text()
    parser.feed(html or "")
    parser.close()
    text = "".join(parser.parts).replace("\xa0", " ")
    return [re.sub(r"\s+", " ", line).strip() for line in text.splitlines() if line.strip()]


def _when(day, clock):
    year, month, date = (int(part) for part in day.split("/"))
    hour, minute = (int(part) for part in clock.split(":"))
    return datetime(year, month, date, hour, minute, tzinfo=_TZ)


def _image(detail):
    try:
        extra = json.loads(detail.get("sExt") or "{}")
    except json.JSONDecodeError:
        extra = {}
    for item in extra.get("720_1") or []:
        url = item.get("url") or ""
        if url.startswith("https://"):
            return url
    match = re.search(r'src="(https://[^"]+)"', detail.get("sContent") or "")
    return match.group(1) if match else None


def _event(info, title, kind, start, end, summary, image, after=False):
    if end <= start:
        return None
    item = {
        "id": f"genshin:{info}",
        "game": "genshin",
        "title": title,
        "kind": kind,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "source": f"https://ys.mihoyo.com/main/news/detail/{info}",
        "summary": summary,
    }
    if image:
        item["image"] = image
    if after:
        item["update"] = True
    return item


def _version_start(get_json):
    listing = get_json(_LIST.format(channel=721, page=1))
    rows = listing.get("data", {}).get("list") or []
    note = next((row for row in rows if "版本更新说明" in row.get("sTitle", "")), None)
    if not note:
        return None, None
    detail = get_json(_DETAIL.format(info=note["iInfoId"])).get("data") or {}
    lines = _plain(detail.get("sContent"))
    for index, line in enumerate(lines):
        if line == "〓更新时间〓" and index + 1 < len(lines):
            match = _UPDATE.search(lines[index + 1])
            if match:
                version = re.search(r"(\d+\.\d+)版本", note.get("sTitle", ""))
                return _when(match.group(1), match.group(2)), version.group(1) if version else None
    return None, None


def _from_detail(detail, version_start, version):
    info = detail.get("iInfoId")
    title = (detail.get("sTitle") or "").strip()
    if not isinstance(info, int) or not title or any(word in title for word in _SKIP):
        return None
    lines = _plain(detail.get("sContent"))
    text = "\n".join(lines)
    image = _image(detail)
    wish = _WISH.search(text)
    if wish and "祈愿预告" in title:
        day, clock, noted, end_day, end_clock = wish.groups()
        after = bool(noted)
        if after:
            if noted != version or version_start is None:
                return None
            start = version_start
        elif day and clock:
            start = _when(day, clock)
        else:
            return None
        summary = next((line for line in lines if "祈愿获取概率" in line), title)
        wish_title = re.sub(r"^.*?(\d+\.\d+版本活动祈愿预告.*)$", r"\1", title)
        return _event(info, wish_title, "banner", start, _when(end_day, end_clock), summary, image, after)

    for index, line in enumerate(lines):
        if line != "〓活动时间〓" or index + 1 >= len(lines):
            continue
        match = _RANGE.fullmatch(lines[index + 1].rstrip("。"))
        if not match:
            return None
        day, clock, noted, end_day, end_clock = match.groups()
        after = bool(noted)
        if after:
            if noted != version or version_start is None:
                return None
            start = version_start
        else:
            start = _when(day, clock)
        kind = "gift" if "签到" in title else "event"
        summary = next((line for line in lines if line.startswith("●")), title)
        short = re.sub(r"^《原神》|活动说明$", "", title).strip(" ：:")
        return _event(info, short, kind, start, _when(end_day, end_clock), summary, image, after)
    return None


def fetch(get_json) -> list[dict]:
    version_start, version = _version_start(get_json)
    events = {}
    for page in (1, 2, 3):
        listing = get_json(_LIST.format(channel=719, page=page))
        if listing.get("retcode") not in (0, None):
            raise ValueError("原神公告列表返回异常")
        for row in listing.get("data", {}).get("list") or []:
            title = row.get("sTitle") or ""
            info = row.get("iInfoId")
            if not isinstance(info, int) or any(word in title for word in _SKIP):
                continue
            if "祈愿预告" not in title and "活动" not in title:
                continue
            detail = get_json(_DETAIL.format(info=info)).get("data") or {}
            if detail.get("iInfoId") != info:
                raise ValueError("原神公告内容与索引不符")
            event = _from_detail(detail, version_start, version)
            if event:
                events[event["id"]] = event
    return sorted(events.values(), key=lambda item: (item["start"], item["id"]))
