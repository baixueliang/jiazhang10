#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""preview_v2.py —— 按 2026-12-12 贴图新口径生成 deliver/preview.html。

与 make_preview.py 的差别：贴图不再逐页挂「标题+说明」，整段文案只从
slides/copy.md 取一段，压在图组下面（图归图、文案归文案）。

单文件内联 CSS；手机 390 / 桌面 760 双视图；每期只留一份 preview.html。
用法：python3 _hub/ops/preview_v2.py --id 2026-12-12-002 [...]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, ACCOUNTS, load, TOPICS, TOPIC_EXTRA
import push

CSS = """
:root{--paper:#FBF9F4;--ink:#22201B;--mut:#6D6A63;--accent:#8E3B2A;--hair:#E2DCCC;--panel:#FFFFFF;
      --font:-apple-system,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;}
*{box-sizing:border-box}
html,body{margin:0;min-height:100%;background:var(--paper);color:var(--ink);font-family:var(--font);-webkit-font-smoothing:antialiased}
.bar{position:sticky;top:0;z-index:9;display:flex;gap:10px;justify-content:center;align-items:center;padding:10px;background:var(--paper);border-bottom:1px solid var(--hair)}
.bar button{appearance:none;border:1px solid var(--hair);background:transparent;color:var(--mut);font:500 12px/1 var(--font);padding:8px 14px;border-radius:999px;cursor:pointer}
.bar button[aria-pressed="true"]{color:var(--ink);border-color:var(--accent)}
.stage{display:flex;justify-content:center;padding:0 12px 60px}
.paper{width:390px;max-width:100%;background:transparent;transition:width .22s ease}
body.wide .paper{width:760px}
.mast{padding:22px 22px 14px;border-bottom:1px solid var(--hair)}
.mast .row{display:flex;justify-content:space-between;gap:10px;font:500 11px/1.4 ui-monospace,Menlo,monospace;color:var(--mut);letter-spacing:.06em}
.mast .acc{color:var(--accent)}
h1{font-size:24px;line-height:1.4;margin:14px 0 8px;letter-spacing:-.3px}
.sum{margin:0;color:var(--mut);font-size:13.5px;line-height:1.7}
.cover{margin:16px 0 0}
.cover img{width:100%;display:block}
.body{padding:20px 22px 8px;font-size:15.5px;line-height:1.95}
.body h2{font-size:17px;margin:28px 0 10px;padding-left:10px;border-left:3px solid var(--accent)}
.body h3{font-size:15.5px;margin:20px 0 8px}
.body p{margin:0 0 14px;text-align:justify}
.body p.lead{font-size:16px}
.body ul,.body ol{margin:0 0 14px;padding-left:20px}
.body blockquote{margin:18px 0;padding:10px 14px;background:var(--panel);border-left:3px solid var(--hair);color:var(--mut)}
.body figure{margin:24px 0}
.body figure img{width:100%;display:block}
.body figcaption{margin:8px 0 0;font-size:12px;color:var(--mut)}
.body .tb{overflow-x:auto}
.body table{width:100%;border-collapse:collapse;font-size:14px}
.body th,.body td{border-bottom:1px solid var(--hair);padding:8px 6px;text-align:left}
.slides{padding:8px 22px 22px}
.slides h2{font-size:13px;color:var(--mut);letter-spacing:.08em;margin:18px 0 12px;font-family:ui-monospace,Menlo,monospace}
.sgrid{display:grid;grid-template-columns:1fr;gap:18px}
body.wide .sgrid{grid-template-columns:1fr 1fr}
.slide img{width:100%;display:block}
.scopy{margin-top:18px;padding:18px 20px;background:var(--panel);border:1px solid var(--hair);border-radius:6px;font-size:14px;line-height:1.85}
.scopy b{display:block;font-size:12px;letter-spacing:.08em;color:var(--accent);margin-bottom:8px;font-family:ui-monospace,Menlo,monospace}
.check{padding:18px 22px 24px;border-top:1px solid var(--hair);font-family:ui-monospace,Menlo,monospace;font-size:11.5px;color:var(--mut)}
.check b{display:block;color:var(--accent);letter-spacing:.08em;margin-bottom:8px}
.check ul{margin:0;padding-left:16px}
@media (max-width:430px){.paper{width:100%}.stage{padding:0 0 50px}body.wide .paper{width:100%}}
"""


