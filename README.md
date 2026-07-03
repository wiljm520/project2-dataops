# DataOps 智能效能平台

基于 AI Agent 的 DataOps 平台，支持自然语言查询数据库、Pipeline 编排与自动化调度。

## 功能特性

- **DataAgent 智能查询**：输入自然语言，自动生成 SQL 并返回查询结果
- **数据源管理**：注册 MySQL 数据源，自动同步表结构
- **Pipeline 编排**：可视化创建 DAG 流水线，支持 SQL 查询、导出、质量检查等节点
- **定时调度**：基于 Cron 表达式自动执行 Pipeline
- **审计日志**：记录所有查询操作，方便追溯

## 技术栈

| 组件     | 技术                           |
|----------|-------------------------------|
| 后端框架 | FastAPI + Python 3.10+         |
| 数据库   | MySQL 8.0 (Docker)             |
| ORM      | SQLAlchemy + MySQLdb          |
| AI 引擎  | 阿里云百炼 Qwen-Plus           |
| 任务调度 | APScheduler                    |
| 前端     | HTML + CSS + JavaScript (原生) |
| 容器化   | Docker Compose                 |

## 快速开始

### 前置条件

- Python 3.10+
- Docker & Docker Compose
- pip

### 1. 克隆项目

git clone <your-repo-url>
cd project2_dataops

### 2. 启动基础设施（MySQL）

docker compose up -d mysql

### 3. 安装 Python 依赖

pip install -r requirements.txt

### 4. 配置环境变量

创建 `.env` 文件：

DB_HOST=localhost
DB_PORT=3307
DB_USER=root
DB_PASS=root123
DB_NAME=dataops

LLM_API_KEY=sk-your-api-key
LLM_MODEL=qwen-plus
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1

### 5. 启动服务

uvicorn app.main:app --reload --host 0.0.0.0 --port 8001

访问 http://localhost:8001 查看API文档。

## 使用指南

### 1. 注册数据源

curl -X POST http://localhost:8001/api/v1/datasources \
-H "Content-Type: application/json" \
-d '{"name":"本地测试","db_type":"mysql","host":"localhost","port":3307,"user":"root","password":"root123","database":"dataops"}'

### 2.同步表结构

curl -X POST http://localhost:8001/api/v1/datasources/1/sync-schema

### 3. 智能查询

访问 http://localhost:8001/api/v1/agent/chat 进入聊天界面，输入自然语言问题。

示例问题：

- 列出所有数据源
- 显示所有表的名称
- 统计每个数据源的记录数

### 4. 创建 Pipeline 编排

访问 http://localhost:8001/api/v1/pipelines/ui 进入 Pipeline 管理界面。

- 点击「新建 Pipeline」创建流水线
- 添加节点（SQL 查询、导出、质量检查）
- 配置边（依赖关系）
- 点击「执行」运行流水线
- 查看执行历史

## API 文档

启动服务后访问 http://localhost:8001/docs 查看 Swagger 文档。

### 主要端点：

|  方法  |                  路径                 |      说明      |
|--------|---------------------------------------|---------------|
| POST   | /api/v1/datasources                   | 注册数据源     |
| GET    | /api/v1/datasources                   | 列出数据源     |
| POST   | /api/v1/datasources/{id}/sync-schema  | 同步表结构     |
| POST   | /api/v1/agent/query                   | DataAgent 查询 |
| POST   | /api/v1/pipelines                     | 创建 Pipeline  |
| GET    | /api/v1/pipelines                     | 列出 Pipelines |
| PUT    | /api/v1/pipelines/{id}                | 编辑 Pipeline  |
| DELETE | /api/v1/pipelines/{id}                | 删除 Pipeline  |
| POST   | /api/v1/pipelines/{id}/execute        | 执行 Pipeline  |
| GET    | /api/v1/pipelines/{id}/executions     | 执行历史       |
| POST   | /api/v1/pipelines/{id}/schedule       | 设置定时调度   |

## 项目结构

project2_dataops/

├── app/

│   ├── main.py               # FastAPI 应用入口

│   ├── models/

│   │   ├── orm.py             # SQLAlchemy 模型

│   │   └── schemas.py         # Pydantic 模式

│   ├── routers/

│   │   ├── datasources.py     # 数据源路由

│   │   ├── agent.py           # DataAgent 路由

│   │   └── pipelines.py       # Pipeline 路由

│   ├── services/

│   │   ├── schema_extractor.py # 表结构提取

│   │   ├── text2sql.py        # NL2SQL 引擎

│   │   ├── pipeline_executor.py # Pipeline 执行引擎

│   │   ├── node_executors.py  # 节点执行器

│   │   └── scheduler.py       # 定时调度器

│   └── db/

│       ├── session.py         # 数据库会话

│       └── crud.py            # CRUD 操作

├── docker-compose.yml         # MySQL 容器配置

├── requirements.txt

└── README.md

## 截图

### DataAgent 聊天界面
![DataAgent Chat](docs/screenshots/agent-chat.png)

### Pipeline 管理界面
![Pipeline UI](docs/screenshots/pipeline-ui.png)

### 执行历史
![Execution History](docs/screenshots/execution-history.png)