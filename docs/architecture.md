# 架构说明

## 分层

- `api/routes`: FastAPI 路由层，负责 HTTP 入参、出参和状态码。
- `schemas`: Pydantic 数据结构，定义接口契约。
- `models`: SQLAlchemy ORM 模型，定义数据库表结构。
- `services`: 业务服务层，承载任务书解析、业绩导入、进度分析、提醒生成、LLM 和通知适配。
- `db`: 数据库连接、基础模型和初始化脚本。
- `utils`: 文件存储等通用工具。

## 业务流程

1. 管理员上传教师目标任务书。
2. `task_book_parser` 解析目标指标，后续持久化到 `task_items`。
3. 管理员上传教师业绩 Excel。
4. `achievement_importer` 导入业绩记录，后续持久化到 `achievements`。
5. `progress_analyzer` 根据目标和业绩计算完成率、缺口和风险等级。
6. `reminder_generator` 生成提醒文本。
7. `notification_service` 预留邮件和钉钉发送能力。

## 可扩展点

- 替换 `DATABASE_URL` 切换 MySQL/PostgreSQL。
- 在 `llm_service.py` 中接入真实大模型。
- 在 `task_book_parser.py` 中接入 Word/PDF/Excel 解析。
- 在 `achievement_importer.py` 中接入 Excel 表头映射、校验和批量入库。
- 在 `notification_service.py` 中接入钉钉开放平台和邮件 SMTP/API。
