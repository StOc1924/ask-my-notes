"""真的 embedding：走 DashScope 的 OpenAI 兼容接口。

key 从 look/ask-my-notes/.env 读，不写在代码里。
"""

from __future__ import annotations

import os
from pathlib import Path

import requests

BASE = "https://dashscope.aliyuncs.com/compatible-mode/v1"
_ENV_LOADED = False


def load_env() -> None:
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    import sys as _sys

    if getattr(_sys, "frozen", False):
        p = Path(_sys.executable).resolve().parent / ".env"
    else:
        p = Path(__file__).resolve().parent.parent / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())
    _ENV_LOADED = True


def embed_many(texts: list[str]) -> list[list[float]]:
    """批量拿向量。DashScope 兼容接口一次最多 25 条，这里按 20 分批。"""
    load_env()
    key = os.environ["DASHSCOPE_EMBED_KEY"]
    model = os.environ.get("EMBED_MODEL", "qwen3.7-text-embedding-flash")

    out: list[list[float]] = []
    for i in range(0, len(texts), 20):
        batch = texts[i : i + 20]
        r = requests.post(
            f"{BASE}/embeddings",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "input": batch},
            timeout=60,
        )
        r.raise_for_status()
        data = r.json()["data"]
        data.sort(key=lambda d: d["index"])
        out.extend([d["embedding"] for d in data])
    return out


def embed(text: str) -> list[float]:
    return embed_many([text])[0]


def cosine(a: list[float], b: list[float]) -> float:
    import math

    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)

