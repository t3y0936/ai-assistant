# RAG 课程知识问答实验

把手写的 RAG 流水线（切块 → embedding → 向量检索 → 拼 prompt → 生成）跑通并评测，
之后用 LangChain 重写对比，验证「框架不改变效果」。

## 一句话

同一份语料、同一个向量库、同一个 k，**手写版与 LangChain 版命中率完全一致（24/30 = 80%，未中 6 条逐条相同）**。
差异只在代码量、依赖体积和可维护性。

## 数据与指标

| 项目 | 值 |
|---|---|
| 语料 | 项目根目录 `README.md` + `notes/*.md` |
| 切块 | 按段落合并，每块 ≈300 字，共 **24 块** |
| Embedding | `bge-m3`（Ollama，**1024 维**） |
| 向量库 | Chroma persistent（`D:\learn\data\chroma`，集合 `notes`，cosine） |
| 生成模型 | `qwen2.5:3b`（Ollama，temperature 0.1） |
| 测试集 | **30 条**问题，每条带期望关键字（`eval_rag.py` 的 `TESTS`） |
| **命中率** | 手写版 **24/30 = 80.0%**，LangChain 版 **24/30 = 80.0%** |

### k 曲线（30 条题，k=1..10）

| k | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| 命中 | 15 | 22 | **24** | 25 | 26 | 27 | 27 | 28 | 28 | 29 |
| 命中率 | 50.0% | 73.3% | **80.0%** | 83.3% | 86.7% | 90.0% | 90.0% | 93.3% | 93.3% | 96.7% |

**k=3 是性价比拐点**：k=2→3 涨 6.7 个点，之后每加 1 只涨 3.3，但 prompt 噪声与 token 成本上升。

### 错误分析（6 条未命中）

| 问题 | 期望关键字 | 含关键字块排名 | 原因 |
|---|---|---|---|
| 数据库配置在哪？ | DATABASE_URL | 第 5（块 14，dist 0.4535） | 被 k=3 截断 |
| 本地怎么运行这个项目？ | uvicorn | 第 10/14/15/19 | **关键字选错**（该块写的是 `fastapi dev main.py`） |
| 服务器上怎么更新代码？ | git pull | 第 6 / 22 | 被截断 + 切块混杂 |
| 项目① 怎么启动？ | streamlit run | 第 8（块 6，dist 0.4381） | 被截断 |
| 有没有自动化部署？ | CI/CD | 第 19（块 19，dist 0.5315） | 切块把多主题并进一块 |
| 项目里怎么测试接口？ | Swagger | 第 4（块 1，dist 0.4093） | 被截断 |

三类原因：① 测试集关键字选错 1 条 ② k=3 截断 4 条 ③ 切块混主题 1 条。

## 手写版 vs LangChain 版

| | 手写版 | LangChain 版 |
|---|---|---|
| 检索代码 | `query_rag01.py` 22 行（自己 embed、算 cos、排序、取前 3） | 核心 5 行（`OllamaEmbeddings` + `Chroma` + `similarity_search`） |
| 依赖 | `requests` + `chromadb` | 再加 8 个 langchain 包（`langchain` 1.7.1 / `langchain-chroma` 1.2.0 / `langchain-ollama` 1.2.0 / `langchain-core` 1.9.6 …） |
| 检索结果 | — | **逐条一致**（同序、同内容、同相似度） |
| 命中率 | 24/30 = 80.0% | 24/30 = 80.0% |

端到端问答（`lc_ask.py` vs `ask_demo.py`）也做了对比，关键在 prompt：

- **无约束 prompt**（少了「不要编造」那句）→ 模型编出一个 `FROM python:3.9-slim` 的 Dockerfile（真实镜像是 3.12，且 README 里根本没有 Dockerfile 内容）。
- **加约束 prompt** → 不再编造，但会把检索到的内容说成「资料里没有提到」（漏答），约 30% 的题偏保守。
- **检索命中 ≠ 回答正确**：问「项目一共几个接口」时块命中了，模型仍答成「项目② 1 个接口」（实际 8 个）。

## 文件

| 文件 | 作用 |
|---|---|
| `chunk_demo.py` / `chunk_demo2.py` | 固定长度切块 → 按段落合并切块（最终用后者） |
| `embed_demo.py` | 调 Ollama `bge-m3` 拿向量 + 余弦相似度实测 |
| `build_rag01.py` | 切块 + embedding + 写入 chroma 集合 `notes` |
| `query_rag01.py` | 手写检索（余弦相似度，n_results=3） |
| `ask_demo.py` | 手写检索 + Ollama 生成（含「不要编造」约束） |
| `eval_rag.py` | 30 条测试集 + 命中率（`TESTS` / `OUT_TESTS`） |
| `eval_k.py` | k 曲线实验（k=1..10 命中率） |
| `eval_detail.py` | 错题分析：打印未命中题的 3 个块与 dist |
| `lc_demo.py` | LangChain 接同一向量库的最小示例 |
| `lc_eval.py` | LangChain 版 30 条评测（与手写版同结果） |
| `lc_ask.py` | LangChain 版端到端问答（检索 + 生成） |
| `requirements-rag.txt` | RAG 相关依赖 |

## 复现

```bash
# 1. 向量库（只需一次）
python xuexi/rag_01/build_rag01.py

# 2. 手写版评测
python xuexi/rag_01/eval_rag.py
python xuexi/rag_01/eval_k.py

# 3. LangChain 版评测
python xuexi/rag_01/lc_eval.py

# 4. 端到端问答
python xuexi/rag_01/ask_demo.py
python xuexi/rag_01/lc_ask.py
```

前置：本机 Ollama 在 11434 端口运行，且已 `ollama pull bge-m3`、`ollama pull qwen2.5:3b`。

## 已知限制

- 语料目前是项目 README + 笔记，不是真正的课程材料（毕设定课后需换成教材内容并重出测试集）。
- 只评了检索命中（关键字匹配），没有人工评分回答质量。
- 生成模型是 3b 小模型，表格类问题（如「几个接口」）容易数错。
- 未接入流式；FastAPI 侧 `/conversations/{id}/ask` 是 server 端调用 Ollama，服务器上没有 Ollama 所以线上会 502（本机可用）。
