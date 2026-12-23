"""雷达 · 一天一轮。

顺序是死的：先盘库存（不联网、永远成功）→ 再采四路 → 再采两路 → 过闸 → 存档 → 出日报。
某一路挂了，日报里写"今天没拿到"，其余照出。不重试、不补跑。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))

import desks          # noqa: E402
import discover       # noqa: E402
import gates          # noqa: E402
import hooks          # noqa: E402
import sources        # noqa: E402
import store          # noqa: E402
import teardown       # noqa: E402

OLD_ACCOUNTS = Path(os.environ.get("RADAR_ACCOUNTS") or (Path.home() / "Desktop/media-matrix/matrix/accounts"))
WEEKDAY_COURSE = {0: "读者的原话", 1: "写作手法", 2: "去 AI 味", 3: "配图与封面",
                  4: "选题与结构", 5: "开源项目", 6: "复盘"}


def load_cfg() -> dict:
    return json.loads((HERE / "config.json").read_text(encoding="utf-8"))


def _lcs(a: str, b: str) -> int:
    """最长公共子串长度——用来判"这题是不是刚写过"，不做语义判断。"""
    best = 0
    for i in range(len(a)):
        for j in range(i + best + 1, len(a) + 1):
            if a[i:j] in b:
                best = j - i
    return best


def _drop_repeat(kept: list, stock: dict[str, list[str]]):
    """同号近 3 期写过的题，今天再出现**不删，降级保留**。

    删掉等于你看不见它——而"这题正在热榜上、但三天前刚写过"本身就是判断依据：
    题在持续发酵，值得换个骨架做第二篇。所以标 `signals["repeat"]` 压到 C 级后排；
    若它同时撞上某条爆款（疑似同题），会在合并那步被吃进爆款行并升 S，这里不用管。
    """
    topics: dict[str, list[tuple[str, str]]] = {}
    for ch, dirs in stock.items():
        for d in dirs[:3]:
            m = re.match(r"(\d{4}-\d{2}-\d{2})-(.+)", d)
            if m:
                topics.setdefault(ch, []).append((m.group(1), m.group(2)))
    out, hit = [], []
    for it in kept:
        same = [(d0, t0) for d0, t0 in topics.get(it.channel or "", []) if _lcs(t0, it.title) >= 4]
        if same:
            d0, t0 = same[0]
            it.signals = dict(it.signals or {})
            it.signals["repeat"] = d0
            it.signals["repeat_topic"] = t0
            it.reason = f"{it.reason}；{d0[5:]} 刚写过同题「{t0}」".strip("；")
            hit.append((it, t0))
        out.append(it)
    return out, hit


def _anchors(cfg: dict) -> dict[str, list[str]]:
    """每号的选题锚词：从关键词里抽 2–4 字的核。热点与爆款要靠它认"这是不是同一件事"。"""
    stop = {"怎么", "如何", "哪些", "什么", "指南", "方法", "攻略"}
    out: dict[str, list[str]] = {}
    for ch, kws in (cfg.get("keywords") or {}).items():
        a: list[str] = []
        for kw in kws or []:
            for seg in re.split(r"[\s/，,]+", kw):
                seg = seg.strip()
                if not seg:
                    continue
                cand = seg if len(seg) <= 4 else seg[:4]
                if len(cand) >= 2 and cand not in stop and cand not in a:
                    a.append(cand)
        out[ch] = a
    return out


def _match_hot(rows: list, hit_title: str, anchors: list[str]) -> list:
    """在同号候选里找"疑似同题"的热搜条：锚词两边都沾边就算，最多认 2 条。
    宁可我认错、让你一眼看出来，也别漏合并——所以标"疑似"，不硬判。"""
    found = []
    for r in rows:
        if r.get("source") != "hot":
            continue
        t = r.get("title") or ""
        for w in anchors:
            if w in hit_title and w in t:
                found.append(r)
                break
            if _lcs(w, hit_title) >= 2 and _lcs(w, t) >= 2:
                found.append(r)
                break
        if len(found) >= 2:
            break
    return found


def _tier(h: dict, has_hot: bool, likes_min: int, pain_min: int) -> str:
    """S/A/B/C 看证据齐不齐，不看名次：热搜在榜 / 赞过万 / 痛点够 / 能直接迁。
    四条齐 S，缺一 A，缺二 B，再少或干脆没法做 C。"""
    fit = h.get("fit") or {}
    pain = (h.get("pain") or {}).get("score", 0) or 0
    likes = h.get("likes") or 0
    verdict = (fit.get("verdict") or "").strip()
    if verdict == "不适合" or pain == 0:
        return "C"
    score = sum([bool(has_hot), likes >= likes_min, pain >= pain_min, verdict == "可直接迁"])
    return "S" if score >= 4 else "A" if score == 3 else "B" if score == 2 else "C"


def run(day: str, push: bool, dry: bool) -> int:
    t0 = time.time()
    cfg = load_cfg()
    log: list[str] = []
    missing: list[str] = []

    def note(msg: str) -> None:
        log.append(f"{time.time() - t0:6.1f}s  {msg}")
        print(log[-1])

    # 00 盘库存（永远成功）
    stock = gates.stocktake(OLD_ACCOUNTS)
    note(f"盘库存：{len(stock)} 个号有历史期")

    # 01–03 采四路
    baidu = sources.fetch_hot()
    toutiao = sources.fetch_toutiao_hot()
    weibo = sources.fetch_weibo_hot()
    zhihu = sources.fetch_zhihu_hot()          # 没 cookie 时自己跳过，不报错
    hot = baidu + toutiao + weibo + zhihu
    note(f"热点 {len(hot)} 条（百度 {len(baidu)} / 头条 {len(toutiao)} / 微博 {len(weibo)} / 知乎 {len(zhihu)}）")
    if not hot:
        missing.append("热点（四路都没返回）")
    elif not zhihu:
        missing.append("知乎热榜（没 cookie，见 tools/radar/cookies.py）")

    bench: list[sources.Item] = []
    for ch, kws in cfg["keywords"].items():
        for kw in kws[:2]:
            bench += sources.fetch_bing(kw)
        bench += sources.fetch_googlenews(kws[0])          # 每号只搜一个词，省预算
    # 单独再搜一轮"能抓到正文的站"，不然库里全是抓不动的头条/知乎链接
    sites = cfg.get("archive_sites") or []
    if sites:
        site = sites[dt.date.fromisoformat(day).toordinal() % len(sites)]
        for ch, kws in cfg["keywords"].items():
            bench += sources.fetch_bing(f"{kws[0]} site:{site}", limit=2)
        note(f"对标补搜 site:{site}")
    bench += sources.fetch_thepaper()
    note(f"对标 {len(bench)} 条（必应 + Google 新闻 + 澎湃）")
    if not bench:
        missing.append("对标（必应搜索没拿到）")

    inbox_path = ROOT / "knowledge" / "inbox" / "爆款标题.md"
    hits = sources.read_hot_titles(inbox_path)
    note(f"爆款标题 {len(hits)} 条（用户贴的）")

    # 04–05 采两路
    if dt.date.fromisoformat(day).weekday() == 5:        # 周六才排开源课
        repos = sources.fetch_opensource(cfg["opensource_queries"])
        repos += sources.fetch_rss("https://www.producthunt.com/feed", 10, "ProductHunt")
        repos += sources.fetch_hn(8)
        note(f"开源 {len(repos)} 个（今日周六，排开源课）")
        if not repos:
            missing.append("开源（GitHub 接口没返回）")
    else:
        repos = []
        note("开源今天不排（只在周六）")

    course = WEEKDAY_COURSE[dt.date.fromisoformat(day).weekday()]
    note(f"今日课：{course}")

    # 过闸
    kept, dropped = gates.run_gates(hot + bench + hits + repos, cfg, ROOT)
    for it in kept:                       # 有钩子结构的往前排：数字、后果、人群、反常识
        tag = hooks.tag_of(it.title)
        it.score += {"数字先出": 3, "后果前置": 3, "反常识": 2, "点名人群": 2, "问题式": 1}.get(
            tag.split("、")[0] if tag != "没钩子" else "", 0)
        it.score -= _vague_penalty(it.title)
    kept.sort(key=lambda x: -x.score)
    note(f"过闸：留 {len(kept)} / 丢 {len(dropped)}")

    kept, repeat = _drop_repeat(kept, stock)
    if repeat:
        per: dict[str, str] = {}
        for it, topic in repeat:
            per.setdefault(it.channel or "公共", topic)
        line = "、".join(f"{ch}（「{t}」刚写过）" for ch, t in per.items())
        note(f"撞近期选题 {len(repeat)} 条（降 C 保留，不删）：{line}")
        missing.append(f"{line}撞近期选题，前排没有新题，今天该换方向而不是重写旧题")

    # 存档 + 案例卡（只存 top，别把库塞满）
    saved = skipped = 0
    # 存档只要直链正文页：Google 新闻是跳转页（抓不到正文），只当线索不进库
    good = [x for x in kept if x.source == "bench" and x.platform == "网页"]
    good.sort(key=lambda x: -x.score)
    if len(good) < 2:                        # 直链不够才退而求其次，但跳转页仍然不进
        good += [x for x in kept if x.source == "bench" and x.platform not in ("网页", "Google新闻")]
    need = cfg["archive"]["keep_per_day"]
    # 按号轮流取，别让一个号（本草的站最好抓）把名额吃光
    buckets: dict[str, list] = {}
    for it in good:
        buckets.setdefault(it.channel or "公共", []).append(it)
    queues = sorted(buckets.values(), key=lambda v: -v[0].score)
    while saved < need and any(queues):
        for q in list(queues):
            if saved >= need or not q:
                continue
            it = q.pop(0)
            if store.save_archive(ROOT, it, day, cfg["archive"]["max_bytes"]):
                saved += 1
            else:
                skipped += 1
        queues = [q for q in queues if q]
    if skipped:
        missing.append(f"{skipped} 篇正文抓不到，没存空壳")
    cards = 0
    for it in [x for x in kept if x.source == "inbox"]:
        store.save_case(ROOT, it, day, borrow="待你补一句")
        cards += 1
    if saved:
        # 存档的原文顺手拆成案例卡，写稿 05 才有骨架可挑（2026-12-07 连通）
        made = teardown.run(day, quiet=True)
        cards += made
        note(f"拆解：{made} 篇原文 → 案例卡进 knowledge/cases/")
    note(f"存档 {saved} 篇 / 案例卡 {cards} 张")

    # 钩子练习
    hook_path = hooks.build(ROOT, day, kept or hot)
    note(f"钩子练习：{hook_path.name if hook_path else '没料，跳过'}")

    # 另外四张桌：写法 / 项目 / 钱 / 情报
    day_date = dt.date.fromisoformat(day)
    hist = desks.read_history(OLD_ACCOUNTS)
    write_lines = desks.write_desk(hist, hooks.tag_of, day_date)
    project = desks.project_desk(hist, day_date)
    money_lines = desks.money_desk(hist, day_date)
    wxa = sources.fetch_wx_announce()          # 微信平台公告，单列一路，不混进选题
    ttn = sources.fetch_toutiao_notice()       # 头条号重要通知（有才报，没有就是 0）
    intel = desks.intel_desk(hot + bench + kept + wxa + ttn)
    note(f"四张桌：写法 {len(write_lines)} 条 / 项目 {len(project)} 号 / 情报 {len(intel)} 条（微信公告 {len(wxa)}／头条通知 {len(ttn)}）")

    # 选题池
    topics = []
    for ch in cfg["keywords"]:
        mine = [x for x in kept if x.channel == ch]
        if mine:
            topics.append(f"- [{ch}] {mine[0].title}｜来源：{mine[0].platform}｜骨架：待定")
    if topics:
        store.add_topics(ROOT, day, topics)

    # 源自检：哪些还活着，写回清单
    try:
        discover.self_check()
        reg = json.loads((HERE / "sources_registry.json").read_text(encoding="utf-8"))
        def _live(x):
            # empty_ok 的源（如头条重要通知）允许 0 条，链路通就算活
            return x["status"]["items"] >= 5 or (x.get("empty_ok") and x["status"]["items"] == 0)
        alive = sum(1 for x in reg["sources"] if _live(x))
        dead = [x["name"] for x in reg["sources"] if not _live(x)]
        note(f"源自检：{alive} 个活着" + (f"，挂了 {len(dead)}" if dead else ""))
    except Exception as e:                      # noqa: BLE001
        alive, dead = 0, []
        missing.append(f"源自检没跑成（{type(e).__name__}）")

    # 出日报
    report = render(day, course, stock, kept, dropped, saved, cards, missing, hook_path, hot, bench,
                    alive, dead, write_lines, project, money_lines, intel)
    out_dir = ROOT / "reports"
    # 目录已存在时不要再调 mkdir(exist_ok=True)：某些沙箱/拦截面会把它当成 EEXIST 抛出来
    if not out_dir.is_dir():
        out_dir.mkdir(parents=True, exist_ok=True)
    md = out_dir / f"{day}.md"
    html = out_dir / f"{day}.html"
    md.write_text(report, encoding="utf-8")
    html.write_text(to_html(day, report), encoding="utf-8")
    if not (out_dir / "_log").is_dir():
        (out_dir / "_log").mkdir(parents=True, exist_ok=True)
    (out_dir / "_log" / f"{day}.log").write_text("\n".join(log + [f"总耗时 {time.time() - t0:.0f}s"]),
                                                 encoding="utf-8")
    # 候选池结构化 JSON：工作台雷达页读的是这份，只出日报 HTML 页面上就没有选题
    cand_path = out_dir / f"{day}.candidates.json"
    hits_path = out_dir / f"{day}.hits.json"
    try:
        by_ch: dict[str, list] = {}
        for it in kept:
            by_ch.setdefault(it.channel or "公共", []).append(it)
        rows: dict[str, list] = {ch: [{"title": x.title, "url": x.url, "source": x.source,
                                       "platform": x.platform, "score": x.score,
                                       "snippet": (x.snippet or "")[:400], "reason": x.reason,
                                       "repeat": (x.signals or {}).get("repeat"),
                                       "repeat_topic": (x.signals or {}).get("repeat_topic")}
                                      for x in items]
                                 for ch, items in by_ch.items()}
        # 爆款池：抖音样本由 Agent 按赞排序取、落 knowledge/bench/爆款/<day>.json，
        # 脚本只合并与排序，不自己造数据（拿不到赞评就不许当爆款）
        anchors = _anchors(cfg)
        tier_cfg = cfg.get("tier") or {}
        likes_min = int(tier_cfg.get("likes_min", 10000))
        pain_min = int(tier_cfg.get("pain_min", 3))
        hsrc = ROOT / "knowledge" / "bench" / "爆款" / f"{day}.json"
        hcount = 0
        if hsrc.exists():
            try:
                hd = json.loads(hsrc.read_text(encoding="utf-8")) or {}
                hits_list = hd.get("hits") or []
                shutil.copy(hsrc, hits_path)
                for h in hits_list:
                    ch = h.get("account")
                    if not ch:
                        continue
                    fit = h.get("fit") or {}
                    pain = h.get("pain") or {}
                    # 疑似同题：同号里被热搜命中的那几条，认锚词重不看赞数
                    same_hot = _match_hot(rows.get(ch, []), h.get("title", ""), anchors.get(ch, []))
                    for r in same_hot:
                        try:
                            rows[ch].remove(r)
                        except ValueError:
                            pass
                    tier = _tier(h, bool(same_hot), likes_min, pain_min)
                    rows.setdefault(ch, []).insert(0, {
                        "title": h.get("title", ""),
                        "url": h.get("url", ""),
                        "source": "抖音爆款",
                        "platform": "抖音",
                        "score": None,
                        "likes": h.get("likes"),
                        "comments": h.get("comments"),
                        "tier": tier,
                        "also_hot": [{"title": r.get("title"), "platform": r.get("platform"),
                                      "url": r.get("url")} for r in same_hot],
                        "snippet": (h.get("opening") or "")[:300],
                        "reason": f"{fit.get('verdict','')}·{fit.get('platform','')}｜{fit.get('why','')}",
                        "fit": fit,
                        "pain": pain,
                        "shape": h.get("shape"),
                    })
                    hcount += 1
            except Exception as e:                  # noqa: BLE001
                missing.append(f"爆款池读不出来（{type(e).__name__}: {e}）")
        else:
            missing.append("今天没有爆款池（抖音那一路没跑）")
        # 只蹭到热搜、没有爆款撑腰的题：B 级（可写，但要自己核"为什么现在热"）
        # 撞过近 3 期的一律压 C：不删，但别占前排
        for ch, items in rows.items():
            for r in items:
                if r.get("repeat"):
                    r["tier"] = "C"
                elif r.get("source") == "hot" and not r.get("tier"):
                    r["tier"] = "B"
        order = {"S": 0, "A": 1, "B": 2, "C": 3, None: 4}
        for ch in rows:
            rows[ch].sort(key=lambda r: (order.get(r.get("tier"), 4), -(r.get("likes") or r.get("score") or 0)))

        cand_path.write_text(json.dumps({
            "day": day,
            "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
            "accounts": rows,
            "dropped": len(dropped),
            "missing": missing,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        note(f"候选池：{cand_path.name}（{sum(len(v) for v in rows.values())} 条 / {len(rows)} 个号，其中爆款 {hcount}）")
    except Exception as e:                      # noqa: BLE001
        cand_path = None
        missing.append(f"候选池没落成（{type(e).__name__}: {e}）")
    # 图法探测：别人今天怎么排图片。只回看不改规格，每周人工提炼进 note-layout
    try:
        import probe_photo
        _pp = probe_photo.run(day)
        note(f"图法：{len(_pp)} 条（存 knowledge/cases/photo-layout/{day}.json）")
    except Exception as e:                      # noqa: BLE001
        missing.append(f"图法探测没跑（{type(e).__name__}: {e}）")
    # 学习快照：平台上除选题外的那几块（写法/情报/钩子/存档/源），不生成就只剩选题
    try:
        import learn_snapshot
        snap = learn_snapshot.build(day)
        snap_path = out_dir / f"{day}.learn.json"
        snap_path.write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")
        note(f"学习快照：{len(snap['report'])} 节 / 钩子 {len(snap['hook']['sections'])} 节 / "
             f"卡 {len(snap['cards'])} 张")
    except Exception as e:                      # noqa: BLE001
        snap_path = None
        missing.append(f"学习快照没生成（{type(e).__name__}: {e}）")
    note(f"日报：{html}")

    if push and not dry:
        # 四样一起走：日报 html、候选池、爆款样本、学习快照。少一样，工作台那块就是空的
        bundle = [html] + [p for p in (cand_path, (hits_path if hits_path.exists() else None), snap_path) if p]
        try:
            if os.environ.get("RADAR_ON_SERVER") == "1":
                # 跑在服务器上：报告目录就在本机，直接拷过去，不再 ssh 回自己
                dst = Path("/var/www/reports"); dst.mkdir(parents=True, exist_ok=True)
                for f in bundle:
                    shutil.copy(f, dst / Path(f).name)
            else:
                subprocess.run(["ssh", "adai-server", "mkdir -p /var/www/reports"], check=True)
                subprocess.run(["scp", "-q", *[str(f) for f in bundle],
                                "adai-server:/var/www/reports/"], check=True)
            note(f"已推到服务器 /reports/：{'、'.join(Path(f).name for f in bundle)}")
        except Exception as e:                  # noqa: BLE001
            note(f"推服务器失败：{type(e).__name__}（本地文件还在）")

    print("\n" + "=" * 60)
    print(report)
    return 0


def render(day, course, stock, kept, dropped, saved, cards, missing, hook_path, hot, bench,
           alive=0, dead=None, write_lines=None, project=None, money_lines=None, intel=None) -> str:
    by_ch = {}
    for it in kept:
        by_ch.setdefault(it.channel or "公共", []).append(it)

    lines = [f"# 雷达日报 · {day}", ""]
    lines += ["## ① 今天写什么", ""]
    if by_ch:
        for ch, items in by_ch.items():
            if ch == "公共":
                continue
            lines.append(f"**{ch}**（{len(items)} 条候选）")
            for it in items[:3]:
                lines.append(f"- {it.title}　`{it.platform}`")
        lines.append("")
        lines.append("> 这里只给候选，不给结论：选哪条要我看过库存骨架再定——"
                     "同一个号连续三期用同一骨架就得换，脚本不知道上一期长什么样。")
    else:
        lines.append("- 今天没有过闸的候选。清单空了不是坏事，说明闸在干活。")
    lines.append("")

    # ② 今天怎么改：情报桌 → 写法桌 → 项目桌（周一）
    lines += ["## ② 今天怎么改", ""]
    if intel:
        lines.append("**情报桌**（会改变做法的才进来）")
        for it in intel:
            mark = "红牌" if it["level"] == "红" else "黄牌"
            lines.append(f"- 【{mark}】{it['title']}　`{it['platform']}`（{it['why']}）")
        lines.append("")
        lines.append("> 红牌今天就看：规则/政策一动，写好的稿可能要改；黄牌本周内消化。")
    else:
        lines.append("**情报桌**：今天没有命中政策或平台规则的条目。")
    lines.append("")
    lines.append("**写法桌**（这个号下期换什么骨架）")
    for t in (write_lines or ["今天没算出来。"]):
        lines.append(f"- {t}")
    lines.append("")
    if project and dt.date.fromisoformat(day).weekday() == 0:
        lines.append("**项目桌**（每周一，五项里最差的一项决定分数）")
        for p_ in sorted(project, key=lambda x: x["score"]):
            lines.append(f"- {p_['acc']}：{p_['score']}/5　{p_['note']}")
    else:
        lines.append("**项目桌**：每周一出，今天不铺开。")
    lines.append("")

    # ③ 钱在哪：周五出
    lines += ["## ③ 钱在哪", ""]
    if dt.date.fromisoformat(day).weekday() == 4:
        for t in (money_lines or ["今天没算出来。"]):
            lines.append(f"- {t}")
        lines.append("")
        lines.append("> 钱桌只给口子与门槛，不替你谈价；要看样例再动手。")
    else:
        lines.append("每周五出。今天只记一句：钱从已有内容里长，不从新选题里长——先把断更补齐。")
    lines.append("")

    lines += ["## ④ 今天我学到什么", "", f"本周科目：**{course}**。", ""]
    all_titles = [i.title for i in (kept or hot)][:10]
    if all_titles:
        tags = {}
        for t in all_titles:
            for tag in hooks.tag_of(t).split("、"):
                tags[tag] = tags.get(tag, 0) + 1
        top_tags = sorted(tags.items(), key=lambda x: -x[1])[:3]
        lines.append("今天过的 " + str(len(all_titles)) + " 条标题里，结构标签出现最多的是："
                     + "、".join(f"{k} {v} 次" for k, v in top_tags) + "。")
        lines.append("")
        lines.append("> 这一句要我自己补：它们为什么有人点、我们哪个号能用这个结构、用错会怎样。"
                     "脚本只数得清次数，判断得人来做。")
    else:
        lines.append("今天没有可拆的标题。")
    if hook_path:
        lines += ["", f"钩子练习已生成：`{hook_path.relative_to(ROOT)}`（三拆一改一兑现）。"]
    lines.append("")

    lines += ["## ⑤ 今天存了什么", ""]
    lines.append(f"- 原文存档 {saved} 篇（`knowledge/archive/`，头部七行齐全）")
    lines.append(f"- 案例卡 {cards} 张（`knowledge/cases/`，八字段）")
    lines.append(f"- 候选池留下 {len(kept)} 条，丢掉 {len(dropped)} 条")
    if dropped:
        why = {}
        for d in dropped:
            k = d["why"].split("：")[0]
            why[k] = why.get(k, 0) + 1
        lines.append("- 丢的原因：" + "，".join(f"{k} {v}" for k, v in why.items()))
    if stock:
        lines.append("")
        lines.append("库存（各号最近几期）：")
        for acc, dirs in stock.items():
            lines.append(f"  - {acc}：{len(dirs)} 期，最近 {dirs[0]}")
    lines.append("")
    lines.append(f"源自检：{alive} 个活着" + (f"，{len(dead)} 个挂了（{'、'.join(dead)}）" if dead else "，全通")
                 + "　明细见 `knowledge/bench/源状态.md`")
    lines.append("")
    lines.append("今日未拿到：" + ("；".join(missing) if missing else "无，六路都通"))
    return "\n".join(lines) + "\n"


def to_html(day: str, md: str) -> str:
    """日报只有一页，别做花活：能一眼看完就行。"""
    def rich(t: str) -> str:                     # **加粗** 与 `代码` 各转一下，别把星号漏到页面上
        t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
        t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
        return t
    body = []
    in_list = False
    for raw in md.splitlines():
        line = raw.rstrip()
        if line.startswith("# "):
            body.append(f"<h1>{line[2:]}</h1>")
        elif line.startswith("## "):
            if in_list:
                body.append("</ul>")
                in_list = False
            body.append(f"<h2>{line[3:]}</h2>")
        elif line.startswith("- "):
            if not in_list:
                body.append("<ul>")
                in_list = True
            body.append(f"<li>{rich(line[2:])}</li>")
        elif line.startswith("  - "):
            body.append(f"<li class='sub'>{line[4:]}</li>")
        elif line.startswith(">"):
            body.append(f"<blockquote>{rich(line.lstrip('> '))}</blockquote>")
        elif line.strip():
            if in_list:                          # 列表后面接段落，先把 <ul> 收口，别让浏览器自己搬
                body.append("</ul>")
                in_list = False
            body.append(f"<p>{rich(line)}</p>")
    if in_list:
        body.append("</ul>")
    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>雷达日报 {day}</title>
<style>
 body{{margin:0;background:#f4f2ed;color:#23201c;
   font:16px/1.75 -apple-system,"PingFang SC","Noto Serif SC",serif}}
 main{{max-width:720px;margin:0 auto;padding:44px 22px 80px}}
 h1{{font-size:26px;letter-spacing:.5px;margin:0 0 6px}}
 h2{{font-size:15px;letter-spacing:2px;color:#8a5a2b;margin:34px 0 10px;
   border-bottom:1px solid #ddd7cc;padding-bottom:6px}}
 ul{{padding-left:20px}} li{{margin:6px 0}} li.sub{{margin-left:14px;color:#5b544b;font-size:14px}}
 code{{font:13px ui-monospace,Menlo,monospace;background:#efebe1;padding:1px 4px}}
 blockquote{{margin:12px 0;padding:10px 14px;border-left:3px solid #b8874f;
   background:#fbf9f4;color:#5b544b;font-size:15px}}
 p{{margin:8px 0}}
 footer{{margin-top:44px;font-size:12px;color:#9a9287}}
</style></head><body><main>
{chr(10).join(body)}
<footer>雷达自动生成 · 判断留给人 · 数据只收爆款标题</footer>
</main></body></html>"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--push", action="store_true", help="把 html 推到服务器 /reports/")
    ap.add_argument("--dry", action="store_true", help="只跑不生效果（不推服务器）")
    a = ap.parse_args()
    sys.exit(run(a.date, a.push, a.dry))


if __name__ == "__main__":
    main()


VAGUE_WORDS = ("那句话", "三句话", "这两句话", "结果才知道", "后来才知道", "我才知道")


def _vague_penalty(title: str) -> int:
    """标题把答案藏成指代（那/这/结果才知道）——压分，答不出来的不给前排。"""
    return 2 if any(w in title for w in VAGUE_WORDS) else 0

