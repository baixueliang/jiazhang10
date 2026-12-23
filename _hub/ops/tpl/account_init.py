#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""账号目录自举 —— 只在本目录内读写，绝不碰别的号。

用法（进到自己的账号目录再跑）：
  python3 bin/init.py            # 缺什么补什么，并更新 .agent.json
  python3 bin/init.py --check    # 只体检，不改任何文件
  python3 bin/init.py --json     # 输出机器可读状态，给 Agent 解析

身份：环境变量 QFN_ACCOUNT 若设置，必须与本目录名一致，否则拒绝运行（防越权）。
"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # 账号目录，例如 accounts/adai
ACC = ROOT.name
CHECK = "--check" in sys.argv
AS_JSON = "--json" in sys.argv
ENV = (os.environ.get("QFN_ACCOUNT") or "").strip()
ISSUE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{3}-")


def die(msg, code=2):
    print(f"[init] {msg}")
    sys.exit(code)


if ENV and ENV != ACC:
    die(f"身份不符：QFN_ACCOUNT={ENV}，当前目录是 {ACC}，拒绝运行（只许操作自己的目录）")


def persona_hash():
    f = ROOT / "persona_v2.md"
    if not f.exists():
        f = ROOT / "persona_v1.md"
    if not f.exists():
        return ""
    m = re.search(r"版本 hash：`([0-9a-f]{12})`", f.read_text(encoding="utf-8"))
    return m.group(1) if m else ""


def read_spec():
    f = ROOT / "style" / "spec.json"
    if not f.exists():
        return {}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return {}


NEED_DIRS = ["issues", "hits", "assets", "bin"]
NEED_FILES = ["persona_v1.md", "style/spec.json", "assets/INDEX.md", "README.md"]

missing, made, warn = [], [], []
for d in NEED_DIRS:
    p = ROOT / d
    if p.is_dir():
        continue
    if CHECK:
        missing.append(d + "/")
    else:
        p.mkdir(parents=True, exist_ok=True)
        made.append(d + "/")

for f in NEED_FILES:
    if not (ROOT / f).exists():
        missing.append(f)

# 期目录体检：名字不合规的不删，只报
bad_issues = []
for p in (ROOT / "issues").iterdir() if (ROOT / "issues").is_dir() else []:
    if p.is_dir() and not ISSUE_RE.match(p.name):
        bad_issues.append(p.name)
if bad_issues:
    warn.append("issues/ 里有不合规目录名（应为 YYYY-MM-DD-NNN-短名）：" + "、".join(bad_issues[:5]))

h = persona_hash()
spec = read_spec()
state = {
    "schema": 1,
    "account": ACC,
    "display_name": spec.get("display_name", ""),
    "persona_hash": h,
    "forms": spec.get("forms", []),
    "layout_ready": bool(spec.get("layout_ready")),
    "ready": not missing and not bad_issues,
    "missing": missing,
    "warn": warn,
    "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
}

# 人设变了的提醒：旧 hash 存在 .agent.json 里
af = ROOT / ".agent.json"
prev = {}
if af.exists():
    try:
        prev = json.loads(af.read_text(encoding="utf-8"))
    except Exception:
        prev = {}
if prev.get("persona_hash") and h and prev["persona_hash"] != h:
    warn.append(f"人设已更新（{prev['persona_hash']} → {h}），重读 persona_v1.md 再动笔")
    state["persona_changed"] = True
else:
    state["persona_changed"] = False

if not CHECK:
    prev.update(state)
    prev["first_ready_at"] = prev.get("first_ready_at") or (state["checked_at"] if state["ready"] else "")
    af.write_text(json.dumps(prev, ensure_ascii=False, indent=2), encoding="utf-8")

if AS_JSON:
    print(json.dumps(state, ensure_ascii=False, indent=2))
else:
    print(f"[{ACC}] {'READY' if state['ready'] else '未就绪'}  人设 {h or '缺失'}  形态 {', '.join(state['forms']) or '未设'}")
    if made:
        print("  已补：" + " ".join(made))
    if missing:
        print("  仍缺：" + " ".join(missing))
    for w in warn:
        print("  注意：" + w)
    if not CHECK and state["ready"]:
        print("  下一步：等宿主派单（claim），不要自己建期目录、不要自己选题")

sys.exit(0 if state["ready"] else 1)
