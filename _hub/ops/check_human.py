#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_human.py — 人话检测（读者体检）：口径 21 的实测数字。

用法：
  python3 _hub/ops/check_human.py --dir accounts/chengzhengyu/issues/2026-12-21-003-xxx
  python3 _hub/ops/check_human.py path/to/body.md

只读，不改文件。输出七项实测数字：术语、数字、长句、破折号、第一人称空档、
空话腔、前 200 字。划走点 / 一句话复述 / 改写由人补。
"""
import pathlib
import re
import sys

STD_RE = re.compile(r"(?:GB|QB|WS|YY|DB|NY|HG|SN|JJF|ISO|IEC|JGJ)[/A-Za-z]*\s*\d+(?:\.\d+)?")
ENG_RE = re.compile(r"[A-Za-z]{2,}")
UNIT_RE = re.compile(r"\d+\s*(?:℃|mg/kg|mg|kg|g|ml|L|%|FP|cm|mm|km|kPa|MPa)")
EMPTY_WORDS = ["其实", "真正", "核心", "关键", "值得注意", "意味着",
               "不难发现", "换句话说", "总的来说"]
TERM_CAND = ["监护仪", "医保卡", "身份证", "押金条", "陪护床", "挂号", "押金", "结账", "检查单", "出院小结"]
SEC_RE = re.compile(r"^0\d\s+\S")


def load_paras(path: pathlib.Path):
    if path.is_dir():
        path = path / "deliver" / "body.md"
    body = path.read_text(encoding="utf-8").strip()
    return [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]


def main():
    p = pathlib.Path(sys.argv[-1])
    ps = load_paras(p)
    body = "\n\n".join(ps)
    headers = [i for i, x in enumerate(ps, 1) if SEC_RE.match(x)]

    print(f"段数 {len(ps)}  节标题段 {headers}")

    # 1 术语墙
    std = STD_RE.findall(body)
    eng = ENG_RE.findall(body)
    unit = UNIT_RE.findall(body)
    terms = {t: body.count(t) for t in TERM_CAND if t in body}
    print(f"\n[1 术语] 标准号 {len(std)} {std}；英文缩写 {len(eng)} {eng}；单位 {len(unit)}；生活词/候选 {terms}")

    # 2 数字口（阿拉伯数字，去节标题里的 01–05）
    nums = []
    for i, x in enumerate(ps, 1):
        if i in headers:
            continue
        for m in re.finditer(r"\d+(?:\.\d+)?", x):
            nums.append((i, m.group()))
    print(f"\n[2 数字] 阿拉伯数字 {len(nums)} 处（不含节号）: {nums}")
    for pat in ["12 月 16 日", "12 月 19 日", "19 天", "180", "几十万"]:
        hit = [i for i, x in enumerate(ps, 1) if pat in x]
        print(f"   「{pat}」×{body.count(pat)} 段{hit}")

    # 3 长句 ≥40（按 。！？ 切；不计标点、空白）
    print("\n[3 长句 ≥40 字]")
    n = 0
    for i, x in enumerate(ps, 1):
        if i in headers:
            continue
        for s in re.split(r"(?<=[。！？」])", x):
            core = re.sub(r"[，。！？、；：\"'「」『』—\s]", "", s)
            if len(core) >= 40:
                n += 1
                print(f"   第{i}段 {len(core)}字: {s.strip()}")
    print(f"   合计 {n} 句")

    # 4 破折号
    dash = [(i, x.count("——")) for i, x in enumerate(ps, 1) if "——" in x]
    print(f"\n[4 破折号] 共 {sum(c for _, c in dash)} 处，段 {[i for i, _ in dash]}")

    # 5 第一人称空档（引号里的「我们家」不算）
    def mine(x):
        if SEC_RE.match(x):
            return False
        t = re.sub(r"「[^」]*」", "", x)
        t = re.sub(r"『[^』]*』", "", t)
        return "我" in t

    mine_ps = [i for i, x in enumerate(ps, 1) if mine(x)]
    gaps, start = [], None
    for i in range(1, len(ps) + 1):
        if i in mine_ps:
            if start is not None:
                gaps.append((start, i - 1, i - start))
                start = None
        elif start is None:
            start = i
    if start is not None:
        gaps.append((start, len(ps), len(ps) - start + 1))
    big = [g for g in gaps if g[2] > 3]
    print(f"\n[5 中段没人] 有「我」的段 {len(mine_ps)} 个；空档>3段的 {big}；最长 {max(gaps, key=lambda x: x[2])}")

    # 6 空话腔 + 重复判语
    print("\n[6 空话腔] " + "；".join(f"{w}×{body.count(w)}" for w in EMPTY_WORDS if body.count(w)))
    if not any(body.count(w) for w in EMPTY_WORDS):
        print("   八个词全为 0")
    for pat in ["12 月 16 日那一版", "那一版", "稿子里", "暖新社", "自己算"]:
        hit = [i for i, x in enumerate(ps, 1) if pat in x]
        if body.count(pat) >= 3:
            print(f"   重复  「{pat}」×{body.count(pat)} 段{hit}")

    # 7 前 200 字
    head = body[:200]
    hsec = len(STD_RE.findall(head))
    hdig = re.findall(r"\d+", head)
    print(f"\n[7 前200字] 标准号 {hsec}（>0 标红）；数字 {len(hdig)} {hdig}；" +
          f"节号 {[x for x in hdig if x in ('01', '02', '03', '04', '05')]}")
    print("\n[9 一句话复述] 需人写（≤25 字，不含术语）")


if __name__ == "__main__":
    main()