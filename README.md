# 潮序 Tideform

多游戏活动日历。默认显示官网公告里写明了起止时间的日程；历史回放用 `#replay` 打开。

## 本地预览

```bash
python3 -m pip install -r requirements-art.txt
npm ci
python3 tools/update.py
npm run build
python3 server.py
```

浏览器打开 http://localhost:8888 。官网模式目前接入鸣潮和原神。星穹铁道与绝区零保留在历史回放里。

## 数据规则

- 只收录公告正文中的明确起止时间，不用文章发布时间代替活动时间。
- 「版本更新后」开始的活动，使用同一版本官方维护结束时间，并标记为更新后开启。鸣潮取维护窗口的结束时刻；原神取公告中的维护开始时间加上写明的预计时长。
- 某一款游戏抓取失败时，保留该游戏上一份可用日程。
- 旧的 `data.json` 搜索结果不再作为日历数据源。

## 素材

`tools/artwork.py` 会识别焦点、裁切横图和方图、提取主色并输出 WebP。构建时下载官方配图后调用它。
