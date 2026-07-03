# IMPLEMENTATION_PLAN.md

## 1. 目标

本计划把 `brand_analysis_assistant` 拆成可独立验证的开发阶段。执行顺序遵循：

```text
先后端基础设施
→ 数据闭环
→ Agent
→ 前端
→ 端到端测试
```

所有阶段仅使用 `design.md` 已确认的架构决策，并吸收当前已锁定的 P0 修正：

- 主推方向评分依赖独立方向定义规则；
- 品牌、品类、季节标准化使用静态领域词典；
- Tool Registry、AgentPlan、ChatService 必须独立建立；
- 空数据、品牌不存在、参数错误的 API 语义必须固定；
- SQLite 相对路径必须统一解析到项目根目录。

---

## 2. 阶段总览

| 阶段 | 名称 | 主要产出 | 依赖 |
|---|---|---|---|
| P0 | 决策记录与项目骨架 | `docs/DECISIONS.md`、目录、`.gitignore`、`Makefile` | 无 |
| P1 | 后端基础设施 | FastAPI、配置、日志、错误、数据库连接、Alembic | P0 |
| P2 | 数据底座与领域词典 | ORM、迁移、seed、静态标准化词典 | P1 |
| P3 | 查询与聚合闭环 | Repository、方向定义、Service、摘要 API | P2 |
| P4 | 规则、Tool 基础与 Tool 闭环 | Tool 基类、ToolRegistry、面料规则、候选条件规则、两个 Tool | P3 |
| P5 | LLM、Memory 与 AgentPlan | Fake LLM、Memory、AgentPlan、ToolCall Contract | P4 |
| P6 | Agent、ChatService 与流式 API | BrandAnalysisAgent、ChatService、会话 API、SSE API | P5 |
| P7 | React 前端闭环 | Vite React、SSE client、聊天页面、工具状态展示 | P6 |
| P8 | 文档一致性与 E2E | docs 补漏、演示脚本、手动或自动端到端验证 | P7 |

---

## P0：决策记录与项目骨架

### 目标

建立项目可执行基础，并创建 `docs/DECISIONS.md` 记录减少返工的关键 ADR。

### 涉及目录

```text
docs/
backend/
frontend/
db/
tests/
.gitignore
Makefile
```

### 输入

- `AGENTS.md`
- `design.md`
- `README.md`
- 当前 P0 修正意见

### 输出

- `docs/DECISIONS.md`
- 后端、前端、数据库、文档和测试目录；
- `.gitignore` 忽略 `.env`、`runtime/`、缓存、虚拟环境、构建产物；
- `Makefile` 提供常用命令入口。

### 依赖关系

无。

### 验证命令

```bash
find . -maxdepth 3 -type d | sort
git status --short
```

### 完成标准

- `runtime/` 不作为必须提交目录，由启动、迁移或 seed 脚本自动创建；
- `docs/DECISIONS.md` 至少包含 ADR-001 至 ADR-007；
- 未创建业务实现；
- 未安装依赖。

---

## P1：后端基础设施

### 目标

建立 FastAPI 后端基础设施，包括配置、日志、错误响应、请求上下文、数据库 Session 和 Alembic。

### 涉及目录

```text
backend/app/api/
backend/app/core/
backend/app/db/
backend/app/main.py
backend/alembic/
backend/pyproject.toml
backend/.env.example
backend/tests/
```

### 输入

- `DATABASE_URL=sqlite:///runtime/fabric_assistant.db`
- 统一错误码；
- SQLite 路径解析 ADR；
- 健康检查接口契约。

### 输出

- FastAPI app 可导入；
- `GET /api/v1/health`；
- `backend/app/core/config.py`；
- request_id、统一错误响应、结构化日志；
- SQLAlchemy Base、Session、Alembic 基础。

### 依赖关系

依赖 P0。

### 验证命令

```bash
cd backend
pytest
ruff check .
ruff format --check .
```

### 完成标准

