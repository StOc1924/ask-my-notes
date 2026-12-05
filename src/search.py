"""检索：把问题变成向量，找最像的几块。

今天是内存版（重启就没了）。换成 chromadb 时，把这一个文件改掉就行。
"""

from __future__ import annotations

import sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

from pathlib import Path

from fake_embed import cosine, embed
from split import split_file


class Store:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add_docs(self, docs_dir: str | Path) -> int:
        n = 0
        for p in Path(docs_dir).rglob("*"):
            if p.suffix.lower() not in {".md", ".txt"}:
                continue
            for chunk in split_file(p):
                chunk["vec"] = embed(chunk["text"])
                self.items.append(chunk)
                n += 1
        return n

    def search(self, question: str, top_k: int = 5) -> list[dict]:
        q = embed(question)
        scored = [dict(it, score=cosine(q, it["vec"])) for it in self.items]
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]


if __name__ == "__main__":
    import sys

    docs = sys.argv[1] if len(sys.argv) > 1 else "docs"
    q = sys.argv[2] if len(sys.argv) > 2 else "这是什么"
    s = Store()
    n = s.add_docs(docs)
    print(f"入库 {n} 块")
    for r in s.search(q):
        print(f"[{r['score']:.3f}] {r['source']}#{r['index']}")
        print("   ", r["text"][:120].replace("\n", " "))

