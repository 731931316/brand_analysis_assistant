import type { ToolStatus } from "../types";

interface ToolStatusListProps {
  tools: ToolStatus[];
}

export function ToolStatusList({ tools }: ToolStatusListProps) {
  if (tools.length === 0) {
    return null;
  }

  return (
    <ul className="tool-list" aria-label="执行过程" data-testid="tool-status-list">
      {tools.map((tool) => (
        <li
          key={tool.toolCallId}
          className={`tool-item tool-item--${tool.status}`}
          data-testid="tool-status-item"
        >
          <span data-testid="tool-name">{toolLabel(tool.toolName, tool.status)}</span>
          <strong data-testid="tool-status">{statusLabel(tool.status)}</strong>
        </li>
      ))}
    </ul>
  );
}

function toolLabel(toolName: string, status: ToolStatus["status"]): string {
  const prefix = status === "pending" ? "正在" : status === "success" ? "已" : "";
  if (toolName === "query_brand_product_summary") {
    return `${prefix}查询商品数据`;
  }
  if (toolName === "search_candidate_products") {
    return `${prefix}筛选候选商品`;
  }
  return `${prefix}执行数据工具`;
}

function statusLabel(status: ToolStatus["status"]): string {
  if (status === "pending") return "进行中";
  if (status === "success") return "完成";
  return "失败";
}
