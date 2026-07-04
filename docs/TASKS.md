# TASKS.md

## 1. 执行原则

- 每个任务必须以 Task ID 为单位验收和记录状态。
- Task 是验收和状态粒度，不等于必须单独开一次 Codex 会话。
- 允许按 Work Package 批量执行连续且低风险的 2 到 4 个 Task。
- 每完成一个 Task，仍需记录修改文件、验证命令、验证结果和 Git 状态。
- 一个 Work Package 对应一个 Git commit；Task 是验收与状态粒度，不要求单独提交。
- 未明确列入“允许修改”的文件或目录，不得修改。
- 遇到不明确内容，不得自行扩展范围；记录到 `docs/DECISIONS.md` 或“待确认决策”。
- 不创建业务范围外能力，不安装未列明依赖。

---

## 2. 固定 API 与数据语义

| 场景 | HTTP 状态 | 返回方式 |
|---|---:|---|
| 参数非法 | 422 | `VALIDATION_ERROR` |
| 品牌不存在 | 404 | `BRAND_NOT_FOUND` |
| 品牌存在，但筛选后没有商品 | 200 | `product_count=0`，空数组，`analysis_eligible=false` |
| 商品不足 3 条 | 200 | 展示商品事实，`analysis_eligible=false`，不输出稳定趋势 |
| Tool 失败 | 500 或 SSE `error` | `TOOL_EXECUTION_FAILED` |
| 会话不存在 | 404 | `SESSION_NOT_FOUND` |

商品摘要必须包含：

```json
{
  "product_count": 0,
  "analysis_eligible": false,
  "insufficient_data_reason": "当前查询范围内无商品记录"
}
```

筛选条件语义：

```text
required_*：全部命中，AND
exclude_*：任意命中即排除
preferred_*：至少命中一个，OR，并影响排序
```

GET 商品摘要推荐使用重复 Query 参数：

```http
GET /api/v1/products/summary?brand_name=Brand%20A&category_code=knitwear&category_code=outerwear&season_code=2025FW
```

进入 Service 前必须标准化为：

```json
{
  "category_codes": ["knitwear", "outerwear"],
  "season_codes": ["2025FW"]
}
```

---

## 3. 任务列表

### TASK-BE-001：创建项目骨架与决策记录

**目标**  
创建项目骨架、`.gitignore`、`Makefile` 和 `docs/DECISIONS.md`。

**允许修改的文件或目录**  
`.gitignore`、`Makefile`、`backend/`、`frontend/`、`db/`、`docs/`、`tests/`

**禁止修改的范围**  
`AGENTS.md`、`design.md`、`README.md`、业务代码实现。

**输入**  
`AGENTS.md` 目录约束；当前 P0 修正意见。

**输出**  
目录骨架、基础 `.gitignore`、基础 `Makefile`、`docs/DECISIONS.md`。

**API 或数据契约**  
无。

**验收条件**  
`runtime/` 被 `.gitignore` 忽略，不作为必须提交目录；`docs/DECISIONS.md` 包含 ADR-001 至 ADR-007。

**必须执行的测试或检查命令**

```bash
find . -maxdepth 3 -type d | sort
git status --short
```

**风险和假设**  
不得安装依赖；不得创建业务实现。

---

### TASK-BE-002：初始化后端包与配置入口

**目标**  
创建后端 Python 包、`pyproject.toml`、配置模块和 `.env.example`。

**允许修改的文件或目录**  
`backend/pyproject.toml`、`backend/.env.example`、`backend/app/core/`、`backend/app/__init__.py`、`backend/tests/`

**禁止修改的范围**  
前端、数据库迁移、业务 Service、Agent、Tool。

**输入**  
环境变量契约：`APP_ENV`、`APP_NAME`、`DATABASE_URL`、`LLM_PROVIDER`、`LLM_MODEL`、`OPENAI_API_KEY`、`LOG_LEVEL`、`CORS_ORIGINS`。

**输出**  
`backend/app/core/config.py`。

**API 或数据契约**  
`DATABASE_URL=sqlite:///runtime/fabric_assistant.db`；所有 SQLite 相对路径一律相对于项目根目录解析。

**验收条件**  
无业务模块直接读取 `os.getenv()`；`.env.example` 不含真实密钥；路径解析有测试。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
依赖未安装时记录原因，不绕过测试要求。

---

### TASK-BE-003：建立 FastAPI 应用和健康检查

**目标**  
创建 `app.main`、API router、健康检查接口和 CORS 配置。

**允许修改的文件或目录**  
`backend/app/main.py`、`backend/app/api/`、`backend/tests/`

**禁止修改的范围**  
数据库模型、Agent、Tool、前端。

**输入**  
`GET /api/v1/health`。

**输出**

```json
{"status": "ok"}
```

**API 或数据契约**  
接口路径固定为 `GET /api/v1/health`。

**验收条件**  
FastAPI app 可导入；健康检查测试通过。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/integration
ruff check .
```

**风险和假设**  
不引入鉴权。

---

### TASK-BE-004：统一错误、日志和请求上下文

**目标**  
实现 request_id、统一错误响应、结构化日志字段。

**允许修改的文件或目录**  
`backend/app/core/`、`backend/app/api/`、`backend/tests/`

**禁止修改的范围**  
业务 Service、Repository、Agent、前端。

**输入**  
错误码：`VALIDATION_ERROR`、`BRAND_NOT_FOUND`、`DATA_NOT_FOUND`、`SESSION_NOT_FOUND`、`TOOL_EXECUTION_FAILED`、`LLM_UNAVAILABLE`、`INTERNAL_ERROR`。

**输出**

```json
{
  "code": "DATA_NOT_FOUND",
  "message": "未找到符合条件的商品数据",
  "request_id": "req_xxx",
  "details": {}
}
```

**API 或数据契约**  
所有 HTTP 错误必须返回统一结构。

**验收条件**  
参数非法返回 422；日志至少包含 request_id、session_id、method、path、status_code、duration_ms、tool_name、tool_status、error_type。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit tests/integration
ruff check .
```

**风险和假设**  
日志输出 stdout，不引入外部日志服务。

---

### TASK-BE-005：建立数据库 Session 和 Alembic

**目标**  
建立 SQLAlchemy Base、Session、Alembic 和 runtime 自动创建逻辑。

**允许修改的文件或目录**  
`backend/app/db/`、`backend/alembic/`、`backend/alembic.ini`、`backend/tests/`

**禁止修改的范围**  
业务查询、API、Agent、前端。

**输入**  
`DATABASE_URL=sqlite:///runtime/fabric_assistant.db`。

**输出**  
数据库连接、Base、Session 依赖、Alembic 基础。

**API 或数据契约**  
Router 不直接创建数据库 Session。

