import unittest
from sources.genshin import fetch

class GenshinTests(unittest.TestCase):
    def test_wish_preview_and_event_range(self):
        def get_json(url):
            if "iChanId=721" in url:
                return {"retcode": 0, "data": {"list": [{"iInfoId": 1, "sTitle": "「她所眷爱的世界」7.3版本更新说明"}]}}
            if "iChanId=719" in url and "iPage=1" in url:
                return {"retcode": 0, "data": {"list": [
                    {"iInfoId": 2, "sTitle": "7.3版本活动祈愿预告第一期"},
                    {"iInfoId": 3, "sTitle": "「详寻殊异之理」活动：差异校对挑战"},
                    {"iInfoId": 4, "sTitle": "刻晴生日快乐"},
                ]}}
            if "iChanId=719" in url:
                return {"retcode": 0, "data": {"list": []}}
            if "iInfoId=1" in url:
                return {"data": {"iInfoId": 1, "sTitle": "「她所眷爱的世界」7.3版本更新说明", "sContent": "<p>〓更新时间〓</p><p>2026/12/16 06:00开始，预计5个小时完成。</p>"}}
            if "iInfoId=2" in url:
                return {"data": {"iInfoId": 2, "sTitle": "7.3版本活动祈愿预告第一期", "sContent": "<p>本期活动祈愿时间为2026/12/16 7.3版本更新后 ~ 2027/01/05 17:59。</p><p>限定5星角色的祈愿获取概率将大幅提升！</p>", "sExt": "{}"}}
            if "iInfoId=3" in url:
                return {"data": {"iInfoId": 3, "sTitle": "「详寻殊异之理」活动：差异校对挑战", "sContent": "<p>〓活动时间〓</p><p>2026/12/18 10:00 ~ 2026/12/28 03:59</p>", "sExt": "{}"}}
            raise AssertionError(url)
        items = {item["id"]: item for item in fetch(get_json)}
        self.assertEqual(items["genshin:2"]["start"], "2026-12-16T06:00:00+08:00")
        self.assertEqual(items["genshin:2"]["end"], "2027-01-05T17:59:00+08:00")
        self.assertTrue(items["genshin:2"]["update"])
        self.assertEqual(items["genshin:3"]["kind"], "event")
        self.assertNotIn("genshin:4", items)

    def test_does_not_use_article_publish_time(self):
        def get_json(url):
            if "iChanId=721" in url:
                return {"retcode": 0, "data": {"list": []}}
            if "iChanId=719" in url and "iPage=1" in url:
                return {"retcode": 0, "data": {"list": [{"iInfoId": 9, "sTitle": "「留馈纪行」活动说明"}]}}
            if "iChanId=719" in url:
                return {"retcode": 0, "data": {"list": []}}
            return {"data": {"iInfoId": 9, "sTitle": "「留馈纪行」活动说明", "dtCreateTime": "2026-12-15 19:47:31", "sContent": "<p>活动期间可获得奖励。</p>"}}
        self.assertEqual(fetch(get_json), [])

if __name__ == "__main__":
    unittest.main()