- SQLite 相对路径无论从项目根目录还是 `backend/` 启动，都解析到 `<project-root>/runtime/fabric_assistant.db`；
- 参数非法返回 422 `VALIDATION_ERROR`；
- Router 不直接创建数据库 Session；
- 配置不在业务代码中直接读取 `os.getenv()`。

---

## P2：数据底座与领域词典

### 目标

建立 SQLite/PostgreSQL 兼容数据模型、演示数据、静态标准化词典和数据字典。

### 涉及目录

```text
backend/app/db/
backend/alembic/
backend/app/domain/
backend/app/scripts/
backend/tests/
db/seeds/
db/schema/
docs/database.md
```

### 输入

- 品牌商品表；
- 会话和工具日志表；
- 合成演示数据；
- `backend/app/domain/catalog_taxonomy.yaml`。

### 输出

- ORM Model 和 Alembic 迁移；
- seed CSV/JSON；
- seed 导入脚本；
- 静态领域词典；
- 数据字典。

### 依赖关系

依赖 P1。

### 验证命令

```bash
cd backend
alembic upgrade head
python -m app.scripts.seed_demo_data
pytest tests/unit
```

### 完成标准

- MVP 不建 categories 表，使用静态领域词典；
- 品牌标准化精确匹配，不做模糊匹配；
- 无法匹配品牌、品类、季节时要求用户澄清；
- 商品记录包含 `data_captured_at` 和 `dataset_version`；
- `docs/database.md` 与模型同步。

---

## P3：查询与聚合闭环

### 目标

实现商品查询、标准化范围、方向定义、聚合统计、主推方向评分和商品摘要 API。

### 涉及目录

```text
backend/app/domain/
backend/app/rules/
backend/app/repositories/
backend/app/schemas/
backend/app/services/
backend/app/api/
backend/tests/
docs/api.md
docs/database.md
```

### 输入

```json
{
  "brand_name": "Brand A",
  "category_codes": ["knitwear"],
  "season_codes": ["2025FW"],
  "start_date": null,
  "end_date": null
}
```

### 输出

```json
{
  "query_scope": {},
  "product_count": 42,
  "analysis_eligible": true,
  "insufficient_data_reason": null,
  "price_statistics": {},
  "top_materials": [],
  "top_colors": [],
  "top_tags": [],
  "top_selling_points": [],
  "top_directions": [],
  "grouped_summaries": [],
  "sample_products": []
}
```

### 依赖关系

依赖 P2。

### 验证命令

```bash
cd backend
pytest tests/unit
pytest tests/integration
ruff check .
```

### 完成标准

- `direction_definitions.yaml` 在主推方向评分前完成；
- Repository 使用参数化 IN 查询；
- 多品类或多季节返回分组聚合；
- 品牌不存在返回 404 `BRAND_NOT_FOUND`；
- 品牌存在但筛选后无商品返回 200、`product_count=0`、`analysis_eligible=false`；
- 商品不足 3 条返回 200，仅展示事实，不输出稳定趋势；
- `docs/api.md` 随 API 同步更新。

---

## P4：规则、Tool 基础与 Tool 闭环

### 目标

实现 Tool 基类、ToolRegistry、面料建议规则、候选条件规则词典和两个只读 Tool。

### 涉及目录

```text
backend/app/tools/
backend/app/rules/
backend/app/services/
backend/app/schemas/
backend/tests/
docs/api.md
docs/database.md
```

### 输入

- `direction_definitions.yaml`
- `fabric_recommendation_rules.yaml`
- `candidate_condition_rules.yaml`
- Tool 输入输出契约。

### 输出

- Tool Base；
- ToolRegistry；
- `query_brand_product_summary`；
- `search_candidate_products`；
- 面料建议候选；
- `intent_code` 到 `candidate_condition` 的映射。

### 依赖关系

依赖 P3。

### 验证命令

```bash
cd backend
pytest tests/unit
pytest tests/integration
ruff check .
```

