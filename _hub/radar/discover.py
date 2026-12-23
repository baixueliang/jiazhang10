"""雷达 · 源自检与扩容。

两件事：
1) 每天把源清单里的地址挨个敲一遍，把"还活着、能拿到几条"写回 status——源会死，
   死的源不许静默留在清单里冒充活的。
2) 源不够用的时候（周日复盘）用 --grow 去找新源候选：搜 GitHub 上的聚合类项目、
   探一批公开榜单，把"能拿到 ≥5 条"的挑出来，等人点头再入册。

规范：只探不采的源 adapter 留空；探到条目为 0 视为不可用。
"""
from __future__ import annotations

import argparse
import datetime as dt
import inspect
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

import sources

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
REG = HERE / "sources_registry.json"
UA = {"User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                     "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")}


def _get(url: str, timeout: int = 12) -> bytes:
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()


def count_items(raw: bytes, kind: str) -> int:
    """只数"有几条"，不解析内容——探针不需要懂业务。"""
    if kind == "rss":
        return len(re.findall(rb"<item[ >]|<entry[ >]", raw))
    try:
        data = json.loads(raw)
    except Exception:                                  # noqa: BLE001
        return 0
    # 结构千奇百怪（data.cards[].content[].content[] 这种），所以深挖找最长的那串
    def longest(node, depth=0):
        if depth > 6:
            return 0
        if isinstance(node, list):
            inner = max((longest(x, depth + 1) for x in node), default=0)
            return max(len(node), inner)
        if isinstance(node, dict):
            return max((longest(v, depth + 1) for v in node.values()), default=0)
        return 0

    return longest(data)


def probe(name: str, url: str, kind: str) -> dict:
    t0 = time.time()
    try:
        raw = _get(url)
        n = count_items(raw, kind)
        ok = n >= 5
        return {"ok": ok, "items": n, "latency": round(time.time() - t0, 1),
                "note": "" if ok else "只拿到不到 5 条"}
    except Exception as e:                              # noqa: BLE001
        return {"ok": False, "items": 0, "latency": round(time.time() - t0, 1),
                "note": f"{type(e).__name__}: {str(e)[:60]}"}


AUTO_HINTS = ("TypeError", "HTTPError", "URLError", "TimeoutError", "socket.timeout",
              "只拿到不到 5 条")

# 适配器缺省参数怎么补：按参数名给值，不靠 adapter 名单硬编码
FILL = {"url": "url", "link": "url", "feed": "url",
        "keyword": "民生政策", "kw": "民生政策", "q": "民生政策",
        "query": "民生政策", "word": "民生政策", "limit": 6}


def _looks_auto(note: str) -> bool:
    return any(h in note for h in AUTO_HINTS)


def _fill_args(fn, s: dict) -> list:
    """只补必填位置参数；有默认值的一律不传，免得改坏采集口径。"""
    args = []
    for p in inspect.signature(fn).parameters.values():
        if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD) or p.default is not p.empty:
            continue
        v = FILL.get(p.name)
        if v is None:
            raise TypeError(f"{fn.__name__}() 需要参数 {p.name}，清单里没给对应值")
        args.append(s["url"] if v == "url" else v)
    return args


