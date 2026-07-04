import { FormEvent, useEffect, useRef, useState } from "react";

import { ToolStatusList } from "../components/ToolStatusList";
import { createSession, streamMessage } from "../services";
import type { ChatMessage, ToolStatus } from "../types";

const DEFAULT_PROMPT = "分析 Brand A 2025FW 针织卖什么";

export function ChatPage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [conversationTitle, setConversationTitle] = useState("新对话");
  const [input, setInput] = useState(DEFAULT_PROMPT);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView?.({ block: "end" });
  }, [messages]);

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
    if (messages.length === 0) {
      setConversationTitle(summarizeTitle(text));
    }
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
          setMessages((current) =>
            current.map((message) =>
              message.id === assistantId
                ? {
                    ...message,
                    tools: [
                      ...(message.tools ?? []),
                      {
                        toolCallId: String(eventData.data.tool_call_id),
                        toolName: String(eventData.data.tool_name),
                        status: "pending",
                      },
                    ],
                  }
                : message,
            ),
          );
        }
        if (eventData.event === "tool_result") {
          setMessages((current) =>
            current.map((message) =>
              message.id === assistantId
                ? {
                    ...message,
                    tools: (message.tools ?? []).map((tool) =>
                      tool.toolCallId === String(eventData.data.tool_call_id)
                        ? { ...tool, status: String(eventData.data.status) as ToolStatus["status"] }
                        : tool,
                    ),
                  }
                : message,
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
        <div className="session-meta" aria-label="当前对话">
          <strong data-testid="session-title">{conversationTitle}</strong>
        </div>
      </aside>

      <section className="workspace">
        <div className="messages" aria-label="聊天消息" data-testid="chat-messages">
          {messages.length === 0 ? (
            <div className="empty-state">
              <h2>输入品牌、品类和季节，查看结构化分析</h2>
              <p>回答会随后端流式事件逐段展示，工具状态保持来自后端事件。</p>
            </div>
          ) : (
            messages.map((message) => (
              <article
                key={message.id}
                className={`message message--${message.role}`}
                data-testid={`message-${message.role}`}
              >
                <span>{message.role === "user" ? "你" : "助手"}</span>
                {message.role === "assistant" ? (
                  <>
                    <ToolStatusList tools={message.tools ?? []} />
                    <MarkdownContent content={message.content || "..."} />
                  </>
                ) : (
                  <p>{message.content}</p>
                )}
              </article>
            ))
          )}
          <div ref={messagesEndRef} aria-hidden="true" />
        </div>

        {error ? (
          <div className="error-banner" data-testid="error-banner">
            {error}
          </div>
        ) : null}

        <form className="composer" onSubmit={handleSubmit}>
          <label htmlFor="chat-input">消息</label>
          <textarea
            id="chat-input"
            data-testid="chat-input"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            rows={3}
          />
          <button type="submit" disabled={isSending} data-testid="send-button">
            {isSending ? "分析中" : "发送"}
          </button>
        </form>
      </section>
    </main>
  );

}

function summarizeTitle(text: string): string {
  const normalized = text.replace(/\s+/g, " ").trim();
  return normalized.length > 18 ? `${normalized.slice(0, 18)}...` : normalized;
}

function MarkdownContent({ content }: { content: string }) {
  const blocks = toMarkdownBlocks(content);

  return (
    <div className="markdown-content">
      {blocks.map((block, index) => {
        if (block.type === "heading") {
          return <h2 key={`${block.text}-${index}`}>{renderInlineMarkdown(block.text)}</h2>;
        }
        if (block.type === "unordered-list") {
          return (
            <ul key={`ul-${index}`}>
              {block.items.map((item) => (
                <li key={item}>{renderInlineMarkdown(item)}</li>
              ))}
            </ul>
          );
        }
        if (block.type === "ordered-list") {
          return (
            <ol key={`ol-${index}`}>
              {block.items.map((item) => (
                <li key={item}>{renderInlineMarkdown(item)}</li>
              ))}
            </ol>
          );
        }
        return <p key={`${block.text}-${index}`}>{renderInlineMarkdown(block.text)}</p>;
      })}
    </div>
  );
}

type MarkdownBlock =
  | { type: "heading"; text: string }
  | { type: "paragraph"; text: string }
  | { type: "unordered-list"; items: string[] }
  | { type: "ordered-list"; items: string[] };

function toMarkdownBlocks(content: string): MarkdownBlock[] {
  const lines = content.split(/\n+/).map((line) => line.trim()).filter(Boolean);
  const blocks: MarkdownBlock[] = [];

  for (const line of lines) {
    if (line.startsWith("## ")) {
      blocks.push({ type: "heading", text: line.replace(/^##\s+/, "") });
      continue;
    }

    const unordered = line.match(/^[-*]\s+(.+)$/);
    if (unordered) {
      const previous = blocks.at(-1);
      if (previous?.type === "unordered-list") {
        previous.items.push(unordered[1]);
      } else {
        blocks.push({ type: "unordered-list", items: [unordered[1]] });
      }
      continue;
    }

    const ordered = line.match(/^\d+[.)]\s+(.+)$/);
    if (ordered) {
      const previous = blocks.at(-1);
      if (previous?.type === "ordered-list") {
        previous.items.push(ordered[1]);
      } else {
        blocks.push({ type: "ordered-list", items: [ordered[1]] });
      }
      continue;
    }

    blocks.push({ type: "paragraph", text: line });
  }

  return blocks;
}

function renderInlineMarkdown(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, index) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={`${part}-${index}`}>{part.slice(2, -2)}</strong>;
    }
    return part;
  });
}
