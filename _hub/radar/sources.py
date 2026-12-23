"""雷达 · 多路采集。

只做"拿回来"，判断交给 gates.py。每一路都自己吞异常：一路挂了不许拖垮整轮。
"""
from __future__ import annotations

import datetime as dt
import json
import re
import html as htmllib
import urllib.parse
import urllib.request
from pathlib import Path
from dataclasses import dataclass, field

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")


@dataclass
class Item:
    """一条候选。哪一路来的、给谁看、凭什么留。"""
    title: str
    url: str = ""
    source: str = ""          # hot / bench / inbox / opensource / writing
    platform: str = ""        # 公众号 / 头条 / 小红书 / GitHub
    channel: str = ""         # adai / zhouling / ...
    score: float = 0.0
    signals: dict = field(default_factory=dict)
    snippet: str = ""
    reason: str = ""


def _get(url: str, timeout: int = 12) -> bytes:
    # Referer 不是礼貌，是门票：头条、知乎这类站没它直接 403
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Referer": "https://www.baidu.com/",
    })
    return urllib.request.urlopen(req, timeout=timeout).read()


# ---------------------------------------------------------------- 01 热点

def fetch_hot(limit: int = 30) -> list[Item]:
    """百度实时热搜。拿不到就返回空，不抛。"""
    out: list[Item] = []
    try:
        raw = json.loads(_get("https://top.baidu.com/api/board?platform=wise&tab=realtime"))
        cards = raw.get("data", {}).get("cards", [])
        for card in cards:
            for group in card.get("content", []):
                for it in group.get("content", []):
                    w = (it.get("word") or "").strip()
                    if not w:
                        continue
                    out.append(Item(
                        title=w, url=it.get("url", ""), source="hot", platform="百度热搜",
                        score=float(it.get("hotScore") or 0) / 10000,
                        signals={"热度": it.get("hotScore", "")},
                    ))
    except Exception as e:                      # noqa: BLE001 - 这一路挂了不影响别路
        out = []
        print(f"[hot] 没拿到：{type(e).__name__}: {e}")
    return out[:limit]


# ---------------------------------------------------------------- 02 对标 / 03 写法样本

BAD_DOMAINS = ("baike.baidu.com", "zhidao.baidu.com", "wikipedia.org", "dict.youdao.com",
               "iciba.com", "hanyu.baidu.com", "so.com/link", "baike.so.com", "sogou.com/baike")


def _clean_title(t: str) -> str:
    """去掉站名尾巴。"_百度百科"" - 知乎"这类留着，标题读起来全是噪声。"""
    t = re.sub(r"[_\-|–—]\s*(百度百科|百度知道|维基百科|知乎|搜狐|新浪|网易|腾讯新闻)\s*$", "", t)
    t = re.sub(r"\s*[_\-|–—]\s*[^_\-|–—]{0,12}$", "", t) if "_" in t or " - " in t else t
    return t.strip()


