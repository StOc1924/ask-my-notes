"""跑验收用例：看 top-3 里有没有期望的文件。

用法：cd src && python eval_run.py ../docs
"""

from __future__ import annotations

import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from search_real import Store

CASES = [
    ("管虫靠什么活着", "热泉.md"),
    ("狮子鱼怎么适应高压", "热泉.md"),
    ("蟹奴怎么寄生", "热泉.md"),
    ("RAG 为什么要切块", "rag笔记.md"),
    ("一个词由它的同伴决定是谁说的", "rag笔记.md"),
]


def main() -> None:
    docs = sys.argv[1] if len(sys.argv) > 1 else "../docs"
    store = Store()
    n = store.add_docs(docs)
    print(f"入库 {n} 块\n")

    hit = 0
    for q, want in CASES:
        hits = store.search(q, top_k=3)
        names = [h["source"] for h in hits]
        ok = want in names
        hit += ok
        mark = "✓" if ok else "✗"
        print(f"{mark} {q}  →  {names}  (期望 {want})")

    print(f"\n命中率 {hit}/{len(CASES)}")


if __name__ == "__main__":
    main()

