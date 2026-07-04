# 数据智能面料开发决策平台：品牌分析助手设计

> **项目名称**：brand_analysis_assistant
> **版本**：v1.0
> **实现范围**：考核题方向 1——品牌分析助手
> **状态**：已锁定 MVP 设计基线

---

## 1. 项目目标

本项目面向纺织企业的产品企划、销售和研发人员，提供基于品牌商品数据的对话式分析能力。

用户给出品牌、品类和时间范围后，系统应回答：

- 该品牌在卖什么；
- 该品牌在推什么；
- 该品类下一步值得开发什么面料；
- 某一方向下有哪些具体商品值得优先关注。

系统要证明的不是“普通 AI 问答”，而是以下可验证闭环：

```text
品牌商品数据
→ 结构化查询
→ 指标聚合与业务规则
→ Agent 工具调用
→ 基于数据依据的自然语言回答
→ 多轮追问与流式展示
```

---

## 2. MVP 范围与非目标

### 2.1 MVP 必须完成

1. 虚构品牌与合成商品数据；
2. 品牌、商品、会话、消息、工具日志的数据表；
3. 品牌/品类/时间范围的商品摘要查询；
4. 两个只读 Agent Tool；
5. 单 Agent 的工具调用与回答编排；
6. 会话记忆和范围复用；
7. HTTP POST 流式聊天接口；
8. React 聊天页面与工具状态展示；
9. Fake LLM 测试模式；
10. 日志、统一错误响应、自动化测试；
11. 可复现的本地运行说明。

### 2.2 MVP 明确不做

```text
真实爬虫或外部电商接口
网页搜索
向量数据库与完整 RAG
多 Agent 协作
登录、复杂权限和多租户
Redis、消息队列和分布式任务
自动 Word / PPT 报告
生产部署、Kubernetes、CI/CD
趋势预测模型
跨会话用户偏好记忆
```

这些能力只作为后续扩展点，不能影响 MVP 交付。

---

## 3. 已确认的技术与架构决策

| 领域 | 决策 | 原因 |
|---|---|---|
| 架构 | Monorepo + 模块化单体 | 考核项目应优先保证可运行、可理解、可复盘 |
| 后端 | Python 3.12+、FastAPI | 与题目建议一致，适合 API 与流式接口 |
| ORM | SQLAlchemy 2.x | 分层清晰，便于 SQLite 和 PostgreSQL 兼容 |
| 数据迁移 | Alembic | 数据模型有演进记录，避免手改数据库 |
| 开发数据库 | SQLite | 启动成本低，适合本地演示 |
| 生产兼容 | PostgreSQL | 保留后续扩展可能 |
| 前端 | React + TypeScript + Vite | 组件化实现聊天与流式展示 |
| LLM | OpenAI Compatible Adapter + Fake Adapter | 保证供应商可替换与测试稳定 |
| 记忆 | 关系型数据库 | 当前只需要会话级记忆，不引入向量数据库 |
| 流式协议 | POST + `text/event-stream` + Fetch Stream | 聊天请求适合 POST，前端可读取流 |
| 推荐机制 | 显式规则 + LLM 解释 | 避免 LLM 虚构趋势和面料建议 |
| 数据 | 虚构品牌 + 合成数据 | 避免数据版权、真实性和抓取争议 |
| ID 策略 | 业务表主键使用 integer autoincrement；对外会话、消息、请求和工具日志 ID 使用字符串 UUID | 兼顾 SQLite 演示便利和接口可追踪性 |
| SQLite 路径 | `DATABASE_URL` 相对路径由配置解析到项目根目录 | 避免后端启动目录影响数据库位置 |
| 时间筛选 | `season_code` 与 `start_date`/`end_date` 二选一 | 避免季节与日期范围冲突导致口径不清 |
| Code 体系 | 数据库与规则内部统一使用 code，前端和回答展示 display name | 避免中英文混用影响规则匹配 |
| 查询规划 | LLM 粗提取范围，标准化层生成合法 code 数组，Repository 使用 IN 查询 | 兼顾自然语言体验与确定性查询 |
| Docker | 不是 MVP | 先交付业务闭环，再考虑部署加分项 |

---

## 4. 总体架构