**验收条件**  
从项目根目录或 `backend/` 启动时，最终数据库文件均指向 `<project-root>/runtime/fabric_assistant.db`。

**必须执行的测试或检查命令**

```bash
cd backend
alembic current
pytest tests/unit
```

**风险和假设**  
`runtime/` 由启动、迁移或 seed 脚本自动创建。

---

### TASK-DATA-001：实现品牌和商品 ORM Model

**目标**  
实现品牌商品相关 ORM Model，并同步数据库文档。

**允许修改的文件或目录**  
`backend/app/db/models/`、`backend/alembic/versions/`、`backend/tests/`、`docs/database.md`

**禁止修改的范围**  
API、Agent、Tool、前端。

**输入**  
`brands`、`products`、`product_materials`、`product_tags`、`product_selling_points`。

**输出**  
ORM Model、迁移脚本、数据字典更新。

**API 或数据契约**  
业务表主键使用 `integer autoincrement`；商品包含 `data_captured_at`、`dataset_version`。

**验收条件**  
迁移成功；模型字段与 `design.md` 一致；`docs/database.md` 同步。

**必须执行的测试或检查命令**

```bash
cd backend
alembic upgrade head
pytest tests/unit
```

**风险和假设**  
MVP 不建 categories 表，使用静态领域词典。

---

### TASK-DATA-002：实现会话和工具日志 ORM Model

**目标**  
实现会话、消息、工具调用日志模型，并同步数据库文档。

**允许修改的文件或目录**  
`backend/app/db/models/`、`backend/alembic/versions/`、`backend/tests/`、`docs/database.md`

**禁止修改的范围**  
Agent 编排、前端、业务 Tool。

**输入**  
`chat_sessions`、`chat_messages`、`tool_call_logs`。

**输出**  
ORM Model、迁移脚本、数据字典更新。

**API 或数据契约**  
会话、消息、请求和工具日志 ID 使用字符串 UUID。

**验收条件**  
字段支持 `latest_scope_json`、`running_summary`、工具输入和结果摘要。

**必须执行的测试或检查命令**

```bash
cd backend
alembic upgrade head
pytest tests/unit
```

**风险和假设**  
JSON 字段需兼容 SQLite 和 PostgreSQL。

---

### TASK-DATA-003：创建演示种子数据和导入脚本

**目标**  
创建虚构品牌商品 seed 数据和导入脚本。

**允许修改的文件或目录**  
`db/seeds/`、`backend/app/scripts/`、`backend/tests/fixtures/`、`backend/tests/`、`docs/database.md`

**禁止修改的范围**  
真实爬虫、外部 API、生产数据、前端。

**输入**  
3 个虚构品牌、3 个品类、2 个季节。

**输出**  
seed CSV/JSON，`python -m app.scripts.seed_demo_data`。

**API 或数据契约**  
数据均为合成演示数据，不表示真实品牌市场表现。

**验收条件**  
导入幂等；重复运行不产生重复脏数据；测试 fixture 可用。

**必须执行的测试或检查命令**

```bash
cd backend
python -m app.scripts.seed_demo_data
pytest tests/unit
```

**风险和假设**  
品牌名称标准化依赖 `TASK-DOMAIN-001` 的静态词典。

---

### TASK-DOMAIN-001：实现品牌、品类、季节标准化词典

**目标**  
实现静态领域词典和精确标准化规则。

**允许修改的文件或目录**  
`backend/app/domain/`、`backend/app/schemas/`、`backend/tests/`、`docs/database.md`

**禁止修改的范围**  
数据库新增 categories 表、LLM 自行猜测品牌、模糊匹配。

**输入**  
`backend/app/domain/catalog_taxonomy.yaml`。

**输出**  
品牌、品类、季节 aliases 到标准 code 的映射服务。

**API 或数据契约**  
先做标准化精确匹配；不做模糊匹配；不让 LLM 自行猜测品牌；无法匹配时要求用户澄清。

**验收条件**  
`针织/毛衫/针织衫 → knitwear`；`2025秋冬/25FW → 2025FW`；`Brand A/BrandA → brand_a`。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
静态词典覆盖有限，不支持项必须追问。

---

### TASK-DATA-004：实现商品 Repository 查询

**目标**  
实现商品范围查询和聚合所需 Repository 方法。

**允许修改的文件或目录**  
`backend/app/repositories/`、`backend/app/schemas/`、`backend/tests/`

**禁止修改的范围**  
Router、Agent、前端。

**输入**  
`brand_name`、`category_codes`、`season_codes`、`start_date/end_date`。

**输出**  
参数化查询结果和聚合原始数据。

**API 或数据契约**  
`category_codes` 使用 IN 查询；`season_codes` 与日期范围二选一。

**验收条件**  
覆盖单品类、多品类、非法空数组、日期范围、品牌不存在、无商品场景。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
不可拼接 SQL；需控制查询返回体积。

---

### TASK-DOMAIN-002：实现主推方向定义与映射规则

**目标**  
在计算 `top_directions` 前建立方向定义与映射规则。

**允许修改的文件或目录**  
`backend/app/rules/direction_definitions.yaml`、`backend/app/services/`、`backend/app/schemas/`、`backend/tests/`、`docs/database.md`

**禁止修改的范围**  
LLM 自由定义方向、前端、数据库模型。

**输入**  
标签 code、卖点 code、方向 code。

**输出**  
方向定义加载器和方向映射结果。

**API 或数据契约**  
`tag_product_count` 为命中方向 tag 的去重商品数；`selling_point_product_count` 为命中方向 selling point 的去重商品数；`mid_high_price_product_count` 为命中方向且价格大于等于查询范围价格中位数的去重商品数。

**验收条件**  
方向如 `commuter`、`comfort` 能通过 tag/selling point 映射稳定计算。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
没有方向定义时不得计算 `top_directions`。

---

### TASK-DATA-005：实现 ProductAnalysisService 聚合与评分

**目标**  
实现商品统计、分组聚合和主推方向评分。

**允许修改的文件或目录**  
`backend/app/services/`、`backend/app/schemas/`、`backend/tests/`

**禁止修改的范围**  
Agent、Tool HTTP 调用、前端。

**输入**  
Repository 查询结果和 `direction_definitions.yaml`。

**输出**  
`price_statistics`、`top_materials`、`top_colors`、`top_tags`、`top_selling_points`、`top_directions`、`grouped_summaries`、`sample_products`、`analysis_eligible`、`insufficient_data_reason`。

**API 或数据契约**  
`direction_score = 1.0 × tag_product_count + 0.8 × selling_point_product_count + 0.3 × mid_high_price_product_count`。

