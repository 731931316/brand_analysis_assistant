# Development

## 前置条件

- Python 3.12+
- Node.js 20+
- npm 10+
- Git

## 后端本地启动

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
.venv/bin/alembic upgrade head
.venv/bin/python -m app.scripts.seed_demo_data
.venv/bin/uvicorn app.main:app --reload --port 8000
```

默认数据库：

```text
<project-root>/runtime/fabric_assistant.db
```

SQLite 相对路径由 `backend/app/core/config.py` 解析到项目根目录，不能依赖命令执行目录。

## 前端本地启动

```bash
cd frontend
npm install
npm run dev
```

Vite 默认地址：

```text
http://localhost:5173
```

前端开发服务器将 `/api` 代理到：

```text
http://127.0.0.1:8000
```

## 常用验证命令

```bash
cd backend
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/ruff format --check .

cd ../frontend
npm run test
npm run lint
npm run build
```

## 开发边界

- 后端 Router 不直接创建数据库 Session；
- Agent 不直接访问数据库；
- Tool 不调用内部 HTTP API；
- 前端页面组件不直接拼装后端 URL，API/SSE 逻辑集中在 `frontend/src/services/`；
- `runtime/`、`.env`、`node_modules/`、`dist/` 不提交 Git。
