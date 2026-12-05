"""同一个提示词，三个模型各出一张，落到 outs/ 里对比。"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import requests

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ENV = Path(__file__).resolve().parent.parent / ".env"
OUT = Path(__file__).resolve().parent.parent / "outs"
OUT.mkdir(exist_ok=True)

BASE = "https://dashscope.aliyuncs.com"
GEN = f"{BASE}/api/v1/services/aigc/image-generation/generation"

PROMPT = (
    "动漫风格，蓝发少女对着镜子自拍。蓝色长发、发梢浅蓝、耳侧半透明鱼鳍、"
    "蓝色鱼尾垂在身后、眼睛半睁着有点困。穿宽松白T恤，一只手举手机挡住半张脸。"
    "镜子边缘挂着发圈和叶子，卧室暖光、背景虚化，手机广角自拍的轻微畸变。竖版构图。"
)

MODELS = ["qwen-image-3.0", "qwen-image-2.1-pro", "wan2.7-image-pro"]


def load_env() -> None:
    for line in ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def submit(key: str, model: str) -> str:
    r = requests.post(
        GEN,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable",
        },
        json={
            "model": model,
            "input": {"messages": [{"role": "user", "content": [{"text": PROMPT}]}]},
            "parameters": {"size": "1024*1536", "n": 1},
        },
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["output"]["task_id"]


def poll(key: str, task: str, timeout: int = 180) -> str:
    start = time.time()
    while time.time() - start < timeout:
        r = requests.get(
            f"{BASE}/api/v1/tasks/{task}",
            headers={"Authorization": f"Bearer {key}"},
            timeout=60,
        )
        r.raise_for_status()
        out = r.json()["output"]
        st = out.get("task_status")
        if st == "SUCCEEDED":
            # 结果在 choices[0].message.content[0].image
            try:
                return out["choices"][0]["message"]["content"][0]["image"]
            except (KeyError, IndexError):
                res = out.get("results") or out.get("task_results") or []
                if res:
                    return res[0]["url"]
                raise RuntimeError(f"没有结果: {list(out.keys())}") from None
        if st == "FAILED":
            raise RuntimeError(f"任务失败: {out.get('message')}")
        time.sleep(4)
    raise TimeoutError("等太久")


def main() -> None:
    load_env()
    key = os.environ["DASHSCOPE_CHAT_KEY"]
    for m in MODELS:
        try:
            t = submit(key, m)
            url = poll(key, t)
            data = requests.get(url, timeout=120).content
            p = OUT / f"cmp-{m}.png"
            p.write_bytes(data)
            print(f"✓ {m} → {p.name}  {len(data)//1024} KB")
        except Exception as e:  # noqa: BLE001
            print(f"✗ {m}: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()