**验收条件**  
商品数少于 3 时不输出稳定主推方向；分组聚合可解释。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
价格为空时需有明确统计策略，不得让 LLM 补齐。

---

### TASK-DATA-006：实现商品摘要 API

**目标**  
实现 `GET /api/v1/products/summary` 并同步 API 文档。

**允许修改的文件或目录**  
`backend/app/api/`、`backend/app/schemas/`、`backend/app/services/`、`backend/tests/`、`docs/api.md`

**禁止修改的范围**  
Agent、LLM、前端。

**输入**  
重复 Query 参数：`brand_name`、`category_code`、`season_code`、`start_date`、`end_date`。

**输出**  
商品摘要响应。

**API 或数据契约**  
重复 Query 参数进入 Service 前标准化为 `category_codes` 和 `season_codes`。

**验收条件**  
422、404、200 空摘要、商品不足 3 条、成功响应均有测试。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/integration
ruff check .
```

**风险和假设**  
不得在 Router 中写业务统计逻辑。

---

### TASK-TOOL-000：实现 Tool 基类与 ToolRegistry

**目标**  
建立 Tool Contract、Tool Base 和 ToolRegistry。

**允许修改的文件或目录**  
`backend/app/tools/`、`backend/app/schemas/`、`backend/tests/`

**禁止修改的范围**  
具体业务 Tool 逻辑、Agent 聊天编排、HTTP API。

**输入**  
Tool 名称、输入 Schema、输出 Schema。

**输出**  
可注册、可查找、可校验的 ToolRegistry。

**API 或数据契约**  
Tool 不调用本系统 HTTP API；Tool 调用 Service。

**验收条件**  
未知 Tool 返回明确错误；重复注册有测试；Tool Contract 可被 AgentPlan 引用。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
不得引入任意代码执行 Tool。

---

### TASK-RULE-001：实现面料建议规则加载

**目标**  
创建并加载 `fabric_recommendation_rules.yaml`。

**允许修改的文件或目录**  
`backend/app/rules/`、`backend/app/services/`、`backend/tests/`、`docs/database.md`

**禁止修改的范围**  
Agent、前端、数据库模型。

**输入**  
主推方向、高频卖点、主力品类、材质结构、价格带。

**输出**  
面料建议候选项。

**API 或数据契约**  
规则输出包含 `fabric_direction`、`applicable_categories`、`recommended_material_or_process`、`evidence_conditions`、`risks_and_validation`。

**验收条件**  
规则匹配可测试；无匹配时返回明确空候选。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
规则只能匹配 code，不匹配中文展示名。

---

### TASK-RULE-002：实现候选商品筛选条件规则词典

**目标**  
实现 `candidate_condition_rules.yaml` 和加载逻辑。

**允许修改的文件或目录**  
`backend/app/rules/`、`backend/app/services/`、`backend/tests/`、`docs/database.md`

**禁止修改的范围**  
LLM 直接生成数据库过滤字段、Agent 自由拼查询。

**输入**  
`intent_code`，例如 `anti_pilling_upgrade`。

**输出**  
`candidate_condition`，例如 `preferred_tags`、`required_selling_points`、`exclude_selling_points`。

**API 或数据契约**  
`candidate_condition` 必须来自规则词典；`required_*` AND；`exclude_*` 任意命中即排除；`preferred_*` OR 并影响排序。

**验收条件**  
匹配、无匹配、低置信度路径均有测试。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
规则覆盖面有限；不支持方向应提示用户。

---

### TASK-TOOL-001：实现 query_brand_product_summary Tool

**目标**  
实现商品摘要 Tool。

**允许修改的文件或目录**  
`backend/app/tools/`、`backend/app/schemas/`、`backend/app/services/`、`backend/tests/`

**禁止修改的范围**  
Agent 自由文本回答、HTTP API 内部调用。

**输入**  
标准化查询范围。

**输出**  
结构化商品摘要。

**API 或数据契约**  
Tool 不生成自然语言结论；不调用本系统 HTTP API。

**验收条件**  
成功、无数据、校验失败、分组聚合均有测试。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
Tool 输出体积需受控。

---

### TASK-TOOL-002：实现 search_candidate_products Tool

**目标**  
实现候选商品筛选 Tool。

**允许修改的文件或目录**  
`backend/app/tools/`、`backend/app/schemas/`、`backend/app/services/`、`backend/tests/`

**禁止修改的范围**  
LLM 直接生成 `candidate_condition`。

**输入**  
标准化查询范围、规则生成的 `candidate_condition`、`limit`。

**输出**  
候选商品、匹配原因、材质、卖点、价格。

**API 或数据契约**  
Tool 只按规则生成的结构化条件查询。

**验收条件**  
支持 preferred、required、exclude 条件；返回 match_reasons。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
无匹配时不编造候选商品。

---

### TASK-LLM-001：实现 FakeLLMAdapter 与 LLM 接口

**目标**  
实现 LLM Adapter 抽象和 Fake LLM 固定行为。

**允许修改的文件或目录**  
`backend/app/llm/`、`backend/app/schemas/`、`backend/tests/`

**禁止修改的范围**  
真实模型强绑定、数据库访问、业务规则。

**输入**  
消息列表、AgentPlan Contract、工具契约、规则候选。

**输出**  
固定可测的流式 token 或结构化 AgentPlan。

**API 或数据契约**  
测试默认使用 Fake LLM。

**验收条件**  
Fake LLM 不需要 API Key；行为可复现。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
DeepSeek / OpenAI Compatible Adapter 可用于本地人工演示，自动化测试仍默认使用 Fake LLM。

---

### TASK-MEM-001：实现 SessionMemory

**目标**  
实现会话级记忆读写、范围复用和上下文裁剪。

**允许修改的文件或目录**  
`backend/app/memory/`、`backend/app/repositories/`、`backend/app/schemas/`、`backend/tests/`

**禁止修改的范围**  
跨会话记忆、向量检索、用户画像。

**输入**  
`session_id`、消息、工具摘要、`latest_scope_json`。

**输出**  
最近一次范围、最近 8 条消息、`running_summary`。

**API 或数据契约**  
`latest_scope_json` 保存 `brand_name`、`category_codes`、`season_codes`、日期范围、最近 Tool ID。

**验收条件**  
范围复用、裁剪、摘要更新有测试。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
不保存用户个人敏感信息。

---

### TASK-AGENT-000：定义 AgentPlan 与 ToolCall Contract

**目标**  
定义 AgentPlan 和 ToolCall Contract，约束 LLM 输出。

**允许修改的文件或目录**  
`backend/app/agents/`、`backend/app/schemas/`、`backend/tests/`

**禁止修改的范围**  
Agent 具体执行逻辑、HTTP API、前端。

**输入**  
LLM 意图识别结果。

**输出**  
`AgentPlan`、`ToolCall` Schema。

**API 或数据契约**  
`AgentPlan.action` 只能是 `brand_analysis`、`candidate_product_search`、`clarify`；包含 `scope`、`candidate_intent_code`、`reason`。

**验收条件**  
非法 action、非法 Tool、LLM 编造 code 均被拒绝。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
AgentPlan 是 LLM 到 Agent 的唯一结构化入口。

---

### TASK-AGENT-001：实现查询范围标准化

**目标**  
实现自然语言范围到合法 code 数组的标准化层。

**允许修改的文件或目录**  
`backend/app/agents/`、`backend/app/domain/`、`backend/app/services/`、`backend/app/schemas/`、`backend/tests/`

**禁止修改的范围**  
LLM 自行发明 code、Repository 自然语言查询。

**输入**  
`category_texts`、`season_texts`、`brand_name`。

**输出**  
合法 `brand_code`、`brand_name`、`category_codes`、`season_codes`。

**API 或数据契约**  
`category_codes` 最多 5 个；`season_codes` 最多 4 个；品牌精确匹配。

**验收条件**  
映射成功、映射失败、范围过宽均有测试。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
静态词典覆盖有限。

---

### TASK-AGENT-002：实现 BrandAnalysisAgent 工具选择

**目标**  
实现单 Agent 的 AgentPlan 验证、工具选择、工具调用编排。

**允许修改的文件或目录**  
`backend/app/agents/`、`backend/app/tools/`、`backend/app/llm/`、`backend/app/memory/`、`backend/app/services/`、`backend/tests/`

**禁止修改的范围**  
多 Agent、RAG、网页搜索、SQL Tool。

**输入**  
用户消息、SessionMemory、ToolRegistry、AgentPlan。

**输出**  
工具调用计划、工具结果、结构化回答输入。

**API 或数据契约**  
首轮调用 `query_brand_product_summary`；追问可调用 `search_candidate_products`。

**验收条件**  
工具选择、数据不足拒答、低置信度追问、回答结构均有测试。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
Agent 不直接查询数据库。

---

### TASK-SVC-001：实现 ChatService

**目标**  
实现聊天业务编排：保存消息、调用 Agent、持久化 Tool 日志、输出流式事件。

**允许修改的文件或目录**  
`backend/app/services/`、`backend/app/repositories/`、`backend/app/schemas/`、`backend/tests/`

**禁止修改的范围**  
前端、数据库模型变更、Tool 内部逻辑。

**输入**  
`session_id`、用户消息、Agent 输出事件。

**输出**  
会话消息、工具调用日志、SSE 事件流。

**API 或数据契约**  
ChatService 是 Router 与 Agent 之间的应用服务层。

**验收条件**  
消息保存、工具日志、异常转 SSE error 均有测试。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/unit
ruff check .
```

