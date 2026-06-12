# API 文档

基础路径：`/api`（认证接口前缀为 `/auth`）

## 认证

### 登录

`POST /auth/login`

请求：

```json
{
  "userName": "1246371949134",
  "password": "your_password",
  "loginType": "user"
}
```

管理员登录（`admin_sums` 表）：

```json
{
  "userName": "admin",
  "password": "your_password",
  "loginType": "admin"
}
```

- `loginType=user`：查询 `teacher_sums`（职工号 / NetID + 密码）
- `loginType=admin`：查询 `admin_sums`（admin_id + admin_passward）

```json
{
  "code": "0000",
  "msg": "ok",
  "data": {
    "token": "access-token",
    "refreshToken": "refresh-token"
  }
}
```

登录账号默认读取 `tea_goals.teacher_sums` 表中的 `职工号` 字段，密码字段默认 `password`。

### 获取当前用户

`GET /auth/getUserInfo`

请求头：

```
Authorization: Bearer {token}
```

### 刷新 Token

`POST /auth/refreshToken`

```json
{
  "refreshToken": "refresh-token"
}
```

### 教师注册

`POST /auth/register`

写入 `tea_goals.teacher_sums` 表。

请求：

```json
{
  "employeeId": "1246371949134",
  "netId": "Zhangsan112",
  "teacherName": "张三",
  "position": "教师",
  "password": "123456"
}
```

- `employeeId` → 职工号（主键，不可重复）
- `netId` → NetID（不可重复，可用于登录）
- `teacherName` → 教师姓名
- `position` → 岗位
- `password` → 密码

响应（成功）：

```json
{
  "code": "0000",
  "msg": "ok",
  "data": {
    "userId": "1246371949134",
    "userName": "张三"
  }
}
```

### 查看 teacher_sums 表结构（开发辅助）

`GET /auth/teacher-sums/schema`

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
