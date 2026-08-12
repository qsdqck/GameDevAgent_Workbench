# 本地基础设施部署

本目录在 M1.4 只部署 PostgreSQL 与 Redis，不创建业务表，也不启动 Agent、Worker 或 Godot Runner。

## 前置条件

- Docker Desktop 或兼容 Docker Compose v2 的运行时；
- Docker 已切换为 Linux 容器；
- Python 3.12 和 Node.js 已按仓库根目录 `README.md` 配置。

## 启动

在仓库根目录执行：

```powershell
Copy-Item .env.example .env
docker compose --env-file .env -f deploy/docker-compose.yml config
docker compose --env-file .env -f deploy/docker-compose.yml up -d --wait
docker compose --env-file .env -f deploy/docker-compose.yml ps
```

默认只把 PostgreSQL `5432` 和 Redis `6379` 绑定到 `127.0.0.1`，不会暴露给局域网。`.env.example` 中的密码仅用于本机开发；共享环境必须替换。

容器健康后，分别启动 API 与 Web。打开 `http://127.0.0.1:5173`，页面应显示接口服务、PostgreSQL 数据库和 Redis 缓存均“运行正常”。也可以直接检查结构化响应：

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health | ConvertTo-Json -Depth 4
```

## 停止

停止容器但保留本地数据卷：

```powershell
docker compose --env-file .env -f deploy/docker-compose.yml down
```

需要彻底重建本地数据时才使用 `down --volumes`；该命令会删除当前项目的 PostgreSQL 与 Redis 本地数据。
