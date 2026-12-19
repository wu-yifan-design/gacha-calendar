"""Offline contracts for the public feed, reviewed posters and per-source failure paths."""
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from sources import bilibili, genshin, notes, wuwa
from sources.http_client import media
from sources.schedule import merge, validate
from tools import update

NOW = "2026-12-19T13:00:00+08:00"
WUWA = {
    "game": "wuwa", "kind": "update", "version": "3.8", "title": "3.8版本更新维护",
    "id": "wuwa:3.8:update", "source": "https://mc.kurogames.com/main/news/detail/5779",
    "start": "2026-11-12T04:00:00+08:00", "end": "2026-11-12T11:00:00+08:00",
}
GENSHIN = {
    "game": "genshin", "kind": "banner", "title": "7.3版本活动祈愿预告第一期",
    "id": "genshin:1", "source": "https://ys.mihoyo.com/main/news/detail/1",
    "start": "2026-12-16T11:00:00+08:00", "end": "2027-01-05T17:59:00+08:00",
}
POST = ("[牵翎祈万声]角色活动唤取\n5星共鸣者「秧秧·玄翎」概率提升\n"
        "唤取时间：2026年12月3日10:00 ~ 2026年12月21日11:59（服务器时间）")


def post(text=POST, uid=1955897084):
    return {"id_str": "101", "type": "DYNAMIC_TYPE_DRAW", "modules": {
        "module_author": {"mid": uid, "name": "鸣潮", "pub_ts": 1},
        "module_dynamic": {"desc": {"text": text}, "major": {"draw": {"items": [
            {"src": "https://i0.hdslb.com/bfs/test.png"}]}}}}}


