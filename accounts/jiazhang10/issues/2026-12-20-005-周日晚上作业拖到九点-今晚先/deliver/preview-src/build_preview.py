# -*- coding: utf-8 -*-
"""生成 preview-src/preview.html（相对路径）与 deliver/preview.html（图片 base64 内联）。"""
import json, re, base64, io, pathlib, html
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent          # deliver/preview-src
DELIVER = HERE.parent                                    # deliver
meta = json.loads((DELIVER/'meta.json').read_text(encoding='utf-8'))
cards = json.loads((DELIVER/'slides/cards.json').read_text(encoding='utf-8'))
body = (DELIVER/'body.md').read_text(encoding='utf-8').strip()
title = meta['title']; summary = meta['summary']; tags = meta['tags']
han = lambda s: len(re.findall(r'[\u4e00-\u9fff]', s))
nwords = han(body)

def esc(s): return html.escape(s, quote=False)

elems = "".join(
  f'<div class="el"><div class="eh"><span class="mono">{esc(e["id"])}</span><span class="nm">{esc(e["name"])}</span>'
  f'<span class="mono wh">{esc(pathlib.Path(e["img"]).name)}</span></div><div class="es">{esc(e["shape"])}</div></div>'
  for e in meta['new_elements'])

marks = {m['img']: m for m in meta['new_element_marks']}
figs = []
for i, c in enumerate(cards['cards'], 1):
    fn = f'slides/slide-0{i}.png'
    m = marks.get(fn)
    nw = '<span class="nw">新增</span>' if c.get('is_new') else ''
    mk = ''
    if m:
        r = m['rect']
        mk = (f'<div class="mk" style="left:{r["x"]}%;top:{r["y"]}%;width:{r["w"]}%;height:{r["h"]}%">'
              f'<span class="tg">{esc(m["name"])}</span></div>')
    figs.append(f'<figure class="card"><figcaption class="hd"><span class="no">{i:02d}</span>'
                f'<span class="fn">{esc(c["element"])}</span>{nw}</figcaption>'
                f'<div class="shot"><img src="../{fn}" alt="">{mk}</div></figure>')
figs = "".join(figs)

paras = "".join(f'<p>{esc(p)}</p>' for p in body.split('\n') if p.strip())
taghtml = "".join(f'<span class="tag">{esc(t)}</span>' for t in tags)

