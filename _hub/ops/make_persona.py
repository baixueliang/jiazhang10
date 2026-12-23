import pathlib
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_persona.py — 从现有真实档案生成七份人设卡、版式 spec、素材索引。

数据源（只读，不编）：
  · 平台/accounts/<id>/profile.json        账号档案（6 个号）
  · 平台/workbench/data/account-detail.json 版式硬线（七个号）
  · 文稿/自媒体/skills/01-写文/生活办事指南/SKILL.md  banshi 口径（它没有 profile.json）
  · 平台/workbench/public/account-assets/、文稿/自媒体/skills/素材/ 素材清点

用法：python3 _hub/ops/make_persona.py [--only adai]
生成后冻结为 v1；改口径请另存 persona_v2.md，不要原地改。
"""

import argparse, hashlib, json
from pathlib import Path
from common import ROOT, ACCOUNTS_DIR, ACCOUNTS

PROFILE_DIR = ROOT / "平台" / "accounts"
DETAIL = ROOT / "平台" / "workbench" / "data" / "account-detail.json"
ASSET_DIRS = [ROOT / "平台" / "workbench" / "public" / "account-assets",
              Path("/Users/baixueliang/Desktop/文稿/自媒体/skills/素材"),
              ROOT / "家长十分钟" / "assets"]

BANSHI = {
    "intro": "把当天时政 / 民生热点讲给读者听：先说清发生了什么、跟读者有什么关系，再给依据或影响，最后一句提醒。",
    "direction": "时政热点分享（不一定是办事干货）；政策热点、社会民生热点；原办事干货只作为热点的落地角度",
    "persona": "时政热点分享者：肯跑、肯核对、不装专家；讲直话，不绕弯，不端着，不灌鸡汤",
    "audience": "30–70 岁头条读者",
    "tracks": ["时政热点", "民生政策（新规生效/补贴发放/缴费窗口）", "社会民生（物价/就业/住房/医疗/教育）"],
    "cadence": "图文 20:00–21:00；只勾首发 + 原创",
    "source": "文稿/自媒体/skills/01-写文/生活办事指南/SKILL.md",
}

JZ = {
    "audience": "小学生家长（孩子 6–12 岁），晚上孩子写作业或睡前刷手机的那十分钟",
    "persona": "陪小学生家长一起想办法的「过来人式」陪伴者：不端专家架子、不制造焦虑、说人话",
    "intro": "给小学生家长十分钟，讲清一件每天都会碰到的小事，并给一个今晚就能试的做法。",
    "direction": "家教方法 / 学习习惯 / 亲子沟通 / 升学常识；四条线按当期题走，一期只讲一件小事",
    "tracks": ["写作业磨蹭", "起床与睡觉", "整理书包", "亲子沟通一句话", "考试前后"],
    "cadence": "用户主动触发，不排期、不设条数",
    "_source": "家长十分钟/01-账号定位.md",
}

REDLINE_PER_ACCOUNT = {
    "baixue": "医疗宣称：不写疗效、剂量、根治/治愈/替代药物；不用患者案例暗示效果。只写食养、传统用法、体质调理，并标出处。",
    "banshi": "政策时效：每条政策带发布日期、文号、生效状态；过期内容主动下架。地方细则写「以当地经办机构为准」。",
    "zhangfang": "隐私与价值观：个案必须去标识，不写可对号入座的家庭纠纷，不做道德审判。",
}


def count_files(d):
    return len([p for p in d.rglob("*") if p.is_file()]) if d.exists() else 0


def spec_of(acc, detail, profile):
    d = detail.get("accounts", {}).get(acc, {})
    fs = ACCOUNTS[acc]["forms"]
    return {
        "account": acc,
        "display_name": ACCOUNTS[acc]["cn"],
        "version": "v1",
        "updated": "2026-12-10",
        "forms": fs,
        "layout_ready": bool(d.get("has_layout")),
        "layout_label": d.get("layout_label", "还没立"),
        "palette": d.get("palette") or {"paper": "", "ink": "", "accent": ""},
        "canvas": d.get("canvas", ""),
        "margin": d.get("margin", ""),
        "fonts": d.get("fonts") or {},
        "min_words": d.get("min_words", ""),
        "min_photos": d.get("min_photos", ""),
        "photos": d.get("photos", ""),
        "strip": {"min": d.get("strip_min", ""), "max": d.get("strip_max", ""), "rule": d.get("strip_rule", "")},
        "header": d.get("header", ""),
        "grid": d.get("grid") or [],
        "carriers": d.get("carriers") or [],
        "density": d.get("density", ""),
        "per_card": d.get("per_card") or [],
        "checks": d.get("checks") or [],
        "forbidden_visual": d.get("forbidden_visual") or [],
        "elements": d.get("elements") or [],
        "ip": d.get("ip", {}),
        "gaps": d.get("gaps") or [],
        "audience_doc": d.get("audience_doc", ""),
        "persona_doc": d.get("persona_doc", ""),
    }


def persona_md(acc, p, s, assets):
    cn = ACCOUNTS[acc]["cn"]
    forms_cn = " / ".join({"wechat-article": "公众号图文", "wechat-cards": "公众号贴图",
                            "toutiao": "头条图文", "xhs-cards": "小红书贴图"}[f] for f in ACCOUNTS[acc]["forms"])
    tracks = p.get("tracks") or []
    if isinstance(tracks, str):
        tracks = [tracks]
    lines = [
        f"# {cn} · 人设卡 v1",
        f"> 账号 id `{acc}`　平台 {ACCOUNTS[acc]['platform']}　形态 {forms_cn}",
        "> 冻结版本 v1（2026-12-10）。改口径请另存 `persona_v2.md`，不原地改；子 Agent 启动时比对末行 hash。",
        "",
        "## 一、写给谁",
    ]
    if p.get("audience"):
        lines.append(f"- 读者：{p['audience']}")
    if acc != "banshi" and s.get("audience_doc") and s.get("audience_doc").replace("，","、") != (p.get("audience") or "").replace("，","、"):
        lines.append(f"- 口径补充：{s['audience_doc']}")
    lines += ["", "## 二、我是谁", f"- 人设：{p.get('persona') or s.get('persona_doc')}"]
    if p.get("intro"):
        lines.append(f"- 自我介绍：{p['intro']}")
    if p.get("direction"):
        lines += ["", "## 三、写什么", f"- 主线：{p['direction']}"]
    if tracks:
        lines.append("- 内容线：" + "；".join(str(t) for t in tracks))
    if p.get("cadence"):
        lines.append(f"- 节奏：{p['cadence']}")
    lines += ["", "## 四、不写什么", "- 全局红线见 `_shared/rules/redlines.md`，禁用词见 `_shared/rules/banned-words.md`。"]
    if acc in REDLINE_PER_ACCOUNT:
        lines.append(f"- **本号最高优先**：{REDLINE_PER_ACCOUNT[acc]}")
    if p.get("note"):
        lines.append(f"- 备注：{p['note']}")
    lines += ["", "## 五、版式硬线（参数原件 `style/spec.json`）"]
    if s.get("layout_ready"):
        lines.append(f"- 状态：{s.get('layout_label')}")
        lines.append(f"- 画布：{s.get('canvas')}")
        lines.append(f"- 色板：纸 {s['palette'].get('paper')} / 墨 {s['palette'].get('ink')} / 强调 {s['palette'].get('accent')}")
        lines.append(f"- 字体：标题 {s['fonts'].get('title','')}；正文 {s['fonts'].get('body','')}")
        lines.append(f"- 字数下限：{s.get('min_words') or '未设'}；配图：≥{s.get('min_photos') or '未设'}")
        if s["strip"]["rule"]:
            lines.append(f"- 贴图：{s['strip']['rule']}（{s['strip']['min']}–{s['strip']['max']} 张）")
        if s.get("header"):
            lines.append(f"- 页眉页脚：{s['header']}")
    else:
        lines.append("- **还没立版式**：只用 `_shared/templates/templates.json` 的通用参数，交付前在 `style/spec.json` 的 gaps 里记一条缺口。")
    lines += ["", "## 六、素材", f"- 索引：`assets/INDEX.md`（{assets}）", "- 只用索引里的东西；缺图报缺，不拿别号的图凑。"]
    lines += ["", "## 七、交付物（一次派单交这些）",
              "- `main.md`（标题 3 选 1 + 正文）",
              "- `platforms/<形态>.md`，每个形态一份",
              "- `selfcheck.json`（按 `_shared/templates/selfcheck.json`）",
              "- `assets/` 本篇用图"]
    lines += ["", "## 八、当前缺口"]
    gaps = []
    if not s.get("layout_ready"):
        gaps.append("版式还没立（画布/配色/字体待定）")
    if not assets:
        gaps.append("素材索引为空")
    gaps.append("爆款结构卡暂无（先参考雷达候选的 fit/why，别凭手感）")
    for g in s.get("gaps") or []:
        gaps.append(str(g))
    if acc == "banshi":
        gaps.append("没有 profile.json（口径取自写文 SKILL.md，源见文末）")
    lines += [f"- {g}" for g in gaps] or ["- 无"]
    src = p.get("_source")
    h = hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:12]
    lines += ["", f"版本 hash：`{h}`", "---"]
    if src:
        lines.append(f"源：{src}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    a = ap.parse_args()
    detail = json.loads(DETAIL.read_text(encoding="utf-8")) if DETAIL.exists() else {"accounts": {}}
    for acc in ACCOUNTS:
        if a.only and acc != a.only:
            continue
        prof = {}
        pf = PROFILE_DIR / acc / "profile.json"
        if pf.exists():
            prof = json.loads(pf.read_text(encoding="utf-8"))
            prof["_source"] = str(pf.relative_to(ROOT))
        else:
            prof = dict(BANSHI)
            prof["_source"] = BANSHI["source"]
        if acc == "jiazhang10":      # 定位文档比 profile 新，整段覆盖
            prof.update({k: v for k, v in JZ.items() if k != "_source"})
            prof["_source"] = JZ["_source"]
        spec = spec_of(acc, detail, prof)
        if acc == "jiazhang10":     # 色值以 03-视觉与排版 v3 为准，detail 里的略旧
            spec["palette"] = {"paper": "#FDFBF7", "ink": "#2F4A3A", "accent": "#D89C30"}
            spec["strip"]["rule"] = "贴图 5–8 张（封面 1 + 内容 4–7），按内容定，不硬套固定张数（v3 密清单）"
            spec["gaps"] = (spec.get("gaps") or []) + ["色值按 03-视觉与排版 v3 覆盖，detail 旧值不用"]
        hits = [d for d in ASSET_DIRS if d.exists() and acc in d.name]
        n_assets = sum(count_files(d / acc) for d in ASSET_DIRS if (d / acc).exists())
        d = ACCOUNTS_DIR / acc
        (d / "style").mkdir(parents=True, exist_ok=True)
        (d / "assets").mkdir(parents=True, exist_ok=True)
        (d / "hits").mkdir(parents=True, exist_ok=True)
        (d / "issues").mkdir(parents=True, exist_ok=True)
        (d / "persona_v1.md").write_text(persona_md(acc, prof, spec, f"{n_assets} 个文件" if n_assets else "空"), encoding="utf-8")
        (d / "style" / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
        (d / "assets" / "INDEX.md").write_text(asset_index(acc, n_assets), encoding="utf-8")
        (d / "README.md").write_text(account_readme(acc), encoding="utf-8")
        (d / "hits" / "README.md").write_text(hits_readme(), encoding="utf-8")
        tpl = pathlib.Path(__file__).resolve().parent / "tpl" / "account_init.py"
        if tpl.exists():
            (d / "bin").mkdir(exist_ok=True)
            (d / "bin" / "init.py").write_text(tpl.read_text(encoding="utf-8"), encoding="utf-8")
        print(f"{acc:<12} 人设 → persona_v1.md | spec → style/spec.json | 素材 {n_assets}")


def asset_index(acc, n):
    lines = [f"# {ACCOUNTS[acc]['cn']} · 素材索引", "",
             "只登记位置和张数，不复制文件。子 Agent 用图前先看这里，**缺图报缺，不拿别号的图凑**。", ""]
    for d in ASSET_DIRS:
        sub = d / acc
        if sub.exists():
            k = count_files(sub)
            rel = str(sub).replace(str(ROOT) + "/", "")
            lines.append(f"- `{rel}`　{k} 个文件")
    if acc == "jiazhang10":
        lines.append("- `家长十分钟/assets/`　fonts / ip / stickers / bg（v3 视觉资产，56MB）")
    if n == 0:
        lines.append("- **暂无素材库**：先用 `_shared/assets/` 的公共底图；实拍图本期自己找，入 `assets/` 并在此登记。")
    lines += ["", "## 自己的在制图", "- 放在本篇目录 `assets/`，文件名 `01-描述.png`，别重名。"]
    return "\n".join(lines) + "\n"


def account_readme(acc):
    cn = ACCOUNTS[acc]["cn"]
    return "\n".join([
        f"# {cn}（{acc}）",
        "",
        "- `persona_v1.md`　唯一身份依据（冻结，别原地改）",
        "- `style/spec.json`　版式硬线（画布/配色/字体/字图下限/贴图规则）",
        "- `assets/INDEX.md`　素材索引（只指位置，不复制文件）",
        "- `hits/`　历史爆款结构卡（只写结构，不存全文）",
        "- `issues/`　在制稿：`<id>-<短名>/`，由 `bus.py claim` 建，**目录存在即视为被认领**",
        "- `bin/init.py`　自检/自举：`python3 bin/init.py`（只补本目录，别自己建期目录）",
        "",
        "写稿只写本目录；不改总线、不碰别号、不发布。",
    ]) + "\n"


def hits_readme():
    return "\n".join([
        "# 爆款结构卡",
        "一条一文件：`YYYY-MM-DD-作者-短名.md`，只写结构不存全文。",
        "",
        "八字段：标题 / 平台 / 账号 / 日期 / 信号（赞藏评） / 骨架（开头-中段-结尾怎么走） / 能借哪层 / 借了会缺什么。",
        "子 Agent 按索引检索，一次只取 2–3 条，不整库塞进上下文。",
    ]) + "\n"


if __name__ == "__main__":
    main()
