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
npm run test:e2e
```

当前覆盖重点：

- SSE 事件解析；
- `delta` 文本追加；
- `tool_call` / `tool_result` 状态展示；
- `error` 事件展示；
- 聊天页面发送行为。

前端页面不计算业务统计，只渲染后端事件和结果。

## E2E

浏览器端到端 smoke test 使用 Playwright + Chromium，测试文件位于：

```text
tests/e2e/brand-analysis-smoke.spec.ts
```

执行：

```bash
cd frontend
npx playwright install chromium
npm run test:e2e
```

`npm run test:e2e` 会先执行 `tests/e2e/prepare-e2e-db.sh`：

1. 删除 `runtime/e2e/fabric_assistant_e2e.db`；
2. 使用 `DATABASE_URL=sqlite:///runtime/e2e/fabric_assistant_e2e.db` 执行 Alembic migration；
3. 导入 demo seed；
4. 由 Playwright 自动启动本地后端 `http://127.0.0.1:8000`；
5. 由 Playwright 自动启动本地前端 `http://127.0.0.1:5173`；
6. 使用 Fake LLM 完成 API smoke、首轮分析和同会话追问。

失败时保留 trace、截图和视频到：

```text
runtime/e2e/playwright-results
```

手动 e2e 记录仍保留在：

```text
tests/e2e/manual-verification.md
docs/demo-script.md
```

## Release Regression

发布回归在干净工作区和已提交的被测实现上执行。标准顺序：

```bash
git status --short
git diff --check

cd backend
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/ruff format --check .

cd ../frontend
npm run test
npm run lint
npm run build
npm run test:e2e
npm run test:e2e
```

`npm run test:e2e` 必须连续执行两次，且每次都通过 `tests/e2e/prepare-e2e-db.sh` 重建
`runtime/e2e/fabric_assistant_e2e.db`。如 8000 或 5173 被旧服务占用，E2E 会因
`reuseExistingServer: false` 主动失败；停止旧服务后重跑即可，该情况属于环境前置条件。