**风险和假设**  
Service 不直接依赖具体模型供应商 SDK。

---

### TASK-API-001：实现会话创建接口

**目标**  
实现 `POST /api/v1/chat/sessions`。

**允许修改的文件或目录**  
`backend/app/api/`、`backend/app/services/`、`backend/app/schemas/`、`backend/tests/`、`docs/api.md`

**禁止修改的范围**  
前端、Agent 流式实现。

**输入**  
可为空的会话创建请求。

**输出**

```json
{"session_id": "session_xxx"}
```

**API 或数据契约**  
`session_id` 使用字符串 UUID。

**验收条件**  
可创建会话；无效请求返回统一错误。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/integration
ruff check .
```

**风险和假设**  
MVP 不做登录和权限。

---

### TASK-API-002：实现流式聊天接口

**目标**  
实现 `POST /api/v1/chat/sessions/{session_id}/messages:stream` 并同步 API 文档。

**允许修改的文件或目录**  
`backend/app/api/`、`backend/app/services/`、`backend/app/agents/`、`backend/tests/`、`docs/api.md`

**禁止修改的范围**  
前端 UI、外部消息队列。

**输入**

```json
{"message": "分析 Brand A 在 2025FW 的针织品类"}
```

**输出**  
SSE 事件：`meta`、`tool_call`、`tool_result`、`delta`、`final`、`error`、`done`。

**API 或数据契约**  
前端使用 `fetch()` + `ReadableStream`，不使用原生 `EventSource`。

**验收条件**  
事件顺序可测；异常输出 `error` 事件；消息和工具日志持久化；`SESSION_NOT_FOUND` 语义固定。

**必须执行的测试或检查命令**

```bash
cd backend
pytest tests/integration
ruff check .
```

**风险和假设**  
不引入 Redis、队列或异步批处理。

---

### TASK-FE-001：初始化前端 Vite React 工程

**目标**  
创建前端基础工程、TypeScript、Vitest、ESLint 配置。

**允许修改的文件或目录**  
`frontend/`

**禁止修改的范围**  
后端、数据库、Agent。

**输入**  
React + TypeScript + Vite 选型。

**输出**  
可运行的前端工程骨架。

**API 或数据契约**  
无业务 API 调用。

**验收条件**  
前端测试和 lint 命令可执行。

**必须执行的测试或检查命令**

```bash
cd frontend
npm run test
npm run lint
```

**风险和假设**  
需要安装 npm 依赖时必须按权限规则执行。

---

### TASK-FE-002：实现 API 与 SSE client

**目标**  
实现前端 API/SSE 服务层。

**允许修改的文件或目录**  
`frontend/src/services/`、`frontend/src/types/`、`frontend/src/test/`

**禁止修改的范围**  
React 页面业务统计、后端。

**输入**  
会话创建接口和流式聊天接口。

**输出**  
`createSession`、`streamMessage`、SSE 事件解析器。

**API 或数据契约**  
支持 `meta/tool_call/tool_result/delta/final/error/done`。

**验收条件**  
事件解析、错误事件、delta 追加逻辑有测试。

**必须执行的测试或检查命令**

```bash
cd frontend
npm run test
npm run lint
```

**风险和假设**  
前端不得伪造 Tool 成功状态。

---

### TASK-FE-003：实现聊天页面

**目标**  
实现首期单页聊天体验。

**允许修改的文件或目录**  
`frontend/src/components/`、`frontend/src/pages/`、`frontend/src/types/`、`frontend/src/test/`

**禁止修改的范围**  
后端、业务统计逻辑。

**输入**  
API/SSE client。

**输出**  
会话列表、聊天消息区、工具状态、输入框。

**API 或数据契约**  
页面只展示后端事件和结果，不计算业务统计。

**验收条件**  
消息渲染、工具状态、错误状态和发送行为有测试。

**必须执行的测试或检查命令**

```bash
cd frontend
npm run test
npm run lint
```

**风险和假设**  
视觉设计保持工作台风格，不做营销落地页。

---

### TASK-DOC-001：核心文档一致性审查与补漏

**目标**  
审查并补齐 MVP 核心文档。

**允许修改的文件或目录**  
`docs/api.md`、`docs/database.md`、`docs/development.md`、`docs/testing.md`、`docs/ai-collaboration.md`

**禁止修改的范围**  
业务代码、`AGENTS.md`、`design.md`、`README.md`

**输入**  
已实现接口、数据模型、测试命令、AI 协作说明。

**输出**  
五份核心 docs 完整且与实现一致。

**API 或数据契约**  
文档必须与实现一致。

**验收条件**  
接口、数据库、启动、测试和 AI 协作边界可复盘。

**必须执行的测试或检查命令**

```bash
git diff -- docs
```

**风险和假设**  
不得把后续扩展写成 MVP 已实现。

---

### TASK-DOC-002：补齐轻量交付文档

**目标**  
补齐轻量部署、编码风格和演示脚本文档。

**允许修改的文件或目录**  
`docs/deployment.md`、`docs/coding-style.md`、`docs/demo-script.md`

**禁止修改的范围**  
业务代码、核心设计文档。

**输入**  
本地运行方式、编码约束、演示路径。

**输出**  
三份轻量 docs。

**API 或数据契约**  
不得引入生产部署承诺。

**验收条件**  
说明 Docker、生产部署、e2e 为后续加分项或轻量内容。

**必须执行的测试或检查命令**

```bash
git diff -- docs
```

**风险和假设**  
文档不得拖慢 MVP 代码闭环。

---

### TASK-E2E-001：后端与前端集成验证

**目标**  
验证本地前后端闭环。

**允许修改的文件或目录**  
`tests/e2e/`、`docs/demo-script.md`

**禁止修改的范围**  
核心业务代码，除非发现阻塞缺陷并另开任务。

**输入**  
已运行的后端和前端。

**输出**  
手动或自动 e2e 验证记录。

**API 或数据契约**  
演示必须覆盖创建会话、首轮分析、多轮追问。

**验收条件**  
能看到 `tool_call/tool_result`，最终回答包含数据依据。

**必须执行的测试或检查命令**

```bash
cd backend
pytest