def build(issue_id):
    _, rows = load(TOPICS, TOPIC_EXTRA)
    row = next((r for r in rows if r["id"] == issue_id), None)
    if not row:
        raise SystemExit(f"总线上没有 {issue_id}")
    acc = row["account"]
    d = (ROOT / row["file_path"]).parent
    dv = d / "deliver"
    meta = json.loads((dv / "meta.json").read_text(encoding="utf-8"))
    body = (dv / "body.md").read_text(encoding="utf-8")

    figs = []
    for it in meta.get("images") or []:
        figs.append((Path(it["file"]).name, int(it.get("after_seg") or 0), push.clean(it.get("caption") or "")))
    body_html = push.md_blocks(body, figs)

    pngs = sorted((dv / "slides").glob("slide-*.png"))
    slides_html = "".join(f'<div class="slide"><img src="slides/{p.name}" alt="贴图 {i+1}" loading="lazy"></div>'
                          for i, p in enumerate(pngs))
    copy_p = dv / "slides" / "copy.md"
    copy_html = ""
    if pngs and copy_p.exists():
        copy_html = ('<div class="scopy"><b>贴图文案 · 整段</b>'
                     + push.esc(copy_p.read_text(encoding="utf-8").strip()).replace("\n", "<br>") + "</div>")

    cover = Path(meta.get("cover") or "").name if meta.get("cover") not in (None, "", "none", "none.txt") else ""
    cover_html = f'<div class="cover"><img src="{cover}" alt="封面"></div>' if cover and (dv / cover).exists() else ""

    sc = {}
    scp = dv / "selfcheck.json"
    if scp.exists():
        try:
            sc = json.loads(scp.read_text(encoding="utf-8"))
        except Exception:
            sc = {}
    items = "".join(f"<li>{push.esc(str(c.get('name') or ''))} {'✓' if c.get('ok') else '✗'}</li>"
                    for c in (sc.get("checks") or []))
    score = sc.get("score")
    foot = f"<b>自检 11 项 · {'PASS' if sc.get('pass') else '未过'}{f' · {score} 分' if score else ''}</b><ul>{items}</ul>"

    slides_sec = ""
    if pngs:
        slides_sec = (f'<section class="slides"><h2>贴图 · {len(pngs)} 张</h2>'
                      f'<div class="sgrid">{slides_html}</div>{copy_html}</section>')

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{push.esc(ACCOUNTS[acc]['cn'])} · {issue_id} · 预览稿</title>
<style>{push.THEMES.get(acc, '')}
{CSS}</style>
</head>
<body>
<div class="bar">
  <button id="btn-phone" aria-pressed="true" type="button">手机 390</button>
  <button id="btn-wide" aria-pressed="false" type="button">桌面 760</button>
</div>
<div class="stage">
  <div class="paper">
    <header class="mast">
      <div class="row"><span class="acc">{push.esc(ACCOUNTS[acc]['cn'])}</span><span>{row['id'][:10]} · {issue_id.split('-')[-1]} 期</span></div>
      <h1>{push.esc(meta.get('title') or '')}</h1>
      <p class="sum">{push.esc(meta.get('summary') or '')}</p>
      {cover_html}
    </header>
    <section class="body">
      {body_html}
    </section>
    {slides_sec}
    <footer class="check">
      {foot}
    </footer>
  </div>
</div>
<script>
(function(){{
  var b=document.body,p=document.getElementById('btn-phone'),w=document.getElementById('btn-wide');
  function set(wide){{b.classList.toggle('wide',wide);p.setAttribute('aria-pressed',String(!wide));w.setAttribute('aria-pressed',String(wide));}}
  p.addEventListener('click',function(){{set(false);}});
  w.addEventListener('click',function(){{set(true);}});
  set(location.hash==='#wide'||window.innerWidth>1000);
}})();
</script>
</body>
</html>
"""
    out = dv / "preview.html"
    out.write_text(html, encoding="utf-8")
    print(f"写 {out.relative_to(ROOT)}（{len(html)//1000}KB / 贴图 {len(pngs)} / 配图 {len(figs)}）")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True, nargs="+")
    a = ap.parse_args()
    for i in a.id:
        build(i)