def fetch_bing(keyword: str, limit: int = 6) -> list[Item]:
    """必应中文搜索结果。用它找同题材别人怎么写，不追流量数据。"""
    out: list[Item] = []
    try:
        q = urllib.parse.quote(keyword)
        html = _get(f"https://cn.bing.com/search?q={q}&ensearch=0").decode("utf-8", "ignore")
        blocks = re.findall(r'<li class="b_algo".*?</li>', html, flags=re.S)
        for b in blocks:
            m = re.search(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', b, flags=re.S)
            if not m:
                continue
            if any(bad in m.group(1) for bad in BAD_DOMAINS):
                continue
            title = _clean_title(htmllib.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip())
            if len(out) >= limit:
                break
            snip = re.sub(r"<[^>]+>", "", b)
            snip = re.sub(r"\s+", " ", snip)[:180]
            out.append(Item(title=title, url=m.group(1), source="bench",
                            platform="网页", snippet=snip))
    except Exception as e:                      # noqa: BLE001
        print(f"[bench] {keyword} 没拿到：{type(e).__name__}: {e}")
    return out


# ---------------------------------------------------------------- 05 开源项目

def fetch_opensource(queries: list[str], days: int = 14, limit: int = 10) -> list[Item]:
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    out: list[Item] = []
    for q in queries:
        url = ("https://api.github.com/search/repositories?q="
               + urllib.parse.quote(q.replace("{since}", since))
               + "&sort=stars&order=desc&per_page=5")
        try:
            raw = json.loads(_get(url))
        except Exception as e:                  # noqa: BLE001
            print(f"[opensource] {q} 没拿到：{type(e).__name__}: {e}")
            continue
        for r in raw.get("items", []):
            lic = (r.get("license") or {}).get("spdx_id") or "无"
            out.append(Item(
                title=r["full_name"], url=r["html_url"], source="opensource",
                platform="GitHub", score=float(r.get("stargazers_count", 0)),
                signals={"stars": r.get("stargazers_count"), "license": lic,
                         "pushed": (r.get("pushed_at") or "")[:10],
                         "desc": (r.get("description") or "")[:120]},
            ))
    out.sort(key=lambda x: -x.score)
    return out[:limit]


# ---------------------------------------------------------------- 04 爆款（只收标题）

def read_hot_titles(path) -> list[Item]:
    """用户只回填爆款标题，一行一条。文件不存在就当今天没有。"""
    out: list[Item] = []
    try:
        for line in open(path, encoding="utf-8"):
            t = line.strip().lstrip("-").strip()
            if not t or t.startswith("#"):
                continue
            out.append(Item(title=t, source="inbox", platform="爆款", channel="", reason="用户贴的爆款"))
    except FileNotFoundError:
        pass
    except Exception as e:                      # noqa: BLE001
        print(f"[inbox] 读不了：{type(e).__name__}: {e}")
    return out


# ---------------------------------------------------------------- 06 原文存档抓取

def fetch_article(url: str, timeout: int = 15) -> str:
    """抓正文，尽量留段落。抓不到返回空串。"""
    try:
        html = _get(url, timeout=timeout).decode("utf-8", "ignore")
    except Exception as e:                      # noqa: BLE001
        print(f"[archive] {url[:60]} 抓不动：{type(e).__name__}")
        return ""
    # 头条这类站正文是塞在 script 的 JSON 里，先试这条路，别再傻等 <p>
    for pat in (r'"content"\s*:\s*"(<[^"]{200,}?)"', r'"articleBody"\s*:\s*"([^"]{200,})"'):
        m = re.search(pat, html, flags=re.S)
        if m:
            blob = m.group(1).encode().decode("unicode_escape", "ignore") if "\\u" in m.group(1) else m.group(1)
            text = re.sub(r"<[^>]+>", "\n", blob)
            text = re.sub(r"\n{2,}", "\n", text).strip()
            if len(text) >= 300:
                return text
    html = re.sub(r"<(script|style|nav|footer|header)[^>]*>.*?</\1>", "", html, flags=re.S | re.I)
    paras = re.findall(r"<p[^>]*>(.*?)</p>", html, flags=re.S | re.I)
    text = "\n".join(re.sub(r"<[^>]+>", "", p).strip() for p in paras)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) < 120:                          # 没 p 标签的站，退回整页剥标签
        whole = re.sub(r"<[^>]+>", "\n", html)
        text = re.sub(r"\n{2,}", "\n", whole).strip()
    return text


# ---------------------------------------------------------------- 07 追加的几路（2026-12-05 起）

def fetch_toutiao_hot(limit: int = 40) -> list[Item]:
    """头条热榜。民生政策多，正好补百度热搜偏娱乐的短板。"""
    out: list[Item] = []
    try:
        raw = json.loads(_get("https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc"))
        for it in raw.get("data", [])[:limit]:
            t = (it.get("Title") or "").strip()
            if t:
                out.append(Item(title=t, url=it.get("Url", ""), source="hot", platform="头条热榜",
                                score=float(it.get("HotValue") or 0) / 10000))
    except Exception as e:                      # noqa: BLE001
        print(f"[toutiao] 没拿到：{type(e).__name__}: {e}")
    return out


def fetch_thepaper(limit: int = 20) -> list[Item]:
    """澎湃首页右侧栏。口径偏官方，适合当"政策原文在哪"的入口。"""
    out: list[Item] = []
    try:
        raw = json.loads(_get("https://cache.thepaper.cn/contentapi/wwwIndex/rightSidebar"))
        data = raw.get("data") or {}
        for key in ("hotNews", "rightSidebar", "recommendList"):
            for it in (data.get(key) or [])[:limit]:
                t = (it.get("name") or it.get("title") or "").strip()
                if t:
                    out.append(Item(title=t, url=it.get("link") or it.get("url", ""),
                                    source="bench", platform="澎湃"))
    except Exception as e:                      # noqa: BLE001
        print(f"[thepaper] 没拿到：{type(e).__name__}: {e}")
    return out[:limit]


