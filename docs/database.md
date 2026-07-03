# Database

## 范围

当前数据库文档覆盖 WP-02 已实现的数据底座：

- 品牌与商品表；
- 商品材质、标签、卖点子表；
- 会话、消息、工具调用日志表；
- 演示 seed 数据与导入脚本。

MVP 不创建 `categories` 表。品牌、品类和季节标准化后续由静态领域词典完成。

## 数据库位置

默认配置：

```env
DATABASE_URL=sqlite:///runtime/fabric_assistant.db
```

相对 SQLite 路径必须由 `backend/app/core/config.py` 解析到项目根目录：

```text
<project-root>/runtime/fabric_assistant.db
```

`runtime/` 不进入 Git。

## 表结构

### brands

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | integer PK | 业务表自增主键 |
| `name` | string unique | 品牌展示名，MVP 使用精确匹配 |
| `country` | string nullable | 国家或地区 |
| `positioning` | string nullable | 品牌定位说明 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |

### products

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | integer PK | 商品自增主键 |
| `brand_id` | FK | 关联 `brands.id` |
| `external_product_id` | string nullable | 演示数据外部商品 ID |
| `product_name` | string | 商品名 |
| `category_code` | string | 品类 code |
| `sub_category_code` | string nullable | 子品类 code |
| `season_code` | string nullable | 季节 code |
| `launch_date` | date nullable | 上新日期 |
| `price_amount` | numeric nullable | 价格 |
| `currency` | string | 币种 |
| `color` | string nullable | 颜色 |
| `source_url` | text nullable | 来源 URL，演示数据为空 |
| `data_captured_at` | datetime | 数据采集时间 |
| `dataset_version` | string | 数据批次版本 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |

唯一约束：

```text
dataset_version + external_product_id
```

### product_materials

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | integer PK | 自增主键 |
| `product_id` | FK | 关联 `products.id` |
| `material_name` | string | 材质名 |
| `proportion` | numeric nullable | 占比 |

### product_tags

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | integer PK | 自增主键 |
| `product_id` | FK | 关联 `products.id` |
| `tag_code` | string | 标签 code |
| `tag_name` | string | 标签展示名 |

### product_selling_points

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | integer PK | 自增主键 |
| `product_id` | FK | 关联 `products.id` |
| `point_code` | string | 卖点 code |
| `point_name` | string | 卖点展示名 |

### chat_sessions

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string PK | 对外会话 UUID |
| `title` | string | 会话标题 |
| `latest_scope_json` | JSON nullable | 最近确认查询范围 |
| `running_summary` | text nullable | 会话摘要 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |

### chat_messages

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string PK | 对外消息 UUID |
| `session_id` | FK | 关联 `chat_sessions.id` |
| `role` | string | `user` / `assistant` / `tool` |
| `content` | text | 消息内容 |
| `tool_name` | string nullable | 工具名 |
| `tool_result_summary_json` | JSON nullable | 工具结果摘要 |
| `created_at` | datetime | 创建时间 |

### tool_call_logs

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string PK | 对外工具日志 UUID |
| `session_id` | FK | 关联 `chat_sessions.id` |
| `request_id` | string | 请求 ID |
| `tool_name` | string | 工具名 |
| `tool_input_json` | JSON | 工具输入 |
| `tool_result_summary_json` | JSON nullable | 工具结果摘要 |
| `tool_status` | string | `success` / `error` |
| `duration_ms` | integer | 执行耗时 |
| `error_message` | text nullable | 错误摘要 |
| `created_at` | datetime | 创建时间 |

## Seed 数据

Seed 文件位于：

```text
db/seeds/
```

当前包含：

- `brands.csv`：3 个虚构品牌；
- `products.csv`：18 个合成商品；
- `product_materials.csv`：34 条材质记录；
- `product_tags.csv`：36 条标签记录；
- `product_selling_points.csv`：36 条卖点记录。

导入命令：

```bash
cd backend
python -m app.scripts.seed_demo_data
```

导入脚本按 `dataset_version + external_product_id` 幂等更新商品，并替换当前 seed 商品的材质、标签和卖点子表记录。

## 领域词典与方向规则

MVP 不创建 `categories` 表。品牌、品类和季节标准化使用：

```text
backend/app/domain/catalog_taxonomy.yaml
```

主推方向定义使用：

```text
backend/app/rules/direction_definitions.yaml
```

方向评分依赖标签 code、卖点 code 和当前查询集合的价格中位数。

面料建议规则使用：

```text
backend/app/rules/fabric_recommendation_rules.yaml
```

候选商品筛选条件规则使用：

```text
backend/app/rules/candidate_condition_rules.yaml
```

候选条件语义：

- `required_*`：全部命中；
- `exclude_*`：任意命中即排除；
- `preferred_*`：至少命中一个，并影响排序。

## 验证命令

```bash
cd backend
alembic upgrade head
python -m app.scripts.seed_demo_data
pytest tests/unit
```

## 已实现数据闭环

当前实现的可追溯链路：

```text
chat_sessions / chat_messages
→ ChatService
→ BrandAnalysisAgent
→ ToolRegistry
→ ProductAnalysisService
→ ProductRepository
→ products / product_materials / product_tags / product_selling_points
→ tool_call_logs
```

Agent 不直接访问数据库；Tool 不调用内部 HTTP API。工具日志只保存输入、状态、耗时和摘要，不保存完整敏感提示词。
