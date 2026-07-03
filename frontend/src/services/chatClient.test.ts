import { describe, expect, it } from "vitest";

import { applyStreamEvent, parseSseEvent } from "./chatClient";

describe("chatClient", () => {
  it("parses SSE event blocks", () => {
    const event = parseSseEvent('event: delta\ndata: {"text":"hello"}');

    expect(event).toEqual({ event: "delta", data: { text: "hello" } });
  });

  it("appends delta text and tracks tool status without fabricating success", () => {
    const initial = { text: "", toolStatuses: new Map<string, string>(), error: null };
    const afterCall = applyStreamEvent(initial, {
      event: "tool_call",
      data: { tool_call_id: "tool_1" },
    });
    const afterDelta = applyStreamEvent(afterCall, {
      event: "delta",
      data: { text: "## 商品结构" },
    });
    const afterResult = applyStreamEvent(afterDelta, {
      event: "tool_result",
      data: { tool_call_id: "tool_1", status: "success" },
    });

    expect(afterCall.toolStatuses.get("tool_1")).toBe("pending");
    expect(afterDelta.text).toBe("## 商品结构");
    expect(afterResult.toolStatuses.get("tool_1")).toBe("success");
  });

  it("stores error event message", () => {
    const next = applyStreamEvent(
      { text: "", toolStatuses: new Map<string, string>(), error: null },
      { event: "error", data: { message: "会话不存在" } },
    );

    expect(next.error).toBe("会话不存在");
  });
});
