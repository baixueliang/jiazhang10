#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""materialize.py —— 给某期抓原文、出拆解卡（大总管这侧的活）

用法：
    python3 _hub/ops/materialize.py --id 2026-12-10-006
读选题卡里的原文链接 → 抓正文 → 写 素材/原文.md + 素材/拆解卡.md（骨架）。

抓不到就写「原文不可达」并留空，不许编。抖音视频链接要视频解析（下一步接），
现在只标链接与标题，等大总管用解析工具补字幕。
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load, TOPICS, TOPIC_EXTRA


def strip_html(html):
    html = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", html, flags=re.I)
    html = re.sub(r"<(br|/p|/div|/li)[^>]*>", "\n", html, flags=re.I)
    html = re.sub(r"<[^>]+>", "", html)
    html = html.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    lines = [l.strip() for l in html.splitlines()]
    return "\n".join(l for l in lines if l)


def fetch(url):
    if not url:
        return None, "没给链接"
    if "douyin" in url or "iesdouyin" in url:
        return None, "抖音视频需解析字幕（下一步接），先按公开信息写"
    r = subprocess.run(["curl", "-sL", "-m", "20", "-A",
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36",
                        url], capture_output=True, text=True)
    if r.returncode != 0 or len(r.stdout) < 200:
        return None, "抓取失败或页面为空"
    return strip_html(r.stdout), None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    ap.add_argument("--asr", help="抖音等视频：把 ASR/字幕文本文件喂进来，直接落原文.md")
    a = ap.parse_args()
    header, rows = load(TOPICS, TOPIC_EXTRA)
    row = next((r for r in rows if r["id"] == a.id), None)
    if not row:
        raise SystemExit("总线上没有这期")
    d = (ROOT / row["file_path"]).parent
    card = (d / "选题卡.md").read_text(encoding="utf-8")
    m = re.search(r"原文链接：(\S+)", card)
    url = m.group(1) if m else ""
    if url in ("（探测时补）", ""):
        url = row.get("source_url", "")

    d.mkdir(parents=True, exist_ok=True)
    mat = d / "素材"
    mat.mkdir(exist_ok=True)
    if a.asr:
        text, why = open(a.asr, encoding='utf-8').read(), None
    else:
        text, why = fetch(url)
    if text:
        (mat / "原文.md").write_text(f"# 原文\n\n- 链接：{url}\n\n---\n\n{text[:20000]}\n", encoding="utf-8")
        print(f"原文已抓 {len(text)} 字 → {(mat / '原文.md').relative_to(ROOT)}")
    else:
        (mat / "原文.md").write_text(f"# 原文（不可达）\n\n- 链接：{url or '无'}\n- 原因：{why}\n\n"
                                     "> 账号端读到这段：先按上面的链接补抓正文并写回本文件；补抓不到就停手报「原文不可达」，不许凭标题编。\n",
                                     encoding="utf-8")
        print(f"原文不可达：{why}")

    dc = mat / "拆解卡.md"
    if not dc.exists():
        dc.write_text("\n".join([
            f"# 拆解卡 {a.id}",
            "",
            f"- 原文链接：{url or '无'}",
            "",
            "## 钩子（第一句原话，逐字抄）",
            "（从原文抄一句，不要自己编）",
            "",
            "## 开头三行在干什么",
            "（给结论 / 给场景 / 给数字 / 给冲突）",
            "",
            "## 段落骨架（它按什么顺序讲）",
            "1. …",
            "2. …",
            "3. …",
            "",
            "## 证据与数字（能搬的）",
            "（每条后面写出处：原文/官方口径/日期）",
            "",
            "## 可借哪层（结构 / 切入点 / 细节）",
            "…",
            "",
            "## 不能搬的",
            "- 地域/时效/个人经历/金额，原样搬会失真；原句、故事不搬",
            "",
            "## 同题不同（我们跟它差在哪）",
            "…",
            "",
            "> 先拆后写：以上填全再动笔。只借骨架，成稿至少换对象、场景、证据三处。",
        ]), encoding="utf-8")
        print(f"拆解卡骨架 → {dc.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
