# DECISIONS.md

## ADR-001：MVP 使用 SQLite，生产兼容 PostgreSQL

MVP 本地开发和演示使用 SQLite，数据库连接通过 `DATABASE_URL` 配置。数据模型和 SQLAlchemy 查询应保持 PostgreSQL 兼容，不使用 SQLite 专属业务语义。

## ADR-002：不建 categories 表，使用静态领域词典

MVP 不创建 categories 数据表。品牌、品类和季节标准化使用 `backend/app/domain/catalog_taxonomy.yaml`。后续如需运营化管理，再迁移为数据库表。

## ADR-003：品牌采用标准化精确匹配，不做模糊匹配

品牌别名必须出现在静态领域词典中。系统先做精确标准化匹配，不做模糊匹配，不允许 LLM 自行猜测品牌。无法匹配时要求用户澄清。

## ADR-004：无商品记录返回 200 + 空摘要

品牌存在但筛选后无商品时，商品摘要接口返回 200，`product_count=0`，数组字段为空，`analysis_eligible=false`，并填写 `insufficient_data_reason`。品牌不存在返回 404 `BRAND_NOT_FOUND`。

## ADR-005：Fake LLM 仅用于测试；真实模型仅用于人工演示

自动化测试默认使用 Fake LLM，不依赖真实 API Key、网络或模型供应商。DeepSeek / OpenAI Compatible Adapter 可用于本地人工演示，必须通过 `.env` 配置 API Key，不进入自动化测试依赖。

## ADR-006：Tool 只能调用 Service，不调用本系统 HTTP API

Tool 对 Agent 暴露受控数据能力，只返回结构化事实。Tool 不调用本系统 HTTP API，不生成自由文本结论，不直接访问 LLM。

## ADR-007：一个 Git commit 对应一个 Work Package

一个 Work Package 对应一个 Git commit；Task 是验收与状态粒度，不要求单独提交。每个 Task 完成后仍需记录状态、验证命令和验证结果。

## ADR-008：Playwright 不进入本次 MVP 交付范围

当前 MVP 使用后端集成测试、前端 Vitest 流式测试和手动演示脚本验证端到端闭环。Playwright 浏览器自动化测试作为后续加分项保留，不在本次最终交付中新增依赖或测试范围。

## ADR-009：商品摘要 Router 的当前实现限制

当前商品摘要 Router 通过 FastAPI 依赖注入获取数据库 Session，并实例化 `ProductRepository` 与 `ProductAnalysisService` 完成查询，没有直接写 SQL 或访问 ORM 查询。后续可抽取 `ProductQueryService` 进一步收紧 Router → Service 边界；本次最终交付不做业务代码重构。
