# AGENTS.md — 项目规则与 Codex 工作入口

> **项目**：brand_analysis_assistant  
> **定位**：数据智能面料开发决策平台的“方向 1：品牌分析助手”  
> **文档状态**：v1.0，项目级约束。后续设计变更必须同步更新本文件、`design.md` 与相关 `docs/` 文档。

---

## 1. 项目目标

实现一个可运行、可测试、可复盘的“品牌分析助手”。

面向产品企划、销售和研发人员，用户输入品牌、品类和时间范围后，系统基于**结构化商品数据**回答：

1. 这个品牌在卖什么；
2. 这个品牌在推什么；
3. 下一步可开发什么面料；
4. 用户继续追问时，哪些具体商品或面料方向值得优先关注。

必须支持：

- 多轮对话；
- 流式回复；
- 工具调用；
- 至少两个只读数据工具；
- 会话上下文记忆；
- 数据依据展示；
- 可替换 LLM Adapter；
- Fake LLM 测试模式；
- 日志、统一错误响应和自动化测试。

---

## 2. 已锁定的架构决策

| 决策项 | 结论 |
|---|---|
| 仓库形态 | Monorepo + 模块化单体，不拆微服务 |
| 后端 | Python 3.12+、FastAPI、Pydantic、SQLAlchemy 2.x |
| 数据迁移 | Alembic |
| 开发数据库 | SQLite |
| 生产兼容数据库 | PostgreSQL |
| 前端 | React + TypeScript + Vite |
| 前端包管理 | npm + `package-lock.json` |
| 后端依赖 | `pyproject.toml` + pip |
| 代码质量 | Ruff、pytest、ESLint、Vitest |
| Agent 形态 | 单 Agent，不做多 Agent 协作 |
| LLM 接入 | OpenAI Compatible Adapter + Fake Adapter |
| 记忆存储 | 关系型数据库，不引入 Redis 或向量数据库 |
| 流式传输 | HTTP POST + `text/event-stream` + Fetch/ReadableStream |
| 推荐逻辑 | 规则生成候选建议；LLM 只解释结构化事实与规则结论 |
| 鉴权 | MVP 不做登录和复杂权限 |
| 演示数据 | 虚构品牌 + 合成商品数据 |
| ID 策略 | 业务表主键使用 integer autoincrement；对外会话、消息、请求和工具日志 ID 使用字符串 UUID |
| SQLite 路径 | `DATABASE_URL` 相对路径必须解析到项目根目录，不受命令执行目录影响 |
| 时间筛选 | `season_code` 与 `start_date`/`end_date` 二选一，同时传入必须报 `VALIDATION_ERROR` |
| Code 体系 | 数据库和规则内部统一使用 code，前端和回答展示 display name |
| 查询规划 | LLM 粗提取范围，标准化层生成合法 code 数组，Repository 使用 IN 查询 |
| Docker | 非 MVP；核心闭环完成后再补 Docker Compose |

不得在未更新 `design.md` 的情况下改变上述决策。

---

## 3. 必读文件与工作顺序

文档优先级如下：

1. 当前用户明确指令优先；
2. `AGENTS.md`：工程约束与行为边界；
3. `design.md` + `docs/DECISIONS.md`：架构、数据、API 和业务决策；
4. `docs/IMPLEMENTATION_PLAN.md` + `docs/TASKS.md`：开发顺序、任务范围、验收标准；
5. `README.md`：运行说明和项目介绍。

开始任何设计、编码、重构、测试或排障任务前，必须按顺序阅读：

1. 本文件 `AGENTS.md`；
2. `design.md`；
3. `README.md`；
4. 当前修改模块对应的 `docs/` 文档；
5. 当前目录与父目录中更近层的 `AGENTS.md`（若后续增加）。

若当前用户指令与文档冲突，以当前用户明确指令为准；若改变架构、数据模型、API 协议或业务口径，必须先更新 `design.md`。

每次任务的工作顺序必须是：

```text
阅读约束
→ 检查现有实现与测试
→ 说明本次修改范围
→ 先定义/调整 Schema、接口或数据结构
→ 实现最小闭环
→ 编写或更新测试
→ 运行验证
→ 更新 README/docs
→ 输出变更与限制说明
```

---

## 4. 目录与归属约束

目标目录结构：

