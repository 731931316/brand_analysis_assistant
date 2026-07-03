import type { ToolStatus } from "../types";

interface ToolStatusListProps {
  tools: ToolStatus[];
}

export function ToolStatusList({ tools }: ToolStatusListProps) {
  if (tools.length === 0) {
    return <p className="muted">等待工具调用</p>;
  }

  return (
    <ul className="tool-list" aria-label="工具状态">
      {tools.map((tool) => (
        <li key={tool.toolCallId} className={`tool-item tool-item--${tool.status}`}>
          <span>{tool.toolName}</span>
          <strong>{tool.status}</strong>
        </li>
      ))}
    </ul>
  );
}