def _rss_items(xml: str, limit: int, platform: str) -> list[Item]:
    out: list[Item] = []
    for block in re.findall(r"<item[ >].*?</item>|<entry[ >].*?</entry>", xml, flags=re.S)[:limit]:
        m = re.search(r"<title[^>]*>(.*?)</title>", block, flags=re.S)
        if not m:
            continue
        title = re.sub(r"<!\[CDATA\[|\]\]>", "", m.group(1))
        title = re.sub(r"<[^>]+>", "", title).strip()
        title = re.sub(r"\s+-\s+[^-]{2,12}$", "", title)      # Google News 尾巴带站名
        link = re.search(r"<link[^>]*href=\"([^\"]+)\"|<link[^>]*>(.*?)</link>", block, flags=re.S)
        url = (link.group(1) or link.group(2)) if link else ""
        if title:
            out.append(Item(title=title, url=url.strip(), source="bench", platform=platform))
    return out


def fetch_googlenews(keyword: str, limit: int = 6) -> list[Item]:
    """按关键词搜中文新闻。比必应干净，标题自带站名，已剥掉。"""
    try:
        u = ("https://news.google.com/rss/search?q=" + urllib.parse.quote(keyword)
             + "&hl=zh-CN&gl=CN&ceid=CN:zh-Hans")
        return _rss_items(_get(u).decode("utf-8", "ignore"), limit, "Google新闻")
    except Exception as e:                      # noqa: BLE001
        print(f"[gnews] {keyword} 没拿到：{type(e).__name__}")
        return []


def fetch_rss(url: str, limit: int = 10, platform: str = "RSS") -> list[Item]:
    try:
        return _rss_items(_get(url).decode("utf-8", "ignore"), limit, platform)
    except Exception as e:                      # noqa: BLE001
        print(f"[rss] {url[:40]} 没拿到：{type(e).__name__}")
        return []


def fetch_hn(limit: int = 10) -> list[Item]:
    """Hacker News 只给 id，标题要再取一次；只取前 N 条，别把 60 秒预算耗光。"""
    out: list[Item] = []
    try:
        ids = json.loads(_get("https://hacker-news.firebaseio.com/v0/topstories.json"))[:limit]
        for i in ids:
            d = json.loads(_get(f"https://hacker-news.firebaseio.com/v0/item/{i}.json"))
            if d.get("title"):
                out.append(Item(title=d["title"], url=d.get("url", ""), source="opensource",
                                platform="HN", score=float(d.get("score", 0))))
    except Exception as e:                      # noqa: BLE001
        print(f"[hn] 没拿到：{type(e).__name__}: {e}")
    return out

# ---------------------------------------------------------------- 08 知乎 / 微博（2026-12-07 起）

COOKIE_FILE = Path(__file__).resolve().parent.parent.parent / ".radar-cookies.json"


def _cookie_header(domain: str) -> str:
    """从 .radar-cookies.json 取某个站的 cookie 串；没有就返回空，让请求照样发出去。"""
    try:
        data = json.loads(COOKIE_FILE.read_text(encoding="utf-8"))
        pairs = data.get(domain) or []
        return "; ".join(f"{c['name']}={c['value']}" for c in pairs if c.get("name"))
    except Exception:
        return ""


def _get_auth(url: str, cookie: str = "", referer: str = "https://www.zhihu.com/hot",
              timeout: int = 12) -> bytes:
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Referer": referer,
        **({"Cookie": cookie} if cookie else {}),
    })
    return urllib.request.urlopen(req, timeout=timeout).read()


def fetch_weibo_hot(limit: int = 30) -> list[Item]:
    """微博热搜。不需要登录，Referer 带上就行。"""
    out: list[Item] = []
    try:
        raw = json.loads(_get_auth("https://weibo.com/ajax/side/hotSearch", referer="https://weibo.com/"))
        for it in (raw.get("data") or {}).get("realtime") or []:
            if it.get("is_ad"):
                continue
            w = (it.get("word") or "").strip()
            if not w:
                continue
            out.append(Item(title=w, url="https://s.weibo.com/weibo?q=%23" + urllib.parse.quote(w) + "%23",
                            source="hot", platform="微博热搜",
                            score=float(it.get("num") or 0) / 10000,
                            signals={"热度": it.get("num"), "标签": it.get("label_name") or ""}))
    except Exception as e:                      # noqa: BLE001
        print(f"[weibo] 没拿到：{type(e).__name__}: {e}")
    return out[:limit]


