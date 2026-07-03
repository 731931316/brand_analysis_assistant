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

成功响应：

```json
{
  "query_scope": {
    "brand_name": "Brand A",
    "category_codes": ["knitwear", "dress"],
    "season_codes": ["2025FW"],
    "start_date": null,
    "end_date": null
  },
  "product_count": 4,
  "analysis_eligible": true,
  "insufficient_data_reason": null,
  "price_statistics": {
    "min": 699,
    "median": 949,
    "max": 1299,
    "average": 974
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