tpl = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>家长十分钟 005 · {esc(title)}</title>
<style>*{{box-sizing:border-box;margin:0;padding:0}}
:root{{--paper:#FFFDF8;--ink:#2F4A3A;--line:#E3DDCD;--muted:#6B7A60;--gold:#D9A13B;--red:#E02B2B}}
html{{-webkit-text-size-adjust:100%}}
body{{background:var(--paper);background-image:radial-gradient(#E3DDCD 1.1px,transparent 1.1px);background-size:24px 24px;color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;line-height:1.7;padding:0 0 64px}}
.wrap{{max-width:390px;margin:0 auto;padding:0 12px}}
.top{{position:sticky;top:0;z-index:9;background:rgba(255,253,248,.94);border-bottom:2px solid var(--ink)}}
.top .in{{max-width:390px;margin:0 auto;padding:9px 12px;display:flex;align-items:baseline;gap:8px}}
.top .t1{{font-size:13px;font-weight:700;letter-spacing:.02em}}
.top .t2{{font-size:11px;color:var(--muted);margin-left:auto}}
.hero{{padding:22px 0 6px}}
.kicker{{display:inline-block;font-size:10.5px;letter-spacing:.16em;color:#fff;background:var(--ink);padding:2px 7px}}
h1{{font-size:26px;line-height:1.32;letter-spacing:.01em;margin:10px 0 10px;font-weight:800}}
.sub{{font-size:12.5px;color:var(--muted);line-height:1.75}}
.stats{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:16px 0 4px}}
.stat{{border:2px solid var(--ink);background:#fff;padding:8px 9px}}
.stat b{{display:block;font-size:17px;line-height:1.2}}
.stat span{{display:block;font-size:10.5px;color:var(--muted)}}
h2{{font-size:13px;letter-spacing:.1em;margin:30px 0 12px;padding-bottom:6px;border-bottom:2px solid var(--ink)}}
h2 em{{font-style:normal;color:var(--gold)}}
.el{{padding:10px 11px;background:#fff;border:2px solid var(--ink)}}
.el+.el{{border-top:none}}
.eh{{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin-bottom:5px}}
.eh .nm{{font-size:13px;font-weight:700}}
.eh .wh{{margin-left:auto;font-size:10px}}
.es{{font-size:11.5px;line-height:1.62;color:#4A5A46}}
.mono{{font-family:ui-monospace,Menlo,monospace;font-size:10.5px;color:#8A6A2A;word-break:break-all}}
.card{{margin:0 0 16px;border:3px solid var(--ink);background:#fff;box-shadow:5px 6px 0 rgba(47,74,58,.13)}}
.hd{{display:flex;align-items:center;gap:7px;padding:6px 9px;border-bottom:2px solid var(--ink);font-size:11px;color:var(--muted)}}
.hd .no{{font-size:12px;font-weight:700;color:var(--ink)}}
.hd .fn{{font-family:ui-monospace,Menlo,monospace;font-size:10px;color:#8A6A2A}}
.hd .nw{{margin-left:auto;font-size:10px;color:#fff;background:var(--red);padding:1px 6px}}
.shot{{position:relative;line-height:0}}
.shot img{{width:100%;display:block}}
.mk{{position:absolute;border:2px solid var(--red)}}
.mk .tg{{position:absolute;left:100%;top:0;margin-left:3px;writing-mode:vertical-rl;letter-spacing:.1em;font-size:10.5px;color:#fff;background:var(--red);padding:5px 3px;line-height:1.35}}
.copy{{background:#fff;border:2px solid var(--ink);padding:16px 15px}}
.copy p{{font-size:15px;line-height:1.95;margin-bottom:15px}}
.copy p:last-child{{margin-bottom:0}}
.meta-box{{background:#fff;border:2px solid var(--ink);padding:13px 14px;font-size:13px;line-height:1.8}}
.meta-box+.meta-box{{margin-top:10px}}
.meta-box .lb{{display:block;font-size:10.5px;letter-spacing:.12em;color:var(--muted);margin-bottom:4px}}
.meta-box .tag{{display:inline-block;font-size:12px;background:#F1EBDC;color:#6A5A32;padding:2px 7px;margin:3px 5px 0 0;border-radius:2px}}
.foot{{margin-top:26px;padding-top:12px;border-top:2px solid var(--ink);font-size:11px;color:var(--muted);line-height:1.9}}
@media(min-width:760px){{.wrap,.top .in{{max-width:760px}}h1{{font-size:32px}}.copy p{{font-size:16px}}}}</style>
</head>
<body>
<div class="top"><div class="in"><span class="t1">家长十分钟 · 第 005 期</span><span class="t2">2026-12-20 发</span></div></div>
<div class="wrap">
  <div class="hero">
    <span class="kicker">今晚那件事</span>
    <h1>{esc(title)}</h1>
    <p class="sub">别喊他写一小时，先把闹钟拨到 15 分钟：周日晚八点，卷子还空着大半——清桌面只留这一科作业和一支笔，闹钟拨到 15 分钟放他抬头看得见的地方，这 15 分钟不开口，铃响就停歇 5 分钟。</p>
    <div class="stats">
      <div class="stat"><b>7</b><span>张贴图</span></div>
      <div class="stat"><b>{nwords}</b><span>正文字数</span></div>
      <div class="stat"><b>2</b><span>新排版结构</span></div>
    </div>
  </div>

  <h2>本期新增的两个结构 <em>红框标出</em></h2>
  {elems}

  <h2>七张贴图</h2>
  {figs}

  <h2>正文 · {nwords} 字</h2>
  <div class="copy">{paras}</div>

  <h2>简介与标签</h2>
  <div class="meta-box"><span class="lb">简介</span>{esc(summary)}</div>
  <div class="meta-box"><span class="lb">标签</span>{taghtml}</div>

  <div class="foot">一句话：别喊他写一小时，先把闹钟拨到 15 分钟。<br>红框为本期新增排版元素（04 桌面只留两样、06 十五分钟块），框旁竖排标名；其余五张沿用本号在役结构（hero-img／dialog／steps／2cites／checklist）。<br>口径：中国教育报 2026-10-21 专家答问（答问人李海燕，北京教育科学研究院基础教育科学研究所副研究员）；扬州 2025-11-26《如何让孩子做时间的「小主人」》；金华 12 月 4 日期末安排（本期未进正文）。正文不写部门全称、不引文号。<br>【待核】「周日晚上八点」「从七点坐到现在」「橡皮被抠掉了一个角」「吼了三回」为叙述场景；两张实拍来源见 meta.sources。
</div>
</div>
</body>
</html>
'''
(HERE/'preview.html').write_text(tpl, encoding='utf-8')

# ---- 内联版：图片转 jpeg base64 ----
def b64(path):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    if w > 900:
        im = im.resize((900, int(h*900/w)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=82, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()

inline = tpl
for i in range(1, 8):
    rel = f'slides/slide-0{i}.png'
    inline = inline.replace(f'src="../{rel}"', f'src="{b64(DELIVER/rel)}"')
(DELIVER/'preview.html').write_text(inline, encoding='utf-8')
print('preview-src', len(tpl), 'inline', len(inline), 'words', nwords)
