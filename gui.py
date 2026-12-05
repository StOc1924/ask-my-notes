"""ask-my-notes 的桌面小窗口（tkinter）。

双击运行，或 python gui.py。
左边提问，右边看回答和依据。
"""

from __future__ import annotations

import os
import sys
import threading
from pathlib import Path

# 打包成窗口版时没有控制台，sys.stdout/stderr 是 None；先把它们兜住，否则任何 print 都会崩
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from ask import answer  # noqa: E402
from search_real import Store  # noqa: E402

def _root() -> Path:
    """打包成 exe 后，资料和 .env 放在 exe 旁边；直接跑脚本时用脚本目录。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


ROOT = _root()


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("ask-my-notes")
        root.geometry("980x680")

        self.store: Store | None = None

        top = ttk.Frame(root, padding=8)
        top.pack(fill="x")

        ttk.Label(top, text="文档目录").pack(side="left")
        self.dir_var = tk.StringVar(value=str(ROOT / "docs"))
        ttk.Entry(top, textvariable=self.dir_var, width=52).pack(side="left", padx=6)
        ttk.Button(top, text="选择", command=self.pick_dir).pack(side="left")
        ttk.Button(top, text="入库", command=self.load_docs).pack(side="left", padx=6)

        self.status = ttk.Label(top, text="还没入库")
        self.status.pack(side="left", padx=10)

        qbar = ttk.Frame(root, padding=(8, 0))
        qbar.pack(fill="x")
        ttk.Label(qbar, text="提问").pack(side="left")
        self.q_var = tk.StringVar()
        ent = ttk.Entry(qbar, textvariable=self.q_var, width=70)
        ent.pack(side="left", padx=6, fill="x", expand=True)
        ent.bind("<Return>", lambda _e: self.ask())
        self.ask_btn = ttk.Button(qbar, text="问", command=self.ask)
        self.ask_btn.pack(side="left")

        self.ans = tk.Text(root, height=10, wrap="word")
        self.ans.pack(fill="both", expand=True, padx=8, pady=(8, 4))

        ttk.Label(root, text="依据").pack(anchor="w", padx=8)
        self.evi = tk.Text(root, height=10, wrap="word")
        self.evi.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.load_docs()

    def pick_dir(self) -> None:
        d = filedialog.askdirectory(initialdir=self.dir_var.get())
        if d:
            self.dir_var.set(d)
            self.store = None
            self.status.config(text="目录已改，记得点入库")

    def load_docs(self) -> None:
        self.status.config(text="入库中…")

        def work() -> None:
            try:
                s = Store()
                n = s.add_docs(self.dir_var.get())
                self.store = s
                self.root.after(0, lambda: self.status.config(text=f"已入库 {n} 块"))
            except Exception as e:  # noqa: BLE001
                msg = f"{type(e).__name__}: {e}"
                self.root.after(0, lambda: self.status.config(text="入库失败"))
                self.root.after(0, lambda: messagebox.showerror("入库失败", msg))

        threading.Thread(target=work, daemon=True).start()

    def ask(self) -> None:
        q = self.q_var.get().strip()
        if not q:
            return
        if self.store is None:
            messagebox.showinfo("先入库", "还没入库，先点上面的「入库」。")
            return
        self.ask_btn.config(state="disabled")
        self.ans.delete("1.0", "end")
        self.ans.insert("end", "检索中…\n")

        def work() -> None:
            try:
                text, hits = answer(self.store, q)
            except Exception as e:  # noqa: BLE001
                msg = f"{type(e).__name__}: {e}"
                self.root.after(0, lambda: self._show("出错：\n" + msg, []))
                return
            self.root.after(0, lambda: self._show(text, hits))

        threading.Thread(target=work, daemon=True).start()

    def _show(self, text: str, hits: list[dict]) -> None:
        self.ask_btn.config(state="normal")
        self.ans.delete("1.0", "end")
        self.ans.insert("end", text)

        self.evi.delete("1.0", "end")
        for h in hits:
            self.evi.insert(
                "end", f"［{h['source']}#{h['index']}］相似度 {h['score']:.3f}\n"
            )
            self.evi.insert("end", h["text"][:300].replace("\n", " ") + "\n\n")


def main() -> None:
    root = tk.Tk()
    try:
        style = ttk.Style()
        style.theme_use("vista")
    except Exception:
        pass
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()


