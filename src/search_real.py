"""检索：真的 embedding 版。

把问题变成向量，找最像的几块。库里一次性全量算向量（文档少，够用）。
"""

from __future__ import annotations

import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from pathlib import Path

from real_embed import cosine, embed, embed_many
from split import split_file


class Store:
    def __init__(self) -> None:
        self.items: list[dict] = []
        self._ready = False

    def add_docs(self, docs_dir: str | Path) -> int:
        chunks: list[dict] = []
        for p in sorted(Path(docs_dir).rglob("*")):
            if p.suffix.lower() not in {".md", ".txt"}:
                continue
            chunks.extend(split_file(p))
        if not chunks:
            return 0
        vecs = embed_many([c["text"] for c in chunks])
        for c, v in zip(chunks, vecs):
            c["vec"] = v
        self.items = chunks
        self._ready = True
        return len(chunks)

    def search(self, question: str, top_k: int = 5) -> list[dict]:
        if not self._ready:
            raise RuntimeError("还没有文档入库")
        q = embed(question)
        scored = [dict(it, score=cosine(q, it["vec"])) for it in self.items]
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]

    def multi_search(self, questions: list[str], top_k: int = 5) -> list[dict]:
        """多路召回：几个问法各查一遍，同一块取最高分。"""
        if not self._ready:
            raise RuntimeError("还没有文档入库")
        vecs = embed_many(questions)
        best: dict[tuple, dict] = {}
        for vec in vecs:
            for it in self.items:
                s = cosine(vec, it["vec"])
                key = (it["source"], it["index"])
                if key not in best or s > best[key]["score"]:
                    best[key] = dict(it, score=s)
        out = sorted(best.values(), key=lambda x: x["score"], reverse=True)
        return out[:top_k]


if __name__ == "__main__":
    docs = sys.argv[1] if len(sys.argv) > 1 else "../docs"
    q = sys.argv[2] if len(sys.argv) > 2 else "这是什么"
    s = Store()
    n = s.add_docs(docs)
    print(f"入库 {n} 块")
    for r in s.search(q):
        print(f"[{r['score']:.3f}] {r['source']}#{r['index']}")
        print("   ", r["text"][:100].replace("\n", " "))

