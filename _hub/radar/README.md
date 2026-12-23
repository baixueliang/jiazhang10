> 本目录是 `平台/tools/radar` 的镜像，只读；要改雷达请改 `平台/tools/radar`，再同步过来。

# 雷达 · 怎么跑、怎么改

每天 07:00 自动跑一轮，产出三段日报：**今天写什么 / 今天我学到什么 / 今天存了什么**。
它不替你拍板，只把当天值得看的东西摆到桌面，把"学到什么"的判断留空给你我填。

## 一条命令

```bash
~/.venvs/matrix-core/bin/python tools/radar/daily.py            # 今天，不推服务器
~/.venvs/matrix-core/bin/python tools/radar/daily.py --date 2026-12-05 --push
```

`--push` 会把日报 html 传到服务器 `/var/www/reports/`，网址 `https://182-92-225-151.sslip.io/reports/<日期>.html`。

## 一轮做六件事

| 步 | 干什么 | 挂了会怎样 |
|---|---|---|
| 1 | 盘库存：读旧仓各号最近 8 期目录名 | 不联网，永远成功 |
| 2 | 采热点：百度实时热搜 | 该路写"今天没拿到" |
| 3 | 采对标：必应用各号关键词搜同题材 | 同上 |
| 4 | 收爆款标题：读 `knowledge/inbox/爆款标题.md` | 没贴就当今天没有 |
| 5 | 采开源：GitHub 近 14 天新项目（**只在周六**） | 同上 |
| 6 | 过四道闸 → 存档 → 出日报 | 闸挂了整轮算失败 |

## 四道闸（`gates.py`）

- **时效**：内容停在 2025 年以前的丢掉；热搜与 inbox 天然算新。
- **对号**：跟我们八个号都不搭的当场丢（含影视、招聘、球赛、股价这类噪声词）。
- **去重**：近 60 天存过的同一个题不再进推荐；同一个链接只留一次。
- **真伪**：没出处的进"待核"不进推荐；标题带硬数字的热搜标一句"数字待核"。

## 库怎么长

```
knowledge/
├─ archive/      原文存档（正文 md，头部七行：title/url/platform/author/grabbed/signals/why）
├─ cases/        爆款案例卡（八字段：标题/平台/账号/日期/信号/骨架/能借哪层/借了会缺什么）
│  └─ hooks/     每日钩子练习（三拆一改一兑现）
├─ topics/       选题池（应季窗口 + 骨架标签 + 给哪个号）
├─ bench/        对标账号与读者原话
└─ inbox/        只收爆款标题，一行一条
```

三条纪律：不设条数上限；抓不到正文**不存空壳**；每条都得写清"为什么存"。

## 加一个号 / 加一门课

- 加号：往 `config.json` 的 `keywords` 里加一行（号名 + 4~6 个中文关键词），再在 `gates.py` 的 `CHANNEL_HINTS` 里加同一批词。两处都改才不会漏。
- 加课：`daily.py` 顶部 `WEEKDAY_COURSE` 改星期对应科目；新课的产物目录在 `knowledge/` 下建一个，别混进 `cases/`。

## 运维

- 定时：`~/Library/LaunchAgents/com.matrix.radar.plist`，07:00 触发 `tools/radar/run.sh`。
- 睡着跑不了：`sudo pmset repeat wakeorpoweron MTWRFSU 06:55:00`（要一次管理员密码，`init.sh` 只提醒不代跑）。
- 没开就跳过，**不补跑**——七点补到十点的决策是过期决策。
- 日志：`reports/_log/<日期>.log`（每步耗时与失败原因）与 `reports/_log/cron.log`（定时任务原始输出）。

## 源会死，所以要有源清单

雷达不写死"去哪儿爬"，源都在 `sources_registry.json` 里，每条记着：地址、类型（json/rss/html）、
给哪门课供货、解析函数名、上次探到几条。

**每天收尾跑一次自检**（`discover.py` 已接进 `daily.py`）：挨个敲一遍，`拿到 < 5 条` 就标挂，
写进 `knowledge/bench/源状态.md`，同时回写清单里的 `status`。挂了的源当天不参与采集，
**不许静默留在清单里冒充活的**。

2026-12-05 实测这批：百度热搜、头条热榜、澎湃、Google 新闻、少数派、Product Hunt、Hacker News 通；
微博热搜 403、知乎热榜 401，抓不动——记在清单里，不删，等哪天通了再启用。

## 源不够用就自己去扩

周日复盘跑一次：

```bash
~/.venvs/matrix-core/bin/python tools/radar/discover.py --grow
```

它按三个方向找新源，产出 `knowledge/bench/新源候选.md`：

1. **公开榜单接口**——有现成 JSON 就别抓页面；
2. **同行常去的站**——探一批 RSS 还开着没（36氪、虎嗅、果壳这类多已关，探过就知道）；
3. **聚合类开源项目**——RSSHub、news-aggregator 的 README 常列几十个源，挑跟我们八门课对得上的。

**只列候选，不自动入册**：源的质量机器判断不了，要人点头才算收。收的方式是改 `sources_registry.json`
加一条、在 `sources.py` 写个解析函数（能用 `fetch_rss` 的就不用写），然后跑一次 `discover.py` 自检。

## 存档为什么总是 0 篇

必应中文前排大半是头条、知乎、百科、m12333 这类**正文抓不动**的站（JS 渲染或直接 403）。
所以每天额外按站点轮搜一轮（`archive_sites`，六个站轮流），专门找能抓正文的页面；
抓不到就换下一个候选，**不存空壳**。这条是 2026-12-05 实测踩出来的，不是猜的。