```text
brand_analysis_assistant/
├── AGENTS.md
├── design.md
├── README.md
├── .gitignore
├── Makefile                         # 后续创建，统一常用命令
│
├── backend/
│   ├── app/
│   │   ├── api/                     # Router、依赖、异常处理
│   │   ├── agents/                  # Agent 编排、Prompt Contract
│   │   ├── core/                    # 配置、日志、错误、request context
│   │   ├── db/                      # SQLAlchemy Base、Session、ORM Model
│   │   ├── llm/                     # LLM Adapter
│   │   ├── memory/                  # 会话记忆抽象与实现
│   │   ├── repositories/            # 数据访问层
│   │   ├── rules/                   # 面料建议规则 YAML 与规则加载器
│   │   ├── schemas/                 # Pydantic 请求、响应、内部 DTO
│   │   ├── services/                # 业务服务层
│   │   ├── tools/                   # Agent 可调用的数据工具
│   │   ├── scripts/                 # 初始化、导入演示数据脚本
│   │   └── main.py
│   ├── alembic/                     # 唯一的数据库迁移位置
│   ├── tests/                       # 后端单元测试、集成测试
│   ├── pyproject.toml
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/                # API / SSE 客户端
│   │   ├── types/
│   │   └── test/
│   ├── package.json
│   └── vite.config.ts
│
├── db/
│   ├── seeds/                       # 提交 Git 的演示 CSV/JSON 数据
│   ├── schema/                      # 数据字典、ER 图、字段说明
│   └── README.md
│
├── docs/
│   ├── api.md
│   ├── database.md
│   ├── development.md
│   ├── testing.md
│   ├── ai-collaboration.md
│   ├── deployment.md               # 轻量补充，不阻塞首轮闭环
│   ├── coding-style.md             # 轻量补充，不阻塞首轮闭环
│   └── demo-script.md
│
├── runtime/                         # SQLite、临时文件；必须被 .gitignore 忽略
│
└── tests/
    └── e2e/                         # 浏览器端到端测试；后期补充
```

目录归属不得混淆：

```text
backend/app/db       = 运行时代码：Model、Session、Base
backend/alembic      = 数据库迁移
db/seeds             = 可提交的演示数据
db/schema            = 数据字典和 ER 文档
runtime              = 本地 SQLite 与临时文件，不提交 Git
backend/tests        = 后端单测和集成测试
tests/e2e            = 浏览器端端到端测试
```

---

## 5. 分层与调用边界

唯一允许的核心调用链：

```text
Router
  → ChatService / ProductQueryService
    → BrandAnalysisAgent
      → Tool
        → ProductAnalysisService
          → Repository
            → Database
```

职责如下：

| 层 | 负责 | 严禁 |
|---|---|---|
| Router | 参数校验、请求上下文、HTTP/SSE 输出 | 直接写 SQL、直接访问 ORM、复杂业务分析 |
| Service | 业务编排、事务、结构化聚合 | 直接依赖具体模型供应商 SDK |
| Agent | 理解问题、选择工具、组织回答 | 直接 SQL、直接 ORM、伪造数据 |
| Tool | 暴露受控的数据能力与结构化事实 | 自由文本分析、直接调用 HTTP API |
| ProductAnalysisService | 指标聚合、趋势评分、规则匹配 | LLM 调用、HTTP 响应拼装 |
| Repository | 数据库读写、参数化查询 | Agent、Prompt、业务结论 |
| LLM Adapter | 模型请求、函数调用、流式 token | 业务规则、数据库访问 |
| Memory | 会话读取、写入、裁剪、摘要 | 与具体 LLM SDK 强耦合 |

强制边界：

```text
Agent 不调用系统内部 HTTP API。
Tool 不调用系统自身 API。
API 与 Tool 共用 Service。
Agent 不直接访问数据库。
LLM 不直接访问数据库。
Router 不直接创建数据库 Session。
```

---

## 6. 品牌分析业务约束

### 6.1 数据优先

“品牌在卖什么”“品牌在推什么”“建议开发什么面料”必须建立在工具返回的数据和规则结果上。

不允许：

- 将模型常识说成平台统计结论；
- 在数据不足时编造趋势；
- 在没有工具结果时给出具体数量、比例、价格区间；
- 将外部品牌事实写入本地模拟数据结论。

数据不足时，必须明确输出：

