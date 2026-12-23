#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""push.py —— 把本地一期打包成平台可导入的「待审包」。

主 Agent 在你说「某期写完了，推上去」时跑这一条：
  python3 _hub/ops/push.py --id 2026-12-10-006            # 只打包，打印导入命令
  python3 _hub/ops/push.py --id 2026-12-10-006 --run      # 打包并直接导进平台库

包的形状按 平台/workbench/import_local.js 的约定来：
  <期号>-<短名>/
    文案.md     **标题** / **摘要** / **标签** + 正文
    article.html（公众号、头条）  或  贴图.html（贴图形态）
    审核.md     给审核页看的对照单（字数、标题、待核、缺图）
    图片        有就放（cover.png / v4-N.png）
"""
import argparse
import json
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, ACCOUNTS, FORMS, load, TOPICS, TOPIC_EXTRA, log

INBOX = ROOT / "平台" / "inbox"
WB = ROOT / "平台" / "workbench"

STYLE = """
:root{--ink:#1b1b1f;--mut:#6b6f76;--accent:#2F4A3A;--hair:#E6E0D2;}
body{margin:0;background:#FDFBF7;color:var(--ink);
  font:17px/1.95 -apple-system,"PingFang SC","Songti SC",serif;
  -webkit-font-smoothing:antialiased;}
.wrap{max-width:660px;margin:0 auto;padding:40px 24px 64px;}
h1{font-size:24px;line-height:1.45;letter-spacing:-.2px;margin:0 0 22px;font-weight:700;}
h2{font-size:18px;line-height:1.6;color:var(--accent);margin:34px 0 12px;
  padding-left:12px;border-left:3px solid var(--accent);font-weight:700;}
h3{font-size:16.5px;color:var(--accent);margin:22px 0 8px;font-weight:700;}
h4{font-size:15.5px;color:var(--mut);margin:18px 0 6px;font-weight:600;}
p{margin:0 0 16px;text-align:justify;}
p.lead{font-size:17.5px;color:#111;}
strong{color:#111;font-weight:700;}
em{font-style:normal;background:linear-gradient(transparent 62%,#F3E7C8 62%);}
code{background:#F1EDE2;border-radius:4px;padding:1px 5px;font-size:14.5px;}
a{color:var(--accent);text-decoration:none;border-bottom:1px solid #C9D3C9;}
ul,ol{margin:0 0 16px;padding-left:22px;}
li{margin:0 0 7px;}
li::marker{color:var(--accent);}
blockquote{margin:20px 0;padding:10px 16px;background:#F7F3E8;
  border-left:3px solid #D8CDB0;color:#4a4a50;font-size:16px;}
blockquote p{margin:0;}
hr{border:none;border-top:1px solid var(--hair);margin:28px 0;}
figure{margin:26px 0;}
figure img{display:block;width:100%;height:auto;border-radius:0;
  box-shadow:0 6px 20px rgba(40,36,28,.10);}
figcaption{margin:10px 2px 0;font-size:13.5px;color:var(--mut);}
.tb{overflow-x:auto;margin:20px 0;}
table{width:100%;border-collapse:collapse;font-size:14.5px;}
th,td{border-bottom:1px solid var(--hair);padding:9px 10px;text-align:left;}
th{color:var(--mut);font-weight:600;background:#FAF7EF;}
@media (max-width:480px){body{font-size:16.5px}.wrap{padding:26px 18px 48px}h1{font-size:21px}}
"""


def inline(t):
    x = esc(t)
    x = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", x)
    x = re.sub(r"`([^`]+)`", r"<code>\1</code>", x)
    return x


def md_blocks(md, figs=None):
    """markdown → html：标题/加粗/列表/引用/表格/分隔线/配图，按段落序号插图。"""
    figs = figs or []
    fnum = {f[0]: k + 1 for k, f in enumerate(figs)}
    lines = str(md).replace("\r\n", "\n").split("\n")
    out, i, pidx, lead = [], 0, 0, True
    while i < len(lines):
        s = lines[i].strip()
        if not s or s.startswith(">"):          # 元信息注记不排进正文
            i += 1; continue
        if re.match(r"^\|.*\|$", s) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip() if i + 1 < len(lines) else ""):
            head = [c.strip() for c in s.strip("|").split("|")]
            i += 2; rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            out.append('<div class="tb"><table><thead><tr>' + "".join(f"<th>{inline(h)}</th>" for h in head) +
                       '</tr></thead><tbody>' + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows) +
                       "</tbody></table></div>")
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            lv = len(m[1]); tag = "h2" if lv <= 2 else ("h3" if lv == 3 else "h4")
            out.append(f"<{tag}>{inline(m[2])}</{tag}>"); i += 1; continue
        if re.match(r"^([-*_])\1{2,}$", s):
            out.append("<hr>"); i += 1; continue
        if re.match(r"^[-*+]\s+", s):
            items = []
            while i < len(lines) and re.match(r"^\s*[-*+]\s+", lines[i]):
                items.append(inline(re.sub(r"^\s*[-*+]\s+", "", lines[i]))); i += 1
            out.append("<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>"); continue
        if re.match(r"^\d+[.)]\s+", s):
            items = []
            while i < len(lines) and re.match(r"^\s*\d+[.)]\s+", lines[i]):
                items.append(inline(re.sub(r"^\s*\d+[.)]\s+", "", lines[i]))); i += 1
            out.append("<ol>" + "".join(f"<li>{x}</li>" for x in items) + "</ol>"); continue
        if s.startswith(">"):
            q = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q.append(inline(re.sub(r"^\s*>\s?", "", lines[i]))); i += 1
            out.append("<blockquote><p>" + "<br>".join(q) + "</p></blockquote>"); continue
        para = [s]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^\s*([-*+]\s|\d+[.)]\s|#{1,6}\s|>|\|)", lines[i]):
            para.append(lines[i].strip()); i += 1
        pidx += 1
        out.append(f'<p{" class=\"lead\"" if lead else ""}>{inline(" ".join(para))}</p>')
        lead = False
        for name, after, cap in figs:
            if after == pidx:
                # 图下不放任何说明小字（图注/编号一律不渲染）——账号口径 2026-12-12
                out.append(f'<figure><img src="{name}" alt="" loading="lazy"></figure>')
    for name, after, cap in figs:             # after_seg 超出段落数时缀在文末
        if after > pidx:
            out.append(f'<figure><img src="{name}" alt="" loading="lazy"></figure>')
    return "\n".join(out)


def esc(x):
    return x.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


THEMES = {
    # 省事君：赛博朋克（近黑底 / 青绿 / 品红）
    "zhouling": """
:root{--ink:#E6F4F1;--mut:#8FB3AD;--accent:#35E0C8;--hot:#FF3D7F;--hair:rgba(230,244,241,.14);}
html{background:#0B0E12;}
body{background:#0B0E12;color:#E6F4F1;}
.wrap{max-width:660px;}
h1{color:#F2FFFC;text-shadow:0 0 22px rgba(53,224,200,.18);}
h2{color:#35E0C8;border-left:3px solid #FF3D7F;}
h3{color:#35E0C8;}
p{color:#D8EAE6;}
p.lead{color:#F4FFFD;}
strong{color:#8CFFE9;}
code{background:#151B22;color:#7FF0DC;}
a{color:#35E0C8;border-bottom-color:#2A5B54;}
blockquote{background:#11161C;border-left-color:#FF3D7F;color:#A7C4BE;}
hr{border-top-color:rgba(230,244,241,.16);}
figure img{box-shadow:none;outline:0;}
figcaption{color:#8FB3AD;}
.tb table th{background:#11161C;color:#8FB3AD;}
.tb table th,.tb table td{border-bottom-color:rgba(230,244,241,.14);}
""",
    "adai": "html{background:#FFFDF7;} :root{--accent:#D9822B;} h2{border-left-color:#F4A93B;}",
    "baixue": "html{background:#F7F1E3;} :root{--accent:#5F7042;} h2{border-left-color:#8C9A6A;}",
    "zhangfang": "html{background:#FBF6F0;} :root{--accent:#9C4A2A;} h2{border-left-color:#B4552F;}",
    "chengzhengyu": "html{background:#F7F5F1;} :root{--accent:#4F6272;} h2{border-left-color:#6E8496;}",
    "banshi": "html{background:#F6F6F4;} :root{--accent:#26557F;} h2{border-left-color:#2F6DB3;}",
    "jiazhang10": "html{background:#FFF9F2;} :root{--accent:#C4702B;} h2{border-left-color:#F08A3C;}",
}


def html(title, body, acc=""):
    extra = THEMES.get(acc, "")
    return (
        "<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        f"<title>{esc(title)}</title><style>{STYLE}{extra}</style></head>"
        f"<body><div class=\"wrap\"><h1>{esc(title)}</h1>\n{body}\n</div></body></html>"
    )


def pick_title(md, fallback):
    m = re.search(r"\|\s*A（推荐）\s*\|([^|]+)\|", md)
    if m:
        return m.group(1).strip()
    m = re.search(r"^\|\s*[ABC]\s*\|([^|]+)\|", md, re.M)
    return m.group(1).strip() if m else fallback


def section(md, name):
    m = re.search(rf"^##\s*{name}[^\n]*\n(.*?)(?=^##\s|\Z)", md, re.S | re.M)
    return m.group(1).strip() if m else ""



def clean(v):
    s = str(v or "")
    s = s.replace("\\n", "\n").replace("\\t", "  ")
    return "\n".join(line.rstrip() for line in s.splitlines()).strip()


def parse_video_copy(txt):
    """从 发布文案.md 取 标题 / 简介 / 标签，视频号独立成期用。
    两种写法都认：`## 标题` 这类 Markdown 标题，和 `**标题（12 字）**：xxx` 这种粗体行。"""
    lines = str(txt or "").splitlines()

    def norm(h):
        h = h.strip().strip("*").strip()
        return h.split("（")[0].split("(")[0].strip()

    secs, cur = {}, None
    for line in lines:
        h = line.strip()
        if h.startswith("#"):
            cur = norm(h.lstrip("#"))
            secs.setdefault(cur, [])
            continue
        m = re.match(r"^\*\*(.+?)\*\*\s*[：:]?\s*(.*)$", h)
        if m:
            cur = norm(m.group(1))
            secs.setdefault(cur, [])
            if m.group(2).strip():
                secs[cur].append(m.group(2).strip())
            continue
        m2 = re.match(r"^(备选标题|备选|标题|简介|标签)\s*[：:]\s*(.*)$", h)
        if m2:
            cur = m2.group(1)
            secs.setdefault(cur, [])
            if m2.group(2).strip():
                secs[cur].append(m2.group(2).strip())
            continue
        if cur and h:
            secs[cur].append(h.lstrip("-* ").strip())

    def pick(kw, exclude=()):
        for k, v in secs.items():
            if kw in k and not any(x in k for x in exclude):
                return v
        return []

    title = next((x for x in pick("标题", ("备选", "副")) if x.strip()), "")
    raw = " ".join(pick("简介", ("备选",)))
    parts = [x for x in raw.replace("。", "。\n").split("\n") if x.strip()][:3]
    digest = "".join(parts).strip()[:220]
    tags = []
    for v in pick("标签", ("备选",)):
        for x in re.split(r"[\s，,、]+", v):
            if x.startswith("#"):
                tags.append(x)
    if not title:                        # 兜底：正文里第一行含「标题」
        for line in lines:
            if "标题" in line and "备选" not in line:
                cand = re.sub(r"^.*?[：:]", "", line).strip().strip("*").strip()
                if cand:
                    title = cand
                    break
    return title, digest, tags


def _para_texts(md):
    """与 md_blocks 同一套段落切分，返回 [(段号, 段文本)]：把 after_text 对成段号用。"""
    lines = str(md).replace("\r\n", "\n").split("\n")
    out, i, pidx = [], 0, 0
    while i < len(lines):
        s = lines[i].strip()
        if not s or s.startswith(">"):
            i += 1; continue
        if re.match(r"^\|.*\|$", s) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip() if i + 1 < len(lines) else ""):
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                i += 1
            continue
        if re.match(r"^(#{1,6})\s+", s):
            i += 1; continue
        if re.match(r"^([-*_])\1{2,}$", s):
            i += 1; continue
        if re.match(r"^[-*+]\s+", s):
            while i < len(lines) and re.match(r"^\s*[-*+]\s+", lines[i]):
                i += 1
            continue
        if re.match(r"^\d+[.)]\s+", s):
            while i < len(lines) and re.match(r"^\s*\d+[.)]\s+", lines[i]):
                i += 1
            continue
        para = [s]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^\s*([-*+]\s|\d+[.)]\s|#{1,6}\s|>|\|)", lines[i]):
            para.append(lines[i].strip()); i += 1
        pidx += 1
        out.append((pidx, " ".join(para)))
    return out


def _seg_of(it, body):
    """配图落点：after_seg 可能是 int、数字串，也可能只给了 after_text（对回正文段号）。"""
    v = it.get("after_seg")
    if isinstance(v, (int, float)):
        return int(v)
    if isinstance(v, str) and v.strip().isdigit():
        return int(v.strip())
    key = str(v or it.get("after_text") or it.get("after") or "").strip()
    if key:
        for idx, txt in _para_texts(body):
            if key in txt or txt in key:
                return idx
        k2 = re.sub(r"\s+", "", key)
        for idx, txt in _para_texts(body):
            if k2 and k2[:16] in re.sub(r"\s+", "", txt):
                return idx
    return 0


def build_from_deliver(row, d, pkg, acc, forms):
    """按 deliver/meta.json 打包：标题/摘要/正文/配图/贴图各自成件，不再合成 md。"""
    meta = json.loads((d / "deliver" / "meta.json").read_text(encoding="utf-8"))
    title = (meta.get("title") or "").strip()
    summary = (meta.get("summary") or "").strip()
    body = (d / "deliver" / "body.md").read_text(encoding="utf-8").strip()
    tags = meta.get("tags") or []
    for f in ("meta.json", "body.md", "title.txt", "summary.txt", "tags.txt", "preview.html"):
        if (d / "deliver" / f).exists():
            (pkg / f).write_bytes((d / "deliver" / f).read_bytes())

    n_img = 0
    cover_rel = meta.get("cover") or "cover.png"
    if isinstance(cover_rel, dict):          # meta 里封面可能写成 {file,size,ratio}
        cover_rel = cover_rel.get("file") or "cover.png"
    if isinstance(cover_rel, str):
        cover_rel = cover_rel.strip() or "cover.png"
    if cover_rel not in ("none", "none.txt") and (d / "deliver" / cover_rel).exists():
        (pkg / "cover.png").write_bytes((d / "deliver" / cover_rel).read_bytes()); n_img += 1

    figs = []
    for i, it in enumerate(meta.get("images") or [], 1):
        src = d / "deliver" / it["file"]
        if not src.exists():
            continue
        name = src.name  # 保留 img-01.png 原名：账号自带的 article.html 里 src 直接对得上
        (pkg / name).write_bytes(src.read_bytes()); n_img += 1
        figs.append((name, _seg_of(it, body), clean(it.get("caption") or "")))

    slides = []
    sits = meta.get("slides")
    if isinstance(sits, (dict, int, float)):   # 有的号把 slides 写成 {count,...} 或只写张数，按目录里的 slide-*.png 兜底
        sd = d / "deliver" / "slides"
        sits = [{"file": p.relative_to(d / "deliver").as_posix()}
                for p in sorted(sd.glob("slide-*.png"))] if sd.is_dir() else []
    for i, it in enumerate(sits or [], 1):
        if isinstance(it, str):              # meta 里 slides 可能只写路径
            it = {"file": it}
        src = d / "deliver" / it["file"]
        if not src.exists():
            continue
        (pkg / f"v4-{i}.png").write_bytes(src.read_bytes()); n_img += 1
        t = clean((it.get("title") or ""))
        x = clean((it.get("text") or ""))
        cap = f"{t}\n\n{x}".strip() if x else t
        if cap:
            (pkg / f"v4-{i}.md").write_text(cap, encoding="utf-8")
        slides.append((f"v4-{i}.png", t, x))

    # 贴图文案：整段一份（2026-12-11 口径），不再逐页配文
    copy_txt = ""
    copy_rel = str(meta.get("copy") or "slides/copy.md")
    if copy_rel not in ("none", "none.txt") and (d / "deliver" / copy_rel).exists():
        copy_txt = clean((d / "deliver" / copy_rel).read_text(encoding="utf-8"))
        (pkg / "贴图文案.md").write_text(copy_txt, encoding="utf-8")

    # 视频号另出（2026-12-12 起，adai 首个）：成片/封面/发布文案/分镜 一起进包，不参与公众号正文
    vd = d / "deliver" / "video"
    if vd.exists():
        (pkg / "video").mkdir(exist_ok=True)
        for f in sorted(vd.iterdir()):
            if f.is_file() and f.stat().st_size > 0:
                (pkg / "video" / f.name).write_bytes(f.read_bytes())
        # 视频号从 2026-12-12 起单独成一期：meta 里补 form=video 与三个发布字段
        cp = vd / "发布文案.md"
        vt, vsum, vtags = parse_video_copy(cp.read_text(encoding="utf-8") if cp.exists() else "")
        cur_form = str(meta.get("form") or "")
        if not cur_form:
            fs0 = meta.get("forms") or forms
            cur_form = ",".join(fs0) if isinstance(fs0, list) else str(fs0)
        if "video" not in cur_form.split(","):
            meta["form"] = (cur_form + ",video").strip(",")
        meta["video_title"] = vt or (meta.get("title") or "")
        meta["video_summary"] = vsum or (meta.get("summary") or "")
        meta["video_tags"] = vtags or (meta.get("tags") or [])
        (pkg / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")

    (pkg / "文案.md").write_text(
        f"**标题**\n{title}\n\n**摘要**\n{summary}\n\n**标签**\n{','.join(tags)}\n\n{body}",
        encoding="utf-8")

    # 正文 html：真 markdown 解析（标题/加粗/列表/引用/表格），配图按 after_seg 落段后
    body_html = md_blocks(body, figs)
    mform = str(meta.get("form") or "")
    if not mform:                                  # meta 只写了 forms 列表（复数）
        mfs = meta.get("forms") or []
        mform = ",".join(mfs) if isinstance(mfs, list) else str(mfs)
    if not mform:
        mform = ",".join(forms)
    own_html = None
    if "toutiao" in mform:
        own_html = d / "deliver" / "body.html"
        tgt = "body.html"
    elif "wechat-article" in mform:
        own_html = d / "deliver" / "article.html"
        tgt = "article.html"
    if own_html is not None and own_html.exists():
        raw = own_html.read_text(encoding="utf-8")
        if "<html" in raw.lower():
            (pkg / tgt).write_text(raw, encoding="utf-8")   # 完整页面：原样用
        else:
            (pkg / tgt).write_text(html(title, raw, acc), encoding="utf-8")  # 片段：套本号主题
    elif own_html is not None:
        (pkg / tgt).write_text(html(title, body_html, acc), encoding="utf-8")

    # 贴图 html：图文各归各位——图按张数排，文案整段一块（不逐页对应）
    if (slides or copy_txt or "wechat-cards" in forms or "xhs-cards" in forms) and "toutiao" not in forms:
        if copy_txt:
            cap_html = "".join(
                f'<div class="slide"><img src="{f}" alt="贴图 {f}"></div>' for f, _, _ in slides)
        else:
            cap_html = "".join(
                f'<div class="slide"><img src="{f}" alt="{esc(t)}"><div class="cap"><b>{esc(t)}</b><p>{esc(x)}</p></div></div>'
                for f, t, x in slides)
        copy_html = ""
        if copy_txt:
            paras = "".join(f"<p>{esc(p.strip())}</p>" for p in copy_txt.split("\n") if p.strip())
            copy_html = f'<div class="copy"><b>贴图文案</b>{paras}</div>'
        NB = {"zhouling": ("#0B0E12", "#E6F4F1", "#9FB6B0", "#35E0C8"),
              "adai": ("#FFFDF7", "#2E2A24", "#6F6659", "#D9822B"),
              "baixue": ("#F7F1E3", "#3B3A2C", "#77735F", "#5F7042"),
              "zhangfang": ("#FBF6F0", "#332A24", "#7A6B60", "#9C4A2A"),
              "chengzhengyu": ("#F7F5F1", "#2F3438", "#6E767C", "#4F6272"),
              "banshi": ("#F6F6F4", "#23282E", "#66707A", "#26557F"),
              "jiazhang10": ("#FFF9F2", "#332A22", "#7A6757", "#C4702B")}.get(acc, ("#FFFDF7", "#2E2A24", "#6F6659", "#D9822B"))
        bg, fg, sub, ac = NB
        css = (f'<style>html,body{{min-height:100%;margin:0;background:{bg};color:{fg};'
               'font:16px/1.7 -apple-system,"PingFang SC",sans-serif}'
               '.slide{margin:0 0 22px}.slide img{display:block;width:100%;max-width:1080px;margin:0 auto;border-radius:0}'
               f'.cap{{max-width:1080px;margin:10px auto 0;padding:0 6px;color:{fg}}}'
               f'.cap b{{display:block;font-size:16px;color:{fg}}}.cap b::before{{content:"";display:inline-block;width:3px;height:14px;background:{ac};margin-right:8px;vertical-align:-2px}}'
               f'.cap p{{margin:6px 0 0;color:{sub}}}'
               f'.copy{{max-width:1080px;margin:26px auto 0;padding:18px 20px;border-top:2px solid {ac};background:{bg};color:{fg}}}'
               f'.copy b{{display:block;font-size:15px;margin-bottom:10px;color:{ac};letter-spacing:.06em}}'
               f'.copy p{{margin:0 0 12px;font-size:16px;line-height:1.85;color:{fg}}}</style>')
        cover_tag = '<img src="cover.png" alt="封面">' if n_img and (pkg / "cover.png").exists() else ''
        (pkg / "贴图.html").write_text(
            f"<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">{css}</head>"
            f"<body>{cover_tag}{cap_html}{copy_html}</body></html>", encoding="utf-8")
    return n_img, title, summary, tags

def build(row):
    d = (ROOT / row["file_path"]).parent
    acc = row["account"]
    mdp = d / "main.md"
    md = mdp.read_text(encoding="utf-8") if mdp.exists() else ""
    title = pick_title(md, row.get("topic", ""))
    lead = section(md, "导语")
    body = section(md, "正文") or md
    summary = re.sub(r"[#>*`|]", "", lead or body).strip().replace("\n", " ")[:60]

    forms = [f for f in (FORMS.keys() if not row.get("form") else row["form"].split(","))]
    name = d.name
    pkg = INBOX / acc / name
    if pkg.exists():
        shutil.rmtree(pkg)          # 每次重打包先清空，避免上一版的 cover/img 残留
    pkg.mkdir(parents=True, exist_ok=True)

    # 分件交付优先：deliver/meta.json 存在就直接按件打包
    forms = [f for f in (FORMS.keys() if not row.get("form") else row["form"].split(","))]
    if (d / "deliver" / "meta.json").exists():
        n_img, title, summary, tags = build_from_deliver(row, d, pkg, acc, forms)
        sc = {}
        scp = d / "selfcheck.json"
        if scp.exists():
            try: sc = json.loads(scp.read_text(encoding="utf-8"))
            except Exception: pass
        (pkg / "审核.md").write_text("\n".join([
            f"# 提审 {row['id']} · {ACCOUNTS[acc]['cn']}",
            f"- 形态：{' / '.join(FORMS[f]['cn'] for f in forms)}",
            f"- 分件：deliver/meta.json（标题/摘要/正文/配图/贴图各自成件；贴图文案整段在 slides/copy.md）",
            f"- 自检：{sc.get('score', '-')} 分，pass={sc.get('pass')}",
            f"- 素材：{n_img} 张",
            f"- 待核：{sc.get('note') or '无'}",
        ]), encoding="utf-8")
        for old in (INBOX / acc).iterdir():
            if old.is_dir() and old != pkg:
                shutil.rmtree(old)
        return pkg, name

    # 正文 html（公众号 / 头条）
    art_forms = [f for f in forms if f in ("wechat-article", "toutiao")]
    body_html = html(title, (f"<p>{esc(lead)}</p>\n" if lead else "") + md_blocks(body))
    if "toutiao" in forms:
        (pkg / "body.html").write_text(body_html, encoding="utf-8")
    elif art_forms:
        (pkg / "article.html").write_text(body_html, encoding="utf-8")

    # 贴图 html
    cards = [f for f in forms if f in ("wechat-cards", "xhs-cards")]
    if cards:
        # 贴图正文就是这 7 张图本身（相对名，导入脚本会补成 /media/<id>/x.png）
        cardfiles = sorted((d / "cards").glob("card-*.png")) if (d / "cards").is_dir() else []
        if not cardfiles and (d / "assets").is_dir():
            cardfiles = sorted((d / "assets").glob("v4-*.png"))   # 账号端直接把贴图落在 assets/
        if cardfiles:
            css = ("<style>body{margin:0;background:#FFFDF8;}"
                   "img{display:block;width:100%;max-width:1080px;margin:0 auto 10px;}</style>")
            tags = "".join(f'<img src="{p.name}" alt="第{i}张">'
                           for i, p in enumerate([pkg / "cover.png"] + [pkg / f"v4-{n}.png"
                           for n in range(1, len(cardfiles) + 1)], 1))
            (pkg / "贴图.html").write_text(
                f"<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">{css}</head>"
                f"<body>{tags}</body></html>", encoding="utf-8")
        else:
            cpath = d / "platforms" / f"{cards[0]}.md"
            cm = cpath.read_text(encoding="utf-8") if cpath.exists() else ""
            (pkg / "贴图.html").write_text(html(title, md_blocks(cm)), encoding="utf-8")

    # 文案.md（导入脚本按这三个字段取标题/摘要/标签）
    tags = {"adai": "办事,医保", "zhouling": "省钱,生活", "chengzhengyu": "家事,照护",
            "baixue": "本草,辨识", "zhangfang": "人情,随礼", "banshi": "办事,政策",
            "jiazhang10": "作业,家长"}[acc]
    (pkg / "文案.md").write_text(
        f"**标题**\n{title}\n\n**摘要**\n{summary}\n\n**标签**\n{tags}\n\n"
        + (f"**导语**\n{lead}\n\n" if lead else "") + body,
        encoding="utf-8")

    # 图片：cover.png（封面）/ img-N（正文图）/ v4-N（贴图），平台导入只认这三个名字
    imgs = []
    if (d / "assets").is_dir():
        imgs = [p for p in sorted((d / "assets").iterdir())
                if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
    stickers = [p for p in imgs if re.match(r"v4-\d+", p.name)]
    toutiao = "toutiao" in forms
    cover = None
    if not toutiao:
        cover = next((p for p in imgs if re.fullmatch(r"cover\.(png|jpe?g|webp)", p.name, re.I)), None)
        if cover is None:
            cover = next((p for p in imgs if "封面" in p.name), None)
    body_imgs = [p for p in imgs if p != cover and p not in stickers]
    n_img = 0
    if cover is not None:
        (pkg / "cover.png").write_bytes(cover.read_bytes()); n_img += 1
    for i, p in enumerate(body_imgs, 1):
        (pkg / f"img-{i}{p.suffix.lower()}").write_bytes(p.read_bytes()); n_img += 1
    for i, p in enumerate(stickers, 1):
        (pkg / f"v4-{i}.png").write_bytes(p.read_bytes()); n_img += 1

    # 正文配图挂进 article/body html，否则平台预览只有文字、没有版式
    figs = sorted(pkg.glob("img-*"))
    if figs:
        ftags = "".join(f'<figure><img src="{p.name}" alt="配图{i}"></figure>' for i, p in enumerate(figs, 1))
        for hname in ("article.html", "body.html"):
            hp = pkg / hname
            if hp.exists():
                h = hp.read_text(encoding="utf-8")
                h = h.replace("</div></body>", f'<div class="figs">{ftags}</div></div></body>')
                h = h.replace("</head>", '<style>.figs{margin:22px 0}.figs img{display:block;width:100%;border-radius:10px;margin:0 0 14px}</style></head>')
                hp.write_text(h, encoding="utf-8")

    # 审核对照单 → reviews.notes
    sc = {}
    scp = d / "selfcheck.json"
    if scp.exists():
        try: sc = json.loads(scp.read_text(encoding="utf-8"))
        except Exception: pass
    words = len(re.sub(r"\s", "", body))
    # 同一账号下只留本期包，避免 import_local 扫到上一期的旧目录连带入库
    for old in (INBOX / acc).iterdir():
        if old.is_dir() and old != pkg:
            shutil.rmtree(old)
    (pkg / "审核.md").write_text("\n".join([
        f"# 提审 {row['id']} · {ACCOUNTS[acc]['cn']}",
        f"- 形态：{' / '.join(FORMS[f]['cn'] for f in forms)}",
        f"- 自检：{sc.get('score', '-')} 分，pass={sc.get('pass')}",
        f"- 字数：正文 {words}（本号下限待对照 spec）",
        f"- 素材：本篇 {n_img} 张；平台要求按形态另算",
        f"- 待核：{sc.get('note') or '无'}",
        f"- red：{sc.get('red') or '无'}",
uniform := "",
        f"- 本地目录：{d.relative_to(ROOT)}",
    ]), encoding="utf-8")
    return pkg, name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    header, rows = load(TOPICS, TOPIC_EXTRA)
    row = next((r for r in rows if r["id"] == a.id), None)
    if not row:
        raise SystemExit(f"总线上没有 {a.id}")
    if row.get("status") != "待审":
        raise SystemExit(f"{a.id} 现在是「{row.get('status')}」，只有「待审」能推审")
    def _title():
        mp = (ROOT / row["file_path"]).parent
        md = mp / "main.md"
        if md.exists():
            return pick_title(md.read_text(encoding="utf-8"), row.get("topic", ""))
        meta = mp / "deliver" / "meta.json"
        if meta.exists():
            return json.loads(meta.read_text(encoding="utf-8")).get("title") or row.get("topic", "")
        return row.get("topic", "")

    pkg, name = build(row)
    print(f"待审包：{pkg.relative_to(ROOT)}")
    print(f"导入：cd 平台/workbench && node import_local.js ../inbox/{row['account']} {row['account']}")
    if not a.run:
        return
    ttl = _title()
    ACC = row["account"]

    DAY = name[:10]
    FORM_SQL = "'article','note','video'"

    def local_ids():
        r = subprocess.run(["mysql", "-h127.0.0.1", "-uqfn", "-pQFN_2026_pw", "qingfenfa_next", "-N", "-e",
                            f"select id from issues where account_id='{ACC}' and issue_date='{DAY}' and form in ({FORM_SQL})"],
                           capture_output=True, text=True)
        return [x.strip() for x in r.stdout.split() if x.strip().isdigit()]

    # 1) 本机中转：同题旧期先清掉，本期 article / note 重新各成一期
    olds = local_ids()
    if olds:
        drop = ";".join(f"delete from {t} where issue_id in ({','.join(olds)})" for t in ("variants", "assets", "reviews"))
        drop += ";" + f"delete from issues where id in ({','.join(olds)})"
        subprocess.run(["mysql", "-h127.0.0.1", "-uqfn", "-pQFN_2026_pw", "qingfenfa_next", "-e", drop], capture_output=True, text=True)
    r = subprocess.run(["node", "import_local.js", f"../inbox/{ACC}", ACC], cwd=str(WB), capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode != 0:
        raise SystemExit("本机中转导入失败：平台服务/数据库没起来？包已留好，可稍后重跑")
    iids = local_ids()
    if not iids:
        raise SystemExit("没拿到本地期号，停手")

    # 2) 线上同题旧期先删，免得重推出一堆重复期
    q = ["mysql -uqfn -p'QFN_2026_pw' qingfenfa_next -N -e \"",
         f"select id from issues where account_id='{ACC}' and issue_date='{DAY}' and form in ({FORM_SQL})\" 2>/dev/null"]
    old = subprocess.run(["ssh", "adai-server", "".join(q)], capture_output=True, text=True)
    rolds = [x.strip() for x in old.stdout.split() if x.strip().isdigit()]
    if rolds:
        drop = ";".join(f"delete from {t} where issue_id in ({','.join(rolds)})" for t in ("variants", "assets", "reviews"))
        drop += ";" + f"delete from issues where id in ({','.join(rolds)})"
        cmd = "mysql -uqfn -p'QFN_2026_pw' qingfenfa_next -e " + shlex.quote(drop)
        r = subprocess.run(["ssh", "adai-server", cmd], capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit("删线上旧期失败：" + r.stderr.strip()[:200])
        print(f"线上旧期已删：{','.join(rolds)}")

    # 3) 逐期推线上（article 先、note 后），先图后库
    py = ROOT / "平台" / ".venv" / "bin" / "python"
    pushed = []
    for iid in iids:
        r3 = subprocess.run([str(py), "push_online.py", iid], cwd=str(ROOT / "平台"),
                            capture_output=True, text=True)
        print(r3.stdout.strip() or r3.stderr.strip())
        if r3.returncode != 0:
            raise SystemExit(f"推线上失败 #{iid}（本地中转留着，可重跑）")
        pushed.append(iid)
        # 4) 清中转：本机不存这一期
        sql = (f"delete from variants where issue_id={iid}; delete from assets where issue_id={iid};"
               f" delete from reviews where issue_id={iid}; delete from issues where id={iid};")
        subprocess.run(["mysql", "-h127.0.0.1", "-uqfn", "-pQFN_2026_pw", "qingfenfa_next", "-e", sql],
                       capture_output=True, text=True)
        for sub in ("storage", "storage-deriv/thumb", "storage-deriv/large"):
            dd = WB / sub / iid
            if dd.is_dir():
                shutil.rmtree(dd, ignore_errors=True)
    print("本机中转已清掉（只留线上）")
    print(f"线上期号 {' / '.join('#%s' % x for x in pushed)}：https://work.182-92-225-151.sslip.io/console/content?stage=unreviewed")


if __name__ == "__main__":
    main()
