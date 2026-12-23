#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""七号矩阵 · 脚本共用件：路径、账号表、CSV、状态机、日志。只用标准库。

一切状态改动都过 advance()，跳步直接拒绝；所有写 CSV 都先写 .tmp 再原子替换。
"""

import csv, json, os, re, sys, datetime
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]      # 自媒体/
SHARED = ROOT / "_shared"
HUB = ROOT / "_hub"
BUS = HUB / "bus"
LOGS = HUB / "logs"
OUTBOX = HUB / "outbox"
ARCHIVE = HUB / "archive"
ACCOUNTS_DIR = ROOT / "accounts"
REPORTS = ROOT / "平台" / "reports"             # 雷达产物（平台副本里的）

TOPICS = BUS / "topics.csv"
CANDIDATES = BUS / "candidates.csv"
QUEUE = BUS / "publish-queue.csv"
METRICS = BUS / "metrics.csv"

# 账号 id 与平台库（qingfenfa_next.accounts）一致，不信别的写法
ACCOUNTS = {
    "adai":       {"cn": "阿呆有办法",   "platform": "wechat",  "forms": ["wechat-article", "wechat-cards"]},
    "zhouling":   {"cn": "省事君",       "platform": "wechat",  "forms": ["wechat-article", "wechat-cards"]},
    "chengzhengyu": {"cn": "山海永相逢", "platform": "wechat",  "forms": ["wechat-article", "wechat-cards"]},
    "baixue":     {"cn": "本草有出处",   "platform": "wechat",  "forms": ["wechat-article", "wechat-cards"]},
    "zhangfang":  {"cn": "人情账房",     "platform": "wechat",  "forms": ["wechat-article", "wechat-cards"]},
    "banshi":     {"cn": "生活办事指南", "platform": "toutiao", "forms": ["toutiao"]},
    "jiazhang10": {"cn": "家长十分钟",   "platform": "xhs",     "forms": ["xhs-cards"]},
}
IDS = list(ACCOUNTS)

STATUSES = ["候选", "已选", "已派发", "写作中", "待审", "已审", "待发布", "已发布", "发布异常", "复盘", "已废"]
NEXT = {"候选": "已选", "已选": "已派发", "已派发": "写作中", "写作中": "待审",
        "待审": "已审", "已审": "待发布", "待发布": "已发布", "已发布": "复盘",
        "发布异常": "已发布"}
BACK = {"已选": "候选", "已派发": "已选", "写作中": "待审", "待审": "写作中", "复盘": "已发布"}

TOPIC_EXTRA = ["gate", "updated_at", "reason"]
CAND_EXTRA = ["cid", "pick", "added_at", "score"]


def today():
    return datetime.date.today().isoformat()


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def load(path, extra=()):
    if not path.exists():
        return list(extra), []
    with path.open(newline="", encoding="utf-8-sig") as f:
        raw = list(csv.reader(f))
    if not raw:
        return list(extra), []
    header = [h.strip() for h in raw[0] if h.strip()]
    for col in extra:
        if col not in header:
            header.append(col)
    rows = []
    for line in raw[1:]:
        if not any(str(x).strip() for x in line):
            continue
        line = list(line) + [""] * (len(header) - len(line))
        rows.append({header[i]: line[i] for i in range(len(header))})
    return header, rows


def save(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in header})
    os.replace(tmp, path)


def log(msg, level="INFO"):
    line = f"{now()} [{level}] {msg}"
    print(line, file=sys.stderr)
    LOGS.mkdir(parents=True, exist_ok=True)
    with (LOGS / f"ops-{today()}.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def advance(row, to, allow_back=False):
    cur = (row.get("status") or "").strip()
    if cur == to:
        return True
    if allow_back:
        if to not in (NEXT.get(cur), BACK.get(cur), "已废"):
            raise SystemExit(f"[状态机] 拒绝 {row.get('id','')}: {cur} → {to}")
    elif NEXT.get(cur) != to:
        raise SystemExit(f"[状态机] 拒绝 {row.get('id','')}: {cur or '空'} → {to}（只允许前进一步；回退请带 --back）")
    row["status"] = to
    row["updated_at"] = now()
    return True


FORMS = {"wechat-article": {"cn": "公众号图文", "need": "封面 2.35:1 + 1:1 各一；实拍/新图 ≥2"},
         "wechat-cards": {"cn": "公众号贴图", "need": "贴图 6–8 张 1080×1440；首张即封面"},
         "toutiao": {"cn": "头条图文", "need": "3 张不同配图；封面 16:9 ≥660×370"},
         "xhs-cards": {"cn": "小红书贴图", "need": "贴图 6–8 张 3:4；首图主体在上 75%"},
         "video": {"cn": "视频号", "need": "另出在 deliver/video/ 六样：成片.mp4（1080×1920 / 30fps）+ 封面.png（9:16 首帧）+ 封面-3x4.png（3:4 列表，两版分别构图）+ 发布文案.md（标题≤20 字 / 2 条备选 / 简介三句 / 5–6 标签）+ 分镜与配音稿.md + 验收.json（静帧≤25%、连续静止≤1.5s、帧差中位≥3）"}}
ALIAS = {"公众号图文": "wechat-article", "公众号贴图": "wechat-cards",
         "头条图文": "toutiao", "小红书贴图": "xhs-cards",
         "视频": "video", "视频号": "video"}


def forms_of(account, form_value=None):
    acc = ACCOUNTS[account]
    if form_value:
        out = []
        for x in re.split(r"[,，、/]", form_value):
            x = x.strip()
            if not x:
                continue
            f = ALIAS.get(x, x)
            if f in acc["forms"] and f not in out:
                out.append(f)
        if out:
            return out
    return acc["forms"]


def similar(a, b):
    return SequenceMatcher(None, a or "", b or "").ratio()


def slugify(text, fallback="t"):
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return s[:24].strip("-") or fallback


def weights():
    p = SHARED / "radar" / "radar-weights.json"
    try:
        return json.loads(p.read_text(encoding="utf-8")).get("score", {})
    except Exception:
        return {"match": 0.4, "writeable": 0.35, "freshness": 0.15, "novelty": 0.10}


def redline_hit(*texts):
    """返回命中的红线词；空列表 = 没撞。表在 _shared/rules/redlines.md 的 JSON 块里。"""
    p = SHARED / "rules" / "redlines.json"
    try:
        words = json.loads(p.read_text(encoding="utf-8")).get("keywords", [])
    except Exception:
        return []
    blob = " ".join(t or "" for t in texts)
    return [w for w in words if w in blob]
