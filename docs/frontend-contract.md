# 前端接口契约

前端只需要调用后端 API，不需要关心 LLM、文件解析和数据库内部实现。

## 基础信息

- 开发服务地址：`http://localhost:8000`
- API 前缀：`/api`
- 交互格式：JSON
- 文件上传：`multipart/form-data`

## 页面所需接口

### 系统健康状态

`GET /api/health`

用于前端启动时检查后端是否可用。

### 教师列表

`GET /api/teachers`

用于教师列表页、下拉选择器和看板筛选。

### 教师详情

`GET /api/teachers/{teacher_id}`

用于教师详情页展示基础信息。

### 教师进度

`GET /api/teachers/{teacher_id}/progress`

用于进度看板、风险卡片和详情页指标表格。

关键字段：

- `overall_completion_rate`: 总体完成率，0 到 1。
- `risk_level`: `low`、`medium`、`high`。
- `items`: 分项进度。

### 上传目标任务书

`POST /api/task-books/upload`

请求类型：`multipart/form-data`

字段：

- `file`: 文件对象

用于任务书上传页。当前返回 mock 解析结果，后续会返回真实结构化目标。

### 上传业绩 Excel

`POST /api/achievements/upload`

请求类型：`multipart/form-data`

字段：

- `file`: 文件对象

用于业绩导入页。当前返回 mock 导入结果，后续会返回导入统计、错误行和预览数据。

### AI 解析任务书文本

`POST /api/ai/parse-task-book`

请求：

```json
{"content": "任务书文本内容"}
```

用于前端提供文本粘贴解析或解析结果预览。

### 生成提醒

`POST /api/reminders/generate`

请求：

```json
{"teacher_id": 1, "channel": "email", "tone": "polite"}
```

用于提醒草稿生成。前端应把返回内容作为可编辑草稿，而不是直接发送。
