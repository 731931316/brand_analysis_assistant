# Deployment

## 当前状态

MVP 以本地运行和演示为目标，不承诺生产部署。

已实现：

- FastAPI 后端；
- SQLite 本地数据库；
- Alembic 迁移；
- React + Vite 前端；
- Fake LLM 测试模式；
- DeepSeek / OpenAI Compatible Adapter 本地演示模式。

未实现：

- Docker Compose；
- 生产反向代理；
- HTTPS；
- 多租户和鉴权；
- CI/CD；
- 监控告警。

## 本地演示部署

后端：

```bash
cd backend
.venv/bin/alembic upgrade head
.venv/bin/python -m app.scripts.seed_demo_data
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

前端：

```bash
cd frontend
npm run dev
```

访问：

```text
http://localhost:5173
```

## 后续生产化方向

生产化前至少需要补齐：

- PostgreSQL 配置和迁移验证；
- Docker Compose；
- 前端构建产物托管；
- 后端 ASGI 进程管理；
- 鉴权和访问控制；
- 日志采集和错误监控；
- 真实 LLM 生产级密钥管理、限流和成本监控。

这些内容不阻塞当前 MVP。
