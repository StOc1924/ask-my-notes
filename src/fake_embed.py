"""不用 API 的假向量：用词频哈希，把每块变成一个定长向量。

目的：让整个检索流程能在一台没配 key 的机器上跑通、能测。
正式版把 embed() 换成模型厂商的 embedding 接口就行，其它代码不用改。
"""

from __future__ import annotations

import hashlib
import math
import re

DIM = 256


def _tokens(text: str) -> list[str]:
    # 中文按字 + 二元组，英文按词；够用就行，不追求分词质量
    text = text.lower()
    words = re.findall(r"[a-z0-9]+", text)
    han = re.findall(r"[\u4e00-\u9fff]", text)
    bigrams = [han[i] + han[i + 1] for i in range(len(han) - 1)]
    return words + han + bigrams


def embed(text: str) -> list[float]:
    vec = [0.0] * DIM
    for tok in _tokens(text):
        h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
        vec[h % DIM] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))