```text
当前查询范围内的数据不足，无法形成稳定结论。
已获得的事实是：……
建议补充：品牌、品类、季节或更多商品记录。
```

### 6.2 首期 Tool 清单

仅实现下列两个只读 Tool：

1. `query_brand_product_summary`
   - 输入：品牌、品类、季节或日期范围；
   - 输出：商品数、价格统计、材质、颜色、标签、卖点、代表商品；
   - 用途：回答“在卖什么”“在推什么”。

2. `search_candidate_products`
   - 输入：品牌、品类、季节或日期范围、候选条件；
   - 输出：匹配的具体商品、材质、卖点、价格、匹配原因；
   - 用途：回答“哪些产品适合做抗起球升级”等追问。

MVP 不实现网页搜索、爬虫、向量检索、SQL Tool、任意代码执行 Tool、自动报告、多 Agent。

### 6.3 统一回答结构

每一次品牌分析回答必须按以下结构组织：

```md
## 商品结构
## 品牌主推方向
## 面料开发建议
## 数据依据与限制
```

面料开发建议必须包含：

- 建议方向；
- 适用品类；
- 推荐材料或工艺；
- 数据或规则依据；
- 风险与验证项。

---

## 7. 主推方向与面料建议的规则边界

LLM 不负责计算“品牌主推方向”，也不负责无依据地产生面料建议。

### 7.1 “在卖什么”的定义

通过以下事实聚合得出：

- 商品数量；
- 子品类分布；
- 价格带；
- 材质分布；
- 颜色分布；
- 标签分布；
- 卖点分布；
- 代表商品列表。

### 7.2 “在推什么”的首期评分口径

对每个标签或卖点计算：

```text
direction_score =
  1.0 × 关联商品数
+ 0.8 × 关联卖点商品数
+ 0.3 × 中高价格带关联商品数
```

其中：

- 中高价格带由当前查询集的价格中位数及以上定义；
- 仅输出分数最高且关联商品数不少于 3 的前 3 个方向；
- 结果必须返回评分组成和代表商品，保证可解释。

### 7.3 “下一步开发什么面料”的生成方式

面料建议由 `backend/app/rules/fabric_recommendation_rules.yaml` 中的显式规则产生候选项。规则输入包括：

- 主推方向；
- 高频卖点；
- 主力品类；
- 当前材质结构；
- 价格带。

规则输出至少包括：

```text
fabric_direction
applicable_categories
recommended_material_or_process
evidence_conditions
risks_and_validation
```

LLM 只能将规则候选项与数据依据解释成自然语言，不得跨越规则边界写成确定事实。

---

## 8. 会话记忆约束

MVP 使用关系型数据库保存同一会话的上下文：

```text
chat_sessions
- id
- title
- latest_scope_json
- running_summary
- created_at
- updated_at
```

`latest_scope_json` 最少保存：

```json
{
  "brand_name": "Brand A",
  "category_codes": ["knitwear"],
  "season_codes": ["2025FW"],
  "start_date": null,
  "end_date": null,
  "latest_tool_call_id": "tool_xxx"
}
```

上下文注入策略：

1. 始终注入最近一次已确认的分析范围；
2. 注入最近 8 条消息；
3. 超过 8 条消息后，生成并保存会话摘要；
4. 不做跨会话记忆；
5. 不引入向量数据库；
6. 不保存用户个人敏感信息。

---

## 8.1 数据筛选与编码约束

时间范围筛选必须遵守：

- `season_codes` 与 `start_date`/`end_date` 只能二选一；
- 同时传入季节和日期范围时返回 `VALIDATION_ERROR`；
- 使用日期范围时，`start_date` 和 `end_date` 必须同时提供。
- `category_codes` 必须是非空数组，最多 5 个；
- `season_codes` 最多 4 个；

编码体系必须遵守：

- 数据库、Tool、规则 YAML 内部统一使用 `category_code`、`tag_code`、`point_code`、`direction_code`；
- 面向用户展示时使用中文或业务 display name；
- 规则匹配不得依赖中文展示名；
- Tool 结果需要保留 code 和 display name，方便前端展示和后端追溯。

查询规划必须遵守：

