# ask-my-notes

把我的笔记变成能问的东西：问一句，从文档里找出相关的几段，让模型照着这几段回答，并标出处。

## 现在到哪一步了

- 切块：能用（`src/split.py`）
- 检索：能用，真 embedding（`src/real_embed.py` + `src/search_real.py`），走百炼的 `qwen3.7-text-embedding-flash`
- 调模型：接上了（`qwen3.7-flash`）
- 链路：`python ask.py ../docs "问题"` → 检索 top-4 → 拼 prompt → 回答 + 标出处

也就是说：现在能证明"找出相关段落"这件事成立，还不能证明"回答得好"。

## 怎么跑

```bash
cd src
python search.py ../docs "管虫靠什么活着"
```

输出：入库多少块、每块相似度、来自哪个文件第几块。

## 目录

```
ask-my-notes/
├── docs/            # 放进来的文档（md/txt）
└── src/
    ├── split.py     # 切块
    ├── fake_embed.py# 假向量（词频哈希），替代 embedding 接口
    └── search.py    # 检索
```

## 现在的短板（还是没解决的）

1. ~~没有增量更新~~ → **已做向量缓存**（2026-12-08）：文本没变的块直接读 `.cache/vectors.json`，只算新增或改过的。缓存 key 是「文本 sha1 + 模型名」，换模型会自动全部重算。重跑验收 7/7 未受影响。
2. ~~没有向量存盘~~ → 同上一并解决（存 `.cache/vectors.json`）。
3. **阈值是拍的**：最高相似度低于 0.35 就当"资料里没有"，这个数没调过。
4. **只取 top-4**：有用的段落在第 5 名就进不了 prompt（这个真发生过，见 FAILURES.md）。

## 已经做过的（踩过的坑都记在 FAILURES.md）

- 切块 → 真 embedding 检索 → Qwen 回答带出处，整条链通
- 问题改写 + 多路召回（解决"同义词接不上"）
- 桌面窗口、网页版、命令行三种用法
- 用 8 个真实问题做验收，记了 3 条失败案例
## 已知的坑

- Windows 控制台是 GBK，直接 print 中文会炸；脚本里已经 `sys.stdout.reconfigure(encoding='utf-8')`。
- PowerShell 的 `-Encoding utf8` 会写 BOM；读的时候用 `utf-8-sig`。
- **验收数字会骗人**：库里只有两篇文档时，top-3 必然全中，跑出来 5/5 毫无意义。要测就得先有几十篇、且问题之间会互相干扰。


## 三种用法

1. **命令行**：`cd src && python ask.py ../docs "问题"`
2. **桌面小窗口**：双击 `run.bat`，或 `python gui.py`
3. **网页版**：`python -m streamlit run app.py`（默认 8501 端口）

## 关于 exe

试过 PyInstaller：控制台版能打出来也能跑，窗口版在这台机器上一启动就退，抓不到报错。
结论：先不发 exe，用 bat 包一层 pythonw 代替，双击体验一样，不弹黑框。

如果以后要发 exe，两个已知的坑：
- `--onefile` 需要往临时目录解压，这台机器上解不开（Could not create temporary directory），要用 `--onedir`。
- `--windowed` 没有控制台，`sys.stdout` 是 None，代码里任何 print 都会崩。gui.py 里已经兜住了，但第三方库里的 print 兜不住。


## 另一个实现：用 LangChain 复现同一套流程

这个仓库的 `src/` 是手写实现——切块、调 embedding、算余弦、拼 prompt，每步都看得见。

另外在 `langchain_demo.py`（不在本仓库）用 LangChain 把同一件事又做了一遍：Loader 读文档 → RecursiveCharacterTextSplitter 切块 → InMemoryVectorStore 存向量 → Retriever 检索 → ChatPromptTemplate 拼提示词 → ChatOpenAI 回答。

**为什么留着两个**：手写那版能说清每一步在算什么；框架那版能看清框架替你封装了什么、以及它没替你做什么（比如阈值拒答、来源校验、失败复盘，它都没有）。

**框架那版更弱的地方**：向量只在内存里，关掉就没了；没有相似度阈值，资料里没有的内容照样编；检索不到时不会说"不知道"。

