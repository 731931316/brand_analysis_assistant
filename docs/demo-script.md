# Demo Script

## 准备

后端：

```bash
cd backend
.venv/bin/alembic upgrade head
.venv/bin/python -m app.scripts.seed_demo_data
.venv/bin/uvicorn app.main:app --reload --port 8000
```

前端：

```bash
cd frontend
npm run dev
```

打开：

```text
http://localhost:5173
```

可选接口检查：

```http
GET /api/v1/products/summary?brand_name=Brand%20A&category_code=knitwear&category_code=dress&category_code=outerwear&season_code=2025FW
```

预期：基于当前 demo seed 返回 `product_count>=16`，并包含 `analysis_eligible`、`top_directions`、`fabric_recommendations` 等字段。数组内容以实际 seed 和规则匹配结果为准。

## 演示路径

### 1. 首轮品牌分析

输入：

```text
分析 Brand A 2025FW 针织卖什么
```

预期现象：

- 自动创建会话；
- 出现 `query_brand_product_summary` 工具状态；
- 工具状态从 `pending` 变为 `success`；
- 回答包含 `## 商品结构`、`## 品牌主推方向`、`## 面料开发建议`、`## 数据依据与限制`。

### 2. 多轮追问

输入：

```text
哪些适合抗起球升级
```

预期现象：

- 沿用最近一次范围；
- 出现 `search_candidate_products` 工具状态；
- 回答包含候选商品和数据依据；
- 不需要重新输入品牌、品类和季节。

### 3. 错误路径

可通过不存在的会话 ID 调用流式接口，预期返回 SSE `error` 事件：

```text
SESSION_NOT_FOUND
```

## 当前限制

- 自动化浏览器 e2e 尚未引入；
- DeepSeek / OpenAI Compatible Adapter 已支持本地演示模式，需自行配置 API Key；
- 数据是虚构品牌和合成商品。
