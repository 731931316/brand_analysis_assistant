# Manual E2E Verification

## 范围

当前 MVP 使用手动 e2e 记录，不引入 Playwright 依赖。

覆盖目标：

- 创建会话；
- 首轮品牌分析；
- 多轮追问；
- `tool_call` / `tool_result` 可见；
- 最终回答包含数据依据与限制。

## 建议步骤

1. 启动后端：

```bash
cd backend
.venv/bin/alembic upgrade head
.venv/bin/python -m app.scripts.seed_demo_data
.venv/bin/uvicorn app.main:app --reload --port 8000
```

2. 启动前端：

```bash
cd frontend
npm run dev
```

3. 打开：

```text
http://localhost:5173
```

4. 输入首轮问题：

```text
分析 Brand A 2025FW 针织卖什么
```

预期：

```text
tool_call: query_brand_product_summary
tool_result: success
final answer: 包含商品结构、主推方向、面料建议、数据依据与限制
```

5. 输入追问：

```text
哪些适合抗起球升级
```

预期：

```text
tool_call: search_candidate_products
tool_result: success
final answer: 包含候选商品和规则依据
```

## 自动化替代验证

当前提交已用以下命令覆盖主要链路：

```bash
cd backend
.venv/bin/pytest

cd ../frontend
npm run test
npm run lint
npm run build
```

Playwright 是否作为 MVP 必须项仍待确认。
