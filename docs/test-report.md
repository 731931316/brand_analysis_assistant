# Release Regression Test Report

## 1. 基本信息

- 项目：brand_analysis_assistant
- Tested commit：0a386ede99774d74b17e0caf06e89b5d29ffd778
- Report commit：待生成
- 执行日期：2026-07-04 15:53:05 CST
- Python：3.12.13（backend/.venv）
- Node：v24.14.0
- npm：11.9.0
- Playwright：1.61.1
- Chromium：Chrome for Testing 149.0.7827.55（playwright chromium v1228）

## 2. 测试环境

- LLM：Fake LLM
- E2E 数据库：`runtime/e2e/fabric_assistant_e2e.db`
- E2E 数据库准备脚本：`tests/e2e/prepare-e2e-db.sh`
- Demo seed：`db/seeds/` 下的虚构品牌与合成商品数据
- 外部依赖：未使用真实 API Key、外部网站或网络数据

E2E 每次运行前执行：

1. 删除 `runtime/e2e/fabric_assistant_e2e.db`；
2. 使用 `APP_ENV=e2e`；
3. 使用 `DATABASE_URL=sqlite:///runtime/e2e/fabric_assistant_e2e.db`；
4. 使用 `LLM_PROVIDER=fake`；
5. 使用 `LLM_MODEL=fake-model`；
6. 执行 Alembic migration；
7. 导入 demo seed。

## 3. 测试范围

- 后端单元测试与集成测试；
- Ruff lint 与 format check；
- 前端 Vitest；
- 前端 ESLint；
- 前端 TypeScript/Vite build；
- Playwright Chromium E2E smoke；
- E2E 数据库隔离与连续两次可重复运行。

## 4. E2E 用例

### E2E-01：应用与商品摘要 API

- 打开前端 `http://127.0.0.1:5173`；
- 后端 health 正常；
- 直接访问后端商品摘要 API；
- 断言 `product_count >= 3`；
- 断言 `analysis_eligible=true`；
- 断言 `top_directions` 非空。

结果：通过。

### E2E-02：首轮品牌分析

- 输入 `分析 Brand A 2025FW 针织卖什么`；
- 断言会话标题出现；
- 断言 `query_brand_product_summary` 对应展示文案出现；
- 断言 Tool 状态为完成；
- 断言最终回答出现 `商品结构`、`品牌主推方向`、`面料开发建议`、`数据依据与限制`。

结果：通过。

### E2E-03：同会话多轮追问

- 在同一页面继续输入 `其中哪些产品最适合做抗起球升级？`；
- 断言 `search_candidate_products` 对应展示文案出现；
- 断言 Tool 状态为完成；
- 断言最终回答包含候选商品、匹配结果或明确无匹配说明；
- 断言包含 `数据依据与限制`。

结果：通过。

## 5. 执行命令与结果

| 命令 | 结果 |
|---|---|
| `git status --short` | 通过；列出当前工作区已有未提交修改与未跟踪 E2E 文件 |
| `git diff --check` | 通过；无空白错误 |
| `bash -n tests/e2e/prepare-e2e-db.sh` | 通过；脚本语法正确 |
| `cd backend && .venv/bin/pytest` | 通过；62 passed，2 warnings |
| `cd backend && .venv/bin/ruff check .` | 通过；All checks passed |
| `cd backend && .venv/bin/ruff format --check .` | 通过；79 files already formatted |
| `cd frontend && npm run test` | 通过；2 files / 5 tests passed |
| `cd frontend && npm run lint` | 通过 |
| `cd frontend && npm run build` | 通过 |
| `cd frontend && npm run test:e2e` | 第一次运行通过；3 passed |
| `cd frontend && npm run test:e2e` | 第二次运行通过；3 passed |

## 6. 测试数量

- 后端：62 个 pytest 用例通过；
- 前端：5 个 Vitest 用例通过；
- E2E：3 个 Playwright 用例通过，连续执行 2 次均通过。

## 7. E2E 连续运行结果

第一次：

- 执行 migration；
- 导入 demo seed；
- Playwright 自动启动后端 `http://127.0.0.1:8000`；
- Playwright 自动启动前端 `http://127.0.0.1:5173`；
- 3 passed。

第二次：

- 再次执行 migration；
- 再次导入 demo seed；
- 再次自动启动本地后端和前端；
- 3 passed。

结论：E2E 数据库隔离和重复运行通过验证。

## 8. Lint、Format、Build

- Ruff check：通过；
- Ruff format check：通过；
- ESLint：通过；
- TypeScript/Vite build：通过。

## 9. Warning 说明

E2E 输出包含：

```text
Warning: The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set.
```

这是 Node/Playwright/Vite 运行环境的颜色输出提示，不影响测试结果、E2E 隔离、业务断言或构建产物。

## 10. 已发现缺陷及修复

- README 缺少 Playwright Chromium 首次安装说明：已补充 `npx playwright install chromium`。
- `docs/ai-collaboration.md` 仍记录“未引入 Playwright”：已更新为当前 Playwright E2E 回归结果。
- E2E 环境注入包含非必要 `OPENAI_API_KEY` 与 `CORS_ORIGINS`：已收紧为 E2E 必需的 Fake LLM 与隔离数据库配置。
- 若本地 8000 或 5173 端口存在旧开发服务，Playwright 会因 `reuseExistingServer: false` 主动失败，这是隔离保护行为；本轮在干净端口状态下完成正式回归。

## 11. 未覆盖范围

- 不覆盖真实 DeepSeek/API Key 调用；
- 不覆盖外部网站或线上数据；
- 不覆盖生产部署、Docker、Redis、消息队列、多 Agent 或 RAG；
- 不覆盖跨浏览器矩阵，仅覆盖 Chromium smoke；
- 不覆盖性能、并发压测和长会话压力测试。

## 12. 最终回归结论

通过，可交付。
