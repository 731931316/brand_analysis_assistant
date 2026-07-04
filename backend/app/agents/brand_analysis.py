import time
from collections.abc import Iterable
from uuid import uuid4

from app.core.errors import AppError
from app.llm import LLMAdapter
from app.schemas.agent import AgentPlan, AgentRunResult, AgentToolResult
from app.schemas.memory import MemoryMessage, MemorySnapshot
from app.schemas.tool import ToolResult
from app.tools.registry import ToolRegistry


class BrandAnalysisAgent:
    def __init__(self, *, llm_adapter: LLMAdapter, tool_registry: ToolRegistry) -> None:
        self.llm_adapter = llm_adapter
        self.tool_registry = tool_registry

    def run(self, *, user_message: str, memory: MemorySnapshot) -> AgentRunResult:
        result = self.run_tools(user_message=user_message, memory=memory)
        answer_text = "".join(
            self.stream_answer(plan=result.plan, tool_results=result.tool_results)
        ).strip()
        return result.model_copy(update={"answer_text": answer_text})

    def run_tools(self, *, user_message: str, memory: MemorySnapshot) -> AgentRunResult:
        messages = [
            *memory.recent_messages,
            MemoryMessage(role="user", content=user_message),
        ]
        plan = self.llm_adapter.plan(
            messages=messages,
            tools=self.tool_registry.definitions(),
            memory=memory,
        )

        if plan.action == "clarify":
            return AgentRunResult(
                plan=plan,
                answer_text=plan.clarification_question or "请补充品牌、品类和时间范围。",
            )

        tool_results = [self._run_tool_call(tool_call, plan) for tool_call in plan.tool_calls]
        return AgentRunResult(
            plan=plan,
            tool_results=tool_results,
            answer_text="",
        )

    def _run_tool_call(self, tool_call, plan: AgentPlan) -> AgentToolResult:
        tool_call_id = f"tool_{uuid4().hex}"
        started_at = time.perf_counter()
        try:
            result = self.tool_registry.run(tool_call.tool_name, tool_call.payload)
            return AgentToolResult(
                tool_call_id=tool_call_id,
                tool_name=tool_call.tool_name,
                payload=tool_call.payload,
                status=result.status,
                data=result.data,
                duration_ms=self._duration_ms(started_at),
            )
        except AppError as exc:
            return AgentToolResult(
                tool_call_id=tool_call_id,
                tool_name=tool_call.tool_name,
                payload=tool_call.payload,
                status="error",
                error_message=exc.message,
                duration_ms=self._duration_ms(started_at),
            )

    @staticmethod
    def _duration_ms(started_at: float) -> int:
        return max(0, round((time.perf_counter() - started_at) * 1000))

    def _build_answer(self, plan: AgentPlan, tool_results: list[AgentToolResult]) -> str:
        if any(result.status == "error" for result in tool_results):
            return self._insufficient_answer("Tool 执行失败，无法形成稳定结论。")
        if plan.action == "candidate_product_search":
            return self._candidate_answer(tool_results)
        return self._summary_answer(tool_results)

    def stream_answer(
        self,
        *,
        plan: AgentPlan,
        tool_results: list[AgentToolResult],
    ) -> Iterable[str]:
        if plan.action == "clarify":
            yield plan.clarification_question or "请补充品牌、品类和时间范围。"
            return
        if any(result.status == "error" for result in tool_results):
            yield self._insufficient_answer("Tool 执行失败，无法形成稳定结论。")
            return
        if not self.llm_adapter.generates_answers:
            yield from self._chunk_answer(self._build_answer(plan, tool_results))
            return

        llm_tool_results = [
            ToolResult(
                tool_name=result.tool_name,
                status=result.status,
                data=result.data or {},
            )
            for result in tool_results
        ]
        yield from self.llm_adapter.stream_response(plan=plan, tool_results=llm_tool_results)

    @staticmethod
    def _chunk_answer(answer_text: str) -> list[str]:
        return [line + "\n" for line in answer_text.splitlines()]

    def _summary_answer(self, tool_results: list[AgentToolResult]) -> str:
        data = tool_results[0].data if tool_results else {}
        product_count = data.get("product_count", 0)
        analysis_eligible = data.get("analysis_eligible", False)
        directions = data.get("top_directions", [])
        recommendations = data.get("fabric_recommendations", [])
        materials = data.get("top_materials", [])

        direction_text = (
            "、".join(item["direction_name"] for item in directions)
            if directions
            else "当前查询范围内的数据不足，无法形成稳定结论。"
        )
        fabric_text = (
            "；".join(
                f"{item['fabric_direction']}：{item['recommended_material_or_process']}"
                for item in recommendations
            )
            if recommendations
            else "暂无命中的面料开发规则候选。"
        )
        material_text = "、".join(item["name"] for item in materials) if materials else "暂无"
        limitation = (
            "商品数不足 3 条，不输出稳定趋势。"
            if not analysis_eligible
            else "结论来自商品结构聚合、方向评分和显式规则。"
        )

        return "\n".join(
            [
                "## 商品结构",
                f"当前范围内共查询到 {product_count} 个商品；高频材质包括：{material_text}。",
                "## 品牌主推方向",
                direction_text,
                "## 面料开发建议",
                fabric_text,
                "## 数据依据与限制",
                limitation,
            ]
        )

    def _candidate_answer(self, tool_results: list[AgentToolResult]) -> str:
        data = tool_results[0].data if tool_results else {}
        products = data.get("products", [])
        total_matches = data.get("total_matches", 0)
        names = (
            "、".join(product["product_name"] for product in products[:5]) if products else "暂无"
        )
        return "\n".join(
            [
                "## 商品结构",
                f"当前规则条件下匹配到 {total_matches} 个候选商品。",
                "## 品牌主推方向",
                "本轮为候选商品追问，沿用最近一次已确认分析范围。",
                "## 面料开发建议",
                f"优先关注：{names}。",
                "## 数据依据与限制",
                "候选商品来自规则生成的 candidate_condition 与结构化商品数据匹配。",
            ]
        )

    @staticmethod
    def _insufficient_answer(reason: str) -> str:
        return "\n".join(
            [
                "## 商品结构",
                "当前查询范围内的数据不足，无法形成稳定结论。",
                "## 品牌主推方向",
                "暂无稳定主推方向。",
                "## 面料开发建议",
                "建议补充品牌、品类、季节或更多商品记录。",
                "## 数据依据与限制",
                reason,
            ]
        )