cd ../frontend
npm run test
npm run lint
```

**风险和假设**  
Playwright 是否作为 MVP 必须项仍需用户确认。

---

## 4. 待确认决策

1. 是否在 MVP 内实现 Playwright e2e，还是只保留手动演示脚本；
2. OpenAI Compatible Adapter 是否需要真实接口演示；
3. 轻量文档 `deployment.md`、`coding-style.md` 是否提前创建，还是 P8 补齐。

---

## 5. 任务依赖图

```mermaid
flowchart TD
  BE001["TASK-BE-001"]
  BE002["TASK-BE-002"]
  BE003["TASK-BE-003"]
  BE004["TASK-BE-004"]
  BE005["TASK-BE-005"]
  DATA001["TASK-DATA-001"]
  DATA002["TASK-DATA-002"]
  DATA003["TASK-DATA-003"]
  DOMAIN001["TASK-DOMAIN-001"]
  DATA004["TASK-DATA-004"]
  DOMAIN002["TASK-DOMAIN-002"]
  DATA005["TASK-DATA-005"]
  DATA006["TASK-DATA-006"]
  TOOL000["TASK-TOOL-000"]
  RULE001["TASK-RULE-001"]
  RULE002["TASK-RULE-002"]
  TOOL001["TASK-TOOL-001"]
  TOOL002["TASK-TOOL-002"]
  LLM001["TASK-LLM-001"]
  MEM001["TASK-MEM-001"]
  AGENT000["TASK-AGENT-000"]
  AGENT001["TASK-AGENT-001"]
  AGENT002["TASK-AGENT-002"]
  SVC001["TASK-SVC-001"]
  API001["TASK-API-001"]
  API002["TASK-API-002"]
  FE001["TASK-FE-001"]
  FE002["TASK-FE-002"]
  FE003["TASK-FE-003"]
  DOC001["TASK-DOC-001"]
  DOC002["TASK-DOC-002"]
  E2E001["TASK-E2E-001"]

  BE001 --> BE002 --> BE003 --> BE004 --> BE005
  BE005 --> DATA001 --> DATA002 --> DATA003 --> DOMAIN001 --> DATA004 --> DOMAIN002 --> DATA005 --> DATA006
  DATA006 --> TOOL000 --> RULE001 --> RULE002 --> TOOL001 --> TOOL002
  TOOL002 --> LLM001 --> MEM001 --> AGENT000 --> AGENT001 --> AGENT002 --> SVC001
  SVC001 --> API001 --> API002
  API002 --> FE001 --> FE002 --> FE003
  FE003 --> DOC001 --> DOC002 --> E2E001
