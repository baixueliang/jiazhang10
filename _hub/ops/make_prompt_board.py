#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成《写稿流程/index.html》—— 离线单页，选账号自动拼提示词。

数据源：accounts/<id>/style/spec.json + common.FORMS，重跑即更新，不手抄参数。
用法：python3 _hub/ops/make_prompt_board.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ACCOUNTS, FORMS, ROOT

PLAT = {"wechat": "公众号", "toutiao": "今日头条", "xhs": "小红书"}
ORDER = ["jiazhang10", "adai", "zhouling", "chengzhengyu", "baixue", "zhangfang", "banshi"]

data = []
for acc in ORDER:
    s = json.loads((ROOT / "accounts" / acc / "style" / "spec.json").read_text(encoding="utf-8"))
    strip = s.get("strip") or {}
    lo, hi = strip.get("min"), strip.get("max")
    if not lo:
        lo, hi = (6, 8) if ("wechat-cards" in s.get("forms", []) or "xhs-cards" in s.get("forms", [])) else (0, 0)
    data.append({
        "id": acc,
        "cn": ACCOUNTS[acc]["cn"],
        "plat": PLAT.get(ACCOUNTS[acc].get("platform"), ""),
        "forms": s.get("forms", []),
        "formsCn": [FORMS[f]["cn"] for f in s.get("forms", [])],
        "needs": {f: FORMS[f]["need"] for f in s.get("forms", [])},
        "minWords": s.get("min_words") or 0,
        "stripLo": lo,
        "stripHi": hi,
        "canvas": s.get("canvas") or "",
        "palette": s.get("palette") or {},
        "minPhotos": s.get("min_photos") or 0,
        "video": s.get("video") or None,
    })

# 总线快照：让页面能自动带出最近一期（离线页面读不到 CSV）
import csv
BUS = []
tp = ROOT / "_hub" / "bus" / "topics.csv"
if tp.exists():
    for r in csv.DictReader(tp.read_text(encoding="utf-8").splitlines()):
        if r.get("status") in ("已派发", "写作中", "待审", "已审", "待发布", "发布异常", "已发布"):
            BUS.append({
                "acc": r["account"], "id": r["id"], "status": r["status"],
                "topic": r.get("topic", ""),
                "dir": r["file_path"].rsplit("/", 1)[0] if r.get("file_path") else "",
                "at": r.get("updated_at", ""),
            })

OUT = ROOT / "写稿流程"
OUT.mkdir(exist_ok=True)

TPL_PATH = Path(__file__).resolve().parent / "tpl" / "prompt_board.html"
html = TPL_PATH.read_text(encoding="utf-8").replace("__DATA__", json.dumps(data, ensure_ascii=False, indent=1)) \
    .replace("__BUS__", json.dumps(BUS, ensure_ascii=False, indent=1))
(OUT / "index.html").write_text(html, encoding="utf-8")
print(f"已写 写稿流程/index.html（{len(html.splitlines())} 行，{OUT.joinpath('index.html').stat().st_size // 1024} KB）")
