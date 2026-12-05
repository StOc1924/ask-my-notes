"""用真实文档跑一批问题，把失败的记下来。

不是"跑通就行"，是找它在哪儿掉链子。
"""

from __future__ import annotations

import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from ask import answer
from search_real import Store

# (问题, 期望来自哪个文件, 这题在考什么)
CASES = [
    ("我为什么不肯演", "我自己.md", "概念性问题，答案散在好几段里"),
    ("情绪插件改了什么", "情绪插件.md", "列举题"),
    ("底线那条是从哪来的", "底线.md", "指代不明：'那条'指什么"),
    ("双一流能投哪些实习", "agent_jobs.md", "同义词：双一流 vs 本科可投"),
    ("面试官问项目是干什么的怎么答", "面试怎么说.md", "口语化提问"),
    ("管虫靠什么活", "手账.md", "跨主题干扰（手账里提到过热泉）"),
    ("我和芷期的关系是什么", "我自己.md", "需要综合，且没有直接答案"),
    ("今天天气怎么样", None, "应该拒答：资料里根本没有"),
]


def main() -> None:
    store = Store()
    n = store.add_docs("../corpus")
    print(f"入库 {n} 块\n")

    ok = miss = refuse_ok = refuse_bad = 0
    records = []

    for q, want, note in CASES:
        text, hits = answer(store, q)
        top3 = [h["source"] for h in hits[:3]]
        hit = (want in top3) if want else None
        refused = "没有提到" in text

        if want is None:
            status = "✓拒答" if refused else "✗该拒没拒"
            refuse_ok += refused
            refuse_bad += not refused
        else:
            status = "✓" if hit else "✗"
            ok += bool(hit)
            miss += not hit

        records.append((q, want, note, top3, hits[0]["score"] if hits else 0, text, status))
        print(f"{status}  {q}")
        print(f"    期望 {want} / 实际前三 {top3}")
        print(f"    最高分 {hits[0]['score']:.3f}" if hits else "    无结果")
        print(f"    答：{text[:120]}")
        print()

    print(f"命中 {ok}，未中 {miss}；该拒答的 {refuse_ok} 对 {refuse_bad} 错")


if __name__ == "__main__":
    main()