```

---

## 6. 推荐执行顺序

```text
WP-01：TASK-BE-001 ～ TASK-BE-005
WP-02：TASK-DATA-001 ～ TASK-DATA-003
WP-03：TASK-DOMAIN-001 → TASK-DATA-004 → TASK-DOMAIN-002 → TASK-DATA-005 → TASK-DATA-006
WP-04：TASK-TOOL-000 → TASK-RULE-001 → TASK-RULE-002 → TASK-TOOL-001 → TASK-TOOL-002
WP-05：TASK-LLM-001 → TASK-MEM-001 → TASK-AGENT-000
WP-06：TASK-AGENT-001 → TASK-AGENT-002 → TASK-SVC-001 → TASK-API-001 → TASK-API-002
WP-07：TASK-FE-001 → TASK-FE-002 → TASK-FE-003
WP-08：TASK-DOC-001 → TASK-DOC-002 → TASK-E2E-001
```

---

## 7. 任务执行记录

### WP-01：后端基础设施

#### TASK-BE-001

- 状态：已完成。
- 修改文件：`.gitignore`、`Makefile`、`backend/`、`frontend/`、`db/`、`tests/`。
- 验证命令：
  - `find . -maxdepth 3 -type d | sort`：已执行，确认后端、前端、数据库、文档和 e2e 目录骨架已创建。
  - `git status --short`：已执行，确认仅暂存 WP-01 范围内文件。
- 验证结果：`runtime/`、`.env`、虚拟环境、缓存和构建产物已写入 `.gitignore`；仅创建骨架与占位文件，未创建业务实现。
- Git 状态：随 WP-01 统一提交。

#### TASK-BE-002

- 状态：已完成，自动化验证受本地依赖环境限制。
- 修改文件：`backend/pyproject.toml`、`backend/.env.example`、`backend/app/core/`、`backend/app/__init__.py`、`backend/tests/`。
- 验证命令：
  - `cd backend && pytest`：已执行，Anaconda Python 3.13 入口发生 segmentation fault。
  - `cd backend && /Users/mahongli/.local/bin/python3.12 -m pytest`：已执行，失败原因是 Python 3.12 环境未安装 `pytest`。
  - `cd backend && ruff check .`：已执行，失败原因是 `ruff` 命令不存在。
  - `cd backend && /Users/mahongli/.local/bin/python3.12 -m compileall app tests`：已执行，通过。
- 验证结果：`DATABASE_URL` 相对 SQLite 路径由 `app/core/config.py` 解析到项目根目录 `runtime/`；配置读取集中在 `app/core/config.py`。
- Git 状态：随 WP-01 统一提交。

#### TASK-BE-003

- 状态：已完成，自动化验证受本地依赖环境限制。
- 修改文件：`backend/app/main.py`、`backend/app/api/`、`backend/tests/integration/`。
- 验证命令：
  - `cd backend && pytest`：已执行，Anaconda Python 3.13 入口发生 segmentation fault。
  - `cd backend && /Users/mahongli/.local/bin/python3.12 -m pytest`：已执行，失败原因是 Python 3.12 环境未安装 `pytest`。
  - `cd backend && ruff check .`：已执行，失败原因是 `ruff` 命令不存在。
  - `cd backend && /Users/mahongli/.local/bin/python3.12 -m compileall app tests`：已执行，通过。
- 验证结果：已实现 `GET /api/v1/health`，响应契约为 `{"status": "ok"}`；未引入鉴权。
- Git 状态：随 WP-01 统一提交。

#### TASK-BE-004

- 状态：已完成，自动化验证受本地依赖环境限制。
- 修改文件：`backend/app/core/`、`backend/app/api/`、`backend/tests/`。
- 验证命令：
  - `cd backend && pytest`：已执行，Anaconda Python 3.13 入口发生 segmentation fault。
  - `cd backend && /Users/mahongli/.local/bin/python3.12 -m pytest`：已执行，失败原因是 Python 3.12 环境未安装 `pytest`。
  - `cd backend && ruff check .`：已执行，失败原因是 `ruff` 命令不存在。
  - `cd backend && ruff format --check .`：已执行，失败原因是 `ruff` 命令不存在。
  - `cd backend && /Users/mahongli/.local/bin/python3.12 -m compileall app tests`：已执行，通过。
- 验证结果：已实现 request_id、统一错误响应结构和 stdout JSON 结构化请求日志；日志字段包含 request_id、session_id、method、path、status_code、duration_ms、tool_name、tool_status、error_type。
- Git 状态：随 WP-01 统一提交。

#### TASK-BE-005

- 状态：已完成，自动化验证受本地依赖环境限制。
- 修改文件：`backend/app/db/`、`backend/alembic/`、`backend/alembic.ini`、`backend/tests/`。
- 验证命令：
  - `cd backend && alembic current`：已执行，失败原因是 `alembic` 命令不存在。
  - `cd backend && pytest`：已执行，Anaconda Python 3.13 入口发生 segmentation fault。
  - `cd backend && /Users/mahongli/.local/bin/python3.12 -m pytest`：已执行，失败原因是 Python 3.12 环境未安装 `pytest`。
  - `cd backend && /Users/mahongli/.local/bin/python3.12 -m compileall app tests`：已执行，通过。
- 验证结果：已建立 SQLAlchemy `Base`、engine、`SessionLocal`、Session 依赖和 Alembic 基础；SQLite 父目录由数据库连接创建逻辑自动创建。
- Git 状态：随 WP-01 统一提交。

### WP-02：数据底座与演示数据

#### TASK-DATA-001

- 状态：已完成。
- 修改文件：`backend/app/db/models/`、`backend/alembic/versions/`、`backend/tests/`、`docs/database.md`。
- 验证命令：
  - `cd backend && .venv/bin/alembic upgrade head`：已执行，通过。
  - `cd backend && .venv/bin/pytest`：已执行，12 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已实现品牌、商品、材质、标签、卖点 ORM Model；业务表主键使用 integer autoincrement；商品包含 `data_captured_at` 和 `dataset_version`；未创建 `categories` 表。
- Git 状态：随 WP-02 统一提交。

#### TASK-DATA-002

- 状态：已完成。
- 修改文件：`backend/app/db/models/`、`backend/alembic/versions/`、`backend/tests/`、`docs/database.md`。
- 验证命令：
  - `cd backend && .venv/bin/alembic upgrade head`：已执行，通过。
  - `cd backend && .venv/bin/pytest`：已执行，12 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已实现 `chat_sessions`、`chat_messages`、`tool_call_logs`；会话、消息、请求和工具日志相关对外 ID 使用字符串；JSON 字段可在 SQLite 下持久化。
- Git 状态：随 WP-02 统一提交。

#### TASK-DATA-003

- 状态：已完成。
- 修改文件：`db/seeds/`、`backend/app/scripts/seed_demo_data.py`、`backend/tests/`、`docs/database.md`。
- 验证命令：
  - `cd backend && .venv/bin/python -m app.scripts.seed_demo_data`：已执行，通过。
  - `cd backend && .venv/bin/pytest`：已执行，12 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已创建 3 个虚构品牌、30 个合成商品、58 条材质、60 条标签、60 条卖点；seed 导入按 `dataset_version + external_product_id` 幂等更新。
- Git 状态：随 WP-02 统一提交。

### WP-03：查询与聚合闭环

#### TASK-DOMAIN-001

- 状态：已完成。
- 修改文件：`backend/app/domain/`、`backend/tests/unit/test_catalog.py`、`docs/database.md`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，17 passed。
  - `cd backend && .venv/bin/pytest`：已执行，23 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已实现静态领域词典和精确 alias 标准化；`针织/毛衫 → knitwear`、`2025秋冬/25FW → 2025FW`、`BrandA → brand_a`；未知范围返回统一错误。
- Git 状态：随 WP-03 统一提交。

#### TASK-DATA-004

- 状态：已完成。
- 修改文件：`backend/app/repositories/`、`backend/app/schemas/product.py`、`backend/tests/unit/test_product_repository.py`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，17 passed。
  - `cd backend && .venv/bin/pytest`：已执行，23 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
- 验证结果：已实现商品范围查询；支持单品类、多品类、季节、日期范围；Repository 使用 SQLAlchemy 参数化查询和 IN 条件。
- Git 状态：随 WP-03 统一提交。

#### TASK-DOMAIN-002

- 状态：已完成。
- 修改文件：`backend/app/rules/direction_definitions.yaml`、`backend/app/services/direction_rules.py`、`backend/tests/unit/test_direction_rules.py`、`docs/database.md`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，17 passed。
  - `cd backend && .venv/bin/pytest`：已执行，23 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
- 验证结果：已在主推方向评分前建立方向定义；方向通过 tag code 和 selling point code 映射，不由 LLM 自由定义。
- Git 状态：随 WP-03 统一提交。

#### TASK-DATA-005

- 状态：已完成。
- 修改文件：`backend/app/services/product_analysis.py`、`backend/app/schemas/product.py`、`backend/tests/unit/test_product_analysis.py`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，17 passed。
  - `cd backend && .venv/bin/pytest`：已执行，23 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
- 验证结果：已实现价格统计、材质、颜色、标签、卖点、分组聚合、样例商品和主推方向评分；商品数少于 3 时不输出稳定方向。
- Git 状态：随 WP-03 统一提交。

#### TASK-DATA-006

- 状态：已完成。
- 修改文件：`backend/app/api/v1/products.py`、`backend/app/api/router.py`、`backend/app/services/product_analysis.py`、`backend/tests/integration/test_product_summary_api.py`、`docs/api.md`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/integration`：已执行，6 passed，2 warnings。
  - `cd backend && .venv/bin/pytest`：已执行，23 passed，2 warnings。
  - `cd backend && .venv/bin/alembic upgrade head`：已执行，通过。
  - `cd backend && .venv/bin/python -m app.scripts.seed_demo_data`：已执行，通过。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已实现 `GET /api/v1/products/summary`；覆盖成功、品牌不存在、空摘要、季节与日期冲突校验；Router 不直接创建数据库 Session。
