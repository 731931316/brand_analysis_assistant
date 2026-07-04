# Test Cases

## E2E Smoke

### E2E-01：应用与商品摘要 API

- 打开前端 `http://127.0.0.1:5173`。
- 直接访问后端 `http://127.0.0.1:8000/api/v1/health`。
- 直接访问商品摘要 API：
  `/api/v1/products/summary?brand_name=Brand%20A&category_code=knitwear&category_code=dress&category_code=outerwear&season_code=2025FW`
- 断言：
  - 页面标题可见；
  - health 返回成功；
  - `product_count >= 3`；
  - `analysis_eligible=true`；
  - `top_directions` 非空。

### E2E-02：首轮品牌分析

- 输入：`分析 Brand A 2025FW 针织卖什么`
- 断言：
  - 会话自动创建；
  - 页面在助手消息中出现 `已查询商品数据`；
  - Tool 状态变为 `完成`；
  - 最终回答出现 `商品结构`、`品牌主推方向`、`面料开发建议`、`数据依据与限制`。

### E2E-03：同会话多轮追问

- 在 E2E-02 同一页面继续输入：`其中哪些产品最适合做抗起球升级？`
- 断言：
  - 页面在助手消息中出现 `已筛选候选商品`；
  - Tool 状态变为 `完成`；
  - 最终回答展示候选商品、匹配结果或明确无匹配说明；
  - 回答包含 `数据依据与限制`。
