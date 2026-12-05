"""试着找出：同一把（百炼）key 能不能调别的生图模型。

只发一次极小的请求，看返回是 200 还是报错，不下载图。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import requests

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ENV = Path(__file__).resolve().parent.parent / ".env"


def load_env() -> None:
    for line in ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


CANDIDATES = [
    "qwen-image-3.0",
    "qwen-image-2.1-pro",
    "qwen-image-2.0-pro",
    "qwen-image-2.0",
    "wan2.7-image-pro",
    "wanx2.1-t2i-turbo",
]


def main() -> None:
    load_env()
    key = os.environ["DASHSCOPE_CHAT_KEY"]
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/image-generation/generation"

    for model in CANDIDATES:
        body = {
            "model": model,
            "input": {"messages": [{"role": "user", "content": [{"text": "一个蓝发少女"}]}]},
            "parameters": {"size": "1024*1024", "n": 1},
        }
        try:
            r = requests.post(
                url,
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                    "X-DashScope-Async": "enable",
                },
                json=body,
                timeout=30,
            )
            ok = r.status_code == 200
            detail = r.text[:160].replace("\n", " ")
            print(f"{'✓' if ok else '✗'} {model:24s} {r.status_code}  {detail}")
        except Exception as e:  # noqa: BLE001
            print(f"✗ {model:24s} 异常 {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