- Git 状态：随 WP-03 统一提交。

### WP-04：规则与 Tool 闭环

#### TASK-TOOL-000

- 状态：已完成。
- 修改文件：`backend/app/tools/`、`backend/app/schemas/tool.py`、`backend/tests/unit/test_tool_registry.py`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，25 passed。
  - `cd backend && .venv/bin/pytest`：已执行，31 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已实现 Tool Base、ToolRegistry、ToolDefinition、ToolResult；未知 Tool 和重复注册均返回明确错误。
- Git 状态：随 WP-04 统一提交。

#### TASK-RULE-001

- 状态：已完成。
- 修改文件：`backend/app/rules/fabric_recommendation_rules.yaml`、`backend/app/services/fabric_rules.py`、`backend/tests/unit/test_fabric_rules.py`、`docs/database.md`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，25 passed。
  - `cd backend && .venv/bin/pytest`：已执行，31 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
- 验证结果：已实现面料建议规则加载和匹配；规则只匹配 code，不匹配中文展示名；无匹配时返回空候选。
- Git 状态：随 WP-04 统一提交。

#### TASK-RULE-002

- 状态：已完成。
- 修改文件：`backend/app/rules/candidate_condition_rules.yaml`、`backend/app/services/candidate_rules.py`、`backend/tests/unit/test_candidate_rules.py`、`docs/database.md`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，25 passed。
  - `cd backend && .venv/bin/pytest`：已执行，31 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
- 验证结果：已实现 `intent_code` 到 `candidate_condition` 的规则映射；未知意图返回 `VALIDATION_ERROR`；候选条件不由 LLM 自由生成。
- Git 状态：随 WP-04 统一提交。

#### TASK-TOOL-001

- 状态：已完成。
- 修改文件：`backend/app/tools/product_tools.py`、`backend/app/services/product_analysis.py`、`backend/tests/unit/test_product_tools.py`、`docs/api.md`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，25 passed。
  - `cd backend && .venv/bin/pytest`：已执行，31 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
- 验证结果：已实现 `query_brand_product_summary` Tool；Tool 调用 Service，不调用本系统 HTTP API，不生成自由文本结论。
- Git 状态：随 WP-04 统一提交。

#### TASK-TOOL-002

- 状态：已完成。
- 修改文件：`backend/app/tools/product_tools.py`、`backend/app/services/product_analysis.py`、`backend/app/repositories/products.py`、`backend/tests/unit/test_product_tools.py`、`docs/api.md`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，25 passed。
  - `cd backend && .venv/bin/pytest`：已执行，31 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
- 验证结果：已实现 `search_candidate_products` Tool；支持 preferred、required、exclude 条件，返回候选商品和 `match_reasons`。
- Git 状态：随 WP-04 统一提交。

### WP-05：LLM、Memory 与 AgentPlan

#### TASK-LLM-001

- 状态：已完成。
- 修改文件：`backend/app/llm/`、`backend/app/schemas/agent.py`、`backend/app/schemas/memory.py`、`backend/tests/unit/test_fake_llm.py`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，37 passed。
  - `cd backend && .venv/bin/pytest`：已执行，43 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已实现 LLM Adapter 抽象、FakeLLMAdapter 固定行为、DeepSeek / OpenAI Compatible Adapter 本地演示模式；Fake LLM 不需要 API Key，输出可复现的 AgentPlan 和流式 token。
- Git 状态：随 WP-05 统一提交。

#### TASK-MEM-001

- 状态：已完成。
- 修改文件：`backend/app/memory/`、`backend/app/repositories/chat.py`、`backend/app/schemas/memory.py`、`backend/tests/unit/test_session_memory.py`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，37 passed。
  - `cd backend && .venv/bin/pytest`：已执行，43 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已实现 SessionMemory、ChatRepository、范围保存、最近 8 条消息裁剪和确定性摘要更新；会话记忆按 session_id 隔离，不做跨会话记忆。
- Git 状态：随 WP-05 统一提交。

#### TASK-AGENT-000

- 状态：已完成。
- 修改文件：`backend/app/schemas/agent.py`、`backend/app/domain/catalog.py`、`backend/tests/unit/test_agent_plan.py`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，37 passed。
  - `cd backend && .venv/bin/pytest`：已执行，43 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已定义 AgentPlan、AgentScope 和 ToolCallRequest Contract；`AgentPlan.action` 限定为 `brand_analysis`、`candidate_product_search`、`clarify`；非法 Tool、非法 action、LLM 编造的 category/season code 均会被拒绝。
- Git 状态：随 WP-05 统一提交。

### WP-06：Agent、ChatService 与流式 API

#### TASK-AGENT-001

- 状态：已完成。
- 修改文件：`backend/app/agents/range_normalizer.py`、`backend/app/agents/__init__.py`、`backend/tests/unit/test_range_normalizer.py`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，47 passed。
  - `cd backend && .venv/bin/pytest`：已执行，56 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已实现品牌、品类、季节范围标准化；品牌精确匹配，品类最多 5 个，季节最多 4 个，冲突时间筛选返回 `VALIDATION_ERROR`。
- Git 状态：随 WP-06 统一提交。

#### TASK-AGENT-002

