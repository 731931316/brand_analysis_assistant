import { APIRequestContext, Browser, Page, expect, request, test } from "@playwright/test";

test.describe.serial("brand analysis smoke", () => {
  let page: Page;
  let api: APIRequestContext;

  test.beforeAll(async ({ browser }: { browser: Browser }) => {
    page = await browser.newPage();
    api = await request.newContext({ baseURL: "http://127.0.0.1:8000" });
  });

  test.afterAll(async () => {
    await api?.dispose();
    await page?.close();
  });

  test("E2E-01: application and product summary API", async () => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "品牌分析助手" })).toBeVisible();

    const healthResponse = await api.get("/api/v1/health");
    expect(healthResponse.ok()).toBeTruthy();

    const summaryResponse = await api.get(
      "/api/v1/products/summary?brand_name=Brand%20A&category_code=knitwear&category_code=dress&category_code=outerwear&season_code=2025FW",
    );
    expect(summaryResponse.ok()).toBeTruthy();
    const summary = await summaryResponse.json();
    expect(summary.product_count).toBeGreaterThanOrEqual(3);
    expect(summary.analysis_eligible).toBe(true);
    expect(summary.top_directions.length).toBeGreaterThan(0);
  });

  test("E2E-02: first brand analysis", async () => {
    await page.goto("/");
    await page.getByTestId("chat-input").fill("分析 Brand A 2025FW 针织卖什么");
    await page.getByTestId("send-button").click();

    await expect(page.getByTestId("session-title")).toContainText("分析 Brand A");
    const summaryTool = page
      .getByTestId("tool-status-item")
      .filter({ hasText: "已查询商品数据" });
    await expect(summaryTool).toContainText("完成");

    const assistantMessage = page.getByTestId("message-assistant").last();
    await expect(assistantMessage).toContainText("商品结构");
    await expect(assistantMessage).toContainText("品牌主推方向");
    await expect(assistantMessage).toContainText("面料开发建议");
    await expect(assistantMessage).toContainText("数据依据与限制");
  });

  test("E2E-03: follow-up reuses session scope", async () => {
    await page.getByTestId("chat-input").fill("其中哪些产品最适合做抗起球升级？");
    await page.getByTestId("send-button").click();

    const candidateTool = page
      .getByTestId("tool-status-item")
      .filter({ hasText: "已筛选候选商品" });
    await expect(candidateTool).toContainText("完成");

    const assistantMessage = page.getByTestId("message-assistant").last();
    await expect(assistantMessage).toContainText(/优先关注|暂无/);
    await expect(assistantMessage).toContainText("数据依据与限制");
  });
});