```text
┌─────────────────────────────────────────────────────────────┐
│                    React + TypeScript Frontend               │
│  会话列表 / 聊天输入 / 流式消息 / Tool 状态 / 数据依据展示     │
└──────────────────────────────┬──────────────────────────────┘
                               │ HTTP / Fetch Stream
┌──────────────────────────────▼──────────────────────────────┐
│                       FastAPI Backend                        │
│                                                             │
│  Router                                                     │
│    ↓                                                        │
│  ChatService / ProductAnalysisService                       │
│    ↓                                                        │
│  BrandAnalysisAgent                                         │
│    ├── SessionMemory                                        │
│    ├── ToolRegistry                                         │
│    └── LLMAdapter                                           │
│         ↓                                                   │
│  query_brand_product_summary / search_candidate_products    │
│         ↓                                                   │
│  ProductAnalysisService                                     │
│    ├── 聚合统计                                             │
│    ├── 主推方向评分                                         │
│    └── 面料规则匹配                                         │
│         ↓                                                   │
│  Repository                                                 │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                        SQLite / PostgreSQL                   │
│ brands / products / product_materials / product_tags        │
│ product_selling_points / chat_sessions / chat_messages      │
│ tool_call_logs                                               │
└─────────────────────────────────────────────────────────────┘
```

核心边界：

```text
API 不直接访问数据库。
Agent 不直接写 SQL。
Agent 不经由内部 HTTP 调用 Tool。
Tool 与 HTTP API 复用同一个 Service。
LLM 不负责事实计算和规则计算。
```

---

## 5. 项目目录与存储位置

```text
brand_analysis_assistant/
├── AGENTS.md
├── design.md
├── README.md
├── .gitignore
├── Makefile
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── agents/
│   │   ├── core/
│   │   ├── db/
│   │   ├── llm/
│   │   ├── memory/
│   │   ├── repositories/
│   │   ├── rules/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── tools/
│   │   ├── scripts/
│   │   └── main.py
│   ├── alembic/
│   ├── tests/
│   ├── pyproject.toml
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── types/
│   │   └── test/
│   └── package.json
│
├── db/
│   ├── seeds/
│   │   ├── brands.csv
│   │   └── products.csv
│   ├── schema/
│   │   └── .gitkeep
│   └── README.md
│
├── docs/
│   ├── api.md
│   ├── database.md
│   ├── development.md
│   ├── deployment.md
│   ├── testing.md
│   ├── coding-style.md
│   ├── ai-collaboration.md
│   └── demo-script.md
│
├── runtime/
│   └── fabric_assistant.db
│
└── tests/
    └── e2e/
```

文件归属：

| 位置 | 内容 | Git 策略 |
|---|---|---|
| `backend/app/db/` | ORM Model、Session、Base | 提交 |
| `backend/alembic/` | 迁移脚本 | 提交 |
| `db/seeds/` | 演示 CSV/JSON | 提交 |
| `db/schema/` | 预留的数据字典与 ER 图目录 | 提交 |
| `backend/app/rules/` | 面料建议规则 YAML | 提交 |
| `runtime/` | 本地 SQLite、临时文件 | 忽略 |
| `backend/tests/` | 单测、集成测试 | 提交 |
| `tests/e2e/` | 浏览器端到端测试 | 提交 |

---

## 6. 业务口径：系统如何得出结论

### 6.1 “品牌在卖什么”

“在卖什么”是商品事实层，不由 LLM 猜测。系统按查询范围聚合：

- 商品数量；
- 子品类；
- 价格带；
- 材质；
- 颜色；
- 标签；
- 卖点；
- 代表商品。

最终输出必须指出查询范围与样本量。

### 6.2 “品牌在推什么”

“在推什么”采用可解释的主推方向评分。对每个标签或卖点计算：

```text
direction_score =
  1.0 × 关联商品数
+ 0.8 × 关联卖点商品数
+ 0.3 × 中高价格带关联商品数
```

约束：

- 中高价格带定义为当前查询集合中价格大于或等于中位数的商品；
- 仅输出关联商品数不少于 3 的方向；
- 最多输出前 3 个方向；
- 每个方向都必须带评分组成与代表商品；
- 若商品数少于 3，则只描述商品事实，不输出“主推方向”结论。

