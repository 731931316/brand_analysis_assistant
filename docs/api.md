# API

## 通用错误结构

所有 HTTP 错误返回统一结构：

```json
{
  "code": "VALIDATION_ERROR",
  "message": "请求参数不合法",
  "request_id": "req_xxx",
  "details": {}
}
```

固定错误语义：

| 场景 | HTTP 状态 | code |
|---|---:|---|
| 参数非法 | 422 | `VALIDATION_ERROR` |
| 品牌不存在 | 404 | `BRAND_NOT_FOUND` |
| 无商品记录 | 200 | 非错误，返回空摘要 |
| Tool 失败 | SSE `error` | `TOOL_EXECUTION_FAILED` |
| 会话不存在 | SSE `error` | `SESSION_NOT_FOUND` |

## 健康检查

```http
GET /api/v1/health
```

响应：

```json
{
  "status": "ok"
}
```

## 商品摘要

```http
GET /api/v1/products/summary
```

推荐使用重复 query 参数：

```http
GET /api/v1/products/summary?brand_name=Brand%20A&category_code=knitwear&category_code=dress&season_code=2025FW
```

参数：

| 参数 | 必填 | 说明 |
|---|---|---|
| `brand_name` | 是 | 品牌名或品牌别名，必须能被静态领域词典精确匹配 |
| `category_code` | 是 | 可重复，进入 Service 前标准化为 `category_codes` |
| `season_code` | 否 | 可重复，进入 Service 前标准化为 `season_codes` |
| `start_date` | 否 | 日期范围开始，需与 `end_date` 同时提供 |
| `end_date` | 否 | 日期范围结束，需与 `start_date` 同时提供 |

约束：

- `category_code` 至少 1 个，最多 5 个；
- `season_code` 最多 4 个；
- `season_code` 与 `start_date` / `end_date` 二选一；
- 品牌、品类和季节由 `backend/app/domain/catalog_taxonomy.yaml` 标准化；
- Repository 使用 SQLAlchemy 参数化查询和 IN 条件。

成功响应字段结构示例：

```json
{
  "query_scope": {
    "brand_name": "Brand A",
    "category_codes": ["knitwear", "dress"],
    "season_codes": ["2025FW"],
    "start_date": null,
    "end_date": null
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
  "top_materials": [],
  "top_colors": [],
  "top_tags": [],
  "top_selling_points": [],
  "top_directions": [],
  "grouped_summaries": [],
  "sample_products": []
}
```

无商品记录响应：

```json
{
  "product_count": 0,
  "analysis_eligible": false,
  "insufficient_data_reason": "当前查询范围内无商品记录",
  "top_directions": []
}
```

商品少于 3 条时：

- 返回 200；
- `analysis_eligible=false`；
- `top_directions=[]`；
- 只展示商品事实，不输出稳定趋势。

## Tool Contract

当前 WP-04 已实现两个只读 Tool。Tool 不调用本系统 HTTP API，不生成自由文本结论，只返回结构化数据。

### query_brand_product_summary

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

输出为商品摘要结构，包含：

- `product_count`
- `analysis_eligible`
- `price_statistics`
- `top_materials`
- `top_tags`
- `top_selling_points`
- `top_directions`
- `fabric_recommendations`
- `grouped_summaries`
- `sample_products`

### search_candidate_products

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

`candidate_condition` 不由 LLM 或调用方直接生成，必须来自：

```text
backend/app/rules/candidate_condition_rules.yaml
```

输出：

```json
{
  "query_scope": {},
  "total_matches": 3,
  "products": [
    {
      "product_name": "Brand A 轻暖羊毛混纺针织开衫",
      "materials": ["羊毛", "腈纶"],
      "tags": ["通勤", "保暖"],
      "selling_points": ["软糯手感", "轻暖"],
      "match_reasons": ["匹配标签 commuter", "匹配卖点 light_warm"]
    }
  ]
}
```

## Chat API

### 创建会话

```http
POST /api/v1/chat/sessions
```

请求体可为空，也可传入标题：

```json
{
  "title": "Brand A 分析"
}
```

响应：

```json
{
  "session_id": "session_xxx"
}
```

`session_id` 是字符串 UUID 风格 ID，由后端生成。

### 流式聊天

```http
POST /api/v1/chat/sessions/{session_id}/messages:stream
```

请求：

```json
{
  "message": "分析 Brand A 在 2025FW 的针织品类"
}
```

响应类型：

```http
content-type: text/event-stream
```

事件顺序：

```text
meta → tool_call → tool_result → delta → final → done
```

若请求过程中发生业务错误，事件顺序为：

```text
error → done
```

异常场景以 SSE `error` 事件返回，随后返回 `done`：

```text
event: error
data: {"code":"SESSION_NOT_FOUND","message":"会话不存在","request_id":"req_xxx","details":{}}
```

事件类型：

| event | 说明 |
|---|---|
| `meta` | 返回 `session_id`、`request_id` |
| `tool_call` | 返回 Tool 调用 ID、Tool 名称和输入摘要 |
| `tool_result` | 返回 Tool 调用状态 |
| `delta` | 流式文本片段 |
| `final` | 完整回答、动作类型和 Tool 数量 |
| `error` | 统一错误结构 |
| `done` | 流结束 |

前端应通过 `fetch()` + `ReadableStream` 读取该接口，不使用原生 `EventSource`。
