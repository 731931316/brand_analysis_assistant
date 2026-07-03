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
- OpenAI Compatible Adapter 仅为接口骨架，真实演示待确认；
- Agent 只通过 ToolRegistry 调用受控 Tool；
- Tool 只调用 Service，不调用内部 HTTP API；
- LLM 只负责计划和表达，不负责计算事实、方向评分或面料规则。
