#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把某天已经定好的选题，汇总成雷达选题页要读的 topic-cards.json。

用法：python3 _hub/ops/make_topic_cards.py --day 2026-12-10
读 accounts/<号>/issues/<day>-*/选题卡.md，每期出一张 A 卡；
输出 平台/reports/<day>.topic-cards.json，再用 scp 传到线上 /var/www/reports/。
"""
import argparse, json, re
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT

ap = argparse.ArgumentParser()
ap.add_argument("--day", required=True)
a = ap.parse_args()
cards = {}
for acc_dir in sorted((ROOT / "accounts").iterdir()):
    iss = [d for d in (acc_dir / "issues").glob(f"{a.day}-*") if d.is_dir()] if acc_dir.is_dir() else []
    if not iss:
        continue
    out = []
    for i, d in enumerate(sorted(iss), 1):
        txt = (d / "选题卡.md").read_text(encoding="utf-8")
        def g(k):
            m = re.search(rf"- {k}：(.+)", txt)
            return m.group(1).strip() if m else ""
        out.append({"id": f"{acc_dir.name}-{a.day[5:7]}{a.day[8:10]}-{i}", "grade": "A",
                    "source": f"大总管加工 · {g('原文链接') or '无链接'}", "angle": g("角度"), "url": g("原文链接"),
                    "emotion": "强实用", "why_now": "人工加工，原文与拆解已落盘",
                    "titles": {"suspend": g("题目"), "contrast": "—", "pain": "—"},
                    "hook": "", "risk": "数字与政策以 素材/原文.md 为准，查不到标待核"})
    cards[acc_dir.name] = {"cards": out, "generated_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"), "by": "大总管"}
data = {"day": a.day, "note": f"{a.day} 大总管加工：每号 1 条已定选题，原文与拆解在各自期目录 素材/",
        "accounts": cards}
out = ROOT / "平台" / "reports" / f"{a.day}.topic-cards.json"
out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"写 {out.relative_to(ROOT)}：{sum(len(v['cards']) for v in cards.values())} 张卡 / {len(cards)} 个号")
print(f"传线上：scp {out} adai-server:/var/www/reports/")
