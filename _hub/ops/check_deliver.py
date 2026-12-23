#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_deliver.py — 交稿体检：交付分件齐不齐、图真不真、口径对不对。

用法：
  python3 _hub/ops/check_deliver.py 2026-12-11-001 [...]
  python3 _hub/ops/check_deliver.py --all-1211

只读，不改任何文件。退出码：0 全过；1 有问题（逐条打印）。
"""
import json, re, sys, csv, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
CHECKS = ["hook", "useful", "evidence", "diff", "viral_reason", "flop_risk",
          "ai_taste", "concrete_detail", "ending", "compliance", "visual"]
MINW = {"wechat-article": 1900, "toutiao": 800, "xhs-cards": 320, "wechat-cards": 0}
PAGE_PAT = re.compile(r"第\s*[0-9一二三四五六七八九十]+\s*页|P\d+\s*/\s*\d+|slide-0?\d\.md|01\s*/\s*07")


def hanzi(s):
    return len(re.findall(r"[\u4e00-\u9fa5]", s or ""))


def dims(p):
    try:
        from PIL import Image
        with Image.open(p) as im:
            return im.size
    except Exception:
        return (0, 0)


def check(issue_id):
    rows = list(csv.DictReader((ROOT / "_hub/bus/topics.csv").open(encoding="utf-8")))
    row = next((r for r in rows if r["id"] == issue_id), None)
    if not row:
        return [f"{issue_id} 不在总线"], {}
    d = (ROOT / row["file_path"]).parent
    dv = d / "deliver"
    forms = [f.strip() for f in row["form"].split(",") if f.strip()]
    bad, info = [], {}

    def need(p, label):
        if not p.exists():
            bad.append(f"缺 {label}（{p.relative_to(d)}）")
        return p.exists()

    # 1 文件齐不齐
    for f in ["title.txt", "titles.md", "body.md", "meta.json", "selfcheck.json", "preview.html"]:
        need(dv / f, f)
    if not (dv / "summary.txt").exists() and not (dv / "none.txt").exists():
        bad.append("缺 summary.txt / none.txt")
    if not (dv / "tags.txt").exists() and not (dv / "none.txt").exists():
        bad.append("缺 tags.txt / none.txt")
    for f in ["main.md", "platforms"]:
        need(d / f, f)

    # 2 正文
    body = (dv / "body.md").read_text(encoding="utf-8") if (dv / "body.md").exists() else ""
    n = hanzi(body)
    need_min = max(MINW.get(f, 0) for f in forms)
    info["字数"] = n
    if need_min and n < need_min:
        bad.append(f"正文 {n} 字 < 下限 {need_min}")
    for w in ["综上所述", "值得注意的是", "首先，", "其次，", "最后，"]:
        if w in body:
            bad.append(f"AI 味词：{w}")

    # 3 meta
    meta = {}
    if (dv / "meta.json").exists():
        try:
            meta = json.loads((dv / "meta.json").read_text(encoding="utf-8"))
        except Exception as e:
            bad.append(f"meta.json 读不了：{e}")
    if meta:
        for k in ["account", "form", "issue", "title", "body"]:
            if not meta.get(k):
                bad.append(f"meta 缺 {k}")
        cover = str(meta.get("cover") or "")
        if cover not in ("none", "none.txt") and not (dv / cover).exists():
            bad.append(f"meta.cover 指向的 {cover} 不存在")
        for it in meta.get("images") or []:
            if not (dv / it["file"]).exists():
                bad.append(f"配图不存在 {it['file']}")
            if "after_seg" not in it:
                bad.append(f"配图 {it['file']} 没写 after_seg")

    # 4 封面
    for name in ["cover.png", "cover-1x1.png"]:
        p = dv / name
        if p.exists():
            info[name] = dims(p)

    # 5 贴图号
    if any(f in ("wechat-cards", "xhs-cards") for f in forms):
        pngs = sorted((dv / "slides").glob("*.png")) if (dv / "slides").is_dir() else []
        info["贴图张数"] = len(pngs)
        if not (6 <= len(pngs) <= 9):
            bad.append(f"贴图 {len(pngs)} 张，不在 6–9")
        for p in pngs[:] + []:
            w, h = dims(p)
            if abs(w / h - 0.75) > 0.02:
                bad.append(f"{p.name} 不是 3:4（{w}×{h}）")
            if w < 1000:
                bad.append(f"{p.name} 分辨率偏低（{w}×{h}）")
        if (dv / "slides" / "copy.md").exists():
            copy = (dv / "slides" / "copy.md").read_text(encoding="utf-8")
            info["文案字数"] = hanzi(copy)
            if PAGE_PAT.search(copy):
                bad.append("copy.md 里还有页码/逐页字样")
            if hanzi(copy) < 120:
                bad.append(f"copy.md 只有 {hanzi(copy)} 字，太短")
        else:
            bad.append("缺 slides/copy.md（贴图文案一整段）")
        stray = list((dv / "slides").glob("slide-*.md"))
        if stray:
            bad.append(f"还留着逐页文案：{[s.name for s in stray][:3]}")
        if meta and "copy" not in meta:
            bad.append('meta 没写 "copy": "slides/copy.md"')

    # 6 selfcheck 11 项
    sc = {}
    if (dv / "selfcheck.json").exists():
        try:
            sc = json.loads((dv / "selfcheck.json").read_text(encoding="utf-8"))
        except Exception as e:
            bad.append(f"selfcheck 读不了：{e}")
    if sc:
        if sc.get("pass") is not True:
            bad.append("selfcheck.pass 不是 true")
        items = sc.get("checks") or []
        names = [str(i.get("name", "")).strip() for i in items]
        hit = [c for c in CHECKS if any(c == nm for nm in names)]
        if len(hit) < 11:
            bad.append(f"自检只对上 {len(hit)}/11 项：缺 {[c for c in CHECKS if c not in hit]}")
        for it in items:
            ev = str(it.get("evidence") or "")
            if it.get("ok") is not True:
                bad.append(f"自检项没过：{it.get('name')}")
            if len(ev) < 20:
                bad.append(f"自检 {it.get('name')} 证据太短（{len(ev)} 字）")
        if not sc.get("score"):
            bad.append("selfcheck 没写 score")

    # 7 preview
    pv = dv / "preview.html"
    if pv.exists():
        t = pv.read_text(encoding="utf-8")
        for k in ["390", "760"]:
            if k not in t:
                bad.append(f"preview 缺 {k} 视图")
        if "<link rel=\"stylesheet\"" in t or re.search(r"<link[^>]+\.css", t):
            bad.append("preview 不是单文件内联 CSS")
        prevs = list(dv.parent.glob("preview*.html"))
        info["preview 份数"] = len(prevs)
        if len(prevs) > 1:
            bad.append(f"目录里有 {len(prevs)} 份 preview，只该留一份")

    return bad, info


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    if args[0] == "--all-1211":
        rows = list(csv.DictReader((ROOT / "_hub/bus/topics.csv").open(encoding="utf-8")))
        ids = [r["id"] for r in rows if r["id"].startswith("2026-12-11")]
    else:
        ids = args
    fail = 0
    for i in ids:
        bad, info = check(i)
        mark = "PASS" if not bad else "FAIL"
        print(f"[{mark}] {i}  {info}")
        for b in bad:
            print("   -", b)
        fail += bool(bad)
    print(f"\n{len(ids)-fail}/{len(ids)} 过")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
