# Code-analysis — 智能代码分析助手

基于 RAG（检索增强生成）与 LLM Agent 架构的智能代码分析系统。支持代码审查、安全分析、性能诊断、重构建议，内置多维度专家知识库，可通过上传文档持续扩展知识。

## 目录

- [功能特性](#功能特性)
- [技术栈](#技术栈)
- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [API 接口](#api-接口)
- [配置说明](#配置说明)
- [Docker 部署](#docker-部署)
- [License](#license)

## 功能特性

- **智能代码分析**：自动识别代码语言，从正确性、安全性、性能、可读性、可维护性五个维度分析
- **RAG 文档问答**：上传文档构建知识库，基于检索增强生成回答问题，附带来源引用
- **文档总结**：对上传的文档自动生成结构化摘要
- **Agent 自动路由**：LangGraph ReAct Agent 根据用户意图自动选择工具或直接对话
- **多轮对话记忆**：支持上下文窗口记忆（最近 3 轮），对话历史持久化到 MySQL
- **会话管理**：支持多会话、会话列表查询、会话删除
- **流式输出**：SSE 实时逐字输出，前端打字机效果
- **多格式文档**：支持 `.md` / `.txt` / `.pdf` / `.docx` 上传
- **文档去重**：基于内容 SHA256 哈希自动检测重复上传
- **文档删除**：支持从向量库中删除已上传的文档
- **预置知识库**：内置代码质量、安全、性能、设计模式、重构、Code Review、测试、错误处理、架构、Git 工作流共 10 个知识库，启动时自动加载
- **专家配置**：通过 YAML 配置文件定义专家人设，换领域只需改配置
- **异步并发 Embedding**：并发调用 Embedding API，上传大文档时显著加速

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + Vite + Tailwind CSS |
| 后端 | Python + FastAPI + LangChain |
| LLM | 阿里云百炼 qwen3.5-plus（OpenAI 兼容接口） |
| Embedding | 百炼 qwen3-vl-embedding（dashscope SDK） |
| 向量数据库 | FAISS（本地持久化） |
| Agent 框架 | LangGraph ReAct Agent |
| 对话存储 | MySQL（pymysql） |

## 项目结构

```
CodeLens/
├── main.py                    # FastAPI 应用入口
├── config.py                  # 全局配置（从 .env 读取）
├── expert_profile.yaml        # 专家人设配置
├── requirements.txt           # Python 依赖
├── test_agent.py              # 端到端测试脚本
├── Dockerfile                 # Docker 多阶段构建（前后端合一）
├── .dockerignore              # Docker 构建排除文件
├── agent/                     # Agent 核心
│   ├── agent.py               # Agent 逻辑 + 对话记忆管理
│   ├── tools.py               # Tool 定义（文档问答、文档总结）
│   └── store.py               # MySQL 对话历史持久化
├── api/                       # API 接口层
│   ├── routes.py              # 全部路由（REST + SSE 流式）
│   └── schemas.py             # 请求/响应模型
├── chains/                    # LangChain 链
│   ├── rag_chain.py           # RAG 问答链
│   └── summary_chain.py       # 文档总结链
├── document/                  # 文档处理
│   └── loader.py              # 文档加载 + 语义分块
├── expert/                    # 专家系统
│   ├── profile.py             # 配置加载器
│   └── knowledge_loader.py    # 知识库自动加载
├── knowledge_base/            # 预置知识库（10 个维度）
│   ├── code_quality.md
│   ├── security.md
│   ├── performance.md
│   ├── design_patterns.md
│   ├── refactoring.md
│   ├── code_review.md
│   ├── testing.md
│   ├── error_handling.md
│   ├── architecture.md
│   └── git_workflow.md
├── models/                    # 模型封装
│   ├── llm.py                 # LLM（百炼 OpenAI 兼容接口）
│   └── embedding.py           # Embedding（同步 + 异步并发）
├── vectorstore/               # 向量存储
│   ├── store.py               # FAISS 索引管理
│   └── registry.py            # 文档注册表（去重）
└── web/                       # Vue 3 前端
```

## 快速开始

### 1. 环境要求

- Python 3.10+
- Node.js 18+
- MySQL 5.7+（用于对话历史持久化）
- Docker（可选，用于容器化部署）

### 2. 数据库准备

```bash
# 创建 MySQL 数据库（应用启动时会自动建表）
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS codelens DEFAULT CHARACTER SET utf8mb4;"
```

### 3. 后端配置

```bash
python -m venv .venv

# 激活虚拟环境（Windows PowerShell）
.venv/Scripts/Activate.ps1

# 激活虚拟环境（Linux / macOS）
# source .venv/bin/activate

pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，填入你的阿里云百炼 API Key 和 MySQL 连接信息
```

### 4. 前端配置

```bash
cd web
npm install
cd ..
```

### 5. 启动服务

```powershell
# 终端 1：启动后端
.venv/Scripts/python -m uvicorn main:app --host 0.0.0.0 --port 8000

# 终端 2：启动前端
cd web
npm run dev
```

浏览器打开 http://localhost:5173

### 6. 运行测试

```powershell
.venv/Scripts/python test_agent.py
```

## API 接口

### 基础

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/health` | 健康检查 |
| `GET` | `/api/ping` | 连通性测试 |

### 文档管理

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/upload` | 上传文档（.md / .txt / .pdf / .docx） |
| `GET` | `/api/documents` | 已入库文档列表 |
| `DELETE` | `/api/documents/{filename}` | 删除指定文档 |

### 会话管理

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/sessions` | 会话列表 |
| `GET` | `/api/sessions/{id}/messages` | 会话历史消息 |
| `DELETE` | `/api/sessions/{id}` | 删除指定会话 |

### RAG 问答

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/chat` | RAG 问答（非流式） |
| `POST` | `/api/chat/stream` | RAG 问答（流式 SSE） |

### Agent 对话

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/agent/chat` | Agent 智能对话（非流式） |
| `POST` | `/api/agent/chat/stream` | Agent 智能对话（流式 SSE） |

### 文档总结

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/summary` | 文档总结（非流式） |
| `POST` | `/api/summary/stream` | 文档总结（流式 SSE） |

## 配置说明

### 环境变量（.env）

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DASHSCOPE_API_KEY` | 阿里云百炼 API Key（必填） | — |
| `LLM_MODEL` | LLM 模型名称 | `qwen3.5-plus` |
| `EMBEDDING_MODEL` | Embedding 模型名称 | `qwen3-vl-embedding` |
| `LLM_BASE_URL` | LLM API 地址 | `https://dashscope.aliyuncs.com/compatible-mode/v1` |
| `EMBEDDING_CONCURRENCY` | Embedding 并发数 | `5` |
| `MYSQL_HOST` | MySQL 主机 | `127.0.0.1` |
| `MYSQL_PORT` | MySQL 端口 | `3306` |
| `MYSQL_USER` | MySQL 用户名 | `root` |
| `MYSQL_PASSWORD` | MySQL 密码 | — |
| `MYSQL_DATABASE` | MySQL 数据库名 | `codelens` |

### 专家配置（expert_profile.yaml）

修改 `persona` 字段可自定义专家人设，修改 `knowledge_files` 可调整预置知识库。换领域（如法律、医疗）只需修改此文件和对应的知识库文档，代码无需改动。

```yaml
# expert_profile.yaml 示例
name: "代码分析助手"
persona: |
  你是一位资深全栈代码分析专家...
knowledge_base_dir: "knowledge_base"
knowledge_files:
  - code_quality.md
  - security.md
  # ... 可自由增减
```

## Docker 部署

```bash
# 构建镜像（多阶段：先构建前端，再集成到后端）
docker build -t codelens .

# 运行（需配置环境变量）
docker run -p 8000:8000 \
  -e DASHSCOPE_API_KEY=你的key \
  -e MYSQL_HOST=你的MySQL主机 \
  -e MYSQL_PASSWORD=你的密码 \
  codelens
```

浏览器打开 http://localhost:8000 ，前后端合并在同一个服务中。

> **注意**：Docker 部署时需确保 MySQL 服务可被容器访问。如 MySQL 也在 Docker 中运行，建议使用 `--network` 或 Docker Compose 编排。

## License

MIT
