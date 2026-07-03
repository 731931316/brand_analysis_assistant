import type { ChatSessionCreateResponse, ChatStreamEvent } from "../types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

export async function createSession(title?: string): Promise<string> {
  const response = await fetch(`${API_BASE_URL}/chat/sessions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: title ? JSON.stringify({ title }) : undefined,
  });
  if (!response.ok) {
    throw new Error(`创建会话失败：${response.status}`);
  }
  const data = (await response.json()) as ChatSessionCreateResponse;
  return data.session_id;
}

export async function streamMessage(
  sessionId: string,
  message: string,
  onEvent: (event: ChatStreamEvent) => void,
): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/chat/sessions/${sessionId}/messages:stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });
  if (!response.ok || response.body === null) {
    throw new Error(`发送消息失败：${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const result = consumeSseBuffer(buffer, onEvent);
    buffer = result.remaining;
  }

  buffer += decoder.decode();
  consumeSseBuffer(buffer, onEvent);
}

export function parseSseEvent(block: string): ChatStreamEvent | null {
  const lines = block.split(/\r?\n/).filter(Boolean);
  const eventLine = lines.find((line) => line.startsWith("event: "));
  const dataLine = lines.find((line) => line.startsWith("data: "));
  if (!eventLine || !dataLine) return null;
  return {
    event: eventLine.replace("event: ", "") as ChatStreamEvent["event"],
    data: JSON.parse(dataLine.replace("data: ", "")) as Record<string, unknown>,
  };
}

export function applyStreamEvent(
  state: { text: string; toolStatuses: Map<string, string>; error: string | null },
  event: ChatStreamEvent,
): { text: string; toolStatuses: Map<string, string>; error: string | null } {
  const nextToolStatuses = new Map(state.toolStatuses);
  if (event.event === "delta") {
    return {
      ...state,
      text: state.text + String(event.data.text ?? ""),
      toolStatuses: nextToolStatuses,
    };
  }
  if (event.event === "tool_call") {
    nextToolStatuses.set(String(event.data.tool_call_id), "pending");
  }
  if (event.event === "tool_result") {
    nextToolStatuses.set(String(event.data.tool_call_id), String(event.data.status));
  }
  if (event.event === "error") {
    return {
      ...state,
      error: String(event.data.message ?? "请求失败"),
      toolStatuses: nextToolStatuses,
    };
  }
  return { ...state, toolStatuses: nextToolStatuses };
}

function consumeSseBuffer(
  buffer: string,
  onEvent: (event: ChatStreamEvent) => void,
): { remaining: string } {
  const blocks = buffer.split(/\n\n/);
  const remaining = blocks.pop() ?? "";
  for (const block of blocks) {
    const event = parseSseEvent(block);
    if (event) onEvent(event);
  }
  return { remaining };
}
