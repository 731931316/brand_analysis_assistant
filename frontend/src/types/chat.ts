export type ChatStreamEventType =
  | "meta"
  | "tool_call"
  | "tool_result"
  | "delta"
  | "final"
  | "error"
  | "done";

export interface ApiErrorPayload {
  code: string;
  message: string;
  request_id: string;
  details: Record<string, unknown>;
}

export interface ChatStreamEvent {
  event: ChatStreamEventType;
  data: Record<string, unknown>;
}

export interface ChatSessionCreateResponse {
  session_id: string;
}

export interface ToolStatus {
  toolCallId: string;
  toolName: string;
  status: "pending" | "success" | "error";
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  tools?: ToolStatus[];
}