### 6.3 “下一步开发什么面料”

面料建议来自显式规则，而不是由 LLM 自由生成。

规则文件：

```text
backend/app/rules/fabric_recommendation_rules.yaml
```

每条规则至少包含：

```yaml
rule_id: knitwear_commuter_pilling_resistant
when:
  categories: [knitwear]
  required_directions: [commuter, basic]
  min_direction_score: 5
recommendation:
  fabric_direction: 轻量抗起球羊毛混纺针织
  applicable_categories: [针织开衫, 针织套头衫]
  recommended_material_or_process: 精纺羊毛 / 腈纶混纺 + 抗起球整理
  risks_and_validation:
    - 起球等级
    - 手感
    - 成本
```

LLM 的职责仅是：

1. 解释已得出的统计和规则候选项；
2. 明确数据或规则依据；
3. 标出风险与验证项；
4. 在数据不足时拒绝给出确定性建议。

---

## 7. 数据模型

### 7.1 品牌与商品数据

```text
brands
- id: integer autoincrement
- name: string, unique
- country: string, nullable
- positioning: string, nullable
- created_at
- updated_at
```

```text
products
- id: integer autoincrement
- brand_id
- external_product_id: string, nullable
- product_name
- category_code
- sub_category_code, nullable
- season_code, nullable
- launch_date, nullable
- price_amount, nullable
- currency
- color, nullable
- source_url, nullable
- data_captured_at
- dataset_version
- created_at
- updated_at
```

```text
product_materials
- id: integer autoincrement
- product_id
- material_name
- proportion, nullable
```

```text
product_tags
- id: integer autoincrement
- product_id
- tag_code
- tag_name
```

```text
product_selling_points
- id: integer autoincrement
- product_id
- point_code
- point_name
```

不将材质、标签、卖点存为逗号分隔字符串；需要支持稳定聚合、过滤和后续扩展。

### 7.2 会话与工具调用

```text
chat_sessions
- id: string UUID
- title
- latest_scope_json
- running_summary
- created_at
- updated_at
```

```text
chat_messages
- id: string UUID
- session_id
- role: user / assistant / tool
- content
- tool_name, nullable
- tool_result_summary_json, nullable
- created_at
```

```text
tool_call_logs
- id: string UUID
- session_id
- request_id
- tool_name
- tool_input_json
- tool_result_summary_json
- tool_status: success / error
- duration_ms
- error_message, nullable
- created_at
```

### 7.3 数据版本要求

每条商品记录必须包含：

```text
data_captured_at
dataset_version
```

目的：回答能够说明“这次分析基于哪一批数据、哪个采集时间点”，避免把模拟数据表述为实时市场事实。

### 7.4 Code 与展示名称

数据库、Tool 输入输出和规则匹配统一使用稳定 code：

```text
category_code
sub_category_code
season_code
tag_code
point_code
direction_code
```

面向用户展示时使用中文或业务 display name：

```text
category_name
sub_category_name
tag_name
point_name
direction_name
```

约束：

- 规则 YAML 只能匹配 code，不匹配中文展示名；
- Agent 可以在回答中使用 display name；
- Tool 结构化结果应同时保留 code 和 display name，便于追溯与展示。

### 7.5 查询范围标准化

LLM / Agent 可以从用户自然语言中粗提取查询范围：

```json
{
  "brand_name": "Brand A",
  "category_texts": ["针织", "外套"],
  "season_texts": ["2025FW"],
  "intent": "brand_summary"
}
```

标准化层负责映射为合法 code 数组：

```json
{
  "brand_name": "Brand A",
  "category_codes": ["knitwear", "outerwear"],
  "season_codes": ["2025FW"]
}
```

约束：

- LLM 不得自行发明 `category_code`、`season_code`、`tag_code`、`point_code`；
- code 必须来自标准化层的合法映射；
- 映射不到时必须追问或提示可选范围；
- `category_codes` 最多 5 个；
- `season_codes` 最多 4 个；
- MVP 保持单品牌，暂不支持多品牌横向对比；
- 多品类或多季节查询必须返回总览和分组聚合结果。

---

