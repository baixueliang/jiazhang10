# -*- coding: utf-8 -*-
"""生成 preview-src/preview.html（相对路径）与 deliver/preview.html（图片 base64 内联）。"""
import json, re, base64, io, pathlib, html
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent          # deliver/preview-src
DELIVER = HERE.parent                                    # deliver
meta = json.loads((DELIVER/'meta.json').read_text(encoding='utf-8'))
cards = json.loads((DELIVER/'slides/cards.json').read_text(encoding='utf-8'))
body = (DELIVER/'body.md').read_text(encoding='utf-8').strip()
copytext = (DELIVER/meta['copy']).read_text(encoding='utf-8').strip()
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
<title>家长十分钟 006 · {esc(title)}</title>
<style>*{{box-sizing:border-box;margin:0;padding:0}}
:root{{--paper:#FFFDF8;--ink:#2F4A3A;--line:#E3DDCD;--muted:#6B7A60;--gold:#D9A13B;--red:#E02B2B}}
html{{-webkit-text-size-adjust:100%}}
body{{background:var(--paper);border-left:10px solid #F4EFE0;color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;line-height:1.7;padding:0 0 64px}}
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
<div class="top"><div class="in"><span class="t1">家长十分钟 · 第 006 期</span><span class="t2">2026-12-24 发</span></div></div>
<div class="wrap">
  <div class="hero">
    <span class="kicker">今晚那件事</span>
    <h1>{esc(title)}</h1>
    <p class="sub">期末前五周，晚上八点半，四道错题摊在本子上。橡皮没按下去，只问一句：你这道是怎么想的？——不擦，点个点；周六 10 分钟，把画点的题重做，对了打勾，没对再点一个点。</p>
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

  <h2>贴图文案 · 整段</h2>
  <div class="meta-box">{esc(copytext)}</div>

  <div class="foot">一句话：错题先画点，周末十分钟重做。<br>红框为本期新增排版元素（04 一周点卡、06 十分钟刻度表），框旁竖排标名；其余五张为近三期未用结构（01 封面为口径⑦定版痛点大字封面；02 时间轴／03 三个记号／05 三句问话／07 极简单页），与 12-23-006、12-22-006 同位同名 0、连期 0。<br>版式本轮整套换轨到第三条轨道「点卡」：打孔活页卡纸（纸 #FFFDF8 平底＋左侧 92px 纸灰孔带）＋青稞体标题＋朱红圆点 ● 计数母题＋姜黄荧光笔＋底部虚线撕口；弃 12-22 点阵纸白卡、12-23 数学作业本横线纸，全篇无白卡框无投影无深墨铺底。<br>口径：抖音《辅导孩子的大忌就是「不许错」》（2026-11-25，ASR 落盘 素材/原文.md，抓取 2026-12-23）三件事——允许错误发生／让孩子把话说完／一周一次集中在周末复盘；正文不引原句、不写点赞评论；04 页页脚标「示意」，06 页分钟分配为示意；封面实拍为公开文章配图（一年级口算错题页，他人孩子笔迹）。</div>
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
