# MindNote — AI 驱动的智能笔记助手

**版本**: v2.0.1

AI 驱动的个人知识管理工具，融合 **多 Agent 协作 + RAG 知识库 + 智能笔记 + 间隔重复回顾**，让知识不再沉睡。

---

## 目录

- [核心特性](#核心特性)
- [技术栈](#技术栈)
- [项目架构](#项目架构)
- [快速开始](#快速开始)
- [项目结构](#项目结构)
- [API 文档](#api-文档)
- [配置说明](#配置说明)
- [故障排除](#故障排除)
- [联系方式](#联系方式)

---

## 核心特性

| 特性 | 说明 |
|------|------|
| **🤖 多 Agent AI 助手** | Supervisor 调度笔记、RAG、复习三个专业 Agent，MCP 跨进程调用工具，Human-in-the-Loop 安全确认 |
| **📚 RAG 知识库** | 上传 PDF/TXT/MD/PPTX/DOCX，自动切片向量化，HyDE + 混合检索 + Cross-encoder 重排序 |
| **📝 智能笔记** | Tiptap 富文本编辑器 + 笔记本分类 + 标签 + AI 续写/扩写/摘要 |
| **🔄 间隔重复回顾** | 艾宾浩斯遗忘曲线（1/2/4/7/15/30 天），AI 自动出选择题辅助巩固 |
| **💬 多会话 AI 对话** | 支持上下文对话、流式 SSE 输出、Agent 中断恢复 |
| **📄 文档管理** | 多格式文档上传、可视化切片详情、MD5 去重、PDF 图片提取 |
| **🗂️ 笔记本管理** | 笔记本/笔记两级结构，支持分类、标签、置顶、语义搜索 |
| **🔒 JWT 用户隔离** | 独立 Django 用户服务，知识库和笔记按用户隔离 |
| **🌐 中英文切换** | 前端 i18n 国际化 |

---

## 技术栈

### 后端

| 技术 | 用途 |
|------|------|
| FastAPI | 高性能异步 Web 框架 |
| LangChain + LangGraph | Agent 编排（Supervisor 模式）、RAG 流程 |
| ChromaDB | 向量数据库（HyDE + BM25 混合检索） |
| SQLAlchemy 2.0 (async) | MySQL ORM |
| Django + DRF | 用户认证服务（JWT） |
| MySQL + Redis | 数据持久化 + 缓存 |
| DashScope / Ollama | 大模型接入（Qwen3 系列 / 本地模型） |
| MCP | 跨进程工具调用协议 |
| Sentence-Transformers | 文本嵌入 |

### 前端

| 技术 | 用途 |
|------|------|
| Vue 3 (Composition API) | 前端框架 |
| Vite 7 | 构建工具 |
| Vant 4 | 移动端 UI 组件库 |
| Tiptap | 富文本编辑器 |
| Pinia | 状态管理 |
| Vue Router | 路由管理 |
| Vue i18n | 国际化（中/英） |

---

## 项目架构

```
+-- Frontend (Vue 3) -----------------------+
|  AIChat · NoteEditor · DailyReview        |
|  KnowledgeBase · Sessions · Settings      |
+--------------------+----------------------+
                     | proxy
+--------------------v----------------------+
|             FastAPI Backend (8000)         |
|  +-- Supervisor Agent (路由决策) ------+  |
|  |  Note Agent  |  RAG Agent           |  |
|  |  Review Agent|  MCP Servers         |  |
|  +----+----+----+---------+------------+  |
+-------v----v-------------v---------------+
    MySQL    Redis      ChromaDB (向量)
      8.0      7
```

### Agent 协作流程

系统采用 **Supervisor + 专业 Agent** 模式：

1. **用户提问** -> Supervisor Agent 分析意图，路由到对应 Agent
2. **Note Agent** -> 搜索、创建、统计笔记（MCP 调用）
3. **RAG Agent** -> 知识库检索、生成总结（HyDE + 混合检索 + 重排序）
4. **Review Agent** -> 获取今日回顾、标记完成（MCP 调用）
5. 关键操作（创建笔记、标记复习）触发 **Human-in-the-Loop**，请求用户确认后执行

---

## 快速开始

### 环境要求

| 环境 | 版本 |
|------|------|
| Python | 3.12+ |
| uv | 0.11+ |
| Node.js | 18+ |

### 1. 克隆并安装

```bash
git clone https://github.com/YSXY3208/mindnote.git
cd mindnote

# 后端
cd backend && uv sync
cd ../DjangoUserService && uv sync
cd ../front && npm install
```

### 2. 配置环境变量

#### 后端 `backend/.env`

```env
LLM_TYPE=ALIYUN
ALIYUN_ACCESS_KEY_SECRET=your_api_key
CHAT_MODEL_NAME=qwen3-max
EMBED_MODEL_TYPE=ALIYUN
ALIYUN_EMBED_MODEL_NAME=text-embedding-v2
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_HOST=localhost
MYSQL_DATABASE=chat_history
REDIS_HOST=localhost
SECRET_KEY=your_jwt_secret
DJANGO_API_URL=http://127.0.0.1:8001
```

#### 用户服务 `DjangoUserService/.env`

```env
JWT_SECRET_KEY=your_jwt_secret
DB_HOST=localhost
DB_NAME=user_service
DB_USER=root
DB_PASSWORD=your_password
REDIS_CACHE_URL=redis://localhost:6379/1
```

```bash
# 执行 Django 迁移
cd DjangoUserService && uv run python manage.py migrate
```

### 3. 启动服务

```bash
# 基础设施（MySQL + Redis）
docker compose up mysql redis -d

# 后端
cd backend && uv run python -m uvicorn main:app --reload --port 8000

# 用户服务（新终端）
cd DjangoUserService && uv run python manage.py runserver 8001

# 前端（新终端）
cd front && npm run dev
```

### Docker 全栈部署

```bash
docker compose up -d
```

访问 http://localhost:3000

---

## 项目结构

```
mindnote/
  backend/                     # FastAPI 后端
    app/
      agent/graph/             # 多 Agent 系统（Supervisor + 3 专业 Agent）
      config/                  # YAML 配置
      core/                    # 中间件（限流、日志、异常处理）
      db/                      # MySQL + Redis 配置
      models/                  # ORM 模型（笔记、笔记本、复习记录）
      prompt/                  # 提示词模板（10 个）
      rag/                     # RAG 引擎
        document_handler/      # 文档解析（txt/pdf/md/pptx/docx）
        retrievers/            # 混合检索（BM25 + Vector）
        md5_manager/           # MD5 去重
        rag_service.py         # RAG 服务（HyDE）
        vector_store.py        # ChromaDB 封装
      router/                  # API 路由
      services/                # 业务逻辑
      utils/                   # 工具函数
    mcp_servers/               # MCP 服务器
    main.py
  DjangoUserService/           # Django 用户服务
    apps/user/                 # 注册/登录/认证
    apps/file/                 # 文件上传
    api.md                     # 用户服务 API 文档
  front/                       # Vue 3 前端
    src/views/                 # 页面组件（12 个）
    src/components/            # 通用组件
    src/store/                 # Pinia 状态管理
    src/i18n/locales/          # 中/英文翻译
  docker-compose.yml
  start_all.bat                # Windows 一键启动
```

---

## API 文档

| 端点 | 说明 |
|------|------|
| `POST /chat/agent/query/stream` | Agent 流式对话（SSE） |
| `POST /chat/agent/resume/stream` | Human-in-the-Loop 恢复 |
| `POST /chat/rag/query` | RAG 检索查询 |
| `POST /chat/reorder` | 文档重排序 |
| `GET /chat/session/{id}` | 获取会话历史 |
| `DELETE /chat/session/{id}` | 删除会话 |
| `GET /chat/sessions` | 所有会话列表 |
| `POST /knowledge/add/single` | 上传单个文档 |
| `POST /knowledge/add/multiple/stream` | 批量上传（SSE 进度） |
| `GET /knowledge/list` | 文档列表 |
| `GET /knowledge/detail` | 文档详情 |
| `GET /knowledge/chunks` | 文档切片详情 |
| `DELETE /knowledge/clean` | 清空用户向量 |
| `GET /knowledge/md5/list` | MD5 记录列表 |
| `GET /knowledge/image/{md5}/{fn}` | 获取 PDF 提取图片（JWT 鉴权） |
| `POST /note/` | 创建笔记 + 自动向量化 |
| `GET /note/` | 笔记列表 |
| `GET /note/search` | 语义搜索笔记 |
| `GET /notebook/` | 笔记本 CRUD |
| `GET /review/today` | 今日回顾列表 |
| `POST /review/done/{id}` | 标记回顾完成 |
| `GET /review/question/{id}` | 生成复习选择题 |
| `POST /user/register` | 注册 |
| `POST /user/login` | 登录 |
| `POST /user/info` | 获取用户信息 |

启动后浏览交互式文档：http://localhost:8000/docs

---

## 配置说明

### LLM 切换

| 变量 | 取值 | 说明 |
|------|------|------|
| `LLM_TYPE` | `ALIYUN` / `OLLAMA` | 选择大模型来源 |
| `EMBED_MODEL_TYPE` | `ALIYUN` / `OLLAMA` | 选择嵌入模型来源 |
| `VISION_MODEL_TYPE` | `ALIYUN` / `OLLAMA` | PDF 图片描述模型 |

- **ALIYUN 模式**：使用 DashScope（通义千问），需配置 `ALIYUN_ACCESS_KEY_SECRET`
- **OLLAMA 模式**：使用本地模型，需提前 `ollama pull <模型名>`

### 重排序模型

配置 `RERANKER_MODEL_PATH` 指向本地下载的 Qwen3-Reranker 模型路径，系统自动从 ModelScope 加载。

### 限流

`RATE_LIMIT_ENABLED=false` 可一键关闭所有路由上的限流，开发调试阶段建议关闭。

---

## 故障排除

| 问题 | 排查方向 |
|------|----------|
| API Key 错误 | 检查 `ALIYUN_ACCESS_KEY_SECRET` 是否已正确填写，开头是否为 `sk-` |
| 数据库连接失败 | 确认 MySQL / Redis 服务已启动 |
| ChromaDB 异常 | 检查 `chroma.yaml` 中的 `persist_directory` 路径是否存在 |
| 重排序模型加载失败 | 确认 `RERANKER_MODEL_PATH` 指向有效路径 |
| Ollama 连接失败 | 确认 `ollama serve` 在运行，端口 11434 未占用 |
| uv trampoline 错误 | 项目改名后需删除 `.venv` 并用 `uv venv` 重新创建 |

---

## 联系方式

- Email: 3512252691@qq.com
- QQ: 3512252691

---

## License

本项目基于 MIT 协议开源，详见 [LICENSE](LICENSE) 文件。
