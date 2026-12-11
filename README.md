# AI 对话应用（两个项目）

同一个业务，两种形态：

- **项目① 对话式 AI 应用**（Streamlit + DeepSeek API）：面向使用者的网页界面，支持多会话、自定义人设、流式输出。
- **项目② 对话管理 API**（FastAPI + MySQL + JWT）：面向开发者的后端接口，提供用户注册登录、对话与消息的增删查，含多用户数据隔离。

## 在线环境

| 项目 | 地址 | 说明 |
|---|---|---|
| 项目① AI 对话助手 | https://ai-assistant-t3y0936.streamlit.app | Streamlit Cloud，免登录可试 |
| 项目② 对话管理 API | http://43.139.87.241/docs | FastAPI，Swagger 页面可直接调 |

> 项目① 依赖见根目录 `requirements.txt`（Streamlit 版），项目② 依赖见 `xuexi/fastapi_01/requirements-api.txt`（FastAPI 版）。**两者不通用，别混装。**

---

# 项目① 对话式 AI 应用

## 功能

- **多会话管理**：新建、切换、删除对话，历史自动保存到本地
- **自定义人设**：每个对话可独立设置昵称和性格，切换对话时人设自动恢复
- **流式输出**：回答逐字显示，不用等整段生成完
- **Token 统计**：每次回答显示输入/输出 token 数，方便估算成本
- **错误提示**：Key 无效、余额不足、网络不通都有明确中文提示

## 技术栈

| 层 | 选型 |
|---|---|
| 界面 | Streamlit 1.67.0 |
| 模型调用 | OpenAI SDK 3.46.0（OpenAI 兼容格式） |
| 模型 | DeepSeek `deepseek-chat` |
| 存储 | 本地 JSON 文件（`data/chats.json`） |

## 快速开始

### 1. 准备环境

需要 Python 3.10 以上（开发环境为 3.12）。

```bash
cd D:\learn
python -m venv .venv1
.\.venv1\Scripts\activate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置 API Key

去 [platform.deepseek.com](https://platform.deepseek.com) 注册并创建 API Key，然后在 PowerShell 里设置环境变量：

```powershell
$env:DEEPSEEK_API_KEY = "sk-你的key"
```

> 环境变量只对当前窗口有效。关掉窗口后要重新设置。

### 4. 启动

```bash
cd D:\learn
streamlit run xuexi/app.py
```

浏览器会自动打开 `http://localhost:8501`。

---

# 项目② 对话管理 API

## 功能

- **用户体系**：注册（bcrypt 哈希存密码）、登录（签发 JWT）
- **JWT 鉴权**：`HTTPBearer`，token 有效期 60 分钟，失效返回 401
- **对话 CRUD**：创建、列表（带消息数统计）、按 ID 查询
- **消息 CRUD**：给对话追加消息、按时间正序读取
- **AI 对话**：发一条消息后自动调用 DeepSeek 生成回复并落库，多轮上下文由服务端拼接全部历史，人设来自对话的 `persona` 字段
- **多用户隔离**：每条对话归属一个用户，越权访问返回 404（不泄露资源是否存在）
- **统一错误处理**：数据冲突（唯一约束/外键）返回 409，模型调用失败返回 502，未配置 key 返回 503，业务错误返回中文 detail

## 接口一览

| 方法 | 路径 | 鉴权 | 说明 |
|---|---|---|---|
| POST | `/register` | 否 | 注册 |
| POST | `/login` | 否 | 登录，返回 `access_token` |
| GET | `/users/me` | 是 | 当前用户信息 |
| GET | `/conversations?skip=0&limit=20` | 是 | 我的对话列表（含消息数），分页参数 `skip`（偏移，≥0）/ `limit`（条数，1–100，默认 20） |
| POST | `/conversations` | 是 | 新建对话 |
| GET | `/conversations/{conv_id}` | 是 | 查单个对话 |
| GET | `/conversations/{conv_id}/messages` | 是 | 该对话的消息（升序） |
| POST | `/conversations/{conv_id}/messages` | 是 | 发一条消息，返回 `{"user": ..., "assistant": ...}` 两条（自动调 DeepSeek） |

## 技术栈

| 层 | 选型 |
|---|---|
| 框架 | FastAPI 0.165.0 + Uvicorn 0.55.0 |
| ORM | SQLAlchemy 2.1.9 |
| 数据库 | MySQL 8.0.46（驱动 PyMySQL 1.2.4） |
| 鉴权 | JWT（python-jose 3.5.0）+ bcrypt（passlib 1.9.5） |
| 大模型 | DeepSeek API（官方 `openai` SDK，OpenAI 兼容接口） |
| Web 服务器 | Nginx 1.24（反向代理） |
| 容器 | Docker 29.1（镜像 `ai-assistant:v1`，286MB） |
| 进程管理 | systemd（宿主机 MySQL/Nginx）+ `docker --restart unless-stopped` |

## 本地运行

```bash
cd D:\learn\xuexi\fastapi_01
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements-api.txt
```

创建数据库和表（本机 MySQL 见 `db.py` 里的默认连接串）：

```bash
python db.py
```

启动（默认监听 `http://127.0.0.1:8000`）：

```bash
fastapi dev main.py
```

打开 `http://127.0.0.1:8000/docs`，用 Swagger 依次试：注册 → 登录 → 右上角 Authorize 贴 token → 调对话接口。

## 部署架构（服务器上）

```
浏览器 → Nginx (:80, 反向代理) → Docker 容器 Uvicorn (:8001) → MySQL 8 (:3306, 宿主机)
```

