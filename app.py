"""ask-my-notes 的界面：streamlit run app.py

左边选资料目录，右边提问；答案下面列出用到的依据。
"""

from __future__ import annotations

import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from ask import answer  # noqa: E402
from search_real import Store  # noqa: E402

st.set_page_config(page_title="ask-my-notes", page_icon="🐟", layout="wide")

ROOT = Path(__file__).resolve().parent

st.title("ask-my-notes")
st.caption("对着自己的资料提问：它只依据找出那几段回答，并标出处。")

with st.sidebar:
    st.header("资料")
    docs_dir = st.text_input("文档目录", value=str(ROOT / "docs"))
    top_k = st.slider("取几段当依据", 1, 8, 4)
    min_score = st.slider("最低相似度（低于就当没有）", 0.0, 0.8, 0.35, 0.05)

    if st.button("重新入库", use_container_width=True):
        st.session_state.pop("store", None)
        st.session_state.pop("n", None)

if "store" not in st.session_state:
    with st.spinner("正在把文档变成向量…"):
        s = Store()
        n = s.add_docs(docs_dir)
        st.session_state["store"] = s
        st.session_state["n"] = n

st.sidebar.success(f"已入库 {st.session_state.get('n', 0)} 块")

q = st.text_input("问点什么", placeholder="例如：管虫靠什么活着")

if q:
    with st.spinner("检索中…"):
        text, hits = answer(
            st.session_state["store"], q, top_k=top_k, min_score=min_score
        )
    st.markdown("### 回答")
    st.write(text)

    with st.expander(f"依据（{len(hits)} 段）", expanded=True):
        for h in hits:
            st.markdown(f"**［{h['source']}#{h['index']}］** 相似度 {h['score']:.3f}")
            st.caption(h["text"][:400].replace("\n", " "))