### 完成标准

- Tool 不生成自由文本结论；
- Tool 不调用本系统 HTTP API；
- `candidate_condition` 必须由规则词典生成；
- `required_*` 为 AND，`exclude_*` 任意命中即排除，`preferred_*` 为 OR 且影响排序；
- 无匹配规则或低置信度时不调用候选商品 Tool。

---

## P5：LLM、Memory 与 AgentPlan

### 目标

建立 LLM Adapter、Fake LLM、SessionMemory、AgentPlan 和 ToolCall Contract。

### 涉及目录

```text
backend/app/llm/
backend/app/memory/
backend/app/agents/
backend/app/repositories/
backend/app/schemas/
backend/tests/
```

### 输入

- 最近一次 `latest_scope_json`；
- 最近 8 条消息；
- `running_summary`；
- ToolRegistry；
- 候选规则词典。

### 输出

- `SessionMemory`；
- `FakeLLMAdapter`；
- `OpenAICompatibleAdapter` 接口骨架；
- `AgentPlan`；
- `ToolCall` Contract。

### 依赖关系

依赖 P4。

### 验证命令

```bash
cd backend
pytest tests/unit
ruff check .
```

### 完成标准

- LLM 只能输出合法 AgentPlan；
- AgentPlan action 限定为 `brand_analysis`、`candidate_product_search`、`clarify`；
- LLM 不访问数据库；
- 测试默认使用 Fake LLM；
- 不做跨会话记忆。

---

## P6：Agent、ChatService 与流式 API

### 目标

实现 BrandAnalysisAgent、ChatService、会话创建接口和 HTTP POST 流式聊天接口。

### 涉及目录

```text
backend/app/agents/
backend/app/api/
backend/app/services/
backend/app/tools/
backend/app/memory/
backend/app/llm/
backend/tests/
docs/api.md
```

### 输入

```json
{
  "session_id": "session_xxx",
  "message": "分析 Brand A 在 2025FW 的针织品类"
}
```

### 输出

```text
event: meta
event: tool_call
event: tool_result
event: delta
event: final
event: error
event: done
```

### 依赖关系

依赖 P5。

### 验证命令

```bash
cd backend
pytest tests/unit
pytest tests/integration
ruff check .
```

### 完成标准

- ChatService 保存消息、调用 Agent、持久化 Tool 日志；
- Agent 不直接访问数据库；
- Agent 不调用内部 HTTP API；
- 会话不存在返回 404 `SESSION_NOT_FOUND`；
- Tool 失败通过 SSE `error` 输出并记录 `TOOL_EXECUTION_FAILED`；
- SSE 事件顺序可测试。

---

## P7：React 前端闭环

### 目标

实现 React 聊天页面、API/SSE client、工具状态展示和统一错误展示。

### 涉及目录

```text
frontend/src/components/
frontend/src/pages/
frontend/src/services/
frontend/src/types/
frontend/src/test/
frontend/package.json
frontend/vite.config.ts
```

### 输入

- `POST /api/v1/chat/sessions`
- `POST /api/v1/chat/sessions/{session_id}/messages:stream`
- SSE 事件契约。

### 输出

- 单页聊天界面；
- API/SSE client；
- 工具状态展示；
- 数据依据摘要展示；
- 前端测试。

### 依赖关系

依赖 P6。

### 验证命令

```bash
cd frontend
npm run test
npm run lint
```

### 完成标准

- API/SSE 处理集中在 `frontend/src/services/`；
- 页面组件不计算业务统计；
- 前端不伪造 Tool 成功状态；
- 流式 `delta` 可逐段追加。

---

## P8：文档一致性与端到端验证

### 目标

审查所有核心文档与实现一致性，补齐轻量交付文档和端到端验证。

### 涉及目录

```text
docs/
tests/e2e/
README.md
```

### 输入

- 已完成的后端、Agent、前端实现；
- 测试结果；
- 演示路径。

### 输出

