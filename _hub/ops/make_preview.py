#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 _shared/templates/preview.html 生成每期的 deliver/preview.html。

只做排版，不改内容：标题/摘要/正文/配图顺序/贴图文案都从 deliver/ 里取。
用法：python3 _hub/ops/make_preview.py --id 2026-12-10-008
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, ACCOUNTS, load, TOPICS, TOPIC_EXTRA
import push

TPL = ROOT / "_shared" / "templates" / "preview.html"

# 每号主题（改模板里的 6 个变量，其余不动）
THEMES = {
    "zhouling": ("#0B0E12", "#12161C", "#E6F4F1", "#7FA6A0", "#35E0C8", "#FF3D7F"),
    "adai": ("#FFFDF7", "#FFFFFF", "#22201B", "#7A7468", "#F4A93B", "#E4572E"),
    "baixue": ("#F7F1E3", "#FFFDF6", "#2E2A22", "#8A7F6A", "#6F7F4E", "#A6462F"),
    "zhangfang": ("#FBF6F0", "#FFFFFF", "#2B2420", "#8B7C6F", "#B4552F", "#7A2E2E"),
    "chengzhengyu": ("#F7F5F1", "#FFFFFF", "#2A2A2E", "#7C7A76", "#5A6B7B", "#8A5A44"),
    "banshi": ("#F6F8FA", "#FFFFFF", "#1F2428", "#6C777F", "#2F6DB3", "#C4552B"),
    "jiazhang10": ("#FFF9F2", "#FFFFFF", "#2C2622", "#8A7A6C", "#F08A3C", "#3E7C6A"),
}


def theme_vars(acc: str) -> str:
    c = THEMES.get(acc)
    if not c:
        return ""
    return (":root{--bg:%s;--panel:%s;--ink:%s;--mut:%s;--accent:%s;--hot:%s}" % c)


def build(issue_id: str) -> Path:
    _, rows = load(TOPICS, TOPIC_EXTRA)
    row = next(r for r in rows if r["id"] == issue_id)
    d = (ROOT / row["file_path"]).parent
    dv = d / "deliver"
    meta = json.loads((dv / "meta.json").read_text(encoding="utf-8"))
    body = (dv / "body.md").read_text(encoding="utf-8")
    acc = row["account"]

    figs = []
    for it in meta.get("images") or []:
        f = Path(it["file"]).name
        figs.append((f, int(it.get("after_seg") or 0), push.clean(it.get("caption") or "")))
    body_html = push.md_blocks(body, figs)

    slides = []
    for i, it in enumerate(meta.get("slides") or [], 1):
        f = Path(it["file"]).name
        t = push.clean(it.get("title") or "")
        x = push.clean(it.get("text") or "")
        slides.append(
            f'<div class="slide"><img src="{f}" alt="{push.esc(t)}" loading="lazy">'
            f'<div class="cap"><b>{push.esc(t)}</b><p>{push.esc(x)}</p></div></div>')

    try:
        sc = json.loads((dv / "selfcheck.json").read_text(encoding="utf-8"))
        checks = sc.get("checks") or []
        rows = "".join(
            f"<li>{push.esc(str(c.get('name') or ''))} {'✓' if c.get('ok') else '✗'}</li>" for c in checks)
    except Exception:                                   # noqa: BLE001
        rows = "<li>自检缺</li>"

    html = TPL.read_text(encoding="utf-8")
    cover = Path(meta.get("cover") or "cover.png").name
    if not (dv / cover).exists():
        cover = ""
    repl = {
        "{{ACCOUNT}}": ACCOUNTS[acc]["cn"],
        "{{ISSUE}}": f"{row['id'].split('-')[-1]} 期",
        "{{DATE}}": row["id"][:10],
        "{{TITLE}}": push.esc(meta.get("title") or ""),
        "{{SUMMARY}}": push.esc(meta.get("summary") or ""),
        "{{COVER}}": cover,
        "{{BODY_HTML}}": body_html,
        "{{STICKERS}}": "".join(slides) or '<div class="slide"><div class="cap"><b>本期无贴图</b></div></div>',
        "{{SELFCHECK}}": rows,
        "</style>": theme_vars(acc) + "\n</style>",
    }
    for k, v in repl.items():
        html = html.replace(k, v)
    out = dv / "preview.html"
    out.write_text(html, encoding="utf-8")
    print(f"写 {out.relative_to(ROOT)}（{len(html)//1000}KB / 贴图 {len(slides)} / 配图 {len(figs)}）")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    a = ap.parse_args()
    build(a.id)