- **服务器**：腾讯云轻量应用服务器，2 核 2G，Ubuntu 24.04 LTS
- **容器**：`ai-assistant:v1`（286MB，基于 `python:3.12-slim`），`--restart unless-stopped` 开机自启
- **网络**：`--network host`，容器与宿主机共享网络栈 —— 容器内的 `127.0.0.1` 就是宿主机，因此能连上只允许本地连接的 `learn@localhost` 账号
- **配置**：`--env-file /etc/ai-assistant.env` 注入 `DATABASE_URL`，连接串不进镜像（换机器只改这个文件）
- **反向代理**：Nginx 转发真实 IP（`X-Real-IP` / `X-Forwarded-For`），8001 端口不对公网暴露
- **数据库**：MySQL 8.0.46，专用账号 `learn` 仅授权 `learn` 库（不用 root 连库）
- **配置管理**：`DATABASE_URL` 走环境变量，本地（3307）与服务器（3306）共用同一份代码

## 部署步骤

```bash
# 服务器上
git clone <repo> /opt/ai-assistant
cd /opt/ai-assistant

# 1. 建表（容器只跑应用，建表用 venv 跑一次即可）
python3 -m venv .venv
.venv/bin/pip install -r xuexi/fastapi_01/requirements-api.txt
.venv/bin/python xuexi/fastapi_01/db.py

# 2. 构建镜像并启动容器
docker build -t ai-assistant:v1 .
docker run -d --name ai-api --restart unless-stopped \
  --network host --env-file /etc/ai-assistant.env \
  ai-assistant:v1 uvicorn main:app --host 127.0.0.1 --port 8001

# 3. 反代生效
nginx -t && systemctl reload nginx
```

更新代码：

```bash
cd /opt/ai-assistant
git pull
docker build -t ai-assistant:v1 .
docker rm -f ai-api
docker run -d --name ai-api --restart unless-stopped \
  --network host --env-file /etc/ai-assistant.env \
  ai-assistant:v1 uvicorn main:app --host 127.0.0.1 --port 8001
```

> 容器重建后约 2 秒才开始监听，验证前先 `sleep 2`，否则会看到 Nginx 的 502。
> 日志命令：`docker logs -f ai-api`（容器化之后不再用 `journalctl -u ai-assistant`）。
> 大模型密钥通过 `--env-file` 注入（`DEEPSEEK_API_KEY`），改 key 只需重建容器，不用重新 build。

## 已知限制

- **项目② 的 AI 回复没有流式输出**：`deepseek.chat.completions.create` 一次返回全文，用户要等 2–5 秒才看到内容；流式需要改成 SSE
- **项目② 每次请求都重发全部历史**：对话越长 token 越贵、越慢，后续需要截断窗口或做摘要
- **必须在 `D:\learn` 目录下启动项目①**：数据文件用相对路径 `data/chats.json`
- **项目① 数据存本地**：换电脑或删掉 `data/` 目录，历史对话就没了（项目② 才是持久化方案）
- **项目② 无刷新令牌**：token 60 分钟过期后必须重新登录
- **项目② 列表分页上限 100 条**：`limit` 超过 100 会被 422 拒绝，需要更多数据请自行扩展（可以放宽上限或加游标分页）
- **项目② 单机部署**：数据库与后端同机，未做读写分离或连接池调优
- **无 CI/CD**：部署靠 `git pull` 手动发布

## 后续计划

- [x] 项目② 接入 DeepSeek，让 API 本身能生成回复
- [ ] 项目② 支持流式输出（SSE），现在是一次性返回全文
- [ ] 项目② 加 RAG：让对话能基于上传的文档回答
- [ ] 项目① 对话标题自动总结、搜索、导出 Markdown
- [ ] 加 GitHub Actions 做 lint 与自动部署

## 项目结构

```
D:\learn\
├── xuexi\
│   ├── app.py                    # 项目① 主程序（Streamlit）
│   └── fastapi_01\               # 项目②
│       ├── main.py               # 路由与业务逻辑
│       ├── db.py                 # 引擎、Session、ORM 模型
│       ├── requirements-api.txt  # 项目② 独立依赖
│       ├── orm_demo.py           # ORM 练习（建表/增查）
│       ├── msg_demo.py           # 关联查询练习
│       └── join_demo.py          # JOIN 聚合练习
├── data\
│   └── chats.json                # 项目① 对话数据（不进 git）
├── notes\                        # 学习笔记
├── requirements.txt              # 项目① 依赖
├── .gitignore
└── README.md
```

## 开发记录

- 2026-11：完成项目①（Streamlit 多会话 + 人设 + 流式），部署到 Streamlit Cloud
- 2026-11 下旬：FastAPI 入门 → 路由/参数/请求体校验 → 异常与中间件 → 依赖注入
- 2026-11-24：接 MySQL + SQLAlchemy ORM，把内存字典换成数据库
- 2026-11-25：SQL 实践（messages 表、JOIN 聚合、外键与索引、事务）
- 2026-12-01：注册 + 登录 + JWT 签发与校验
- 2026-12-02：多用户隔离（user_id 外键 + 全接口鉴权）
- 2026-12-03：补三处安全洞（消息接口鉴权、删除测试后门、409 统一处理）→ 部署到腾讯云 + systemd + Nginx
- 2026-12-04：绑定域名 t3y0936.cn，DNS 解析生效，等待备案
- 2026-12-07：补分页（`skip` / `limit` 校验与 `offset` / `limit` 查询）
- 2026-12-09：修复线上 500（systemd 的 `Environment=` 未生效 → 改用 `EnvironmentFile`）；Docker 容器化部署（镜像 286MB，Nginx 改指 8001，systemd 服务退役）
- 2026-12-11：消息接口接入 DeepSeek（服务端拼全部历史 + persona 作 system prompt，用户消息先落库再调模型，失败返回 502）并部署上线
