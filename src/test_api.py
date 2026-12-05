"""先确认 key 和模型名对不对：各发一次最小请求。"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import requests

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = "https://dashscope.aliyuncs.com/compatible-mode/v1"


def load_env() -> None:
    p = Path(__file__).resolve().parent.parent / ".env"
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def main() -> None:
    load_env()
    ek = os.environ["DASHSCOPE_EMBED_KEY"]
    ck = os.environ["DASHSCOPE_CHAT_KEY"]
    em = os.environ["EMBED_MODEL"]
    cm = os.environ["CHAT_MODEL"]

    print(f"embed 模型: {em}  key: {ek[:8]}…")
    r = requests.post(
        f"{BASE}/embeddings",
        headers={"Authorization": f"Bearer {ek}"},
        json={"model": em, "input": ["深海热泉口有管虫"]},
        timeout=30,
    )
    print("embedding:", r.status_code, r.text[:300])

    print(f"\nchat 模型: {cm}  key: {ck[:8]}…")
    r2 = requests.post(
        f"{BASE}/chat/completions",
        headers={"Authorization": f"Bearer {ck}"},
        json={"model": cm, "messages": [{"role": "user", "content": "说“通了”两个字"}]},
        timeout=30,
    )
    print("chat:", r2.status_code, r2.text[:400])


if __name__ == "__main__":
    main()
