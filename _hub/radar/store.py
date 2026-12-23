"""雷达 · 落盘：原文存档、案例卡、选题池。

三条纪律（AGENTS.md 第五节）：原文只给自己看、单份超过 300KB 截断、每条都得说清"为什么存"。
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

from sources import Item, fetch_article

CASE_FIELDS = ["标题", "平台", "账号", "日期", "信号", "骨架标签", "能借哪一层", "借了会缺什么"]


def _safe(name: str, n: int = 40) -> str:
    s = re.sub(r"[\s/\\:*?\"<>|（）()【】\[\]，。！？、]+", "-", name).strip("-")
    return s[:n] or "untitled"


def save_archive(root: Path, item: Item, day: str, max_bytes: int = 300_000,
                 channel: str = "") -> Path | None:
    """抓正文存成 md，头部固定七行。抓不到正文就只存标题与链接，不装样子。"""
    body = fetch_article(item.url) if item.url else ""
    if len(body) < 300:                     # 抓不到正文就别存空壳，空壳比没存更误导
        return None
    if len(body.encode("utf-8")) > max_bytes:
        body = body.encode("utf-8")[:max_bytes].decode("utf-8", "ignore") + "\n\n（超过 300KB，已截断）"
    d = root / "knowledge" / "archive"
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"{day}-{_safe(item.platform)}-{_safe(item.title)}.md"
    who = channel or item.channel or "未定"
    why = item.reason or f"对标样本，归 {who}"
    head = [
        "---",
        f"title: {item.title}",
        f"url: {item.url or '（无）'}",
        f"platform: {item.platform}",
        f"author: {item.signals.get('author', '未知')}",
        f"grabbed: {dt.datetime.now():%Y-%m-%d %H:%M}",
        f"signals: {item.signals or '拿不到'}",
        f"why: {why}",
        "---",
        "",
    ]
    path.write_text("\n".join(head) + (body or "（正文没抓到，只有链接）") + "\n\n拆解结论见 cases/\n",
                    encoding="utf-8")
    return path


def save_case(root: Path, item: Item, day: str, skeleton: str = "", borrow: str = "",
              gap: str = "", pair: str = "", diff: str = "") -> Path:
    """爆款案例卡。原八字段 + 对照组、差分结论两栏（2026-12-07 加）。

    没想清的就写"待定"，不许编。单看爆款学不到边界，pair 必须填同话题没起火的一到两篇。
    """
    d = root / "knowledge" / "cases"
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"{day}-{_safe(item.title)}.md"
    rows = {
        "标题": item.title,
        "平台": item.platform,
        "账号": item.channel or "未定",
        "日期": day,
        "信号": item.signals or "拿不到",
        "骨架标签": skeleton or "待定",
        "能借哪一层": borrow or "待定",
        "借了会缺什么": gap or "待定",
        "对照组": pair or "待定",
        "差分结论": diff or "待定",
    }
    txt = [f"# 案例卡 · {item.title}", "", "| 字段 | 内容 |", "|---|---|"]
    txt += [f"| {k} | {v} |" for k, v in rows.items()]
    txt += ["", f"原文：{item.url or '（无）'}", "",
            "> 骨架标签只写结构（算账／条件／流程／判据／场景／时间线），不是标题模板。",
            "> 对照组写同话题没起火的一到两篇（链接 + 大致数据），差分结论一句话说清哪一刀是关键。"]
    path.write_text("\n".join(txt) + "\n", encoding="utf-8")
    return path


def add_topics(root: Path, day: str, lines: list[str]) -> Path:
    d = root / "knowledge" / "topics"
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"{day}-选题池.md"
    if not path.exists():
        path.write_text(f"# {day} 选题池\n\n应季窗口、结构标签、给哪个号，三样写齐才算一条。\n\n",
                        encoding="utf-8")
    with path.open("a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


SKELETON_HINTS = [
    ("算账", ("多少钱", "省下", "差", "元", "划算", "贵", "便宜", "扣", "%")),
    ("条件", ("只要", "满足", "符合", "门槛", "资格", "条件")),
    ("流程", ("第一步", "先", "再", "然后", "办理", "申请", "窗口", "去哪")),
    ("判据", ("千万别", "不要", "注意", "坑", "记住", "最怕", "别")),
    ("时间线", ("那年", "那天", "后来", "去年", "今年", "月底", "之前")),
]


def guess_skeleton(text: str) -> str:
    """按词频粗判骨架标签（结构层，不是标题模板）。判不准就归"场景"，不硬猜。"""
    t = text or ""
    best, score = "场景", 0
    for name, kws in SKELETON_HINTS:
        n = sum(t.count(k) for k in kws)
        if n > score:
            best, score = name, n
    return best if score >= 3 else "场景"


def read_archive(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    meta, body = {}, raw
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) >= 3:
            for line in parts[1].strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            body = parts[2]
    return {"meta": meta, "body": body}


def pick_quotes(body: str, n: int = 3) -> list[str]:
    """摘 2–3 句"带数字或带判断"的短句，只供比对，不进稿。"""
    sents = [re.sub(r"&nbsp;|&amp;|&#\d+;|\s+", " ", s).strip()
             for s in re.split(r"(?<=[。！？!?])", body or "")]
    sents = [s for s in sents if 12 <= len(s) <= 70]
    hot = [s for s in sents if re.search(r"\d|元|%|别|其实|因为|只要", s)]
    out = (hot or sents)[:n]
    return out


def case_from_archive(root: Path, path: Path) -> Path:
    """把一份存档拆成案例卡：骨架标签自动判，"能借哪一层"留给人过闸。"""
    a = read_archive(path)
    m, body = a["meta"], a["body"]
    title = m.get("title") or path.stem
    sk = guess_skeleton(body)
    quotes = pick_quotes(body)
    d = root / "knowledge" / "cases"
    d.mkdir(parents=True, exist_ok=True)
    _m = re.match(r"^(\d{4}-\d{2}-\d{2})", path.name)
    day = _m.group(1) if _m else path.stem[:10]
    out = d / f"{day}-{_safe(title)}.md"
    if out.exists():
        old = out.read_text(encoding="utf-8")
        if "待你补一句" not in old:      # 人工过闸填过的卡不许被重跑覆盖
            return out
    rows = {
        "标题": title,
        "平台": m.get("platform", "未知"),
        "账号": m.get("why", "未定"),
        "日期": day,
        "信号": m.get("signals", "拿不到"),
        "骨架标签": f"{sk}（自动判，可改）",
        "能借哪一层": "待你补一句：结构 / 切入点 / 细节，三选一",
        "借了会缺什么": "待定",
        "对照组": "待定",
        "差分结论": "待定",
    }
    txt = [f"# 案例卡 · {title}", "", "| 字段 | 内容 |", "|---|---|"]
    txt += [f"| {k} | {v} |" for k, v in rows.items()]
    txt += ["", f"原文：{m.get('url', '（无）')}", f"存档：knowledge/archive/{path.name}", ""]
    if quotes:
        txt.append("可借的三句（自动摘，只供比对，不直接抄）：")
        txt += [f"{i}. {q}" for i, q in enumerate(quotes, 1)]
        txt.append("")
    txt += ["", "> 骨架标签只写结构（算账／条件／流程／判据／场景／时间线），不是标题模板。",
            "> 过闸：把「能借哪一层」「借了会缺什么」填了才算入库；没填的留在 cases/ 里标着待补。"]
    out.write_text("\n".join(txt) + "\n", encoding="utf-8")
    return out
