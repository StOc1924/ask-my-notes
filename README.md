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

## 下一步（按顺序）

1. 把 `fake_embed.py` 换成真的 embedding 接口——这是唯一一处必须改的。
2. 写 `ask.py`：检索 top-k，拼进 prompt，要求模型只能用这些内容回答并标出处。
3. 加一个"答不上来"的判断：最高相似度低于阈值就明说资料里没有。
4. streamlit 界面。
5. 五个固定问题做验收（`eval/`）。

## 已知的坑

- Windows 控制台是 GBK，直接 print 中文会炸；脚本里已经 `sys.stdout.reconfigure(encoding='utf-8')`。
- PowerShell 的 `-Encoding utf8` 会写 BOM；读的时候用 `utf-8-sig`。
- **验收数字会骗人**：库里只有两篇文档时，top-3 必然全中，跑出来 5/5 毫无意义。要测就得先有几十篇、且问题之间会互相干扰。


## 三种用法

1. **命令行**：`cd src && python ask.py ../docs "问题"`
2. **桌面小窗口**：双击 `打开问笔记.bat`（桌面也放了一份），或 `python gui.py`
3. **网页版**：`python -m streamlit run app.py`（默认 8501 端口）

## 关于 exe

试过 PyInstaller：控制台版能打出来也能跑，窗口版在这台机器上一启动就退，抓不到报错。
结论：先不发 exe，用 bat 包一层 pythonw 代替，双击体验一样，不弹黑框。

如果以后要发 exe，两个已知的坑：
- `--onefile` 需要往临时目录解压，这台机器上解不开（Could not create temporary directory），要用 `--onedir`。
- `--windowed` 没有控制台，`sys.stdout` 是 None，代码里任何 print 都会崩。gui.py 里已经兜住了，但第三方库里的 print 兜不住。
