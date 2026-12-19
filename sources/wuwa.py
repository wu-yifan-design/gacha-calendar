"""鸣潮国服官网：从版本公告正文提取有完整起止时间的日程。"""

import re
from datetime import datetime, timedelta, timezone
from hashlib import blake2s
from html.parser import HTMLParser


_ROOT = "https://media-cdn-mingchao.kurogame.com/akiwebsite/website2.0"
_API = f"{_ROOT}/json/G152/zh"
_TZ = timezone(timedelta(hours=8))
_NOTICE = re.compile(r"(\d+\.\d+)版本(内容说明|更新维护预告)$")
_GUIDE = re.compile(r"版本资讯\s*[|｜]\s*(\d+\.\d+)版本")
_HEADING = re.compile(r"\[([^\[\]]{1,60})\]([\w・]{0,20}(?:活动|签到|唤取))")
_STAMP = r"(\d{4}年\d{1,2}月\d{1,2}日\s*\d{1,2}:\d{2})"
_PERIOD = re.compile(
    rf"✦?\s*(更新维护|活动|开放|唤取)时间[：:]\s*{_STAMP}\s*[~～至]\s*{_STAMP}"
    r"\s*[（(](?:服务器时间|UTC\+8)[）)]"
)
_AFTER = re.compile(
    rf"✦?\s*(活动|开放|唤取)时间[：:]\s*(\d+\.\d+)版本更新后\s*[~～至]\s*{_STAMP}"
    r"\s*[（(](?:服务器时间|UTC\+8)[）)]"
)


class _Article(HTMLParser):
    """官网同时使用段落和 <br> 分行，日期内部还可能嵌套 <span>。"""

    def __init__(self):
        super().__init__()
        self.parts = []
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag in ("p", "div", "br"):
            self.parts.append("\n")
        elif tag == "img":
            src = dict(attrs).get("src") or ""
            if src.startswith(f"{_ROOT}/images/"):
                self.images.append(src)

    def handle_endtag(self, tag):
        if tag in ("p", "div"):
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def _timestamp(value):
    dt = datetime.strptime(re.sub(r"\s+", "", value), "%Y年%m月%d日%H:%M")
    return dt.replace(tzinfo=_TZ)


def event_id(version, title):
    return f"wuwa:{version}:" + blake2s(title.encode(), digest_size=8).hexdigest()


def _events(article, version):
    body = _Article()
    body.feed(article["articleContent"])
    body.close()
    heading = None
    maintenance_end = None
    lines = [raw.strip() for raw in "".join(body.parts).splitlines()]
    # 维护时间有时单独占一行，先记下结束时刻，供“版本更新后”使用。
    for i, line in enumerate(lines):
        if line.rstrip("：:") in ("✦更新维护时间", "更新维护时间"):
            nxt = next((j for j in range(i + 1, len(lines)) if lines[j]), None)
            if nxt is not None:
                lines[i] = "✦更新维护时间：" + lines[nxt]
                lines[nxt] = ""
    for line in lines:
        if not line:
            continue
        match = _HEADING.fullmatch(line)
        if match:
            heading = match.groups()
            description = []
            continue

        period = _PERIOD.fullmatch(line)
        after = None if period else _AFTER.fullmatch(line)
        if not period and not after:
            # 不穿过其他章节、时间说明或未识别的标题去匹配上一项。
            if line.startswith(("✦", "【", "[", "「")) or "时间：" in line:
                heading = None
            elif heading:
                description.append(line)
            continue

        if period:
            label, first, last = period.groups()
            try:
                start, end = _timestamp(first), _timestamp(last)
            except ValueError:
                heading = None
                continue
        else:
            label, noted, last = after.groups()
            if noted != version or maintenance_end is None or not heading:
                heading = None
                continue
            start = maintenance_end
            try:
                end = _timestamp(last)
            except ValueError:
                heading = None
                continue
        if label == "更新维护":
            title = f"{version}版本更新维护"
            kind = "update"
            summary = "版本更新维护期间无法登录游戏，实际结束时间以官方通知为准。"
            maintenance_end = end
        elif heading:
            title, category = heading
            kind = "banner" if "唤取" in category else "gift" if "签到" in category else "event"
            summary = "".join(description) or category
        else:
            continue
        heading = None
        if end <= start:
            continue
        event = {
            "id": f"wuwa:{version}:update" if kind == "update" else event_id(version, title),
            "version": version,
            "game": "wuwa",
            "title": title,
            "kind": kind,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "source": f"https://mc.kurogames.com/main/news/detail/{article['articleId']}",
            "summary": summary,
        }
        if after:
            event["update"] = True
        if kind == "update" and body.images:
            event["image"] = body.images[0]
        yield event


def fetch(get_json) -> list[dict]:
    """只取最近两个版本；同版本的正式说明优先于预告，避免重复维护日程。"""
    notices = {}
    for entry in get_json(f"{_API}/MainMenu.json")["article"]:
        match = _NOTICE.search(entry["articleTitle"])
        article_id = entry["articleId"]
        if not match or not isinstance(article_id, int) or article_id <= 0:
            continue
        version, category = match.groups()
        if category == "内容说明" or version not in notices:
            notices[version] = article_id

    versions = sorted(notices, key=lambda v: tuple(map(int, v.split("."))), reverse=True)
    events = {}
    for version in versions[:2]:
        article_id = notices[version]
        article = get_json(f"{_API}/article/{article_id}.json")
        if article["articleId"] != article_id or article.get("gameId") != "G152":
            raise ValueError("鸣潮公告内容与索引不符")
        parsed = list(_events(article, version))
        if article.get("articleTitle") and not any(row["kind"] == "update" for row in parsed):
            raise ValueError(f"鸣潮 {version} 维护时段缺失")
        if "内容说明" in article.get("articleTitle", "") and len(parsed) == 1:
            raise ValueError(f"鸣潮 {version} 版本说明未解析出活动")
        for event in parsed:
            events[event["id"]] = event
    return sorted(events.values(), key=lambda e: (e["start"], e["id"]))
