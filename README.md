# Prompt Factory 本地 Docker Compose 启动指南

本指南帮助你使用 Docker Compose 一键启动前端、后端与数据库，适合新手快速上手。

## 快速开始
- 安装 Docker 与 Docker Compose（macOS 用户安装 Docker Desktop 即可）
- 在项目根目录执行：

```bash
docker compose up -d
```

- 打开前端：http://localhost:8080
- 后端 API：http://localhost:8000

## 架构与端口
- 前端（Nginx，静态页面）：8080 → 80
- 后端（FastAPI/Uvicorn）：8000 → 8000
- 数据库（MongoDB）：27018 → 27017（宿主机访问端口为 27018）

## 服务说明
- 前端
  - 基于 Nginx 直接服务 [index.html](file:///Users/jake/workspace/python_space/prompt-factory/frontend/index.html)
  - 通过浏览器向后端发起请求，后端已开启 CORS
- 后端
  - FastAPI 应用，入口为 [main.py](file:///Users/jake/workspace/python_space/prompt-factory/backend/main.py)
  - 读取环境变量 `MONGODB_URI` 连接数据库，默认值为 `mongodb://localhost:27017/prompt_db`
  - 连接逻辑在 [database.py](file:///Users/jake/workspace/python_space/prompt-factory/backend/database.py)
- 数据库
  - 使用官方 `mongo:6` 镜像
  - 数据持久化卷：`mongodb_data`，位于容器 `/data/db`
  - 已配置健康检查与 Apple Silicon 平台支持（arm64）
  - 默认映射宿主机端口为 27018，避免与本机已有 27017 冲突

## 项目结构
- Compose 文件：[docker-compose.yml](file:///Users/jake/workspace/python_space/prompt-factory/docker-compose.yml)
- 后端镜像构建文件：[Dockerfile](file:///Users/jake/workspace/python_space/prompt-factory/backend/Dockerfile)
- 前端镜像构建文件：[Dockerfile](file:///Users/jake/workspace/python_space/prompt-factory/frontend/Dockerfile)

## 常用命令
- 启动：`docker compose up -d`
- 查看状态：`docker compose ps`
- 查看日志：`docker compose logs -f backend` 或 `frontend` 或 `mongo`
- 停止并移除容器：`docker compose down`
- 变更后重建：`docker compose up -d --build`
- 彻底重建镜像：`docker compose build --no-cache`

## 配置与环境变量
- 后端可通过环境变量 `MONGODB_URI` 指定数据库连接，例如：

```yaml
environment:
  - MONGODB_URI=mongodb://mongo:27017/prompt_db
```

- 如果 MongoDB 有账号密码，形如：

```text
mongodb://user:pass@mongo:27017/prompt_db
```

## 数据持久化
- MongoDB 使用本地卷 `mongodb_data`，容器删除后数据仍保留
- 如需清空数据，执行：

```bash
docker compose down -v
```

## 常见问题
- 端口占用
  - 8080/8000/27018 被占用时，可在 `docker-compose.yml` 中修改端口映射
  - 如果你希望使用其它端口（例如 27019），将 `ports` 改为：`["27019:27017"]`
- 前端无法加载数据
  - 确认后端与 MongoDB 容器正常运行：`docker compose ps`
  - 查看后端日志：`docker compose logs -f backend`
- 数据库连接失败
  - 检查 `MONGODB_URI` 是否正确
  - 使用 `mongo` 客户端或 `mongosh` 测试连通性

## 进一步开发
- 修改前端或后端代码后，执行：

```bash
docker compose up -d --build
```

以重建并热更新容器。
