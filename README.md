# 潮序 Tideform

鸣潮和原神的国服活动日历。展示北京时间、角色和武器卡池、活动配图及公告原文。历史回放使用独立的 `#replay` 数据，不参与同步。追踪和提醒偏好只存在本机，不发送通知。

## 本地预览

需要 Node.js 22+、Python 3.11+。在项目根目录执行以下命令，macOS 或 Linux 可将安装命令中的 `python` 换为 `python3`。

```sh
python -m pip install -r requirements-art.txt
npm ci
npm start
```

打开 [http://localhost:8888/](http://localhost:8888/)。默认读取仓库里的快照，首次构建需要联网取图。若端口已被占用，可在 `npm run build` 后用 `node tools/python.mjs server.py --port 8889`。脚本优先使用环境变量 `PYTHON` 指定的解释器，再检查项目下的 `.venv` 和系统 Python。Windows 使用 UTF-8 读写。

| 命令 | 用途 |
| --- | --- |
| `npm run update` | 联网核对两款游戏的公告，更新 `calendar/events.json` |
| `npm run build` | 用现有快照生成 `tideform/`，重新加载网页即可查看 |
| `npm test` | 离线运行 JS 与 Python 测试 |
| `npm run test:browser` | 构建后运行，自动在临时端口检查桌面、手机和回放。可用 `CHROME_PATH` 指定 Chrome 或 Edge，截图存入 `calendar/.screenshots/` |

本地服务仅公开 `tideform/`。旧搜索版源码与数据留在 `legacy/`，不参与构建和部署。

## 数据流

- `sources/wuwa.py` 和 `sources/genshin.py` 从国服正文读取起止时间。公告发布时间不作为日程。标有“更新后”的起点引用同版本维护结束时间，原神按维护开始加上公告中的预计时长计算。
- 原神同一期祈愿按角色和武器分组。可解析角色时，原有公告 ID 留给角色组，武器组增加 `:weapons`。不推断角色和武器之间的对应关系。
- `sources/notes.py` 核对鸣潮版本资讯中的长图，补充正文没有的卡池和活动。图内时间需要人工核实，规则见下文。
- `sources/bilibili.py` 尝试读取[鸣潮](https://space.bilibili.com/1955897084/dynamic)和[原神](https://space.bilibili.com/401742377/dynamic)的公开动态首页。只接受 UID 与账号名都匹配的原创图文，忽略转发和时间不明的帖子。不使用个人 Cookie。接口拒绝请求时记录状态，不阻止官网数据更新。
- `sources/schedule.py` 校验 ID、时间和来源。相同游戏内，按活动名称或卡池类型与 UP 名单合并时间重叠的记录。优先级依次为官网正文、已核实长图、官方动态。时间分歧保留高优先级记录并写入 `status.conflicts`，不同期复刻分别保留。
- `tools/update.py` 在官网请求失败、结果为空或仍有效的官网记录意外消失时保留该游戏上次快照。两款官网均失败时退出并阻止发布。最后成功核对时间另写入本地 `calendar/.checks.json`，仅内容或状态变化才提交快照。页面顶部的“数据来源”显示各游戏的同步和补充来源状态。
- `tools/assets.py` 按原图分组下载和解码，`tools/artwork.py` 生成横图、缩略图与主色。仅核对过 SHA-256 的长图使用更大的解码限额。原图缓存位于 `calendar/.cache/`，不进 Git。

## 核对鸣潮长图

运行 `node tools/python.mjs -m sources.notes 3.8`，将版本号换成目标版本。命令只打印官方版本资讯与各图的链接和 SHA-256。逐项阅读[官方版本资讯](https://mc.kurogames.com/main/news/detail/5748)中的详细时段，只有日期的总览图不足以确认截止时刻。

参考 [3.8 的核对记录](sources/notes/3.8.json) 新增相应版本的 JSON。填写文章 ID、原图文件名、指纹、时段和条目。仅“版本更新后”可用 `"start": "update"`，其他时间使用含 `+08:00` 的 ISO 时间。配图框采用原图像素 `[左, 上, 右, 下]`，右下边界不包含在内。已有正文日程只需在 `illustrations` 按标题补图。重新同步、构建并检查截图。

文章编号、版本或长图指纹变化时，暂停使用该版本的长图补充数据并标记待核对。网络临时失败时可沿用已验证的上次记录。新版本不会自动套用旧版本时间。

## GitHub Pages

在仓库 Settings → Pages 中将发布来源选为 GitHub Actions。PR 只读构建并测试仓库快照。合入 main、每天北京时间 10 点或手动在 main 运行时重新同步并构建。测试通过后单独保存变化的快照，再由 `github-pages` 环境发布 `tideform/`。部署不需要 B 站账号或个人令牌。