## 8. Agent、Tool 与 Memory 设计

### 8.1 Agent 流程

```text
用户消息
→ 读取 SessionMemory
→ 提取显式范围（品牌、品类、时间）
→ 用 latest_scope 补全缺失范围
→ 标准化自然语言范围为合法 code 数组
→ 判断是否需要调用 Tool
→ 调用一个或多个 Tool
→ 执行主推方向评分与面料规则匹配
→ 将结构化结果交给 LLM Adapter
→ 流式输出回答
→ 保存消息、范围、工具摘要与日志
```

### 8.2 Tool 一：商品摘要查询

名称：

```text
query_brand_product_summary
```

输入：

```json
{
  "brand_name": "Brand A",
  "category_codes": ["knitwear"],
  "season_codes": ["2025FW"],
  "start_date": null,
  "end_date": null
}
```

筛选约束：

- `season_codes` 与 `start_date`/`end_date` 只能二选一；
- 同时传入 `season_codes` 和任意日期范围时，返回 `VALIDATION_ERROR`；
- 使用日期范围时，`start_date` 与 `end_date` 必须同时提供。
- `category_codes` 必须是非空数组，最多 5 个；
- `season_codes` 最多 4 个；
- Repository 必须使用参数化 IN 查询，不允许拼接 SQL。

输出：

```json
{
  "query_scope": {
    "brand_name": "Brand A",
    "category_codes": ["knitwear", "dress", "outerwear"],
    "season_codes": ["2025FW"]
  },
  "product_count": 16,
  "analysis_eligible": true,
  "insufficient_data_reason": null,
  "price_statistics": {
    "min": 599,
    "median": 914,
    "max": 1699,
    "average": 991.5
  },
  "top_materials": [{"name": "羊毛", "product_count": 2}],
  "top_colors": [{"name": "灰色", "product_count": 1}],
  "top_tags": [{"code": "commuter", "name": "通勤", "product_count": 3}],
  "top_selling_points": [{"code": "soft_touch", "name": "软糯手感", "product_count": 2}],
  "top_directions": [{"direction_code": "commuter", "direction_name": "通勤"}],
  "grouped_summaries": [{"category_code": "knitwear", "season_code": "2025FW"}],
  "sample_products": [{"product_name": "Brand A 轻暖羊毛混纺针织开衫"}],
  "fabric_recommendations": [{"fabric_direction": "轻量抗起球羊毛混纺针织"}]
}
```

### 8.3 Tool 二：候选商品筛选

名称：

```text
search_candidate_products
```

输入：

```json
{
  "brand_name": "Brand A",
  "category_codes": ["knitwear"],
  "season_codes": ["2025FW"],
  "intent_code": "anti_pilling_upgrade",
  "limit": 10
}
```

筛选约束同 `query_brand_product_summary`：`season_codes` 与日期范围二选一。

候选条件来源：

- `search_candidate_products` 采用方案 C；
- LLM / Agent 负责识别“抗起球升级”等追问意图，并输出 `intent_code`；
- 规则词典根据 `intent_code` 生成 `candidate_condition`；
- LLM 不得自由生成数据库过滤字段；
- 无匹配规则时必须追问或返回可支持的升级方向。

规则文件：

```text
backend/app/rules/candidate_condition_rules.yaml
```

规则示例：

```yaml
- intent_code: anti_pilling_upgrade
  display_name: 抗起球升级
  aliases:
    - 抗起球
    - 抗起球升级
    - 起球改善
  candidate_condition:
    preferred_tags: [commuter, basic]
    preferred_selling_points: [soft, warm]
    exclude_selling_points: [anti_pilling]
  recommendation_focus:
    - 优先选择适合通勤、基础和轻暖表达，但尚未强调抗起球的商品
```

LLM 只能在规则词典中选择 `intent_code`。若多个意图可能匹配，应输出置信度并选择最高置信度；低置信度或无匹配时不调用 Tool，先向用户澄清。

输出：

```json
{
  "query_scope": {},
  "total_matches": 2,
  "products": [
    {
      "product_name": "羊毛混纺针织开衫",
      "price_amount": 899,
      "materials": ["羊毛", "腈纶"],
      "tags": ["通勤", "基础款"],
      "selling_points": ["轻暖", "抗起球"],
      "match_reasons": ["匹配通勤标签", "已有抗起球卖点"]
    }
  ]
}
```

