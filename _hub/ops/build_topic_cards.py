#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 _hub/选题池/<day>.cards.json 出成线上选题页读的三件：html / candidates / topic-cards。

用法：python3 _hub/ops/build_topic_cards.py --day 2026-12-13
三件都落到 平台/reports/，再用
  rsync -az 平台/reports/<day>.{html,candidates.json,topic-cards.json} adai-server:/var/www/reports/
"""
import argparse, json, html
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT

NAMES = {"adai": "阿呆有办法", "zhouling": "省事君", "chengzhengyu": "山海永相逢",
         "baixue": "本草有出处", "zhangfang": "人情账房", "banshi": "生活办事指南",
         "jiazhang10": "家长十分钟"}
MUTED = {"banshi"}  # 2026-12-17 起：生活办事指南从平台剔除，不再上选题页
SUB = "今天写、明天发 · 每号 3 条，等拍板 · 加工后的卡在「选题」页点开就看得到"
CSS = """body{font:15px/1.8 -apple-system,"PingFang SC",sans-serif;max-width:760px;margin:40px auto;padding:0 20px;color:#222}
h1{font-size:24px;margin:0 0 6px}.sub{color:#777;font-size:13px;margin-bottom:28px}
h2{font-size:16px;margin:26px 0 6px}h2 small{color:#999;font-weight:400;font-size:12px;margin-left:6px}
ol{padding-left:20px;margin:0}li{margin:10px 0}li span{color:#666;font-size:13px}
.vid{margin-top:10px;padding:10px 12px;border:1px solid #dfe8f3;background:#f6f9fd;border-radius:8px;font-size:13px;line-height:1.7;color:#33506d}
.vid b{display:inline-block;font-size:11px;color:#fff;background:#26619c;border-radius:4px;padding:1px 6px;margin-right:8px;vertical-align:1px}
.vid p{margin:4px 0}.vid i{font-style:normal;color:#7c8fa4}
@media (max-width:520px){body{margin:20px auto;padding:0 16px}li{margin:12px 0}}"""


def build(day, sheets):
    cards, cand = {}, {}
    html_parts = []
    for acc, pack in sheets["accounts"].items():
        if acc in MUTED:
            continue
        cs = pack.get("cards", [])
        got = []
        for i, c in enumerate(cs, 1):
            c2 = dict(c)
            c2["id"] = f"{acc}-{day[5:7]}{day[8:10]}-{i}"
            # 平台写作流只认 source_url；老卡若只有 source_urls，取第一条兜底
            if not c2.get("source_url"):
                urls = c2.get("source_urls") or []
                if urls:
                    c2["source_url"] = urls[0]
            got.append(c2)
        cards[acc] = {"generated_at": sheets.get("generated_at", ""), "by": sheets.get("by", "主Agent 补题"), "cards": got}
        cand[acc] = [{"title": c["titles"]["suspend"], "text": c.get("angle", "")[:120], "tier": c.get("grade", "B")} for c in got]

        def li(c):
            v = ""
            if c.get("video_title"):
                tags = " ".join(c.get("video_tags", []))
                v = (f"<br><span>视频号：{html.escape(c['video_title'])}｜{html.escape(tags)}"
                     f"｜{html.escape(c.get('video_summary', ''))}</span>")
            return f"<li><b>{html.escape(c['titles']['suspend'])}</b><br><span>{html.escape(c.get('angle', ''))}</span>{v}</li>"
        items = "".join(li(c) for c in got)
        vid = None
        vid_html = ""
        if vid:
            tags = " ".join(vid.get("video_tags", []))
            vid_html = (f'<div class="vid"><b>视频号</b><p>{html.escape(vid.get("video_title", ""))}</p>'
                        f'<p>{html.escape(vid.get("video_summary", ""))}</p>'
                        f'<p><i>{html.escape(tags)}</i></p>'
                        f'<p><i>{html.escape(vid.get("video_outline", ""))}</i></p></div>')
        html_parts.append(f'<section class="rsec"><h2>{NAMES.get(acc, acc)} <small>{acc}</small></h2>'
                          f'<ol>{items}</ol>{vid_html}</section>')

    doc = (f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">\n'
           f'<meta name="viewport" content="width=device-width,initial-scale=1">\n'
           f'<title>{day} 选题池（补题）</title>\n<style>{CSS}</style></head><body>\n'
           f'<h1>{day} 选题池</h1>\n<div class="sub">{html.escape(SUB)}</div>\n'
           + "\n".join(html_parts) + "\n</body></html>\n")

    out = ROOT / "平台" / "reports"
    (out / f"{day}.html").write_text(doc, encoding="utf-8")
    (out / f"{day}.topic-cards.json").write_text(json.dumps(
        {"day": day, "note": sheets.get("note", ""), "accounts": cards}, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / f"{day}.candidates.json").write_text(json.dumps(
        {"day": day, "accounts": cand, "dropped": [], "missing": []}, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len(v["cards"]) for v in cards.values())
    print(f"{day}：{len(cards)} 个号 / {n} 张卡 → 平台/reports/{day}.html .candidates.json .topic-cards.json")
    print(f"传线上：rsync -az --no-owner --no-group 平台/reports/{day}.{{html,candidates.json,topic-cards.json}} adai-server:/var/www/reports/")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", required=True)
    a = ap.parse_args()
    src = ROOT / "_hub" / "选题池" / f"{a.day}.cards.json"
    build(a.day, json.loads(src.read_text(encoding="utf-8")))