def fetch_zhihu_hot(limit: int = 30) -> list[Item]:
    """知乎热榜。要登录 cookie，没有就整路跳过。"""
    ck = _cookie_header("zhihu")
    if not ck:
        print("[zhihu] 没 cookie，跳过（跑 tools/radar/cookies.py 取一次）")
        return []
    out: list[Item] = []
    try:
        raw = json.loads(_get_auth(
            "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total?limit=50&desktop=true", ck))
        for row in raw.get("data") or []:
            t = row.get("target") or {}
            title = (t.get("title") or "").strip()
            if not title:
                continue
            metric = (((t.get("metrics_area") or {}).get("text")) or "")
            if not metric:                      # 新版接口把热度换成了计数，自己拼一个
                n = t.get("follower_count") or 0
                metric = f"{n} 关注" if n else ""
            out.append(Item(title=title, url=t.get("url") or "",
                            source="hot", platform="知乎热榜",
                            score=float(t.get("follower_count") or 0) / 1000,
                            signals={"热度": metric, "回答": t.get("answer_count"),
                                     "摘": (t.get("excerpt") or "")[:60]}))
    except Exception as e:                      # noqa: BLE001
        print(f"[zhihu] 没拿到：{type(e).__name__}: {e}")
    return out[:limit]

# ---------------------------------------------------------------- 09 平台规则公告（2026-12-07 起）

def fetch_wx_announce(limit: int = 12) -> list[Item]:
    """微信公众号「平台公告」。不要 token，接口自己给 JSON；只取标题与上线时间。"""
    out: list[Item] = []
    url = ("https://mp.weixin.qq.com/cgi-bin/announce?action=getannouncementlist"
           "&token=&lang=zh_CN&f=json&ajax=1")
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": UA, "Referer": "https://mp.weixin.qq.com/",
            "X-Requested-With": "XMLHttpRequest", "Accept": "application/json",
        })
        raw = json.loads(urllib.request.urlopen(req, timeout=12).read())
        rows = ((raw.get("getannouncementlist_resp") or {}).get("list")) or []
        for it in rows[:limit]:
            t = (it.get("title") or "").strip()
            if not t:
                continue
            key = it.get("key") or ""
            ts = it.get("online_time") or 0
            day = dt.datetime.fromtimestamp(ts).date().isoformat() if ts else ""
            out.append(Item(title=t, url=("https://mp.weixin.qq.com/cgi-bin/announce"
                                          f"?action=getannouncement0&lang=zh_CN&key={key}"),
                            source="wxa", platform="微信公告", signals={"上线": day}))
    except Exception as e:                      # noqa: BLE001
        print(f"[wx-announce] 没拿到：{type(e).__name__}: {e}")
    return out


def fetch_toutiao_notice(limit: int = 12) -> list[Item]:
    """头条号站内「重要通知」——规则调整、处罚预告、活动口径都走这条。

    接口是后台消息中心加载时自己调的（`from=pgc_important`），要登录态；
    没登录或没通知时 msg_list 为空，直接返回空，不编条目。
    """
    out: list[Item] = []
    ck = _cookie_header("toutiao")
    if not ck:
        print("[toutiao-notice] 没有 cookie，跳过")
        return out
    url = ("https://mp.toutiao.com/api/msg/v1/list/?aid=13&app_name=news_article"
           "&from=pgc_important")
    try:
        raw = json.loads(_get_auth(url, cookie=ck, referer="https://mp.toutiao.com/"))
        rows = ((raw.get("data") or {}).get("msg_list")) or []
        for it in rows[:limit]:
            t = (it.get("title") or it.get("content") or "").strip()
            if not t:
                continue
            ts = it.get("create_time") or it.get("publish_time") or 0
            day = dt.datetime.fromtimestamp(ts).date().isoformat() if ts else ""
            mid = it.get("id") or it.get("msg_id") or ""
            out.append(Item(title=t[:80],
                            url=("https://mp.toutiao.com/profile_v4/personal/message"
                                 f"?type=message_letter&id={mid}" if mid else
                                 "https://mp.toutiao.com/profile_v4/personal/message"),
                            source="ttn", platform="头条公告", signals={"上线": day}))
    except Exception as e:                      # noqa: BLE001
        print(f"[toutiao-notice] 没拿到：{type(e).__name__}: {e}")
    return out
