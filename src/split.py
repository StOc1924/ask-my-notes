"""把文档切成块。

切块策略：按段落切，每块不超过 max_chars 字，重叠 overlap 字。
为什么按段落而不按固定长度：段落本来就是意思的边界，硬切会把一句话切成两半。
为什么要重叠：一个概念常跨两段，不重叠会两边都检索不到。
"""

from __future__ import annotations

import re
from pathlib import Path


def split_text(text: str, max_chars: int = 500, overlap: int = 100) -> list[str]:
    """把一段文本切成若干块。"""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    buf = ""
    for p in paras:
        if len(buf) + len(p) + 2 <= max_chars:
            buf = f"{buf}\n\n{p}" if buf else p
            continue
        if buf:
            chunks.append(buf)
        # 单段就超长：硬切，带重叠
        if len(p) > max_chars:
            start = 0
            while start < len(p):
                chunks.append(p[start : start + max_chars])
                start += max_chars - overlap
            buf = ""
        else:
            buf = p
    if buf:
        chunks.append(buf)

    # 加一点跨块重叠：每块开头接上前一块的尾巴
    if overlap > 0 and len(chunks) > 1:
        out = [chunks[0]]
        for i in range(1, len(chunks)):
            tail = chunks[i - 1][-overlap:]
            out.append(tail + "\n" + chunks[i])
        return out
    return chunks


def split_file(path: str | Path, **kw) -> list[dict]:
    p = Path(path)
    text = p.read_text(encoding="utf-8-sig", errors="ignore")
    chunks = split_text(text, **kw)
    return [{"source": p.name, "index": i, "text": c} for i, c in enumerate(chunks)]


if __name__ == "__main__":
    import sys

    target = sys.argv[1] if len(sys.argv) > 1 else "README.md"
    parts = split_file(target)
    print(f"{target}: {len(parts)} 块")
    for c in parts[:3]:
        print("---")
        print(c["text"][:200])

