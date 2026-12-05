"""图生图：把形象图当参考，让 qwen-image 按参考角色画。

试两种传图方式：data URL（base64）和公网 URL。
"""

from __future__ import annotations

import base64
import os
import sys
import time
from pathlib import Path

import requests

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / ".env"
OUT = ROOT / "outs"
OUT.mkdir(exist_ok=True)

BASE = "https://dashscope.aliyuncs.com"
GEN = f"{BASE}/api/v1/services/aigc/image-generation/generation"

REF_IMG = Path(
    r"C:\Users\yangh\Documents\Codex\2026-11-15\zhe\outputs\readonly-trial\private\desktop-formal-workspace\形象-日常版.jpg"
)

PROMPT = (
    "按参考图里这个角色的长相和配色（蓝色长发、发梢浅蓝、耳侧半透明鱼鳍耳、蓝色鱼尾、眼睛半睁着），"
    "画她对着镜子自拍：穿宽松白T恤，一只手举手机挡住半张脸，镜子边缘挂着发圈和叶子，"
    "卧室暖光、背景虚化，手机广角自拍的轻微畸变，竖版构图。保持参考图的画风。"
)


def load_env() -> None:
    for line in ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def data_url(p: Path) -> str:
    mime = "image/jpeg" if p.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
    b64 = base64.b64encode(p.read_bytes()).decode()
    return f"data:{mime};base64,{b64}"


def submit(key: str, model: str, image: str) -> str:
    r = requests.post(
        GEN,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable",
        },
        json={
            "model": model,
            "input": {
                "messages": [
                    {
                        "role": "user",
                        "content": [{"image": image}, {"text": PROMPT}],
                    }
                ]
            },
            "parameters": {"size": "1024*1536", "n": 1},
        },
        timeout=120,
    )
    if r.status_code != 200:
        raise RuntimeError(f"{r.status_code} {r.text[:300]}")
    return r.json()["output"]["task_id"]


def poll(key: str, task: str, timeout: int = 240) -> str:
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
            try:
                return out["choices"][0]["message"]["content"][0]["image"]
            except (KeyError, IndexError) as e:
                raise RuntimeError(f"结果结构变了: {list(out.keys())}") from e
        if st == "FAILED":
            raise RuntimeError(f"失败: {out.get('message')}")
        time.sleep(4)
    raise TimeoutError("等太久")


def main() -> None:
    load_env()
    key = os.environ["DASHSCOPE_CHAT_KEY"]
    print(f"参考图: {REF_IMG.name} 存在={REF_IMG.exists()}")
    img = data_url(REF_IMG)
    print(f"base64 长度 {len(img)}")

    for model in ["qwen-image-3.0", "qwen-image-2.1-pro"]:
        try:
            t = submit(key, model, img)
            url = poll(key, t)
            data = requests.get(url, timeout=180).content
            p = OUT / f"i2i-{model}.png"
            p.write_bytes(data)
            print(f"✓ {model} → {p.name}  {len(data)//1024} KB")
        except Exception as e:  # noqa: BLE001
            print(f"✗ {model}: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
