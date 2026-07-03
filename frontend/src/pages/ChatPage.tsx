import { FormEvent, useState } from "react";

import { ToolStatusList } from "../components/ToolStatusList";
import { createSession, streamMessage } from "../services";
import type { ChatMessage, ToolStatus } from "../types";

const DEFAULT_PROMPT = "分析 Brand A 2025FW 针织卖什么";

export function ChatPage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [input, setInput] = useState(DEFAULT_PROMPT);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [tools, setTools] = useState<ToolStatus[]>([]);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function ensureSession(): Promise<string> {
    if (sessionId) return sessionId;
    const created = await createSession("品牌分析");
    setSessionId(created);
    return created;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = input.trim();
    if (!text || isSending) return;

    setError(null);
    setIsSending(true);
    setInput("");
    setTools([]);
    const assistantId = crypto.randomUUID();
    setMessages((current) => [
      ...current,
      { id: crypto.randomUUID(), role: "user", content: text },
      { id: assistantId, role: "assistant", content: "" },
    ]);

    try {
      const activeSessionId = await ensureSession();
      await streamMessage(activeSessionId, text, (eventData) => {
        if (eventData.event === "tool_call") {
          setTools((current) => [
            ...current,
            {
              toolCallId: String(eventData.data.tool_call_id),
              toolName: String(eventData.data.tool_name),
              status: "pending",
            },
          ]);
        }
        if (eventData.event === "tool_result") {
          setTools((current) =>
            current.map((tool) =>
              tool.toolCallId === String(eventData.data.tool_call_id)
                ? { ...tool, status: String(eventData.data.status) as ToolStatus["status"] }
                : tool,
            ),
          );
        }
        if (eventData.event === "delta") {
          setMessages((current) =>
            current.map((message) =>
              message.id === assistantId
                ? { ...message, content: message.content + String(eventData.data.text ?? "") }
                : message,
            ),
          );
        }
        if (eventData.event === "error") {
          setError(String(eventData.data.message ?? "请求失败"));
        }
      });
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "请求失败");
    } finally {
      setIsSending(false);
    }
  }

  return (
    <main className="shell">
      <aside className="sidebar" aria-label="会话列表">
        <h1>品牌分析助手</h1>
        <div className="session-meta">
          <span>当前会话</span>
          <strong>{sessionId ?? "未创建"}</strong>
        </div>
        <ToolStatusList tools={tools} />
      </aside>

      <section className="workspace">
        <div className="messages" aria-label="聊天消息">
          {messages.length === 0 ? (
            <div className="empty-state">
              <h2>输入品牌、品类和季节，查看结构化分析</h2>
              <p>回答会随后端流式事件逐段展示，工具状态保持来自后端事件。</p>
            </div>
          ) : (
            messages.map((message) => (
              <article key={message.id} className={`message message--${message.role}`}>
                <span>{message.role === "user" ? "你" : "助手"}</span>
                <p>{message.content || "..."}</p>
              </article>
            ))
          )}
        </div>

        {error ? <div className="error-banner">{error}</div> : null}

        <form className="composer" onSubmit={handleSubmit}>
          <label htmlFor="chat-input">消息</label>
          <textarea
            id="chat-input"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            rows={3}
          />
          <button type="submit" disabled={isSending}>
            {isSending ? "分析中" : "发送"}
          </button>
        </form>
      </section>
    </main>
  );
}
