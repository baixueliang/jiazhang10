"""雷达 · 每日钩子练习：拆 3 条、改写 1 条、写 1 句"第二行怎么兑现"。

拆的是结构，不是抄句式。结构标签只有六个，用来判断"这条为什么有人点"，
不是拿来套模板——同一件事的标题，结构可以换，话得自己说。
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

from sources import Item

TAGS = [
    ("数字先出", r"\d"),
    ("反常识", r"别|不要|越.{0,6}越|反而|其实|并不"),
    ("点名人群", r"家长|老人|父母|租房|独居|上班族|中年|孩子"),
    ("后果前置", r"吃亏|罚|罚钱|白交|拿不到|亏|追回|补不了"),
    ("问题式", r"[？?]$"),
]


def tag_of(title: str) -> str:
    hits = [name for name, pat in TAGS if re.search(pat, title)]
    return "、".join(hits) if hits else "没钩子"


def build(root: Path, day: str, pool: list[Item], need: int = 3) -> Path | None:
    picks = [x for x in pool if x.source in ("hot", "bench", "inbox")][:need]
    if not picks:
        return None
    d = root / "knowledge" / "cases" / "hooks"
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"{day}.md"
    out = [f"# 钩子练习 · {day}", "",
           "每天三拆一改一兑现。拆的是结构，不是抄句子；改的那条必须自己重写，不许换同义词。", ""]
    for i, it in enumerate(picks, 1):
        out += [f"## {i}. {it.title}", "",
                f"- 结构标签：**{tag_of(it.title)}**",
                f"- 来源：{it.platform}　{it.url or '（无链接）'}",
                "- 它靠什么让人点：（一句话，写完再看下一行）",
                "- 点进来后第二行给了什么：（有没有兑现，答不出就是标题党）", ""]
    out += ["## 改写一条", "",
            "挑上面一条，换成另一种结构重写。写两版，标出哪版更像我们号说话的口气：", "",
            "- 版本 A：", "- 版本 B：",
            "- 我选：　理由：", "",
            "## 兑现判断", "",
            "> 这句留给明天用：如果我用了这个标题，正文第 2–3 行要给出什么具体东西，才不算骗人。", "",
            "- 兑现内容：", ""]
    path.write_text("\n".join(out), encoding="utf-8")
    return path


if __name__ == "__main__":
    p = build(Path.cwd(), dt.date.today().isoformat(),
              [Item(title="医保断了三个月还能补吗？很多人白交了", platform="测试")])
    print(p)