- 状态：已完成。
- 修改文件：`backend/app/agents/brand_analysis.py`、`backend/app/schemas/agent.py`、`backend/tests/unit/test_brand_analysis_agent.py`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，47 passed。
  - `cd backend && .venv/bin/pytest`：已执行，56 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已实现单 Agent 的 AgentPlan 验证、ToolRegistry 调用、首轮摘要 Tool、追问候选商品 Tool 和低置信度追问；Agent 不直接查询数据库。
- Git 状态：随 WP-06 统一提交。

#### TASK-SVC-001

- 状态：已完成。
- 修改文件：`backend/app/services/chat.py`、`backend/app/repositories/chat.py`、`backend/app/schemas/chat.py`、`backend/tests/unit/test_chat_service.py`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/unit`：已执行，47 passed。
  - `cd backend && .venv/bin/pytest`：已执行，56 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已实现 ChatService 保存消息、调用 Agent、持久化 Tool 日志、更新最新范围并输出 SSE 事件；会话不存在以 SSE `error` 事件返回。
- Git 状态：随 WP-06 统一提交。

#### TASK-API-001

- 状态：已完成。
- 修改文件：`backend/app/api/v1/chat.py`、`backend/app/api/router.py`、`backend/app/schemas/chat.py`、`backend/tests/integration/test_chat_api.py`、`docs/api.md`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/integration`：已执行，9 passed，2 warnings。
  - `cd backend && .venv/bin/pytest`：已执行，56 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已实现 `POST /api/v1/chat/sessions`；请求体可为空，返回字符串 UUID 会话 ID；MVP 不做登录和权限。
- Git 状态：随 WP-06 统一提交。

#### TASK-API-002

- 状态：已完成。
- 修改文件：`backend/app/api/v1/chat.py`、`backend/app/services/chat.py`、`backend/app/agents/brand_analysis.py`、`backend/tests/integration/test_chat_api.py`、`docs/api.md`。
- 验证命令：
  - `cd backend && .venv/bin/pytest tests/integration`：已执行，9 passed，2 warnings。
  - `cd backend && .venv/bin/pytest`：已执行，56 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
- 验证结果：已实现 `POST /api/v1/chat/sessions/{session_id}/messages:stream`；SSE 事件包含 `meta`、`tool_call`、`tool_result`、`delta`、`final`、`error`、`done`；消息和工具日志会持久化。
- Git 状态：随 WP-06 统一提交。

### WP-07：React 前端闭环

#### TASK-FE-001

- 状态：已完成。
- 修改文件：`frontend/package.json`、`frontend/package-lock.json`、`frontend/index.html`、`frontend/vite.config.ts`、`frontend/tsconfig*.json`、`frontend/eslint.config.js`、`frontend/src/`。
- 验证命令：
  - `cd frontend && npm install`：已执行，生成并同步 `package-lock.json`。
  - `cd frontend && npm run test`：已执行，2 files / 5 tests passed。
  - `cd frontend && npm run lint`：已执行，通过。
  - `cd frontend && npm run build`：已执行，通过。
- 验证结果：已创建 Vite + React + TypeScript 前端工程，配置 Vitest、Testing Library、ESLint；`node_modules/` 和 `dist/` 未进入 Git。
- Git 状态：随 WP-07 统一提交。

#### TASK-FE-002

- 状态：已完成。
- 修改文件：`frontend/src/services/`、`frontend/src/types/`、`frontend/src/test/`。
- 验证命令：
  - `cd frontend && npm run test`：已执行，2 files / 5 tests passed。
  - `cd frontend && npm run lint`：已执行，通过。
  - `cd frontend && npm run build`：已执行，通过。
- 验证结果：已实现 `createSession`、`streamMessage`、SSE 事件解析器和 delta 追加状态更新；支持 `meta/tool_call/tool_result/delta/final/error/done`；前端不伪造 Tool 成功状态。
- Git 状态：随 WP-07 统一提交。

#### TASK-FE-003

- 状态：已完成。
- 修改文件：`frontend/src/components/`、`frontend/src/pages/`、`frontend/src/types/`、`frontend/src/styles/base.css`、`frontend/src/test/`。
- 验证命令：
  - `cd frontend && npm run test`：已执行，2 files / 5 tests passed。
  - `cd frontend && npm run lint`：已执行，通过。
  - `cd frontend && npm run build`：已执行，通过。
- 验证结果：已实现单页聊天体验，包含会话状态、聊天消息区、工具状态、错误状态和输入框；页面只展示后端事件和结果，不计算业务统计。
- Git 状态：随 WP-07 统一提交。

### WP-08：文档一致性与端到端验证

#### TASK-DOC-001

- 状态：已完成。
- 修改文件：`docs/api.md`、`docs/database.md`、`docs/development.md`、`docs/testing.md`、`docs/ai-collaboration.md`。
- 验证命令：
  - `git diff -- docs`：已执行，确认核心 docs 与已实现 API、数据库、启动、测试和 AI 协作边界一致。
  - `cd backend && .venv/bin/pytest`：已执行，56 passed，2 warnings。
  - `cd backend && .venv/bin/ruff check .`：已执行，通过。
  - `cd backend && .venv/bin/ruff format --check .`：已执行，通过。
  - `cd frontend && npm run test`：已执行，2 files / 5 tests passed。
  - `cd frontend && npm run lint`：已执行，通过。
- 验证结果：已补齐核心 API、数据库、开发、测试和 AI 协作文档；未修改 `AGENTS.md`、`design.md`、`README.md`。
- Git 状态：随 WP-08 统一提交。

#### TASK-DOC-002

- 状态：已完成。
- 修改文件：`docs/deployment.md`、`docs/coding-style.md`、`docs/demo-script.md`。
- 验证命令：
  - `git diff -- docs`：已执行，确认轻量交付文档未承诺生产部署。
  - `cd frontend && npm run build`：已执行，通过。
- 验证结果：已补齐部署说明、编码风格和演示脚本；Docker、生产部署和 Playwright 均标记为后续扩展或待确认项。
- Git 状态：随 WP-08 统一提交。

#### TASK-E2E-001

- 状态：已完成。
- 修改文件：`tests/e2e/manual-verification.md`、`docs/demo-script.md`。
- 验证命令：
  - `cd backend && .venv/bin/pytest`：已执行，56 passed，2 warnings。
  - `cd frontend && npm run test`：已执行，2 files / 5 tests passed。
  - `cd frontend && npm run lint`：已执行，通过。
  - `cd frontend && npm run build`：已执行，通过。
- 验证结果：已记录手动 e2e 路径，覆盖创建会话、首轮分析、多轮追问、`tool_call/tool_result` 和数据依据；未引入 Playwright 依赖。
- Git 状态：随 WP-08 统一提交。
