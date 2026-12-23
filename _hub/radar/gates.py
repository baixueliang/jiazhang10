"""雷达 · 四道闸：时效、对号、去重、真伪。

过不了闸的当场丢，不留"也许有用"的垃圾。闸门顺序有讲究：先便宜的后贵的，
去重放在对号之后，免得拿一堆不相干的东西去跟库比对。
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from pathlib import Path

from sources import Item

# 只写事实，不写评价：哪个号的读者会关心这件事
CHANNEL_HINTS = {
    "adai": ["医保", "社保", "公积金", "补贴", "退休", "缴费", "报销", "继承", "办事", "证件"],
    "zhouling": ["租房", "押金", "水电", "燃气", "独居", "省钱", "二手", "搬家", "一个人",
                 "买菜", "食材", "冰箱", "厨房", "清洁", "备菜", "挑选"],
    "chengzhengyu": ["父母", "老人", "老家", "照护", "旧物", "遗物", "告别", "清明", "过年回家"],
    "baixue": ["本草", "中药", "药材", "植物", "古籍", "本草纲目", "诗经", "药名", "记载", "本草故事"],
    "zhangfang": ["随礼", "份子", "人情", "红包", "婚礼", "丧事", "还礼", "婚宴", "酒桌", "礼仪", "送礼", "拒绝", "称呼"],
    "jiazhang10": ["小学", "初中", "家长", "作业", "中考", "亲子", "老师", "开学", "时间表", "清单", "可打印"],
}

# 这些词一出现就不用往下走了：跟我们八个号都没关系
BLOCK_WORDS = ["明星", "恋情", "球赛", "比分", "彩票", "股价", "涨停", "基金净值",
               "游戏", "手游", "电影票房", "综艺", "网红打卡",
               "电视剧", "全集", "在线观看", "免费看", "完整版", "小说", "下载",
               "招聘", "招考", "报名入口",
               "名录", "名单", "排名", "有哪些", "一览", "排行榜", "电话地址", "大全", "官网", "词典", "翻译", "意思", "解释", "拼音", "造句",
               "特展", "竞赛", "技能大赛", "论坛", "峰会", "揭牌", "斩获", "获奖", "票选", "评选"]


def _norm(t: str) -> str:
    return re.sub(r"[\s，。！？、,.!?：:；;“”\"'（）()【】\[\]·—\-]+", "", t).lower()


def fingerprint(title: str) -> str:
    return hashlib.sha1(_norm(title).encode("utf-8")).hexdigest()[:12]


def load_seen(root: Path, days: int = 60) -> set[str]:
    """最近 N 天已经存过的标题指纹。库是文件，不是数据库，所以按文件名取日期。"""
    seen: set[str] = set()
    cutoff = dt.date.today() - dt.timedelta(days=days)
    for d in (root / "knowledge" / "archive", root / "knowledge" / "cases"):
        if not d.exists():
            continue
        for f in d.rglob("*.md"):
            m = re.match(r"(\d{4}-\d{2}-\d{2})", f.name)
            if m and dt.date.fromisoformat(m.group(1)) < cutoff:
                continue
            try:
                head = f.read_text(encoding="utf-8", errors="ignore")[:600]
            except OSError:
                continue
            m2 = re.search(r"^title:\s*(.+)$", head, flags=re.M)
            if m2:
                seen.add(fingerprint(m2.group(1)))
    return seen


def match_channel(item: Item, keywords: dict[str, list[str]]) -> str:
    """按关键词把一条候选派给某个号；派不上就返回空串。

    只拿整条关键词比（"医保缴费"）太严，热搜写的是"居民医保12月31日截止"，
    对不上就被丢掉——热点永远进不来，也就永远碰不上爆款。所以改成：
    关键词按空格拆词 + CHANNEL_HINTS 兜一层，按命中的字长累加，最长的那个号接。
    """
    text = f"{item.title} {item.snippet}"
    best, best_score = "", 0
    for ch, kws in keywords.items():
        score = 0
        for k in kws:
            for seg in k.split():
                if seg and seg in text:
                    score += len(seg)
        for w in CHANNEL_HINTS.get(ch, []):
            if w in text:
                score += len(w)
        if score > best_score:
            best, best_score = ch, score
    return best


def gate_timeliness(item: Item, cfg: dict) -> tuple[bool, str]:
    """闸一：时效。热搜与 inbox 天然是新的；网页结果里出现陈旧年份的丢掉。"""
    if item.source in ("hot", "inbox"):
        return True, ""
    years = [int(y) for y in re.findall(r"(20\d{2})", item.title + item.snippet)]
    floor = cfg["gates"]["drop_year_before"]
    if years and max(years) < floor:
        return False, f"内容停在 {max(years)} 年"
    return True, ""


def gate_match(item: Item, cfg: dict) -> tuple[bool, str]:
    """闸二：对号。跟我们八个号都不搭的当场丢。"""
    text = f"{item.title} {item.snippet}"
    if any(w in text for w in BLOCK_WORDS):
        return False, "跟八个号都不搭"
    if item.source == "opensource":
        return True, ""
    if item.channel:
        return True, ""
    ch = match_channel(item, cfg["keywords"])
    if not ch:
        return False, "没有号接得住"
    item.channel = ch
    return True, ""


NAME_BAN_DEFAULT = ("你妈", "我妈", "你爸", "我爸", "你奶奶", "你爷爷", "你公公", "你婆婆")


def gate_names(item: Item, cfg: dict) -> tuple[bool, str]:
    """闸：称呼。亲属称谓会把读者推到别人家，也容易让矩阵各号写成同一句式；改写具体人。"""
    text = f"{item.title} {item.snippet}"
    for w in (cfg.get("name_ban") or NAME_BAN_DEFAULT):
        if w in text:
            return False, f"亲属称谓「{w}」——改具体人（老刘/老张/隔壁王姐/老陈家老太太）"
    return True, ""


def gate_dedup(item: Item, seen: set[str]) -> tuple[bool, str]:
    """闸三：去重。近期存过的同一个题不再进推荐。"""
    if fingerprint(item.title) in seen:
        return False, "近期存过"
    return True, ""


def gate_truth(item: Item) -> tuple[bool, str]:
    """闸四：真伪。没有出处的、带硬数字的政策类，进"待核"不进推荐。"""
    if item.source in ("bench", "inbox") and not item.url:
        return False, "没出处，待核"
    if re.search(r"\d+\s*(元|%|岁|天|个月|年)", item.title) and item.source == "hot":
        item.reason = (item.reason + "；数字待核").strip("；")
    return True, ""


def run_gates(items: list[Item], cfg: dict, root: Path) -> tuple[list[Item], list[dict]]:
    seen = load_seen(root, cfg["gates"]["dedup_days"])
    seen_urls: set[str] = set()
    kept: list[Item] = []
    dropped: list[dict] = []
    for it in items:
        if len(it.title) < cfg["gates"]["min_title_len"]:
            dropped.append({"title": it.title, "why": "标题太短"})
            continue
        if it.url:
            if it.url.split("?")[0] in seen_urls:
                dropped.append({"title": it.title, "why": "去重闸：同一篇搜到两次"})
                continue
            seen_urls.add(it.url.split("?")[0])
        for name, fn in (("时效", lambda x: gate_timeliness(x, cfg)),
                         ("对号", lambda x: gate_match(x, cfg)),
                         ("称谓", lambda x: gate_names(x, cfg)),
                         ("去重", lambda x: gate_dedup(x, seen)),
                         ("真伪", gate_truth)):
            ok, why = fn(it)
            if not ok:
                dropped.append({"title": it.title, "why": f"{name}闸：{why}"})
                break
        else:
            seen.add(fingerprint(it.title))
            kept.append(it)
    return kept, dropped


def stocktake(old_root: Path) -> dict[str, list[str]]:
    """盘库存：不联网，读旧仓各号最近 8 期目录名。五秒能跑完，网全挂了也还有这一段。"""
    out: dict[str, list[str]] = {}
    if not old_root.exists():
        return out
    for acc in sorted(p for p in old_root.iterdir() if p.is_dir() and not p.name.startswith("_")):
        prev = acc / "preview"
        if not prev.exists():
            continue
        dirs = sorted((d.name for d in prev.iterdir() if d.is_dir()), reverse=True)[:8]
        if dirs:
            out[acc.name] = dirs
    return out


if __name__ == "__main__":
    print(json.dumps(stocktake(Path.home() / "Desktop/media-matrix/matrix/accounts"),
                     ensure_ascii=False, indent=2))
