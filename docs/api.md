# API 文档

基础路径：`/api`

## 健康检查

`GET /api/health`

响应：

```json
{"status": "ok"}
```

## 教师

`GET /api/teachers`

返回教师列表。

`GET /api/teachers/{teacher_id}`

返回单个教师信息。

## 进度

`GET /api/teachers/{teacher_id}/progress`

返回教师目标完成率、缺口和风险等级。

## 任务书

`POST /api/task-books/upload`

表单字段：

- `file`: 目标任务书文件

当前行为：保存上传文件，返回 mock 结构化指标。

## 业绩

`POST /api/achievements/upload`

表单字段：

- `file`: 教师业绩 Excel 文件

当前行为：保存上传文件，返回 mock 导入结果。

## AI

`POST /api/ai/parse-task-book`

请求：

```json
{"content": "任务书文本内容"}
```

响应：结构化目标指标列表。

## 提醒

`POST /api/reminders/generate`

请求：

```json
{"teacher_id": 1, "channel": "email", "tone": "polite"}
```

响应：个性化提醒文本列表。