class SourceTests(unittest.TestCase):
    def test_public_post_requires_exact_author_and_full_range(self):
        for item in (post(uid=1), {**post(), "orig": post()}, post("活动开始了"), post(POST + POST),
                     post("国际服" + POST), post(POST.replace("2026年12月3日", ""))):
            self.assertEqual(bilibili.parse("wuwa", item, {}), [])
        rows = bilibili.fetch("wuwa", lambda url: {"code": 0, "data": {"items": [post()]}}, [])
        self.assertEqual(rows[0]["characters"], ["秧秧·玄翎"])
        self.assertEqual(rows[0]["source"], "https://t.bilibili.com/101")
        self.assertEqual(rows[0]["start"], "2026-12-03T10:00:00+08:00")
        self.assertEqual(rows[0]["pool"], "角色唤取")

    def test_duplicate_enrichment_and_conflict(self):
        new = bilibili.parse("wuwa", post(), {})[0]
        base = {**new, "source": WUWA["source"], "id": "wuwa:3.8:1", "origin": "notes"}
        del base["image"]
        rows, conflicts = merge([base], [new, new])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["also"], [new["source"]])
        self.assertEqual(rows[0]["image"], new["image"])
        self.assertFalse(conflicts)
        wrong = {**new, "end": "2026-12-20T11:59:00+08:00"}
        rows, conflicts = merge([base], [wrong])
        self.assertEqual(rows, [base])
        self.assertEqual(conflicts[0]["ignored"], wrong["source"])

    def test_reruns_and_parallel_pools_stay_separate(self):
        new = bilibili.parse("wuwa", post(), {})[0]
        rerun = {**new, "id": "wuwa:rerun", "start": "2027-01-04T10:00:00+08:00",
                 "end": "2027-01-20T11:59:00+08:00"}
        weapon = {**new, "pool": "武器唤取", "id": "wuwa:other"}
        self.assertEqual(len(merge([new], [rerun, weapon])[0]), 3)

    def test_genshin_groups_keep_bookmark_and_extract_names(self):
        banner = {**GENSHIN, "summary": "限定5星角色「称号·甲(冰)」「称号·乙（雷）」，限定5星武器「银昼」「春潮」等"}
        characters, weapons = genshin.wishes(banner)
        self.assertEqual(characters["id"], banner["id"])
        self.assertEqual(characters["characters"], ["甲", "乙"])
        self.assertEqual(weapons["weapons"], ["银昼", "春潮"])
        self.assertNotEqual(characters["id"], weapons["id"])
        self.assertEqual(weapons["end"], characters["end"])

    def test_reviewed_notes_match_article_and_version(self):
        spec = json.loads((notes.NOTES / "3.8.json").read_text(encoding="utf-8"))
        body = "".join(f'<img src="{wuwa._ROOT}/images/{s["file"]}">' for s in spec["sheets"])
        article = {"articleId": 5748, "articleTitle": "版本资讯 | 3.8版本", "articleContent": body, "gameId": "G152"}
        verified = []
        def check(url, digest, refresh):
            self.assertTrue(refresh)
            verified.append(digest)
        rows, art = notes.read("3.8", 5748, [WUWA], lambda url: article, check)
        self.assertEqual(len(verified), 2)
        self.assertEqual(len(validate(rows, "wuwa")), 17)
        by_name = {row["title"]: row for row in rows}
        self.assertEqual(by_name["安魂"]["start"], WUWA["end"])
        self.assertEqual(by_name["天之苍苍"]["end"], "2026-12-21T11:59:00+08:00")
        with self.assertRaises(ValueError):
            notes.read("3.8", 5748, [WUWA], lambda url: {**article, "articleContent": ""}, check)
        with self.assertRaises(ValueError):
            notes.read("3.8", 5749, [WUWA], lambda url: article, check)

    def test_wrong_digest_and_foreign_host_rejected(self):
        with patch("sources.http_client.download", return_value=b"changed"):
            with self.assertRaises(ValueError):
                media(wuwa._ROOT + "/images/a.png", "0" * 64, refresh=True)
        for url in ["https://i0.hdslb.com.invalid/x", "http://pbs.twimg.com/x", "https://foo@pbs.twimg.com/x"]:
            with self.assertRaises(ValueError):
                media(url)

    def test_changed_evidence_is_not_a_network_outage(self):
        extra = {**WUWA, "id": "wuwa:3.8:x", "kind": "banner", "origin": "notes", "title": "卡池"}
        previous = {"events": [WUWA, extra]}
        def fake(url):
            return {"article": [{"articleTitle": "版本资讯 | 3.8版本", "articleId": 5748}]}
        for error, expected in ((TimeoutError("timeout"), [WUWA, extra]), (ValueError("changed"), [WUWA])):
            with patch.object(notes, "read", side_effect=error), patch.object(bilibili, "fetch", return_value=[]):
                rows, state = update.collect("wuwa", lambda get: [WUWA], fake, previous, NOW)
            self.assertEqual(rows, expected)
            self.assertTrue(state["review"])

    def test_bad_optional_post_does_not_hide_valid_neighbor(self):
        bad = {**post(POST.replace("12月3日", "13月3日")), "id_str": "102"}
        response = {"code": 0, "data": {"items": [bad, post()]}}
        rows = bilibili.fetch("wuwa", lambda url: response, [])
        self.assertEqual([row["id"] for row in rows], ["wuwa:bili:101"])

    def test_official_account_genshin_wishes_resolve_update_window(self):
        item = post("7.3版本活动祈愿预告第一期\n本期活动祈愿时间为7.3版本更新后 ~ 2027/01/05 17:59。\n"
                    "限定5星角色「称号·甲(冰)」，限定5星武器「银昼」等的祈愿获取概率将大幅提升！")
        item["modules"]["module_author"] = {"mid": 401742377, "name": "原神"}
        response = {"code": 0, "data": {"items": [item]}}
        self.assertEqual(bilibili.fetch("genshin", lambda url: response, []), [])
        rows = bilibili.fetch("genshin", lambda url: response, [{**GENSHIN, "update": True}])
        self.assertEqual([row["pool"] for row in rows], ["角色祈愿", "武器祈愿"])
        self.assertEqual(rows[1]["start"], GENSHIN["start"])

    def test_invalid_times_and_ids_rejected(self):
        for rows in ([WUWA, WUWA], [{**WUWA, "start": WUWA["end"]}], [{**WUWA, "end": "2026-12-19"}],
                     [{**WUWA, "source": GENSHIN["source"]}]):
            with self.assertRaises(ValueError):
                validate(rows, "wuwa")

    def test_partial_outage_and_no_op_refresh(self):
        def outage(get):
            raise ValueError("官网失败")
        def unavailable(url):
            raise HTTPError(url, 412, "blocked", {}, None)
        with patch.object(update, "GAMES", {"wuwa": outage, "genshin": lambda get: [GENSHIN]}):
            first = update.refresh({"events": [WUWA]}, NOW, unavailable)
            second = update.refresh(first, "2026-12-20T10:00:00+08:00", unavailable)
        self.assertEqual(first, second)
        self.assertEqual(first["events"], [WUWA, GENSHIN])
        self.assertEqual(first["status"]["wuwa"]["kept"], 1)
        self.assertTrue(first["status"]["genshin"]["ok"])
        self.assertFalse(first["status"]["genshin"]["bilibili"]["ok"])

    def test_partial_silent_drop_keeps_active_snapshot(self):
        old = {"events": [GENSHIN]}
        rows, state = update.collect("genshin", lambda get: [{**GENSHIN, "id": "genshin:2"}], None, old, NOW)
        self.assertFalse(state["ok"])
        self.assertEqual(rows, old["events"])

    def test_both_down_no_write(self):
        with patch.object(update, "get_json"), patch.object(update, "GAMES", {"wuwa": lambda get: [], "genshin": lambda get: []}), \
                patch.object(update, "load_previous", return_value={"events": [WUWA, GENSHIN]}), \
                patch.object(update, "write") as write, self.assertRaises(SystemExit):
            update.main()
        write.assert_not_called()
