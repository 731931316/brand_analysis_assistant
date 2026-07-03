# Testing

## 后端

```bash
cd backend
.venv/bin/pytest tests/unit
.venv/bin/pytest tests/integration
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

当前覆盖重点：

- 配置与 SQLite 路径解析；
- ORM Model、Session、Alembic 基础；
- seed 数据幂等导入；
- 领域词典、方向规则、面料规则、候选条件规则；
- Repository 查询和 ProductAnalysisService 聚合；
- ToolRegistry 和两个只读 Tool；
- Fake LLM、AgentPlan、SessionMemory；
- BrandAnalysisAgent、ChatService、Chat API SSE；
- 健康检查和商品摘要 API。

后端测试不得依赖真实 LLM、外部网站、生产数据库或私有密钥。

## 前端

```bash
cd frontend
npm run test
npm run lint
npm run build
```

当前覆盖重点：

- SSE 事件解析；
- `delta` 文本追加；
- `tool_call` / `tool_result` 状态展示；
- `error` 事件展示；
- 聊天页面发送行为。

前端页面不计算业务统计，只渲染后端事件和结果。

## E2E

MVP 当前采用轻量手动 e2e 记录，见：

```text
tests/e2e/manual-verification.md
docs/demo-script.md
```

Playwright 是否作为 MVP 必须项仍待确认；当前不引入浏览器自动化依赖。
