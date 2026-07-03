# Coding Style

## 后端

- Python 公共函数使用 type hints；
- API 请求和响应使用 Pydantic Schema；
- Repository 负责 SQLAlchemy 查询；
- Service 负责业务编排；
- Agent 不直接访问数据库；
- Tool 不调用内部 HTTP API；
- 禁止裸 `except:`；
- 禁止用 `print()` 代替日志；
- 配置只能通过 `backend/app/core/config.py` 读取。

质量命令：

```bash
cd backend
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/pytest
```

## 前端

- React 页面组件只负责渲染和交互；
- API/SSE 处理位于 `frontend/src/services/`；
- 类型定义位于 `frontend/src/types/`；
- 页面不得计算品牌统计或方向评分；
- 工具状态只能来自后端 `tool_call` / `tool_result` 事件；
- 样式保持工作台风格，避免营销页结构。

质量命令：

```bash
cd frontend
npm run lint
npm run test
npm run build
```

## 文档

- 架构、数据模型、API 或业务口径变化先更新 `design.md`；
- 任务执行结果记录在 `docs/TASKS.md`；
- 不把后续扩展写成 MVP 已实现能力。