def self_check() -> Path:
    """挨个敲一遍，回写 registry，出一张人看的表。"""
    reg = json.loads(REG.read_text(encoding="utf-8"))
    day = dt.date.today().isoformat()
    lines = [f"# 源状态 · {day}", "",
             "每天自检一次。`拿到条数 < 5` 或报错的源，当天不参与采集。", "",
             "| 源 | 给哪门课 | 状态 | 条数 | 耗时 | 备注 |", "|---|---|---|---|---|---|"]
    for s in reg["sources"]:
        if s.get("adapter") and hasattr(sources, s["adapter"]):
            # 走采集器本身：带 cookie、带 Referer，探针才跟真实采集一个口径
            t0 = time.time()
            try:
                fn = getattr(sources, s["adapter"])
                n = len(fn(*_fill_args(fn, s)))
                empty_ok = bool(s.get("empty_ok"))
                if n >= 5:
                    r = {"ok": True, "items": n, "latency": round(time.time() - t0, 1), "note": ""}
                elif empty_ok and n == 0:
                    # 这类源本来就是「有就报、没有就是 0」——0 条说明链路通、当前无内容
                    r = {"ok": True, "items": 0, "latency": round(time.time() - t0, 1),
                         "note": "链路通，当前无内容（正常）"}
                else:
                    r = {"ok": False, "items": n, "latency": round(time.time() - t0, 1),
                         "note": "只拿到不到 5 条（cookie 过期？）"}
            except Exception as e:                  # noqa: BLE001
                r = {"ok": False, "items": 0, "latency": round(time.time() - t0, 1),
                     "note": f"{type(e).__name__}: {str(e)[:60]}"}
        else:
            url = s["url"].replace("{kw}", urllib.parse.quote("民生政策"))
            r = probe(s["name"], url, s["kind"])
        st = s["status"]
        # 老数据里故障备注写在 note 上，会永久挂着——迁移到 note_auto，note 只留人写的
        if not st.get("note_auto") and _looks_auto(st.get("note", "")):
            st["note_auto"] = st.pop("note", "")
        if r["ok"]:
            st["last_ok"] = day
            st["items"] = r["items"]
            st["latency"] = r["latency"]
            st["note_auto"] = ""                     # 通了就把上一轮的故障清掉
            if st.get("empty_ok") and r["items"] == 0:
                st["note_auto"] = "链路通，当前无内容（正常）"
        else:
            st["items"] = 0
            st["note_auto"] = r["note"]
        flag = "通" if r["ok"] else "挂"
        shown = st.get("note_auto") or st.get("note", "")
        lines.append(f"| {s['name']} | {s['course']} | {flag} | {r['items']} | {r['latency']}s | {shown} |")
        print(f"[{'ok ' if r['ok'] else 'bad'}] {s['name']:18} {r['items']:>4} 条  {r['latency']}s  {shown}")
    REG.write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
    out = ROOT / "knowledge" / "bench" / "源状态.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


GROW_QUERIES = [
    "rsshub created:>{since} stars:>200",
    "news aggregator rss created:>{since} stars:>100",
]

PROBE_POOL = {
    "36氪": ("https://36kr.com/feed", "rss"),
    "虎嗅": ("https://www.huxiu.com/rss/0.xml", "rss"),
    "少数派": ("https://sspai.com/feed", "rss"),
    "阮一峰周刊": ("https://feeds.feedburner.com/ruanyifeng", "rss"),
    "界面新闻": ("https://a.jiemian.com/index.php?m=article&a=rss", "rss"),
    "果壳": ("https://www.guokr.com/rss/", "rss"),
    "知乎日报": ("https://www.zhihu.com/rss", "rss"),
    "百度新闻RSS": ("https://news.baidu.com/ns?word=%E6%B0%91%E7%94%9F&tn=newsrss&sr=0&cl=2&rn=20&ct=0", "rss"),
}


def grow() -> Path:
    """找新源。只列候选，不自动入册——入册要人点头，因为源的质量只有人看得出来。"""
    day = dt.date.today().isoformat()
    since = (dt.date.today() - dt.timedelta(days=120)).isoformat()
    lines = [f"# 新源候选 · {day}", "",
             "自动探出来的，**没有自动入册**。要收哪个跟我说，我把它写进 `sources_registry.json` 并跑一次自检。", "",
             "## 一、现成 RSS 能不能用", "", "| 站 | 状态 | 条数 |", "|---|---|---|"]
    alive = []
    for name, (url, kind) in PROBE_POOL.items():
        r = probe(name, url, kind)
        lines.append(f"| {name} | {'通' if r['ok'] else '挂'} | {r['items']} |")
        if r["ok"]:
            alive.append(f"{name}（{url}）")
    lines += ["", "## 二、聚合类开源项目（它们的 README 常列几十个源）", ""]
    for q in GROW_QUERIES:
        u = ("https://api.github.com/search/repositories?q="
             + urllib.parse.quote(q.replace("{since}", since)) + "&sort=stars&per_page=3")
        try:
            for it in json.loads(_get(u)).get("items", []):
                lines.append(f"- [{it['full_name']}]({it['html_url']}) ★{it['stargazers_count']} — "
                             f"{(it.get('description') or '')[:80]}")
        except Exception as e:                          # noqa: BLE001
            lines.append(f"- （{q} 没搜到：{type(e).__name__}）")
    lines += ["", "## 三、直接能用的", ""] + ([f"- {x}" for x in alive] or ["- 今天没有"])
    out = ROOT / "knowledge" / "bench" / "新源候选.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--grow", action="store_true", help="找新源候选（周日复盘跑）")
    a = ap.parse_args()
    print(grow() if a.grow else self_check())
