#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""import_stats.py — 吃公众号后台导出的表，写进 bus/stats.csv。

为什么是"导出"而不是接口：微信数据统计接口只对认证号开放，未认证号返回 48001
（2026-12-15 在 adai 上实测）。导出是唯一稳定通路，所以这里做解析。

用法：
  python3 _hub/ops/import_stats.py ~/Downloads/内容分析.xls
  python3 _hub/ops/import_stats.py ~/Downloads/*.csv --to-metrics
  python3 _hub/ops/import_stats.py <文件> --dry      # 只打印，不落盘

认三种格式：csv（utf-8/gbk）、伪装成 .xls 的 HTML 表（后台导出的常见样子）、xlsx。
认不出的列会列出来，不瞎猜。
"""
import argparse
import csv
import difflib
import io
import pathlib
import re
import sys
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parents[2]
BUS = ROOT / "_hub/bus"

# 后台导出列名 → 我们的字段。左边是可能出现的写法，右边是我们统一的
ALIAS = {
    "标题": ["标题", "图文标题", "文章标题", "内容标题", "title"],
    "日期": ["日期", "统计日期", "数据日期", "时间", "发表时间", "ref_date", "date"],
    "阅读人数": ["阅读人数", "阅读用户数", "阅读人数（人）", "阅读人数(人)", "总阅读人数"],
    "阅读次数": ["阅读次数", "总阅读次数", "阅读量", "阅读次数（次）"],
    "分享人数": ["分享人数", "转发人数", "分享用户数"],
    "分享次数": ["分享次数", "转发次数", "分享转发次数", "分享次数（次）"],
    "收藏": ["收藏", "收藏人数", "收藏次数", "微信收藏"],
    "阅读后关注": ["阅读后关注", "阅读后关注人数", "阅读后新增关注", "新增关注人数"],
    "送达人数": ["送达人数", "送达用户数", "群发送达人数"],
    "会话": ["公众号会话", "会话", "会话阅读"],
    "朋友圈": ["朋友圈", "朋友圈阅读"],
    "看一看": ["看一看", "在看", "看一看阅读"],
    "搜一搜": ["搜一搜", "搜索", "搜一搜阅读"],
    "其他": ["其他", "其它", "其他来源"],
}
FIELDS = list(ALIAS)
# 落盘列的顺序：日期、账号、标题、期号在前，方便人看
OUT = ["日期", "账号", "标题", "issue_id", "阅读人数", "阅读次数", "分享人数", "分享次数",
       "收藏", "阅读后关注", "送达人数", "会话", "朋友圈", "看一看", "搜一搜", "其他"]


class TableParser(HTMLParser):
    """把 <table> 拆成 rows（后台导出的 .xls 其实是 HTML）。"""

    def __init__(self):
        super().__init__()
        self.rows, self._row, self._cell = [], None, None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._row.append("".join(self._cell).strip())
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if any(self._row):
                self.rows.append(self._row)
            self._row = None


def read_any(p: pathlib.Path):
    """返回 (rows, 说明)。rows 是 list[list[str]]。"""
    raw = p.read_bytes()
    if raw[:2] == b"PK":
        try:
            from openpyxl import load_workbook
        except ImportError:
            return [], "xlsx 需要 openpyxl：pip3 install openpyxl"
        wb = load_workbook(io.BytesIO(raw), data_only=True)
        rows = []
        for ws in wb.worksheets:
            for r in ws.iter_rows(values_only=True):
                cells = ["" if v is None else str(v).strip() for v in r]
                if any(cells):
                    rows.append(cells)
        return rows, f"xlsx（{len(wb.worksheets)} 个工作表）"
    text = None
    for enc in ("utf-8-sig", "utf-8", "gb18030", "utf-16"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        return [], "编码认不出（试过 utf-8/gbk/utf-16）"
    if "<table" in text.lower():
        pr = TableParser()
        pr.feed(text)
        return pr.rows, "html 表（.xls 常见形态）"
    rows = [r for r in csv.reader(io.StringIO(text)) if any(x.strip() for x in r)]
    return rows, "csv"


def pick_header(rows):
    """找表头行：第一个含有"标题"或"日期"且至少有 3 个非空格的行的位置。"""
    for i, r in enumerate(rows[:12]):
        cells = [c.strip() for c in r]
        if len([c for c in cells if c]) >= 3 and any("标题" in c or "日期" in c for c in cells):
            return i, cells
    return None, []


def map_columns(header):
    """列名 → 字段。先精确匹配别名，再退回包含关系。"""
    out, unknown = {}, []
    for idx, name in enumerate(header):
        n = re.sub(r"\s", "", str(name))
        if not n:
            continue
        hit = None
        for field, alias in ALIAS.items():
            if field in out:
                continue
            if n in [re.sub(r"\s", "", a) for a in alias]:
                hit = field
                break
        if hit is None:
            for field, alias in ALIAS.items():
                if field in out:
                    continue
                if any(re.sub(r"\s", "", a) in n for a in alias):
                    hit = field
                    break
        if hit:
            out[hit] = idx
        else:
            unknown.append(name)
    return out, unknown


def norm_title(t: str) -> str:
    return re.sub(r"[\s《》「」『』：:，,。.、；;！!？?…—\-－·\"'“”‘’()（）]", "", t or "")


def load_titles():
    """账号目录里所有期标题 → {归一标题: (账号, issue_id)}。"""
    idx = {}
    for p in (ROOT / "accounts").glob("*/issues/*/deliver/title.txt"):
        issue = p.parents[1].name
        acc = p.parents[3].name
        idx[norm_title(p.read_text(encoding="utf-8"))] = (acc, issue)
    return idx


def match(title, idx):
    n = norm_title(title)
    if not n:
        return None, 0.0
    if n in idx:
        return idx[n], 1.0
    best, score = None, 0.0
    for k, v in idx.items():
        s = difflib.SequenceMatcher(None, n, k).ratio()
        if s > score:
            best, score = v, s
    return (best if score >= 0.85 else None), round(score, 3)


def num(v):
    s = re.sub(r"[^\d.]", "", str(v or ""))
    try:
        return int(float(s)) if s else 0
    except ValueError:
        return 0


def norm_date(v):
    s = str(v or "").strip()
    m = re.search(r"(\d{4})[-/年.]?(\d{1,2})[-/月.]?(\d{1,2})", s)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--to-metrics", action="store_true", help="顺带回填 metrics.csv（按 issue_id）")
    ap.add_argument("--dry", action="store_true", help="只打印，不写文件")
    a = ap.parse_args()

    idx = load_titles()
    print(f"期号索引：{len(idx)} 条标题（来自 accounts/*/issues/*/deliver/title.txt）")

    out_rows, unmatched = [], []
    for f in a.files:
        p = pathlib.Path(f).expanduser()
        if not p.exists():
            print(f"[跳过] 文件不存在：{p}")
            continue
        rows, kind = read_any(p)
        if not rows:
            print(f"[跳过] {p.name}：{kind}")
            continue
        hpos, header = pick_header(rows)
        if hpos is None:
            print(f"[跳过] {p.name}：前 12 行里找不到表头（要有『标题』或『日期』）")
            continue
        colmap, unknown = map_columns(header)
        print(f"\n{p.name}｜{kind}｜表头在第 {hpos + 1} 行｜认出 {len(colmap)} 列")
        if unknown:
            print("  没认出的列（不参与入库）：", "、".join(unknown))
        if "标题" not in colmap:
            print("  [跳过] 这份里没有『标题』列，像是账号级汇总而不是逐篇")
            continue
        for r in rows[hpos + 1:]:
            def cell(k):
                i = colmap.get(k)
                return r[i].strip() if (i is not None and i < len(r)) else ""
            title = cell("标题")
            if not title or title in ("合计", "总计", "总数"):
                continue
            hit, score = match(title, idx)
            rec = {"日期": norm_date(cell("日期")),
                   "账号": hit[0] if hit else "",
                   "标题": title,
                   "issue_id": hit[1] if hit else "",
                   "阅读人数": num(cell("阅读人数")),
                   "阅读次数": num(cell("阅读次数")),
                   "分享次数": num(cell("分享次数")),
                   "收藏": num(cell("收藏")),
                   "阅读后关注": num(cell("阅读后关注")),
                   "送达人数": num(cell("送达人数")),
                   "会话": num(cell("会话")),
                   "朋友圈": num(cell("朋友圈")),
                   "看一看": num(cell("看一看")),
                   "搜一搜": num(cell("搜一搜")),
                   "来源文件": p.name}
            out_rows.append(rec)
            if not hit:
                unmatched.append((title, score))

    if not out_rows:
        print("\n没有任何数据行。检查：是不是导成了「账号汇总」而不是「单篇数据」？")
        return 1

    out_rows.sort(key=lambda r: (r["日期"], -r["阅读人数"]))
    print(f"\n共 {len(out_rows)} 行；匹配到期号 {sum(1 for r in out_rows if r['issue_id'])} 行，"
          f"未匹配 {len(unmatched)} 行")
    print(f"{'日期':12}{'阅读':>5}{'分享':>5}{'关注':>5}{'收藏':>5}  标题（账号）")
    for r in out_rows[:20]:
        acc = r["账号"] or "未匹配"
        print(f"{r['日期']:12}{r['阅读人数']:>5}{r['分享次数']:>5}{r['阅读后关注']:>5}"
              f"{r['收藏']:>5}  {r['标题'][:22]}（{acc}）")
    if len(out_rows) > 20:
        print(f"……另有 {len(out_rows) - 20} 行")

    # 按号汇总：只有三个数有用——阅读、分享、阅读后关注
    by = {}
    for r in out_rows:
        k = r["账号"] or "未匹配"
        d = by.setdefault(k, {"篇": 0, "阅": 0, "享": 0, "注": 0})
        d["篇"] += 1
        d["阅"] += r["阅读人数"]
        d["享"] += r["分享次数"]
        d["注"] += r["阅读后关注"]
    print(f"\n{'账号':10}{'篇':>3}{'阅读':>6}{'分享':>5}{'分享率':>7}{'新增关注':>8}")
    for k, d in sorted(by.items(), key=lambda x: -x[1]["阅"]):
        rate = f"{d['享'] / d['阅'] * 100:.2f}%" if d["阅"] else "—"
        print(f"{k:10}{d['篇']:>3}{d['阅']:>6}{d['享']:>5}{rate:>7}{d['注']:>8}")
    if unmatched:
        print("\n未匹配的标题（近一半像我们的稿，改标题库里的期名后再跑一次）：")
        for t, s in unmatched[:10]:
            print(f"  {s:>5}  {t[:40]}")

    if a.dry:
        print("\n--dry：没有落盘。")
        return 0

    BUS.mkdir(parents=True, exist_ok=True)
    dst = BUS / "stats.csv"
    old = []
    if dst.exists():
        old = list(csv.DictReader(dst.open(encoding="utf-8")))
    key = lambda r: (r.get("日期", ""), norm_title(r.get("标题", "")))  # noqa: E731
    merged = {key(r): r for r in old}
    for r in out_rows:
        merged[key(r)] = {k: str(v) for k, v in r.items()}
    with dst.open("w", encoding="utf-8", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=OUT + ["来源文件"])
        w.writeheader()
        for r in sorted(merged.values(), key=lambda x: (x.get("日期", ""), x.get("标题", ""))):
            w.writerow({k: r.get(k, "") for k in OUT + ["来源文件"]})
    print(f"\n写入 {dst.relative_to(ROOT)}（累计 {len(merged)} 行）")

    if a.to_metrics:
        mp = BUS / "metrics.csv"
        rows = list(csv.DictReader(mp.open(encoding="utf-8"))) if mp.exists() else []
        cols = ["issue_id", "unit_id", "platform", "views", "read_through",
                "saves", "followers", "d3", "d7", "note"]
        have = {r["issue_id"] for r in rows}
        added = 0
        for r in out_rows:
            if not r["issue_id"] or r["issue_id"] in have:
                continue
            rows.append({"issue_id": r["issue_id"], "unit_id": "", "platform": "wechat",
                         "views": str(r["阅读人数"]), "read_through": "",
                         "saves": str(r["收藏"]), "followers": str(r["阅读后关注"]),
                         "d3": "", "d7": "",
                         "note": f"{r['日期']}｜阅读次数 {r['阅读次数']}｜分享 {r['分享次数']}"})
            have.add(r["issue_id"])
            added += 1
        with mp.open("w", encoding="utf-8", newline="") as fp:
            w = csv.DictWriter(fp, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        print(f"metrics.csv 新增 {added} 行（已有期不覆盖）")
    return 0


if __name__ == "__main__":
    sys.exit(main())