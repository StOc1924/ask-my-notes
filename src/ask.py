"""问答：检索 top-k，拼 prompt，调 Qwen 回答，要求标出处。"""

from __future__ import annotations

import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import requests

from real_embed import load_env
from search_real import Store

BASE = "https://dashscope.aliyuncs.com/compatible-mode/v1"

PROMPT = """你只能依据下面这些资料回答问题。

资料：
{context}

问题：{question}

要求：
1. 只写资料里有的。
2. 每句结论后面标出处，格式［文件名#块号］。
3. 不要补充资料之外的知识。
4. 问题里的说法在资料里可能换了个词说（比如问"双一流"，资料里写的是"本科可投""不卡名校"）。**同义说法要认**，按资料里的原话回答，不要因为字面不同就说没有。
5. 只有当资料里连相近的意思都没有时，才回一句「资料里没有提到。」，且不要标任何出处。
"""


def build_prompt(question: str, hits: list[dict]) -> str:
    context = "\n\n".join(f"［{h['source']}#{h['index']}］\n{h['text']}" for h in hits)
    return PROMPT.format(context=context, question=question)


def call_model(prompt: str) -> str:
    load_env()
    key = os.environ["DASHSCOPE_CHAT_KEY"]
    model = os.environ.get("CHAT_MODEL", "qwen3.7-flash")
    r = requests.post(
        f"{BASE}/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": model, "messages": [{"role": "user", "content": prompt}]},
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def answer(
    store: Store,
    question: str,
    top_k: int = 4,
    min_score: float = 0.35,
    use_rewrite: bool = True,
) -> tuple[str, list[dict]]:
    """检索 -> 拼 prompt -> 回答。

    use_rewrite=True 时先用模型把问题改写成几种说法，多路召回。
    """
    variants = [question]
    if use_rewrite:
        try:
            from rewrite import rewrite

            variants += rewrite(question)
        except Exception as e:  # noqa: BLE001
            print(f"（改写失败，退回原问题：{type(e).__name__}: {e}）")

    hits = store.multi_search(variants, top_k=top_k) if len(variants) > 1 else store.search(question, top_k=top_k)
    if not hits or hits[0]["score"] < min_score:
        return "资料里没有提到。", hits
    return call_model(build_prompt(question, hits)), hits


if __name__ == "__main__":
    docs = sys.argv[1] if len(sys.argv) > 1 else "../docs"
    q = sys.argv[2] if len(sys.argv) > 2 else "这是什么"

    s = Store()
    n = s.add_docs(docs)
    print(f"入库 {n} 块\n")

    text, hits = answer(s, q)
    print("=== 依据 ===")
    for h in hits:
        print(f"[{h['score']:.3f}] {h['source']}#{h['index']}")
    print("\n=== 回答 ===")
    print(text)



