# HR Secretary Agent

“人事秘书小助手 Agent”后端项目骨架，用于学院教师考核任务管理。系统预留教师目标任务书解析、教师业绩 Excel 导入、完成进度计算、风险分析、提醒生成、LLM/Agent 服务和通知服务。

本仓库只包含后端、AI/Agent 服务层、数据库模型和接口文档，不包含前端页面。

## 技术栈

- Python FastAPI
- SQLAlchemy
- SQLite 开发数据库，可通过 `DATABASE_URL` 切换 MySQL/PostgreSQL
- Pydantic
- uv 管理依赖

## 安装依赖

```bash
cd hr-secretary-agent
uv venv
source .venv/bin/activate
uv pip install -r backend/requirements.txt
```

## 启动后端

```bash
cd hr-secretary-agent
cp .env.example .env
./scripts/dev_backend.sh
```

服务启动后访问：

- 健康检查：http://localhost:8000/api/health
- Swagger 文档：http://localhost:8000/docs
- ReDoc 文档：http://localhost:8000/redoc

## 当前接口

- `GET /api/health`
- `GET /api/teachers`
- `GET /api/teachers/{teacher_id}`
- `GET /api/teachers/{teacher_id}/progress`
- `POST /api/task-books/upload`
- `POST /api/achievements/upload`
- `POST /api/ai/parse-task-book`
- `POST /api/reminders/generate`

上传和 AI 接口当前返回 mock 结构，后续可替换为真实 Excel/Word/PDF 解析、数据库持久化和 LLM 调用。
