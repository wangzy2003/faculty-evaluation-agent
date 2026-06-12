# 人事秘书小助手 Agent（后端）

学院教师考核任务管理后端服务，配合前端 `faculty-evaluation-agent-webUI` 使用。当前已实现 **JWT 认证**、**教师注册**、**目标任务书异步上传（WorkBuddy 解析 + 合规校验 + MySQL 入库）** 等能力；业绩导入、进度分析、提醒生成等模块仍为占位实现。

本仓库仅包含后端 API、服务层与数据库访问，不含前端页面。

## 技术栈

| 类别 | 选型 |
|------|------|
| Web 框架 | FastAPI + Uvicorn |
| 数据校验 | Pydantic v2 |
| 数据库 | MySQL（`tea_goals`，生产主库）；SQLite 配置项保留作占位 |
| ORM | SQLAlchemy 2.x（反射 `teacher_sums` / `teacher_goals` / `admin_sums` 表结构） |
| 认证 | JWT（access + refresh） |
| 文档解析 | WorkBuddy `parse-task-book` skill（`.doc` / `.docx` / `.pdf`） |
| HTTP 客户端 | httpx（WorkBuddy 在线模式） |

## 项目结构

```
faculty-evaluation-agent/
├── .env.example              # 环境变量模板
├── docs/
│   └── api.md                # 接口说明（部分条目待与实现对齐）
├── uploads/                  # 上传文件与任务运行时产物（运行时生成）
│   ├── task-books/           # 目标任务书原件
│   ├── teacher-goals-jobs/   # 异步上传任务 meta / progress / result
│   └── workbuddy-runs/       # WorkBuddy 在线解析运行目录
└── backend/
    ├── requirements.txt
    ├── app/
    │   ├── main.py           # FastAPI 入口
    │   ├── api/routes/       # 路由：auth、teacher_goals、health 等
    │   ├── core/             # 配置、JWT
    │   ├── db/               # MySQL 会话
    │   ├── models/           # 表反射与列映射
    │   ├── schemas/          # 请求/响应模型
    │   ├── services/         # 业务逻辑（认证、上传、WorkBuddy 客户端等）
    │   └── utils/            # 统一响应、文件存储
    ├── scripts/
    │   └── workbuddy_task_book_pipeline.py   # WorkBuddy Agent 编排脚本
    └── tests/                # pytest 用例
```

## 前置条件

1. **Python 3.10+**（推荐 3.12）
2. **MySQL 8.x**，已创建数据库 `tea_goals`，并具备以下表（列名可通过 `.env` 映射）：
   - `teacher_sums` — 教师账号（职工号 / NetID、密码、姓名、岗位等）
   - `teacher_goals` — 教师目标任务（教学/课程建设/科研/其他任务等）
   - `admin_sums` — 管理员账号
3. **WorkBuddy**（目标任务书上传，`WORKBUDDY_PARSE_MODE=online` 时）：
   - 已安装并启动 WorkBuddy，HTTP 服务可用
   - 已安装 `parse-task-book` skill，脚本路径配置到 `WORKBUDDY_PARSE_TASK_BOOK_SCRIPT`
   - WorkBuddy 使用的 Python 环境需具备 `python-docx`、`pypdf`、`pymupdf`；Windows 解析 `.doc` 还需 `pywin32`

## 快速开始

### 1. 克隆并进入项目

```powershell
cd yourpath/faculty-evaluation-agent
```

