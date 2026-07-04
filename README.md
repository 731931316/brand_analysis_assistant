# brand_analysis_assistant

面向纺织企业产品企划、销售和研发的品牌商品分析助手。

项目将品牌商品数据、面料规则和 Agent 对话能力组合为一个可验证的决策闭环，回答：

- 这个品牌在卖什么；
- 这个品牌在推什么；
- 下一步可开发什么面料；
- 具体哪些商品值得优先做面料升级。

> 当前仓库采用“先设计、后实现”的方式。`AGENTS.md` 和 `design.md` 已锁定架构、业务口径和范围；代码脚手架应严格遵照这两份文件生成。

---

## 1. 考核目标映射

本项目实现“方向 1：品牌分析助手”：

| 考核要求 | 项目对应实现 |
|---|---|
| 多轮对话 | `chat_sessions`、`chat_messages`、`SessionMemory` |
| 流式回复 | POST + `text/event-stream` |
| 工具调用 | 两个只读品牌商品 Tool |
| 数据查询 | Brand / Category / Season 或日期范围商品查询 |
| 上下文记忆 | 最近消息 + 最近确认范围 + 会话摘要 |
| 数据平台骨架 | Router / Service / Agent / Tool / Repository 分层 |
| 配置、日志、错误 | `core/`、统一错误结构、`tool_call_logs` |
| 可运行与可测试 | SQLite、Fake LLM、pytest、Vitest |

---

## 2. 业务闭环

```text
用户输入品牌分析问题
→ Agent 识别品牌、品类、时间范围与意图
→ 标准化层将自然语言范围映射为合法 code 数组
→ 调用结构化商品数据 Tool，并使用 IN 查询范围
→ Service 聚合商品结构与主推方向评分
→ 规则引擎匹配面料开发候选项
→ LLM 基于工具结果组织回答
→ 前端流式展示回答、工具状态与数据依据
→ 保存会话范围，支持下一轮追问
```

关键原则：

```text
数据负责事实；
规则负责候选建议；
LLM 负责理解、编排和表达；
任何结论都必须能追溯到数据或规则。
```

---

## 3. 项目结构

```text
brand_analysis_assistant/
├── AGENTS.md                     # Codex 规则入口与项目自定义规范
├── design.md                     # 架构、边界、数据模型、接口、业务口径
├── README.md                     # 项目说明与运行方式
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
│   │   └── scripts/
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
│   ├── seeds/                    # 演示品牌和商品数据
│   └── schema/                   # 预留的数据字典与 ER 说明目录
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
├── runtime/                      # 本地数据库、临时文件，不提交 Git
│
└── tests/
    └── e2e/
```

`AGENTS.md` 是 Codex 的规则文件。题目要求的“skill 或项目自定义规范”由 `AGENTS.md` 和 `design.md` 提供；本 MVP 暂不单独建立 `skill/` 目录。

---

## 4. 功能范围

### 已实现

- 虚构品牌商品数据导入；
- 商品摘要查询；
- 品牌、品类、季节或日期范围过滤；
- 商品数量、价格带、材质、颜色、标签、卖点聚合；
- 主推方向的可解释评分；
- 基于 YAML 规则的面料建议；
- 单 Agent 工具调用；
- 会话记忆和多轮追问；
- SSE 风格的 POST 流式输出；
- React 对话页面；
- Fake LLM 本地测试模式；
- OpenAI Compatible LLM 可选演示模式；
- 自动化测试、日志与统一错误响应。

### 明确不做

- 真实爬虫或外部电商网站接入；
- 网页搜索、向量检索、RAG；
- 多 Agent；
- 权限、多租户、复杂工作流；
- Redis、队列、异步批处理；
- Word/PPT 导出；
- 生产部署和 CI/CD。

---

## 5. 技术栈

| 模块 | 选型 |
|---|---|
| Backend | Python 3.12+、FastAPI |
| Validation | Pydantic |
| ORM | SQLAlchemy 2.x |
| Migration | Alembic |
| Local DB | SQLite |
| Production-compatible DB | PostgreSQL |
| Frontend | React、TypeScript、Vite |
| Streaming | `fetch()` + `ReadableStream` + `text/event-stream` |
| LLM | OpenAI Compatible Adapter / Fake Adapter |
| Backend Test | pytest |
| Frontend Test | Vitest |
| Lint | Ruff、ESLint |

---

## 6. 本地启动

以下命令用于本地复现当前 MVP。

### 6.1 前置条件

```text
Python 3.12+
Node.js 20+
npm 10+
Git
```

### 6.2 后端

```bash
cd backend

python -m venv .venv
source .venv/bin/activate
```

Windows PowerShell：

```powershell
.venv\Scripts\Activate.ps1
```

安装依赖：

```bash
pip install -e ".[dev]"
```

配置环境变量：

```bash
cp .env.example .env
```

推荐默认配置：

