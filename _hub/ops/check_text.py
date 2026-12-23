#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_text.py — 文本体检：口径 17/18/19 的五个数，一个标题一个结构编号。

用法：
  python3 _hub/ops/check_text.py 2026-12-16-001 [...]
  python3 _hub/ops/check_text.py --dir accounts/adai/issues/2026-12-16-001-xxx

只读，不改任何文件。退出码永远是 0——这是诊断表，不是闸门：
五个数看完，人决定改不改。闸门还是 check_deliver.py。
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
TITLE_LIM = {"adai": 24, "banshi": 30, "jiazhang10": 20}
TITLE_LIM_DEFAULT = 32
NAME_BAN = ["你妈", "我妈", "你爸", "我爸", "你奶奶", "你爷爷", "你公公", "你婆婆"]
WEAK = ["我没查清", "没查出", "我搞错", "我算错", "我没试", "我不知道", "问了两处",
        "没法确认", "说不准", "没敢写死"]
GOLD_SEC = re.compile(r"不是|而是|才是|越.*越")


def hanzi(s):
    return len(re.findall(r"[\u4e00-\u9fa5]", s or ""))


def stats(d: pathlib.Path):
    dv = d / "deliver"
    title = (dv / "title.txt").read_text(encoding="utf-8").strip() if (dv / "title.txt").exists() else ""
    body = (dv / "body.md").read_text(encoding="utf-8") if (dv / "body.md").exists() else ""
    plain = re.sub(r"^#+ .*$", "", body, flags=re.M)
    paras = [re.sub(r"\s", "", x) for x in plain.split("\n") if x.strip()]
    secs = re.findall(r"^##\s+(.*)$", body, flags=re.M)
    short = [p for p in paras if hanzi(p) < 20]
    neg = len(re.findall(r"不是[^。！？]{0,20}[，。；]?\s*[^。！？]{0,8}是", plain))
    table = len(re.findall(r"^\|.*\|$", body, flags=re.M))
    # 正文里的"表"：md 表格行 / html table
    has_table = table >= 3 or "<table" in body.lower()
    weak_at = 0
    for i, p in enumerate(paras, 1):
        if any(w in p for w in WEAK):
            weak_at = i
            break
    hook = ""
    sc = dv / "selfcheck.json"
    if sc.exists():
        try:
            data = json.loads(sc.read_text(encoding="utf-8"))
            for it in data.get("checks") or []:
                if str(it.get("name", "")).strip() == "hook":
                    hook = str(it.get("evidence") or "")
        except Exception:
            pass
    shape = re.search(r"\bT([1-9])\b", hook)
    return dict(title=title, body=body, plain=plain, paras=paras, secs=secs,
                short=len(short), neg=neg, table=table, has_table=has_table,
                weak_at=weak_at, hook=hook, shape=("T" + shape.group(1)) if shape else "")


def account_of(d: pathlib.Path):
    parts = d.resolve().parts
    if "issues" in parts:
        i = parts.index("issues")
        if i >= 1:
            return parts[i - 1]
    return ""


def report(path: pathlib.Path, label=""):
    if not (path / "deliver").is_dir():
        print(f"\n=== {label or path.name} ===\n   - 没有 deliver 目录，路径可能不对：{path}")
        return False
    s = stats(path)
    acc = account_of(path)
    lim = TITLE_LIM.get(acc, TITLE_LIM_DEFAULT)
    n_title = len(re.sub(r"\s", "", s["title"]))
    print(f"\n=== {label or path.name}  [{acc}] ===")
    print(f"标题（{n_title}/{lim} 字）：{s['title'] or '（空）'}")
    bad = []
    if n_title > lim:
        bad.append(f"标题超 {lim} 字")
    hit = [w for w in NAME_BAN if w in s["title"]]
    if hit:
        bad.append(f"标题含亲属称谓：{'、'.join(hit)}")
    if not s["shape"]:
        bad.append("selfcheck.hook 没写结构编号（T1–T6）")
    print(f"结构编号：{s['shape'] or '未写（口径 19 要求 hook 证据写「T3｜兑现于第 2 段」）'}")

    # 口径 17 的三件套
    print(f"表：{'有' if s['has_table'] else '没有'}（正文表格行 {s['table']}）")
    if not s["has_table"]:
        bad.append("正文没有一张表（口径 17 三件套之一）")

    # 口径 18 的五个数
    print(f"一句段 {s['short']} 个（要 ≥3）｜「不是…是…」{s['neg']} 处（要 ≤2）"
          f"｜小节 {len(s['secs'])} 个（要 ≤5）｜示弱句在第 {s['weak_at'] or '—'} 段")
    if s["short"] < 3:
        bad.append(f"一句段只有 {s['short']} 个，要 ≥3")
    if s["neg"] > 2:
        bad.append(f"「不是…是…」{s['neg']} 处，要 ≤2")
    if len(s["secs"]) > 5:
        bad.append(f"小节 {len(s['secs'])} 个，要 ≤5")
    if s["secs"]:
        gold = [t for t in s["secs"] if GOLD_SEC.search(t) or hanzi(t) > 14]
        if gold:
            bad.append(f"疑似金句小标题：{gold[:2]}")
    if not s["weak_at"]:
        bad.append("全篇没有示弱句（承认不知道/搞错的那一句）")

    for b in bad:
        print("   -", b)
    print(f"   结论：{'五个数都过' if not bad else f'{len(bad)} 项待改'}")
    return not bad


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    ok = fail = 0
    if args[0] == "--dir":
        for a in args[1:]:
            p = pathlib.Path(a)
            if not p.is_absolute():
                p = ROOT / a
            if report(p):
                ok += 1
            else:
                fail += 1
        print(f"\n{ok} 过 / {fail} 待改（诊断表，不拦推审）")
        return
    rows = {}
    bus = ROOT / "_hub/bus/topics.csv"
    if bus.exists():
        import csv
        for r in csv.DictReader(bus.open(encoding="utf-8")):
            rows[r["id"]] = r
    for i in args:
        r = rows.get(i)
        if not r:
            print(f"[跳过] {i} 不在总线")
            continue
        d = (ROOT / r["file_path"]).parent
        if report(d, i):
            ok += 1
        else:
            fail += 1
    print(f"\n{ok} 过 / {fail} 待改（诊断表，不拦推审）")


if __name__ == "__main__":
    main()