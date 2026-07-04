# AI Collaboration

## 文档优先级

1. 当前用户明确指令；
2. `AGENTS.md`：工程约束与行为边界；
3. `design.md` + `docs/DECISIONS.md`：架构、数据、API 和业务决策；
4. `docs/IMPLEMENTATION_PLAN.md` + `docs/TASKS.md`：开发顺序、任务范围、验收标准；
5. `README.md`：运行说明和项目介绍。

## 执行协议

- 一个 Work Package 对应一个 Git commit；
- Task 是验收与状态粒度，不要求单独提交；
- 每个 Task 完成后更新 `docs/TASKS.md` 的状态、修改文件、验证命令和验证结果；
- 不提前实现未列入当前 Work Package 的业务能力；
- 不修改用户未明确允许修改的未跟踪文件。

## AI 可做的事情

- 阅读约束和现有实现；
- 在允许目录内实现最小闭环；
- 添加或更新自动化测试；
- 运行验证命令；
- 同步任务记录和相关 docs；
- 创建 Work Package commit。

## AI 不应做的事情

- 绕过 `design.md` 改架构；
- 引入未批准的外部服务或付费服务；
- 使用真实 LLM、外部网站或生产数据库跑自动化测试；
- 删除校验、降低测试标准或伪造数据来通过测试；
- 把 LLM 常识写成平台统计结论。

## 已实现的 AI 边界

- 自动化测试默认使用 Fake LLM；
- DeepSeek / OpenAI Compatible Adapter 已支持本地演示模式，自动化测试仍默认使用 Fake LLM；
- Agent 只通过 ToolRegistry 调用受控 Tool；
- Tool 只调用 Service，不调用内部 HTTP API；
- LLM 只负责计划和表达，不负责计算事实、方向评分或面料规则。

## 最终验证结果

最终交付前已执行：

- Tested commit：`0a386ede99774d74b17e0caf06e89b5d29ffd778`；
- 后端：`.venv/bin/pytest`，62 passed，2 warnings；
- 后端：`.venv/bin/ruff check .`，通过；
- 后端：`.venv/bin/ruff format --check .`，通过；
- 前端：`npm run test`，2 files / 5 tests passed；
- 前端：`npm run lint`，通过；
- 前端：`npm run build`，通过。
- E2E：`npm run test:e2e` 连续执行 2 次，均通过；每次执行前重建 `runtime/e2e/fabric_assistant_e2e.db`。

Playwright E2E 使用 Fake LLM、隔离 SQLite 数据库和 demo seed，不依赖真实 API Key、外部网站或网络数据。后端集成测试覆盖 Chat/SSE 事件顺序，前端测试覆盖 SSE 解析、delta 追加、工具状态和错误状态，`docs/demo-script.md` 与 `tests/e2e/manual-verification.md` 保留可复现的手动演示路径。

## AI 协助范围与人工确认内容

AI 协助：

- 项目骨架、后端基础设施、数据模型、Tool、Agent、前端页面和文档的初稿实现；
- 测试用例、任务记录和交付文档整理；
- 根据既定设计执行 Work Package，并逐包提交。

人工确认：

- MVP 范围与非目标；
- 架构决策、数据口径和分层边界；
- `search_candidate_products` 采用方案 C；
- Playwright E2E 采用 Fake LLM 与隔离数据库；
- 最终交付前的文档收口要求。