### 8.4 Memory 策略

本项目只实现会话级 Memory：

```text
永久保存：
- session_id
- 用户消息
- 助手消息
- 工具调用摘要
- 最近一次确认的分析范围

每次调用注入：
- latest_scope_json
- 最近 8 条消息
- running_summary

不实现：
- 跨会话记忆
- 用户画像
- 向量检索
```

---

## 9. API 与流式协议

### 9.1 API

```http
GET /api/v1/health
```

```http
GET /api/v1/products/summary?brand_name=Brand%20A&category_code=knitwear&category_code=dress&category_code=outerwear&season_code=2025FW
```

HTTP API 使用重复 query 参数；进入 Service 前必须标准化为数组：

```text
category_code=knitwear&category_code=outerwear → category_codes=["knitwear", "outerwear"]
season_code=2025FW                              → season_codes=["2025FW"]
```

```http
POST /api/v1/chat/sessions
```

```http
POST /api/v1/chat/sessions/{session_id}/messages:stream
Content-Type: application/json
Accept: text/event-stream
```

请求示例：

```json
{
  "message": "分析 Brand A 在 2025FW 的针织品类，告诉我它在卖什么、在推什么，以及下一步可开发什么面料。"
}
```

### 9.2 流式事件

前端采用 `fetch()` + `ReadableStream` 消费 POST 响应，不使用浏览器原生 `EventSource`。

事件类型固定为：

```text
meta
tool_call
tool_result
delta
final
error
done
```

示例：

```text
event: meta
data: {"request_id":"req_xxx","session_id":"session_xxx"}

event: tool_call
data: {"tool_call_id":"tool_xxx","tool_name":"query_brand_product_summary","payload":{}}

event: tool_result
data: {"tool_call_id":"tool_xxx","tool_name":"query_brand_product_summary","status":"success"}

event: delta
data: {"text":"## 商品结构\n"}

event: final
data: {"action":"brand_analysis","message":"...","tool_count":1}

event: done
data: {}
```

任何 SSE 事件解析错误必须以 `error` 事件输出，并在服务端记录 request_id。

---

## 10. 配置、日志与错误处理

### 10.1 最低配置

```env
APP_ENV=development
APP_NAME=brand_analysis_assistant
DATABASE_URL=sqlite:///runtime/fabric_assistant.db
LLM_PROVIDER=fake
LLM_MODEL=fake-model
OPENAI_API_KEY=
LOG_LEVEL=INFO
CORS_ORIGINS=http://localhost:5173
```

要求：

- 所有配置经 `app/core/config.py` 读取；
- `DATABASE_URL` 中的相对路径必须解析到项目根目录，而不是当前命令执行目录；
- `.env` 和 `runtime/` 必须进入 `.gitignore`；
- 测试默认使用测试数据库与 `FakeLLMAdapter`；
- 不允许在代码中硬编码密钥或数据库连接串。

### 10.2 日志

每个请求记录：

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

### 10.3 错误格式

```json
{
  "code": "DATA_NOT_FOUND",
  "message": "未找到符合条件的商品数据",
  "request_id": "req_xxx",
  "details": {}
}
```

错误码：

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

## 11. 前端设计

首期只实现一个可用聊天页面：

```text
左侧：会话列表（可简化为当前会话）
中间：聊天消息区
消息下方：工具调用状态和数据依据摘要
底部：输入框和发送按钮
```

前端职责：

- 创建/恢复 `session_id`；
- 以 POST 请求发送消息；
- 解析 event stream；
- 逐段追加 `delta` 内容；
- 展示 Tool 的 pending/success/error 状态；
- 在 `final` 后更新会话状态；
- 展示统一错误信息。

前端不得：

- 直接编写业务统计；
- 直接访问数据库；
- 在组件中散落 API 逻辑；
- 假造 Tool 成功状态。

---

## 12. 测试策略

### 12.1 后端单元测试

