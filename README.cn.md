# jfds-task

jfds-task 是一个基于 FastAPI 构建的个人任务管理后端服务。它可以帮助用户整理日常计划、创建和更新任务，并按日期或日期区间查看任务安排，适合用于甘特图式规划和工作流跟踪。

## 主要功能

- 用户认证：支持注册、登录，并通过 JWT 获取当前用户信息。
- 任务管理：创建、更新、删除、标记完成以及回退任务状态。
- 任务查询：可查询指定某一天的任务，也可以查询例如一周时间范围内的数据。
- API 集成：返回结构化 JSON 响应，便于前端界面或数据看板调用。

## 技术栈

- FastAPI
- MySQL
- JWT 身份认证
- Python 3.10+

## 快速开始

1. 安装依赖：`poetry install`
2. 在 `config.py` 中配置数据库连接信息
3. 启动服务：`poetry run python -m jfds_task.main`
4. 打开 API 文档：`http://localhost:8000/docs`
