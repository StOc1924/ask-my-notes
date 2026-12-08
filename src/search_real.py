"""检索：真的 embedding 版（带向量缓存）。

改动：向量存到 .cache/vectors.json。文本没变就直接读缓存，不再重复调接口。
缓存的 key 是「文本内容的 sha1 + 模型名」，所以：
- 文档改了 → 这一块的 hash 变 → 重算这一块
- 换了 embedding 模型 → 全部重算（不同模型的向量不能混用）
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from pathlib import Path

from real_embed import cosine, embed, embed_many
from split import split_file

CACHE_DIR = Path(__file__).resolve().parent.parent / ".cache"
CACHE_FILE = CACHE_DIR / "vectors.json"


def _model_name() -> str:
    return os.environ.get("EMBED_MODEL", "qwen3.7-text-embedding-flash")


def _key(text: str, model: str) -> str:
    return hashlib.sha1(f"{model}\x00{text}".encode("utf-8")).hexdigest()


def _load_cache() -> dict[str, list[float]]:
    if not CACHE_FILE.exists():
        return {}
    try:
        data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_cache(cache: dict[str, list[float]]) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(cache), encoding="utf-8")
    tmp.replace(CACHE_FILE)


class Store:
    def __init__(self) -> None:
        self.items: list[dict] = []
        self._ready = False
        self.last_stats: dict[str, int] = {}

    def add_docs(self, docs_dir: str | Path) -> int:
        chunks: list[dict] = []
        for p in sorted(Path(docs_dir).rglob("*")):
            if p.suffix.lower() not in {".md", ".txt"}:
                continue
            chunks.extend(split_file(p))
        if not chunks:
            return 0

        model = _model_name()
        cache = _load_cache()

        hits = 0
        miss_idx: list[int] = []
        for i, c in enumerate(chunks):
            k = _key(c["text"], model)
            if k in cache:
                c["vec"] = cache[k]
                hits += 1
            else:
                miss_idx.append(i)

        if miss_idx:
            vecs = embed_many([chunks[i]["text"] for i in miss_idx])
            for i, v in zip(miss_idx, vecs):
                chunks[i]["vec"] = v
                cache[_key(chunks[i]["text"], model)] = v
            _save_cache(cache)

        self.last_stats = {"chunks": len(chunks), "hit": hits, "miss": len(miss_idx)}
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
    st = s.last_stats
    print(f"入库 {n} 块（缓存命中 {st.get('hit',0)}，新算 {st.get('miss',0)}）")
    for r in s.search(q):
        print(f"[{r['score']:.3f}] {r['source']}#{r['index']}")
        print("   ", r["text"][:100].replace("\n", " "))