```text
Repository：条件过滤与聚合查询
ProductAnalysisService：价格统计、主推方向评分、规则匹配
Tool：输入、结构化输出、数据为空
Memory：范围复用、最近 8 条裁剪、摘要逻辑
Agent：工具选择、数据不足拒答、回答结构
LLM Adapter：Fake Adapter 的固定行为
```

### 12.2 后端集成测试

```text
健康检查
商品摘要 API
创建会话
流式聊天的事件顺序
工具调用日志
统一错误响应
```

### 12.3 前端测试

```text
消息渲染
delta 追加
Tool 状态展示
错误状态
输入发送
```

### 12.4 端到端测试

Playwright 是后续加分项，不属于本次 MVP 交付范围。当前 MVP 通过后端集成测试、前端流式测试和手动演示脚本覆盖核心闭环；后续可用 Playwright 补充：

```text
创建会话
发送品牌分析问题
看到 tool_call / tool_result
看到最终回答和数据依据
继续追问
```

### 12.5 当前实现限制

当前商品摘要 HTTP Router 会实例化 `ProductRepository` 与 `ProductAnalysisService`，仍通过 FastAPI 依赖注入获取数据库 Session，未直接写 SQL 或访问 ORM 查询。后续可抽取 `ProductQueryService` 进一步收紧 Router → Service 边界；本次最终交付不做重构。

---

## 13. 实施阶段

### Phase 0：仓库与文档

- 创建本项目三份核心文档；
- 优先生成 `docs/api.md`、`docs/database.md`、`docs/development.md`、`docs/testing.md`、`docs/ai-collaboration.md`；
- 轻量补充 `docs/deployment.md`、`docs/coding-style.md`、`docs/demo-script.md`；
- 初始化 `.gitignore`、后端与前端脚手架。

### Phase 1：数据底座

- 建立 ORM Model 和 Alembic；
- 导入 3 个虚构品牌、3 个品类、2 个季节的演示数据；
- 实现商品摘要查询 API；
- 完成 Repository 与 Service 测试。

### Phase 2：规则与 Tool

- 实现主推方向评分；
- 编写面料建议 YAML；
- 实现两个 Tool；
- 完成 Tool 测试。

### Phase 3：Agent 与 Memory

- 实现 SessionMemory；
- 实现 BrandAnalysisAgent；
- 实现 Fake Adapter 和 OpenAI Compatible Adapter；
- 完成 Agent 与多轮追问测试。

### Phase 4：流式前端与演示

- 实现 SSE POST；
- 实现 React 聊天页面；
- 展示工具状态、数据依据；
- 编写 demo script；
- 录制/复盘演示。

---

## 14. 完成标准

MVP 完成时，必须能演示：

1. 本地启动后端与前端；
2. 导入合成品牌商品数据；
3. 查询某品牌、某品类、某季节的数据摘要；
4. 创建会话并发起品牌分析；
5. Agent 调用 `query_brand_product_summary`；
6. 前端以流式方式展示回答；
7. 回答展示商品结构、主推方向、面料建议、数据依据与限制；
8. 用户继续追问，系统复用会话范围并调用 `search_candidate_products`；
9. 测试不依赖真实 LLM 或外部服务；
10. README、设计说明、运行方式和 AI 协作说明完整。

---

## 15. 后续扩展点

```text
CSV / Excel 导入、数据清洗与发布
品牌横向对比
真实品牌资料 RAG
趋势报告生成
异步批量分析
Word / PPT 导出
用户权限、多租户
Docker Compose、部署和可观测性增强
```

后续扩展必须优先复用已有 Service、Repository、Tool Contract 和 LLM Adapter，不得绕开当前分层。

---

## 16. 已确认的查询规划策略

以下策略已确认：

1. LLM / Agent 负责粗提取自然语言查询范围和追问意图；
2. 标准化层负责生成合法 `category_codes`、`season_codes` 等 code 数组；
3. Tool 入参使用数组，Repository 使用参数化 IN 查询；
4. 多品类或多季节结果必须按 `category_code`、`season_code` 分组聚合；
5. `search_candidate_products` 采用方案 C：LLM 识别追问意图，规则词典生成 `candidate_condition`，LLM 不直接生成最终过滤字段；
6. 查询范围过宽或映射失败时，系统必须追问或提示可选范围。
