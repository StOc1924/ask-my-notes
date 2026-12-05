"""问题改写：让模型把一个问题换成几种问法，再去检索。

为什么需要：文档里写"本科可投"，问题里问"双一流"，字面不重合，向量也救不回来。
改写一次，能让两边在词面上靠拢。
"""

from __future__ import annotations

import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import requests

from real_embed import load_env

BASE = "https://dashscope.aliyuncs.com/compatible-mode/v1"

PROMPT = """把下面这个问题改写成 3 句用于检索的短句。

关键：不要保留问题里的专有说法（比如"双一流""大厂"这类标签词），
换成文档里更可能出现的**描述性说法**。例如：
- "双一流" → "本科、不卡名校"
- "大厂" → "大型互联网公司"
- "秋招" → "校园招聘"

要求：
1. 每句不超过 20 字，一行一句，不要编号，不要解释。
2. 三句用不同的说法，不要只是同义替换一次。

问题：{q}
"""


def rewrite(question: str) -> list[str]:
    load_env()
    key = os.environ["DASHSCOPE_CHAT_KEY"]
    model = os.environ.get("CHAT_MODEL", "qwen3.7-flash")
    r = requests.post(
        f"{BASE}/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": model,
            "messages": [{"role": "user", "content": PROMPT.format(q=question)}],
        },
        timeout=60,
    )
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"]
    lines = [ln.strip(" -*·　") for ln in text.splitlines()]
    outs = [ln for ln in lines if ln and len(ln) < 80]
    return outs[:3]


if __name__ == "__main__":
    q = sys.argv[1] if len(sys.argv) > 1 else "双一流能投哪些实习"
    print("原问题:", q)
    for i, v in enumerate(rewrite(q), 1):
        print(f"  改写{i}: {v}")