### 2. 创建虚拟环境并安装依赖

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
```

若使用 [uv](https://github.com/astral-sh/uv)：

```powershell
uv venv
.\.venv\Scripts\Activate.ps1
uv pip install -r backend/requirements.txt
```

### 3. 配置环境变量

```powershell
Copy-Item .env.example .env
# 编辑 .env，至少填写 MYSQL_PASSWORD、JWT_SECRET、WORKBUDDY_PARSE_TASK_BOOK_SCRIPT
```

关键配置项见 [环境变量](#环境变量) 一节。

### 4. 启动后端

```powershell
$env:PYTHONPATH = "$PWD\backend"
uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000 --reload
```

启动后访问：

| 地址 | 说明 |
|------|------|
| http://localhost:8000/api/health | 健康检查 |
| http://localhost:8000/docs | Swagger 文档 |
| http://localhost:8000/redoc | ReDoc 文档 |

前端开发时请将 `BACKEND_CORS_ORIGINS` 包含前端地址（默认已含 `5173`）。

## 环境变量

复制 `.env.example` 为 `.env` 后按需修改。常用项：

| 变量 | 说明 | 默认 |
|------|------|------|
| `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE` | MySQL 连接 | `localhost:3306`，库 `tea_goals` |
| `MYSQL_TABLE_TEACHER_SUMS` | 教师登录表 | `teacher_sums` |
| `MYSQL_TABLE_TEACHER_GOALS` | 目标任务表 | `teacher_goals` |
| `MYSQL_TABLE_ADMIN_SUMS` | 管理员表 | `admin_sums` |
| `AUTH_*_COLUMN` | 各表字段名映射 | 见 `.env.example` |
| `WORKBUDDY_PARSE_TASK_BOOK_SCRIPT` | parse-task-book 脚本绝对路径 | — |
| `WORKBUDDY_PARSE_MODE` | `online`（WorkBuddy Agent）或 `local`（后端本地） | `online` |
| `WORKBUDDY_API_BASE_URL` | WorkBuddy HTTP 地址；留空则自动从 `~/.workbuddy/sessions/*.json` 发现 | 空 |
| `WORKBUDDY_PARSE_FALLBACK_LOCAL` | online 失败时是否回退 local | `true` |
| `JWT_SECRET` | JWT 签名密钥 | 开发默认值（生产务必修改） |
| `BACKEND_CORS_ORIGINS` | 允许跨域的前端源，逗号分隔 | 含 5173 端口 |
| `UPLOAD_DIR` | 上传与任务产物目录 | `uploads` |

完整列表见 `backend/app/core/config.py` 与 `.env.example`。

## 接口概览

统一响应格式：`{ "code": "0000", "msg": "ok", "data": ... }`（失败时 `code` 为业务错误码）。

### 已实现（生产可用）

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/auth/login` | 登录（`loginType`: `user` / `admin`） |
| POST | `/auth/register` | 教师注册，写入 `teacher_sums` |
| GET | `/auth/getUserInfo` | 当前用户信息（需 Bearer Token） |
| POST | `/auth/refreshToken` | 刷新 access token |
| GET | `/auth/teacher-sums/schema` | 查看 `teacher_sums` 表结构（开发辅助） |
| GET | `/auth/admin-sums/schema` | 查看 `admin_sums` 表结构（开发辅助） |
| GET | `/api/health` | 健康检查 |
| GET | `/api/teacher-goals/me` | 获取当前教师目标任务（需教师 Token） |
| POST | `/api/teacher-goals/upload` | 上传目标任务书，返回 `{ jobId }` |
| GET | `/api/teacher-goals/upload/jobs/{job_id}/stream` | SSE 推送上传/解析进度 |

### 占位 / Mock（待后续接入）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/teachers` | Mock 教师列表 |
| GET | `/api/teachers/{teacher_id}` | Mock 教师详情 |
| GET | `/api/teachers/{teacher_id}/progress` | Mock 完成进度 |
| POST | `/api/task-books/upload` | 旧版任务书上传（本地 mock 解析） |
| POST | `/api/achievements/upload` | Mock 业绩 Excel 导入 |
| POST | `/api/ai/parse-task-book` | Mock 文本解析 |
| POST | `/api/reminders/generate` | Mock 提醒文案 |

详细请求示例见 [docs/api.md](./docs/api.md)（目标任务书新接口以本文与 Swagger 为准）。

## 目标任务书上传流程

教师通过 **`/api/teacher-goals/upload`** 上传 `.doc` / `.docx` / `.pdf`，后端创建异步任务并通过 **SSE** 推送进度。

```mermaid
sequenceDiagram
    participant FE as 前端
    participant API as FastAPI
    participant Job as 上传任务
    participant WB as WorkBuddy Agent
    participant DB as MySQL tea_goals

    FE->>API: POST /api/teacher-goals/upload (file + JWT)
    API->>Job: create job, 保存文件
    API-->>FE: jobId
    FE->>API: GET .../jobs/{jobId}/stream (SSE)
    Job->>WB: online 模式：Agent 执行 pipeline
    Note over WB: 解析 → 合规校验 → 输出 parse.json / manifest.json
    WB-->>Job: status=validated
    Job->>DB: 后端 write_to_mysql 入库 teacher_goals
    Job-->>FE: SSE progress done 100%
```

**进度阶段**（`task_book_upload_progress.py`）：

`connecting` → `submitted` → `parsing` → `validating` → `validated` → `saving` → `done`

**解析模式**（`WORKBUDDY_PARSE_MODE`）：

- **`online`（默认）**：WorkBuddy Agent 运行 `backend/scripts/workbuddy_task_book_pipeline.py`（`--skip-mysql-write`），完成解析与合规校验；通过后由**后端**调用 `write_to_mysql` 写入数据库。
- **`local`**：后端直接加载 `parse-task-book` 脚本，本地完成解析、校验、入库。
- online 失败且 `WORKBUDDY_PARSE_FALLBACK_LOCAL=true` 时，自动回退到 local。

**业务规则摘要**：

- 仅**教师账号**（`loginType=user`）可上传；每个职工号**仅允许上传一次**。
- 上传前校验文件格式；解析结果需通过合规校验（账号一致性、考核期、日期等）。
- 入库主键使用登录账号的**职工号**。

## 运行测试

```powershell
$env:PYTHONPATH = "$PWD\backend"
pytest backend/tests -q
```

现有用例覆盖：任务书合规校验、账号一致性、WorkBuddy 在线客户端发现逻辑等。

## 与前端联调

1. 启动本后端（端口 `8000`）。
2. 启动前端 `faculty-evaluation-agent-webUI`，配置 API 基址指向 `http://localhost:8000`。
3. 使用 `teacher_sums` 中已有账号或 `/auth/register` 注册后登录。
4. 在教师端上传目标任务书，观察 SSE 进度与 `/api/teacher-goals/me` 返回的任务条目。

## 常见问题

**Q: 上传卡在 90% 或长时间无响应？**  
确认 WorkBuddy 已启动且 HTTP 健康检查可达；查看 `uploads/teacher-goals-jobs/{jobId}/progress.json` 与 `uploads/workbuddy-runs/*/manifest.json`。

**Q: 提示找不到 parse-task-book 脚本？**  
检查 `.env` 中 `WORKBUDDY_PARSE_TASK_BOOK_SCRIPT` 是否为本机 skill 脚本的**绝对路径**。

**Q: WorkBuddy 报缺少 pymysql / pypdf 等库？**  
在线模式下 Agent 侧 Python 需安装解析依赖；MySQL 写入由后端负责，pipeline 使用 `--skip-mysql-write`。

**Q: MySQL 连接失败？**  
核对 `.env` 中 MySQL 配置，并确认 `teacher_sums` / `teacher_goals` 表存在且列名与 `AUTH_*`、`TEACHER_GOAL_*` 映射一致。

## 许可证与说明

内部项目。部署生产环境前请修改 `JWT_SECRET`、数据库密码，并限制 CORS 来源。