- LLM / Agent 只能粗提取自然语言范围和意图；
- 标准化层负责生成合法 `category_codes`、`season_codes` 等 code 数组；
- Tool 只接收标准化后的合法 code；
- Repository 使用参数化 IN 查询，不允许拼接 SQL；
- 多品类或多季节结果必须分组聚合；
- `search_candidate_products` 采用方案 C；
- LLM / Agent 只负责识别追问意图并选择 `intent_code`；
- `candidate_condition` 必须由 `backend/app/rules/candidate_condition_rules.yaml` 中的规则词典生成；
- 无匹配规则或低置信度时必须追问或提示可支持的升级方向；
- LLM 不得自由生成最终数据库过滤字段。

---

## 9. 配置、安全、日志与错误处理

### 9.1 配置

所有配置只能经 `backend/app/core/config.py` 读取。

要求：

- 使用环境变量；
- `DATABASE_URL` 中的相对路径必须解析到项目根目录；
- 不得依赖当前命令执行目录决定 SQLite 数据库位置；
- 提交 `.env.example`；
- 不提交 `.env`；
- 不在业务代码中直接调用 `os.getenv()`；
- 不在代码、测试、日志、截图中暴露 API Key、连接串或访问令牌。

### 9.2 日志

每个请求至少记录：

```text
request_id
session_id
method
path
status_code
duration_ms
tool_name
tool_status
error_type
```

日志输出 stdout；工具调用摘要同时持久化到 `tool_call_logs`。

禁止记录：

- API Key；
- 完整数据库连接串；
- 完整敏感提示词；
- 无必要的个人数据。

### 9.3 统一错误响应

所有 HTTP 错误必须使用：

```json
{
  "code": "DATA_NOT_FOUND",
  "message": "未找到符合条件的商品数据",
  "request_id": "req_xxx",
  "details": {}
}
```

最低错误码：

```text
VALIDATION_ERROR
BRAND_NOT_FOUND
DATA_NOT_FOUND
SESSION_NOT_FOUND
TOOL_EXECUTION_FAILED
LLM_UNAVAILABLE
INTERNAL_ERROR
```

---

## 10. 编码与测试规则

### 10.1 编码

- Python 公共函数必须使用 type hints；
- API 请求和响应必须使用 Pydantic Schema；
- 只允许 Repository 书写 SQLAlchemy 查询；
- 禁止裸 `except:`；
- 禁止 `print()` 代替日志；
- 禁止在 React 页面组件里直接调用后端接口；
- 前端 API/SSE 处理必须位于 `frontend/src/services/`；
- 新增依赖必须说明用途，并更新对应锁定文件；
- 禁止为了演示效果删除错误处理、日志或测试。

### 10.2 测试

每次新增或修改核心逻辑，必须更新测试。最低覆盖：

- Repository 条件查询；
- ProductAnalysisService 指标聚合与评分；
- Tool 输入、输出与错误场景；
- Agent 的工具选择和数据不足策略；
- Memory 的范围复用与上下文裁剪；
- API 成功和失败响应；
- SSE 事件基本顺序；
- 前端聊天消息与工具状态渲染。

测试不得依赖真实 LLM、外部网站、生产数据库、私有文件或线上密钥。

---

## 11. 完成定义

在声明一个功能完成前，必须满足：

1. 功能代码、测试和相关文档已同步更新；
2. 所有新增接口有 Schema、异常处理和日志；
3. 数据分析结论可追溯到 Tool 结果；
4. 已运行相关测试、lint 或类型检查；
5. 已说明测试未覆盖部分与原因；
6. 未引入超出 MVP 的不必要基础设施。

# 开发执行协议

- 开发任务必须以 `docs/TASKS.md` 中的 Task ID 为单位执行。
- 未明确属于当前 Task 的内容不得提前实现。
- 每个 Task 完成后必须更新任务状态、修改文件、验证命令和验证结果。
- 遇到非阻塞性不确定项时，采用项目已有默认约定，并记录到 `docs/DECISIONS.md`。
- 只有以下情况可以暂停并向用户提问：
  1. 需求与 design.md 明确冲突；
  2. 需要选择不可逆的数据模型或公共 API；
  3. 需要引入未批准的第三方服务、付费服务或外部数据源；
  4. 无法通过测试且存在多个合理修复方向。
- 不允许为了通过测试删除校验、降低测试标准或伪造数据。
- 每个 Task 必须保持可运行、可测试、可提交。
- 一个 Work Package 对应一个 Git commit；Task 是验收与状态粒度，不要求单独提交。
