#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bus.py — 七号矩阵总线。所有状态改动走这一个脚本，别手改 CSV 的 status。

子命令（对应 12 步流程）：
  import   --day 2026-12-09            雷达候选 → candidates.csv（候选）
  dispatch                             pick=1 的候选 → topics.csv（已选）
  gate     [--id ...|--all]            三查：红线 / 撞题 / 素材 → 已派发，不过退回候选
  init     [--account adai]           账号目录自举：补结构、写 .agent.json、报未就绪
  claim    --account adai [--json]     账号 Agent 领工单：建目录、写选题卡、写作中
  settle   --id 2026-12-10-001         查落盘与自检 → 待审
  review   --list | --id ... --verdict pass|fix|kill
  publish  plan | apply --file urls.csv
  collect  --unit u1 --views 1200 ...  T+3/T+7 回采 → 复盘
  check                                全表校验
  status                               一眼看卡在哪

用法示例：
  python3 _hub/ops/bus.py import --day 2026-12-09
  python3 _hub/ops/bus.py dispatch
  python3 _hub/ops/bus.py gate --all
  python3 _hub/ops/bus.py claim --account adai --json
"""

import argparse, json, re, sys, datetime, pathlib
from common import *

TOPIC_HEADER = ["id", "account", "platform", "form", "owner", "status", "claimed_at", "topic", "angle",
                "template_id", "file_path", "publish_url", "assets_need", "selfcheck", "verdict",
                "metrics", "gate", "updated_at", "reason"]
CAND_HEADER = ["cid", "topic", "source", "account", "angle", "window", "match", "writeable",
               "dup", "note", "pick", "added_at", "score"]
QUEUE_HEADER = ["unit_id", "issue_id", "account", "platform", "form", "file", "cover",
                "assets_ok", "layout_ok", "status", "publish_url", "published_at"]
METRIC_HEADER = ["issue_id", "unit_id", "platform", "views", "read_through", "saves",
                 "followers", "d3", "d7", "note"]


def cn_slug(text, n=10):
    s = re.sub(r"[^\w\u4e00-\u9fa5]+", "-", (text or "").strip())
    s = s.strip("-")[:n].strip("-")
    return s or "t"


def tier_score(t):
    return {"S": 4, "A": 3, "B": 2, "C": 1}.get(str(t or "").upper(), 0)


# ---------------------------------------------------------------- 01 导入
def cmd_import(a):
    day = a.day or today()
    src = REPORTS / f"{day}.candidates.json"
    if a.file:
        src = Path(a.file)
    if not src.exists():
        raise SystemExit(f"没找到候选池：{src}（先跑雷达，或用 --file 指一个 json）")
    data = json.loads(src.read_text(encoding="utf-8"))
    header, rows = load(CANDIDATES, CAND_EXTRA + CAND_HEADER[:1])
    known = [r.get("topic", "") for r in rows]
    added = 0
    for acc, items in (data.get("accounts") or {}).items():
        if acc not in ACCOUNTS:
            log(f"跳过未知账号 {acc}", "WARN")
            continue
        for i, it in enumerate(items or [], 1):
            title = (it.get("title") or "").strip()
            if not title:
                continue
            if any(similar(title, k) >= 0.85 for k in known):
                continue
            fit = it.get("fit") or {}
            rows.append({
                "cid": f"{day}-{acc}-{i}",
                "topic": title,
                "source": it.get("source") or it.get("platform") or "",
                "account": acc,
                "angle": (fit.get("verdict") or "") + ("：" + fit.get("why") if fit.get("why") else "")
                          or it.get("shape") or "",
                "window": it.get("tier") or "",
                "match": str(it.get("score") or tier_score(it.get("tier"))) ,
                "writeable": "有" if (it.get("pain", {}) or {}).get("score", 0) >= 2 else "待核",
                "dup": str(it.get("repeat") or ""),
                "note": (it.get("reason") or "")[:60],
                "pick": "",
                "added_at": now(),
                "score": str(tier_score(it.get("tier"))),
            })
            known.append(title)
            added += 1
    save(CANDIDATES, CAND_HEADER, rows)
    log(f"导入 {added} 条候选（池 {len(rows)} 条）")


# ---------------------------------------------------------------- 02 入表
def cmd_dispatch(a):
    _, cands = load(CANDIDATES, CAND_EXTRA)
    header, rows = load(TOPICS, TOPIC_EXTRA)
    picked = [c for c in cands if str(c.get("pick", "")).strip().lower() in ("1", "是", "y", "yes", "true")]
    if not picked:
        log("没有 pick=1 的候选。先在 _hub/bus/candidates.csv 里给要用的行填 1", "WARN")
        return
    made = 0
    for c in picked:
        acc = c["account"]
        if acc not in ACCOUNTS:
            log(f"跳过：账号 {acc} 不在册", "WARN"); continue
        if any(r.get("account") == acc and similar(r.get("topic", ""), c["topic"]) >= 0.85 for r in rows):
            log(f"跳过重复：{c['topic'][:24]}", "WARN"); continue
        day = today()      # 期号用生产日，不用候选池日期；来源记在 reason 里
        n = len([r for r in rows if r.get("id", "").startswith(day + "-")]) + 1
        tid = f"{day}-{n:03d}"
        fs = forms_of(acc, None)
        path = f"accounts/{acc}/issues/{tid}-{cn_slug(c['topic'])}/main.md"
        rows.append({
            "id": tid, "account": acc, "platform": ACCOUNTS[acc]["platform"],
            "form": ",".join(fs), "owner": acc, "status": "已选", "claimed_at": "",
            "topic": c["topic"], "angle": c.get("angle", ""), "template_id": ",".join(fs),
            "file_path": path, "publish_url": "",
            "assets_need": " ｜ ".join(FORMS[f]["need"] for f in fs),
            "selfcheck": "", "verdict": "", "metrics": "", "gate": "未查", "updated_at": now(),
            "reason": f"来源 {c.get('cid','')}",
        })
        made += 1
    c_header, _ = load(CANDIDATES, CAND_EXTRA)
    for c in picked:
        c["pick"] = "2"      # 已入表，避免重复入
    save(CANDIDATES, c_header or CAND_HEADER, cands)
    save(TOPICS, TOPIC_HEADER, rows)
    log(f"入表 {made} 条（已选）")


# ---------------------------------------------------------------- 03 闸门
def cmd_gate(a):
    header, rows = load(TOPICS, TOPIC_EXTRA)
    todo = [r for r in rows if r.get("status") == "已选" and (a.all or not a.id or r["id"] == a.id)]
    if not todo:
        log("没有待过闸的「已选」行", "WARN"); return
    decided = [r for r in rows if r.get("status") in ("已审", "待发布", "已发布", "复盘")]
    for r in todo:
        bad = []
        hits = redline_hit(r.get("topic"), r.get("angle"))
        if hits:
            bad.append("红线词：" + "、".join(hits))
        if not str(r.get("assets_need") or "").strip():
            bad.append("素材需求为空")
        if r.get("account") not in ACCOUNTS:
            bad.append("账号不在册")
        near = [d["topic"] for d in decided if d.get("account") == r.get("account")
                and similar(d.get("topic", ""), r.get("topic", "")) >= 0.6]
        if near:
            bad.append("撞历史：" + near[0][:20])
        if bad:
            r["gate"] = "fail：" + "；".join(bad)
            r["reason"] = r["gate"]
            advance(r, "候选", allow_back=True)
            log(f"打回 {r['id']}：{r['gate']}", "WARN")
        else:
            r["gate"] = "pass"
            advance(r, "已派发")
            log(f"放行 {r['id']} → 已派发")
    save(TOPICS, TOPIC_HEADER, rows)


# ---------------------------------------------------------------- 04 认领
def workorder(r):
    fs = forms_of(r["account"], r.get("form"))
    return {
        "id": r["id"], "account": r["account"], "account_cn": ACCOUNTS[r["account"]]["cn"],
        "topic": r.get("topic", ""), "angle": r.get("angle", ""),
        "forms": [{"id": f, "cn": FORMS[f]["cn"], "need": FORMS[f]["need"]} for f in fs],
        "assets_need": r.get("assets_need", ""),
        "dir": str((ROOT / r["file_path"]).parent.relative_to(ROOT)),
        "files": {"main": "main.md", "platforms": "platforms/", "assets": "assets/",
                  "selfcheck": "selfcheck.json", "card": "选题卡.md"},
        "read": {"persona": f"accounts/{r['account']}/persona_v1.md",
                 "style": f"accounts/{r['account']}/style/spec.json",
                 "assets_index": f"accounts/{r['account']}/assets/INDEX.md",
                 "template": "_shared/templates/templates.json",
                 "redlines": "_shared/rules/redlines.md",
                 "banned": "_shared/rules/banned-words.md"},
        "deadline": "当天；写不完就报卡点，不要自己缩水交付",
    }


def ensure_account_dir(acc, quiet=False):
    """账号目录自愈：bin/init.py 在就补它；.agent.json 缺就跑一次（幂等）。"""
    import shutil, subprocess
    d = ROOT / "accounts" / acc
    if not d.is_dir():
        log(f"账号目录不存在：{d.relative_to(ROOT)}", "WARN"); return False
    tpl = pathlib.Path(__file__).resolve().parent / "tpl" / "account_init.py"
    ini = d / "bin" / "init.py"
    if not ini.exists() and tpl.exists():
        (d / "bin").mkdir(exist_ok=True); shutil.copyfile(tpl, ini); ini.chmod(0o755)
    if not ini.exists():
        return False
    if not (d / ".agent.json").exists() or not quiet:
        r = subprocess.run([sys.executable, "bin/init.py"], cwd=str(d),
                           env={**__import__("os").environ, "QFN_ACCOUNT": acc},
                           capture_output=True, text=True)
        if not quiet:
            for line in (r.stdout or "").strip().splitlines():
                print("  " + line)
        if r.returncode != 0:
            log(f"{acc} 目录未就绪，先处理 init.py 的输出", "WARN"); return False
    return True


def cmd_init(a):
    accs = [a.account] if a.account else list(ACCOUNTS.keys())
    bad = 0
    for acc in accs:
        print(f"[{acc}] {ACCOUNTS[acc]['cn']}")
        if not ensure_account_dir(acc):
            bad += 1
    print()
    print("全部就绪" if not bad else f"{bad} 个号还有缺口，看上面输出")



def cmd_prepare(a):
    """把「已派发」的期落成磁盘：建目录 + 写选题卡，状态转「写作中」。"""
    header, rows = load(TOPICS, TOPIC_EXTRA)
    picked = [r for r in rows if r.get("status") == "已派发"]
    if a.account:
        picked = [r for r in picked if r["account"] == a.account]
    if not picked:
        print("没有「已派发」的期，先 dispatch / gate"); return
    for r in picked:
        acc, iid = r["account"], r["id"]
        short = re.sub(r"[^0-9A-Za-z\u4e00-\u9fa5]+", "-", r.get("short") or iid.split("-")[-1])[:18]
        fp = r.get("file_path") or ""
        d = (ROOT / fp).parent if fp else (ROOT / "accounts" / acc / "issues" / f"{iid}-{short}")
        (d / "platforms").mkdir(parents=True, exist_ok=True)
        (d / "assets").mkdir(parents=True, exist_ok=True)
        (d / "素材").mkdir(parents=True, exist_ok=True)
        card = d / "选题卡.md"
        if not card.exists():
            card.write_text("\n".join([
                f"# 选题卡 {iid} · {ACCOUNTS[acc]['cn']}",
                "",
                f"- 题目：{r.get('topic','')}",
                f"- 角度：{r.get('angle','')}",
                f"- 形态：{' / '.join(FORMS[f]['cn'] for f in (r.get('form') or '').split(',') if f in FORMS)}",
                f"- 字数下限：{r.get('min_words','')}",
                f"- 出处分：{r.get('source','')}",
                f"- 原文链接：{r.get('source_url','') or '（探测时补）'}",
                "- 原文与拆解：`素材/` 下（原文.md = 链接或抓到的正文/字幕；拆解卡.md = 钩子/结构/证据/收尾）",
                "",
                "## 动手前先读（先拆后写）",
                "- `素材/原文.md`：只有链接就先按链接补抓正文、写回本文件；抓不到就报「原文不可达」，别凭标题编",
                "- `素材/拆解卡.md`：空着就先拆原文——钩子句、结构骨架、证据数字、不能搬的口径，填完再写稿",
                "",
                "## 底线（子 Agent 只读）",
                "- 口吻与禁区：persona_v1.md",
                "- 画布配色字数图数：style/spec.json",
                "- 红线：_shared/rules/redlines.md；禁用词：_shared/rules/banned-words.md",
                "- 查不到出处的数字/政策：停手报「待核」，不许编",
                "",
                "## 落盘（三件）",
                "main.md / platforms/<形态>.md / selfcheck.json",
            ]), encoding="utf-8")
        orig = d / "素材" / "原文.md"
        if not orig.exists():
            url = r.get("source_url", "")
            orig.write_text("\n".join([
                f"# 原文（待抓）· {iid}",
                "",
                f"- 原文链接：{url or '（无）'}",
                "- 抓取状态：待主Agent抓正文；账号端开工时如仍只有链接，先补抓并写回本文件",
                "",
                "> 只认链接或抓到的正文，不许凭标题编。抓到正文后把下面替换成正文，并写明抓取时间。",
            ]), encoding="utf-8")
        r["status"] = "写作中"
        r["file_path"] = str(d.relative_to(ROOT) / "main.md")
        r["updated_at"] = now()
        print(f"准备 {iid} {ACCOUNTS[acc]['cn']} → {d.relative_to(ROOT)}")
    save(TOPICS, header, rows)
    log(f"prepare {len(picked)} 期")

def cmd_claim(a):
    header, rows = load(TOPICS, TOPIC_EXTRA)
    got = []
    for r in rows:
        if r.get("status") != "已派发":
            continue
        if a.id and r["id"] != a.id:
            continue
        if a.account and r.get("owner") != a.account:
            continue
        if str(r.get("claimed_at") or "").strip():
            log(f"跳过 {r['id']}：已认领于 {r['claimed_at']}", "WARN"); continue
        issue_dir = (ROOT / r["file_path"]).parent
        if issue_dir.exists() and any(issue_dir.iterdir()):
            log(f"跳过 {r['id']}：目录已有内容（视为被占）", "WARN"); continue
        if not a.dry_run:
            ensure_account_dir(r["account"], quiet=not a.json)
            r["claimed_at"] = now()
            issue_dir.mkdir(parents=True, exist_ok=True)
            (issue_dir / "platforms").mkdir(exist_ok=True)
            (issue_dir / "assets").mkdir(exist_ok=True)
            (issue_dir / "选题卡.md").write_text(brief(r), encoding="utf-8")
            advance(r, "写作中")
        got.append(r)
        if not a.json:
            print(f"领到 {r['id']}  {r.get('topic','')[:30]}")
            print(f"  目录 {issue_dir.relative_to(ROOT)}")
    if not a.dry_run:
        save(TOPICS, TOPIC_HEADER, rows)
    if a.json:
        print(json.dumps([workorder(r) for r in got], ensure_ascii=False, indent=2))
    elif not got:
        log("没有可领的任务", "WARN")


def brief(r):
    fs = forms_of(r["account"], r.get("form"))
    lines = [
        f"# 选题卡 {r['id']}",
        f"- 账号：{ACCOUNTS[r['account']]['cn']}（{r['account']}）",
        f"- 形态：{' / '.join(FORMS[f]['cn'] for f in fs)}",
        f"- 题目：{r.get('topic','')}",
        f"- 角度：{r.get('angle','')}",
        f"- 素材需求：{r.get('assets_need','')}",
        "",
        "## 交付清单",
        "- `main.md`：主稿（标题 3 条备选 + 正文）",
        "- `platforms/`：每个形态一份，文件名 = 形态 id（wechat-article.md / wechat-cards.md / toutiao.md / xhs-cards.md）",
        "- `selfcheck.json`：按 `_shared/templates/selfcheck.json` 填，`pass` 必须为 true 才能进待审",
        "- `assets/`：本篇用到的图，原图放这里",
        "",
        "## 必读",
        f"- accounts/{r['account']}/persona_v1.md",
        f"- accounts/{r['account']}/style/spec.json",
        f"- accounts/{r['account']}/assets/INDEX.md",
        "- _shared/templates/templates.json",
        "- _shared/rules/redlines.md",
        "- _shared/rules/banned-words.md",
        "",
        "只写本目录。不改总线、不碰别号、不发布。",
    ]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- 05 落盘
def cmd_settle(a):
    header, rows = load(TOPICS, TOPIC_EXTRA)
    todo = [r for r in rows if a.all or r["id"] == a.id]
    todo = [r for r in todo if r.get("status") == "写作中"]
    if not todo:
        raise SystemExit("没有「写作中」的行可结算")
    blocked = 0
    for r in todo:
        if not str(r["file_path"]).startswith(f"accounts/{r['account']}/"):
            log(f"[越界] {r['id']} 的 file_path 不在 accounts/{r['account']}/ 下，拒绝结算", "ERROR")
            blocked += 1
            continue
        d = (ROOT / r["file_path"]).parent
        miss = []
        if not (d / "main.md").exists():
            miss.append("main.md")
        pdir = d / "platforms"
        if not pdir.exists() or not any(pdir.glob("*.md")) and not any(pdir.glob("*.html")):
            miss.append("platforms/ 下没有形态文件")
        sc = {}
        scp = d / "selfcheck.json"
        if not scp.exists():
            miss.append("selfcheck.json")
        else:
            try:
                sc = json.loads(scp.read_text(encoding="utf-8"))
            except Exception as e:
                miss.append(f"selfcheck.json 读不了（{e}）")
        if not miss and not sc.get("pass"):
            miss.append("selfcheck.pass 不是 true")
        if miss:
            log(f"{r['id']} 不能结算：" + "；".join(miss), "WARN")
            print(f"缺：{'；'.join(miss)}")
            continue
        r["selfcheck"] = json.dumps({k: sc.get(k) for k in ("pass", "score", "red", "note") if k in sc},
                                    ensure_ascii=False)
        advance(r, "待审")
        log(f"{r['id']} → 待审（自检 {sc.get('score','-')}）")
    save(TOPICS, TOPIC_HEADER, rows)
    if blocked:
        raise SystemExit(f"{blocked} 条越界，已跳过（不许写到别人的目录）")


# ---------------------------------------------------------------- 06 终审
def cmd_review(a):
    header, rows = load(TOPICS, TOPIC_EXTRA)
    if a.list or not a.id:
        todo = [r for r in rows if r.get("status") == "待审"]
        if not todo:
            print("没有待审的稿子")
        for r in todo:
            print(f"{r['id']}  {ACCOUNTS[r['account']]['cn']:<8} {r['topic'][:26]:<28} 自检 {r.get('selfcheck') or '-'}")
        return
    row = next((r for r in rows if r["id"] == a.id), None)
    if not row:
        raise SystemExit(f"没有 {a.id}")
    if a.verdict == "pass":
        row["verdict"] = "pass" + ("：" + a.note if a.note else "")
        advance(row, "已审")
        log(f"{a.id} → 已审")
    elif a.verdict == "fix":
        row["verdict"] = "fix：" + (a.note or "")
        row["reason"] = a.note or ""
        advance(row, "写作中", allow_back=True)
        log(f"{a.id} 退回写作中：{a.note}", "WARN")
    elif a.verdict == "kill":
        row["verdict"] = "kill：" + (a.note or "")
        advance(row, "已废", allow_back=True)
        log(f"{a.id} 废稿：{a.note}", "WARN")
    else:
        raise SystemExit("--verdict 只能是 pass / fix / kill")
    save(TOPICS, TOPIC_HEADER, rows)


# ---------------------------------------------------------------- 07 发布
def cmd_publish(a):
    if a.action == "plan":
        header, rows = load(TOPICS, TOPIC_EXTRA)
        todo = [r for r in rows if r.get("status") == "已审"]
        if not todo:
            print("没有已审待发布的稿子"); return
        q_header, q = load(QUEUE)
        have = {x["unit_id"] for x in q}
        out = []
        for r in todo:
            d = (ROOT / r["file_path"]).parent
            for f in forms_of(r["account"], r.get("form")):
                unit = f"{r['id']}-{f}"
                pf = d / "platforms" / f"{f}.md"
                cover = (d / "assets") if (d / "assets").exists() else d
                ok = "有" if pf.exists() else "缺"
                if unit not in have:
                    q.append({"unit_id": unit, "issue_id": r["id"], "account": r["account"],
                              "platform": ACCOUNTS[r["account"]]["platform"], "form": f,
                              "file": str(pf.relative_to(ROOT)) if pf.exists() else "",
                              "cover": str(cover.relative_to(ROOT)), "assets_ok": "",
                              "layout_ok": "", "status": "待发", "publish_url": "", "published_at": ""})
                out.append((unit, r["topic"], ok))
        for r in todo:
            advance(r, "待发布")
        save(TOPICS, TOPIC_HEADER, rows)
        save(QUEUE, QUEUE_HEADER, q)
        print("发布清单（每单元一行；file=缺 的先修再发）")
        for unit, topic, ok in out:
            print(f"  {unit:<44} {topic[:24]:<26} file:{ok}")
        print(f"\n写好后执行：python3 _hub/ops/bus.py publish apply --file urls.csv（列：unit_id,publish_url）")
        return
    # apply
    if not a.file:
        raise SystemExit("apply 需要 --file urls.csv（unit_id,publish_url）")
    import csv as _csv
    with open(a.file, newline="", encoding="utf-8-sig") as f:
        for rec in _csv.DictReader(f):
            uid = (rec.get("unit_id") or "").strip()
            url = (rec.get("publish_url") or "").strip()
            if not uid or not url:
                continue
            q_header, q = load(QUEUE)
            for x in q:
                if x["unit_id"] == uid:
                    x["status"] = "已发布"; x["publish_url"] = url; x["published_at"] = now()
            save(QUEUE, QUEUE_HEADER, q)
            t_header, ts = load(TOPICS, TOPIC_EXTRA)
            m = re.match(r"^(\d{4}-\d{2}-\d{2}-\d{3})-", uid)
            tid = m.group(1) if m else ""
            for t in ts:
                if t["id"] != tid:
                    continue
                units = [y for y in q if y["issue_id"] == t["id"]]
                if units and all(y["status"] == "已发布" for y in units):
                    t["publish_url"] = url
                    advance(t, "已发布")
            save(TOPICS, TOPIC_HEADER, ts)
            log(f"回写 {uid} → {url}")


# ---------------------------------------------------------------- 08 回采
def cmd_collect(a):
    if not a.unit and not a.id:
        raise SystemExit("给 --unit 或 --id")
    m_header, ms = load(METRICS)
    ms.append({"issue_id": a.id or "", "unit_id": a.unit or "", "platform": a.platform or "",
               "views": str(a.views or ""), "read_through": str(a.read3 or ""), "saves": str(a.saves or ""),
               "followers": str(a.followers or ""), "d3": a.d3 or "", "d7": a.d7 or "", "note": a.note or ""})
    save(METRICS, METRIC_HEADER, ms)
    if a.id and a.d7:
        t_header, ts = load(TOPICS, TOPIC_EXTRA)
        for t in ts:
            if t["id"] == a.id and t.get("status") == "已发布":
                t["metrics"] = f"d3={a.d3 or '-'} d7={a.d7 or '-'}"
                advance(t, "复盘")
        save(TOPICS, TOPIC_HEADER, ts)
    log(f"回采记录 {a.unit or a.id}")


# ---------------------------------------------------------------- 09 校验
def cmd_check(a):
    _, rows = load(TOPICS, TOPIC_EXTRA)
    bad = []
    seen = set()
    for r in rows:
        rid = r.get("id", "")
        if not rid:
            bad.append("有空 id 的行"); continue
        if rid in seen:
            bad.append(f"{rid} 重复")
        seen.add(rid)
        if r.get("account") not in ACCOUNTS:
            bad.append(f"{rid} 账号不在册：{r.get('account')}")
        if r.get("owner") != r.get("account"):
            bad.append(f"{rid} owner≠account")
        if r.get("status") not in STATUSES:
            bad.append(f"{rid} 状态非法：{r.get('status')}")
        if r.get("status") in ("写作中", "待审", "已审") and not r.get("claimed_at"):
            bad.append(f"{rid} 没有 claimed_at")
        if r.get("status") in ("待审", "已审") and not r.get("selfcheck"):
            bad.append(f"{rid} 没有自检记录")
        d = (ROOT / r.get("file_path", "")).parent
        if r.get("status") in ("写作中", "待审", "已审") and not d.exists():
            bad.append(f"{rid} 目录不存在：{d}")
    print(f"行 {len(rows)}，问题 {len(bad)}")
    for b in bad:
        print("  ✗", b)
    if not bad:
        print("  ✓ 全过")


def cmd_status(a):
    _, rows = load(TOPICS, TOPIC_EXTRA)
    cnt = {}
    for r in rows:
        cnt[r.get("status", "")] = cnt.get(r.get("status", ""), 0) + 1
    print("总线状态：", "  ".join(f"{k} {v}" for k, v in sorted(cnt.items(), key=lambda x: -x[1])) or "空")
    hint = {
        "候选": "→ 去 candidates.csv 填 pick=1，再 dispatch",
        "已选": "→ gate 过闸",
        "已派发": "→ 子 Agent claim 领走",
        "写作中": "→ 等 Agent 落盘，或催",
        "待审": "→ 你 review（先看自检）",
        "已审": "→ publish plan 出清单",
        "待发布": "→ 你点确认，publish apply",
        "已发布": "→ T+3 / T+7 回采",
        "发布异常": "→ 查链接，重试一次",
    }
    for s, h in hint.items():
        if cnt.get(s):
            print(f"  {s} {cnt[s]} 条 {h}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("import"); p.add_argument("--day"); p.add_argument("--file"); p.set_defaults(fn=cmd_import)
    p = sub.add_parser("dispatch"); p.set_defaults(fn=cmd_dispatch)
    p = sub.add_parser("gate"); p.add_argument("--id"); p.add_argument("--all", action="store_true"); p.set_defaults(fn=cmd_gate)
    p = sub.add_parser("prepare"); p.add_argument("--account"); p.add_argument("--all", action="store_true"); p.set_defaults(fn=cmd_prepare)
    p = sub.add_parser("claim"); p.add_argument("--account"); p.add_argument("--id")
    p.add_argument("--json", action="store_true"); p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_claim)
    p = sub.add_parser("settle"); p.add_argument("--id"); p.add_argument("--all", action="store_true"); p.set_defaults(fn=cmd_settle)
    p = sub.add_parser("review"); p.add_argument("--list", action="store_true"); p.add_argument("--id")
    p.add_argument("--verdict", choices=["pass", "fix", "kill"]); p.add_argument("--note"); p.set_defaults(fn=cmd_review)
    p = sub.add_parser("publish"); p.add_argument("action", choices=["plan", "apply"]); p.add_argument("--file"); p.set_defaults(fn=cmd_publish)
    p = sub.add_parser("collect"); p.add_argument("--unit"); p.add_argument("--id"); p.add_argument("--platform")
    p.add_argument("--views"); p.add_argument("--read3"); p.add_argument("--saves"); p.add_argument("--followers")
    p.add_argument("--d3"); p.add_argument("--d7"); p.add_argument("--note"); p.set_defaults(fn=cmd_collect)
    p = sub.add_parser("init"); p.add_argument("--account"); p.set_defaults(fn=cmd_init)
    p = sub.add_parser("check"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("status"); p.set_defaults(fn=cmd_status)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