- 核心 docs 一致性审查；
- `docs/deployment.md`；
- `docs/coding-style.md`；
- `docs/demo-script.md`；
- 手动 E2E 或可选 Playwright。

### 依赖关系

依赖 P7。

### 验证命令

```bash
cd backend
pytest
ruff check .
ruff format --check .

cd ../frontend
npm run test
npm run lint
```

### 完成标准

- README 能指导他人复现；
- AI 协作边界与人工审查内容清楚；
- 未完成项和限制明确；
- 核心测试通过；
- 不把后续扩展写成 MVP 必须项。

---

## 3. 固定 API 语义

| 场景 | HTTP 状态 | 返回方式 |
|---|---:|---|
| 参数非法 | 422 | `VALIDATION_ERROR` |
| 品牌不存在 | 404 | `BRAND_NOT_FOUND` |
| 品牌存在，但筛选后没有商品 | 200 | `product_count=0`，空数组，`analysis_eligible=false` |
| 商品不足 3 条 | 200 | 展示商品事实，`analysis_eligible=false`，不输出稳定趋势 |
| Tool 失败 | 500 或 SSE `error` | `TOOL_EXECUTION_FAILED` |
| 会话不存在 | 404 | `SESSION_NOT_FOUND` |

商品摘要响应必须包含：

```json
{
  "product_count": 0,
  "analysis_eligible": false,
  "insufficient_data_reason": "当前查询范围内无商品记录"
}
```

---

## 4. 待确认决策

以下内容不在当前计划中自行扩展：

1. 是否在 MVP 内实现 Playwright e2e，还是只保留手动演示脚本；
2. OpenAI Compatible Adapter 是否需要真实接口演示；
3. 轻量文档 `deployment.md`、`coding-style.md` 是否要求提前创建，还是 P8 补齐。

---

## 5. 任务依赖图

```mermaid
flowchart TD
  P0["P0 决策记录与项目骨架"]
  P1["P1 后端基础设施"]
  P2["P2 数据底座与领域词典"]
  P3["P3 查询与聚合闭环"]
  P4["P4 规则与 Tool 闭环"]
  P5["P5 LLM、Memory 与 AgentPlan"]
  P6["P6 Agent、ChatService 与流式 API"]
  P7["P7 React 前端闭环"]
  P8["P8 文档一致性与 E2E"]

  P0 --> P1 --> P2 --> P3 --> P4 --> P5 --> P6 --> P7 --> P8
```

## 6. 推荐执行顺序

```text
P0 → P1 → P2 → P3 → P4 → P5 → P6 → P7 → P8
```

---

## 7. 推荐工作包

Task 是验收和状态粒度，不等于必须单独开一次 Codex 会话。允许按 Work Package 批量执行连续且低风险的 2 到 4 个 Task；每完成一个 Task，仍需更新状态、测试结果和 Git 状态。

| Work Package | 包含任务 |
|---|---|
| WP-01 | `TASK-BE-001` 到 `TASK-BE-005` |
| WP-02 | `TASK-DATA-001` 到 `TASK-DATA-003` |
| WP-03 | `TASK-DOMAIN-001`、`TASK-DATA-004`、`TASK-DOMAIN-002`、`TASK-DATA-005`、`TASK-DATA-006` |
| WP-04 | `TASK-TOOL-000`、`TASK-RULE-001`、`TASK-RULE-002`、`TASK-TOOL-001`、`TASK-TOOL-002` |
| WP-05 | `TASK-LLM-001`、`TASK-MEM-001`、`TASK-AGENT-000` |
| WP-06 | `TASK-AGENT-001`、`TASK-AGENT-002`、`TASK-SVC-001`、`TASK-API-001`、`TASK-API-002` |
| WP-07 | `TASK-FE-001`、`TASK-FE-002`、`TASK-FE-003` |
| WP-08 | `TASK-DOC-001`、`TASK-DOC-002`、`TASK-E2E-001` |
