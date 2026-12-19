"""Small, bounded downloads for the public calendar and image build."""
from hashlib import sha256
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

CACHE = Path(__file__).resolve().parents[1] / "calendar" / ".cache"
KURO = "media-cdn-mingchao.kurogame.com"
BILI = "api.bilibili.com"
API_HOSTS = {KURO, "act-api-takumi-static.mihoyo.com", BILI}
MEDIA_HOSTS = {KURO, "pbs.twimg.com", "fastcdn.mihoyo.com", "upload-bbs.mihoyo.com",
               "webstatic.mihoyo.com", "i0.hdslb.com", "i1.hdslb.com", "i2.hdslb.com"}
UA = "TideformCalendar/1.0 (+https://github.com/wu-yifan-design/gacha-calendar)"


def allowed(url, hosts):
    parsed = urlsplit(url)
    return parsed.scheme == "https" and parsed.netloc in hosts


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def download(url, hosts, limit, attempts=3):
    if not allowed(url, hosts):
        raise ValueError("非白名单地址")
    request = Request(url, headers={"User-Agent": UA})
    for attempt in range(attempts):
        try:
            with build_opener(NoRedirect).open(request, timeout=18) as response:
                data = response.read(limit + 1)
            if not 0 < len(data) <= limit:
                raise ValueError("内容为空或超出大小限制")
            return data
        except HTTPError as exc:
            if exc.code < 500 or attempt + 1 == attempts:
                raise
        except (URLError, OSError):
            if attempt + 1 == attempts:
                raise
        time.sleep(1 + attempt)


def get_json(url):
    attempts = 1 if urlsplit(url).hostname == BILI else 3
    return json.loads(download(url, API_HOSTS, 10 * 1024**2, attempts))


def media(url, digest=None, *, refresh=False):
    """Only allow tall posters with an independently reviewed digest."""
    if not allowed(url, MEDIA_HOSTS):
        raise ValueError("非白名单素材地址")
    limit = (24 if digest else 12) * 1024**2
    path = CACHE / sha256(url.encode()).hexdigest()
    if not refresh and path.is_file() and path.stat().st_size <= limit:
        content = path.read_bytes()
        if not digest or sha256(content).hexdigest() == digest:
            return content
    content = download(url, MEDIA_HOSTS, limit, attempts=2)
    if digest and sha256(content).hexdigest() != digest:
        raise ValueError("官方长图已变化，需重新核对时间和裁切位置")
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return content