```env
APP_ENV=development
APP_NAME=brand_analysis_assistant
DATABASE_URL=sqlite:///runtime/fabric_assistant.db
LLM_PROVIDER=fake
LLM_MODEL=fake-model
LLM_BASE_URL=https://api.deepseek.com
LLM_TIMEOUT_SECONDS=30
OPENAI_API_KEY=
DEEPSEEK_API_KEY=
LOG_LEVEL=INFO
CORS_ORIGINS=http://localhost:5173
```

如需模拟生产问答模式，可改为 DeepSeek：

```env
LLM_PROVIDER=deepseek
LLM_MODEL=deepseek-chat
LLM_BASE_URL=https://api.deepseek.com
DEEPSEEK_API_KEY=你的 DeepSeek API Key
```

自动化测试仍默认使用 `LLM_PROVIDER=fake`，不依赖真实模型、外部网络或私有密钥。

配置加载要求：

- `DATABASE_URL` 中的相对路径必须由 `backend/app/core/config.py` 解析到项目根目录；
- 不能依赖当前命令执行目录决定 SQLite 文件位置；
- `runtime/` 位于项目根目录，必须被 Git 忽略。

初始化数据库并导入演示数据：

```bash
.venv/bin/alembic upgrade head
.venv/bin/python -m app.scripts.seed_demo_data
```

启动后端：

```bash
.venv/bin/uvicorn app.main:app --reload --port 8000
```

服务地址：

```text
http://localhost:8000
http://localhost:8000/docs
```

### 6.3 前端

另开一个终端：

```bash
cd frontend
npm install
npm run dev
```

默认地址：

```text
http://localhost:5173
```

---

## 7. 演示路径

### 7.1 商品摘要接口

当前实际接口使用重复 query 参数：

```http
GET /api/v1/products/summary?brand_name=Brand%20A&category_code=knitwear&category_code=dress&category_code=outerwear&season_code=2025FW
```

以下为基于当前 demo seed 的字段结构示例，数组内容有省略：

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
    "min": 699,
    "median": 949,
    "max": 1299,
    "average": 974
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

### 7.2 创建会话

```http
POST /api/v1/chat/sessions
```

### 7.3 首轮分析问题

```text
分析 Brand A 在 2025FW 的针织品类，告诉我它在卖什么、在推什么，以及我们下一步可以开发什么面料。
```

系统必须：

1. 识别品牌、品类、季节；
2. 将“针织”等自然语言范围标准化为合法 `category_codes`；
3. 调用 `query_brand_product_summary`；
4. 返回商品结构、主推方向、面料建议、数据依据与限制；
5. 在前端展示工具运行状态；
6. 以流式方式逐段输出回答。

### 7.4 多轮追问

```text
其中哪些产品最适合做抗起球升级？
```

系统必须：

1. 从会话中复用 Brand A、针织、2025FW；
2. 调用 `search_candidate_products`；
3. 返回具体商品、匹配原因、建议面料和验证风险；
4. 不要求用户重复输入已确认范围。

---

## 8. Tool 清单

| Tool | 作用 | 输入 | 输出 |
|---|---|---|---|
| `query_brand_product_summary` | 商品结构与主推方向摘要 | 品牌、品类 code 数组、季节 code 数组/日期 | 聚合统计、分组统计、代表商品、主推方向 |
| `search_candidate_products` | 筛选适合某升级方向的商品 | 标准化范围、规则候选条件 | 具体商品和匹配原因 |

Tool 只返回结构化事实。它们不生成自然语言结论，也不通过 HTTP 调用本系统自身接口。

查询规划边界：

```text
LLM / Agent 负责从自然语言中粗提取查询范围和意图；
标准化层负责将“针织、毛衫、秋冬”等表达映射为合法 code 数组；
Tool 只接收合法 code，不接收未经标准化的自然语言范围；
Repository 使用 IN 查询 `category_codes` 和 `season_codes`；
Service 必须同时返回总览和按品类/季节分组的聚合结果。
```

候选商品查询采用方案 C：

```text
LLM / Agent 识别追问意图，例如 anti_pilling_upgrade；
规则词典根据 intent_code 生成 candidate_condition；
search_candidate_products 只按规则生成的结构化条件查询；
LLM 最后解释商品、匹配原因、规则依据和验证风险。
```

规则文件：

```text
backend/app/rules/candidate_condition_rules.yaml
```

LLM 不得临时编造 `candidate_condition`。如果没有匹配到规则，系统应追问或提示当前支持的升级方向。

范围限制：

```text
category_codes 最多 5 个；
season_codes 最多 4 个；
brand_name MVP 保持单品牌；
season_codes 与 start_date/end_date 仍然二选一。
```

---

## 9. 业务结论如何产生

### “在卖什么”

由商品数量、价格、材质、颜色、标签、卖点和代表商品的聚合统计得出。

### “在推什么”

由标签和卖点的透明评分得出：

```text
direction_score =
  1.0 × 关联商品数
+ 0.8 × 关联卖点商品数
+ 0.3 × 中高价格带关联商品数
```

