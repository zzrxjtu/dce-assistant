# DCE-Assistant

数据中心能效 AI 研究助手 — Data Center Energy Efficiency AI Assistant

面向数据中心能效优化领域的垂直 AI 研究助手，集成流式对话、知识库 RAG、长期记忆、多 Agent 深度研究和领域专业工具。

## 功能概览

| 模块 | 说明 |
|------|------|
| **流式 AI 对话** | SSE 实时输出，Thinking 过程折叠展示，多轮上下文对话 |
| **知识库 RAG** | 上传 PDF/TXT/MD → 自动分块向量化 → 对话时语义检索注入上下文 |
| **长期记忆** | 自动摘要历史对话 → 向量化存储 → 跨会话语义召回 |
| **深度研究** | 6 Agent 流水线（规划→检索→分析→综合→撰写→评审），SSE 实时展示进度 |
| **领域工具** | PUE 计算器、制冷方案对比（5年TCO）、碳排放估算（含区域电网因子） |
| **附件支持** | 上传文件内容自动注入当次对话上下文 |

## 技术栈

**后端**: FastAPI · SQLAlchemy · PostgreSQL 15 · Redis 7 · Milvus 2.3 · LangGraph · DashScope (Qwen/DeepSeek)

**前端**: React 19 · TypeScript · Arco Design · Zustand · Tailwind CSS · Vite · ECharts

**基础设施**: Docker Compose（PostgreSQL + Redis + Milvus + etcd + MinIO + Elasticsearch）

## 架构

```
浏览器
  ↕ HTTP / SSE
React 前端 (:5173)
  ↕ /api/* Vite Proxy
FastAPI 后端 (:8000)
  ├── PostgreSQL (:5432)  — 用户、会话、消息、知识库元数据
  ├── Redis (:6379)       — 会话缓存、研究取消信号
  └── Milvus (:19530)     — 文档向量 + 记忆向量
       ├── etcd            — 元数据
       └── MinIO           — 对象存储
```

## 快速开始

### 前置要求

- Docker & Docker Compose
- Node.js >= 18
- Python >= 3.10
- [DashScope API Key](https://dashscope.console.aliyun.com/)（阿里云百炼平台）

### 1. 克隆项目

```bash
git clone https://github.com/zzrxjtu/dce-assistant.git
cd dce-assistant
```

### 2. 配置环境变量

```bash
cp backend/.env.example backend/.env
```

编辑 `backend/.env`，填入你的 API Key：

```env
DASHSCOPE_API_KEY=sk-your-actual-key-here
```

### 3. 启动基础服务

```bash
docker compose up -d postgres redis etcd minio milvus
```

等待所有服务健康就绪（约 30-60 秒）：

```bash
docker compose ps
```

### 4. 启动后端

```bash
cd backend
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
cd app
python main.py
```

后端运行在 http://localhost:8000，API 文档：http://localhost:8000/docs

### 5. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端运行在 http://localhost:5173

### 6. 开始使用

打开浏览器访问 http://localhost:5173，注册账号后即可使用。

## 深度研究 Agent 流水线

```
Planner → Explorer → Analyzer → Synthesizer → Composer → Reviewer
研究规划    信息检索    数据分析    知识综合     报告撰写    质量评审
```

每个 Agent 配置独立的 LLM 模型和温度参数：

| Agent | 模型 | 温度 | 职责 |
|-------|------|------|------|
| Planner | deepseek-v3 | 0.3 | 分解研究问题，制定搜索策略 |
| Explorer | qwen-plus | 0.5 | 执行 Web 搜索，收集信息源 |
| Analyzer | deepseek-v3 | 0.2 | 提取关键数据点，数据分析 |
| Synthesizer | qwen-plus | 0.6 | 交叉验证，综合多源信息 |
| Composer | deepseek-v3 | 0.7 | 撰写结构化研究报告 |
| Reviewer | deepseek-v3 | 0.1 | 质量评审，输出评分与改进建议 |

## 领域工具

### PUE 计算器
输入 IT 设备功耗和各分项（制冷、供电、照明、其他），计算 PUE 值和 DCiE，输出能耗拆解和优化建议。

### 制冷方案对比
对比风冷/水冷/液冷/自然冷却四种方案，计算 5 年 TCO、PUE 贡献和适用场景，推荐最优方案。

### 碳排放估算
按区域电网排放因子（华北/华东/华南/华中/西北/西南）估算年度碳足迹，支持光伏减排模拟。

## API 端点

| 模块 | 端点前缀 | 说明 |
|------|----------|------|
| 认证 | `/auth` | 注册、登录、用户信息 |
| 会话 | `/sessions` | CRUD、历史消息 |
| 对话 | `/chat` | SSE 流式对话 |
| 知识库 | `/knowledge` | 知识库管理、文档上传 |
| 记忆 | `/memory` | 长期记忆 CRUD |
| 能效工具 | `/energy` | PUE、制冷、碳排放计算 |
| 深度研究 | `/research` | 启动研究、进度查询 |

完整 API 文档请访问后端 `/docs` 端点。

## 项目结构

```
dce-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI 入口
│   │   ├── config/                 # 配置（settings, llm_config）
│   │   ├── core/                   # 基础设施（database, security, redis, milvus）
│   │   ├── models/                 # SQLAlchemy 模型
│   │   ├── routers/                # API 路由
│   │   ├── schemas/                # Pydantic 数据模型
│   │   └── services/               # 业务逻辑
│   │       └── deep_research/
│   │           ├── agents/         # 6 个研究 Agent
│   │           ├── graph.py        # LangGraph 工作流
│   │           └── state.py        # 研究状态定义
│   ├── .env.example                # 环境变量模板
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/                    # Axios API 层
│   │   ├── components/             # 通用组件
│   │   ├── hooks/                  # 自定义 Hook（SSE）
│   │   ├── layouts/                # 布局（Sidebar, TopNav）
│   │   ├── pages/                  # 页面
│   │   │   ├── chat/               # 对话页
│   │   │   └── tools/              # 工具页（PUE, 制冷, 碳排放）
│   │   ├── stores/                 # Zustand 状态管理
│   │   └── styles/                 # 全局样式
│   ├── package.json
│   ├── vite.config.ts
│   └── tailwind.config.ts
├── docker-compose.yml              # 基础服务编排
└── doc/                            # 项目文档
```

## Docker 一键部署

```bash
# 复制并配置环境变量
cp backend/.env.example backend/.env
# 编辑 backend/.env 填入 DASHSCOPE_API_KEY

# 启动所有服务（含后端）
docker compose up -d

# 前端仍需单独启动
cd frontend && npm install && npm run dev
```

## 环境变量说明

| 变量 | 必填 | 说明 |
|------|------|------|
| `DASHSCOPE_API_KEY` | 是 | 阿里云 DashScope API Key |
| `DASHSCOPE_BASE_URL` | 否 | DashScope API 地址（默认已配置） |
| `DEFAULT_MODEL` | 否 | 默认 LLM 模型（默认 qwen-plus） |
| `JWT_SECRET_KEY` | 生产必填 | JWT 签名密钥（开发环境有默认值） |
| `SERPER_API_KEY` | 否 | Serper Web 搜索 API Key（深度研究用） |
| `POSTGRES_*` | 否 | PostgreSQL 连接信息（Docker 默认已配置） |
| `REDIS_*` | 否 | Redis 连接信息（Docker 默认已配置） |
| `MILVUS_*` | 否 | Milvus 连接信息（Docker 默认已配置） |

完整变量列表见 `backend/.env.example`。

## License

MIT
