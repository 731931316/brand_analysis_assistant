import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ChatPage } from "./ChatPage";

describe("ChatPage", () => {
  it("renders messages, tool status, and streamed assistant text", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValueOnce({
          ok: true,
          json: async () => ({ session_id: "session_test" }),
        })
        .mockResolvedValueOnce({
          ok: true,
          body: streamFromText(
            [
              'event: meta\ndata: {"session_id":"session_test","request_id":"req_1"}',
              'event: tool_call\ndata: {"tool_call_id":"tool_1","tool_name":"query_brand_product_summary"}',
              'event: tool_result\ndata: {"tool_call_id":"tool_1","tool_name":"query_brand_product_summary","status":"success"}',
              'event: delta\ndata: {"text":"## 商品结构\\n- **商品数**：10 款\\n1. 通勤方向"}',
              'event: final\ndata: {"message":"done","tool_count":1}',
              "event: done\ndata: {}",
            ].join("\n\n"),
          ),
        }),
    );

    render(<ChatPage />);
    await userEvent.click(screen.getByRole("button", { name: "发送" }));

    expect(await screen.findByText("已查询商品数据")).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText("完成")).toBeInTheDocument());
    expect(await screen.findByRole("heading", { name: "商品结构" })).toBeInTheDocument();
    expect(await screen.findByText("商品数")).toBeInTheDocument();
    expect(await screen.findByText("通勤方向")).toBeInTheDocument();
    expect(screen.queryByText("session_test")).not.toBeInTheDocument();

    vi.unstubAllGlobals();
  });

  it("renders error events", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValueOnce({
          ok: true,
          json: async () => ({ session_id: "session_test" }),
        })
        .mockResolvedValueOnce({
          ok: true,
          body: streamFromText(
            [
              'event: error\ndata: {"message":"会话不存在"}',
              "event: done\ndata: {}",
            ].join("\n\n"),
          ),
        }),
    );

    render(<ChatPage />);
    await userEvent.click(screen.getByRole("button", { name: "发送" }));

    expect(await screen.findByText("会话不存在")).toBeInTheDocument();

    vi.unstubAllGlobals();
  });
});

function streamFromText(text: string): ReadableStream<Uint8Array> {
  return new ReadableStream({
    start(controller) {
      controller.enqueue(new TextEncoder().encode(text));
      controller.close();
    },
  });
}