只有样本足够时才输出主推方向。

### “开发什么面料”

由 YAML 规则基于主推方向、主力品类、卖点和材质结构生成候选建议。LLM 负责解释而不是自由创作结论。

---

## 10. 流式接口

```http
POST /api/v1/chat/sessions/{session_id}/messages:stream
Content-Type: application/json
Accept: text/event-stream
```

固定事件：

```text
meta
tool_call
tool_result
delta
final
error
done
```

前端使用 `fetch` 和 `ReadableStream` 消费响应，以支持 POST 消息体和实时渲染。

---

## 11. 测试与质量检查

### 后端

```bash
cd backend
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

单元测试：

```bash
.venv/bin/pytest tests/unit
```

集成测试：

```bash
.venv/bin/pytest tests/integration
```

### 前端

```bash
cd frontend
npm run test
npm run lint
npm run build
npm run test:e2e
```

首次运行 Playwright E2E 前需要安装 Chromium 浏览器：

```bash
cd frontend
npx playwright install chromium
```

`npm run test:e2e` 使用 Playwright + Chromium，自动准备隔离数据库
`runtime/e2e/fabric_assistant_e2e.db`，导入 demo seed，并启动本地后端与前端。
失败时 trace、截图和视频保留在 `runtime/e2e/playwright-results`。

### 最低测试范围

```text
Repository 查询
Service 聚合与评分
Tool 输入输出
Agent 工具选择
Memory 范围复用
API 成功与错误响应
SSE 事件顺序
前端流式消息与 Tool 状态
```

测试默认使用：

```text
FakeLLMAdapter
测试 SQLite 数据库
本地演示种子数据
```

不得依赖真实模型 API、外部网站或生产数据库。

---

## 12. 配置与安全

- 所有配置集中在 `backend/app/core/config.py`；
- `.env`、`runtime/`、密钥文件必须被 Git 忽略；
- 不在代码、日志或测试中保存 API Key；
- 数据库查询必须参数化；
- Agent、Tool 和 Router 都不得直接拼接 SQL；
- 用户输入进入 LLM 前需要长度控制和基础清洗；
- 会话按 `session_id` 隔离。

---

## 13. 文档要求

代码脚手架生成阶段优先补齐：

```text
docs/api.md
docs/database.md
docs/development.md
docs/testing.md
docs/ai-collaboration.md
```

以下文档可以轻量化补充，不阻塞首轮业务闭环：

```text
docs/deployment.md
docs/coding-style.md
docs/demo-script.md
```

其中 `docs/ai-collaboration.md` 必须说明：

```text
AI 辅助了哪些工作；
人工做了哪些架构和代码修改；
使用了哪些测试或演示验证；
当前未完成项与原因。
```

---

## 14. AI 协作说明

建议在最终提交时写明：

```text
AI 协助：
- 目录脚手架初稿；
- 常规 Router/Schema/Test 模板；
- 文档结构整理；
- 重复代码补全。

人工负责：
- 业务边界；
- 数据口径；
- Agent/Tool/Service/Repository 边界；
- 面料推荐规则；
- 演示数据合理性；
- 代码审查；
- 测试验证；
- 最终复盘表达。
```

不得把 AI 生成内容视为未经验证的最终结果。

---

## 15. 交付检查清单

```text
[ ] AGENTS.md、design.md、README.md 完整
[ ] docs/ 说明完整
[ ] 后端、前端、数据库目录清晰
[ ] SQLite 可初始化、种子数据可导入
[ ] 商品摘要 API 可用
[ ] 两个 Tool 可用
[ ] Agent 能调用 Tool
[ ] 多轮记忆可用
[ ] 流式前端可用
[ ] 日志、错误处理可演示
[ ] 核心测试通过
[ ] Fake LLM 可运行
[ ] README 可指导其他人复现
[ ] AI 协作与未完成项已说明
```

---

## 16. 当前限制

- 数据均为合成演示数据，不表示真实品牌市场表现；
- 首期只覆盖少量品牌、品类和季节；
- 面料建议为规则候选项，不替代实验室验证；
- 不具备生产级权限、并发、审计和运维能力；
- Docker 和生产部署作为后续加分项；当前 MVP 已使用后端集成测试、前端流式测试、Playwright E2E smoke 和手动演示脚本覆盖核心闭环。

---

## 17. 已确认的查询规划策略

以下策略已确认：

1. LLM / Agent 可以提取自然语言查询范围，但不能直接生成或发明最终 code；
2. `category_codes`、`season_codes` 等查询 code 必须来自标准化层的合法映射；
3. Tool 入参使用数组，Repository 使用 IN 查询；
4. 多品类或多季节查询必须返回分组聚合，不能只输出混合总览；
5. `search_candidate_products` 采用方案 C：LLM 识别追问意图，规则词典生成 `candidate_condition`，LLM 只负责解释结果。
