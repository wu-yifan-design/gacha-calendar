import json
import unittest
from pathlib import Path
from sources.wuwa import fetch

ROOT = Path(__file__).parent / "fixtures"

class WuwaTests(unittest.TestCase):
    def test_reads_explicit_range_and_update_relative_start(self):
        menu = json.loads((ROOT / "wuwa-menu.json").read_text(encoding="utf-8"))
        article = json.loads((ROOT / "wuwa-article.json").read_text(encoding="utf-8"))
        def get_json(url):
            if url.endswith("MainMenu.json"):
                return menu
            if url.endswith("/article/11.json"):
                return article
            raise AssertionError(url)
        items = fetch(get_json)
        titles = {item["title"]: item for item in items}
        self.assertIn("3.8版本更新维护", titles)
        self.assertEqual(titles["梦野寻奇"]["start"], "2026-12-03T10:00:00+08:00")
        self.assertEqual(titles["昔梦赠礼"]["start"], "2026-11-12T11:00:00+08:00")
        self.assertTrue(titles["昔梦赠礼"]["update"])
        self.assertNotIn("发布时间", "".join(titles))

    def test_ignores_publish_date_without_activity_range(self):
        menu = {"article": [{"articleId": 11, "articleTitle": "「潮声」3.8版本内容说明"}]}
        article = {"articleId": 11, "gameId": "G152", "articleContent": "<p>发布时间：2026年11月12日10:00</p>"}
        def get_json(url):
            return menu if url.endswith("MainMenu.json") else article
        self.assertEqual(fetch(get_json), [])

if __name__ == "__main__":
    unittest.main()
