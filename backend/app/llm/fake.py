from collections.abc import Iterable
from typing import Any

from app.domain.catalog import load_catalog_normalizer
from app.llm.base import LLMAdapter
from app.schemas.agent import AgentPlan, AgentScope, ToolCallRequest
from app.schemas.memory import MemoryMessage, MemorySnapshot
from app.schemas.tool import ToolDefinition, ToolResult


class FakeLLMAdapter(LLMAdapter):
    def plan(
        self,
        *,
        messages: list[MemoryMessage],
        tools: list[ToolDefinition],
        memory: MemorySnapshot | None = None,
    ) -> AgentPlan:
        del tools
        latest_user_text = self._latest_user_text(messages)
        scope = self._extract_scope(latest_user_text, memory)

        if self._is_candidate_search(latest_user_text):
            if not self._has_minimum_scope(scope):
                return self._clarify_plan(scope, "请补充品牌、品类和季节或日期范围。")
            return AgentPlan(
                action="candidate_product_search",
                scope=scope,
                candidate_intent_code="anti_pilling_upgrade",
                reason="用户在已确认范围内追问抗起球升级候选商品。",
                tool_calls=[
                    ToolCallRequest(
                        tool_name="search_candidate_products",
                        payload={
                            "brand_name": scope.brand_name,
                            "category_codes": scope.category_codes,
                            "season_codes": scope.season_codes,
                            "start_date": scope.start_date,
                            "end_date": scope.end_date,
                            "intent_code": "anti_pilling_upgrade",
                        },
                    )
                ],
            )

        if self._is_brand_analysis(latest_user_text) and self._has_minimum_scope(scope):
            return AgentPlan(
                action="brand_analysis",
                scope=scope,
                reason="用户请求品牌商品结构和主推方向分析。",
                tool_calls=[
                    ToolCallRequest(
                        tool_name="query_brand_product_summary",
                        payload={
                            "brand_name": scope.brand_name,
                            "category_codes": scope.category_codes,
                            "season_codes": scope.season_codes,
                            "start_date": scope.start_date,
                            "end_date": scope.end_date,
                        },
                    )
                ],
            )

        return self._clarify_plan(scope, "请补充品牌、品类和季节或日期范围。")

    def stream_response(
        self,
        *,
        plan: AgentPlan,
        tool_results: list[ToolResult],
    ) -> Iterable[str]:
        yield f"action={plan.action}"
        if tool_results:
            yield f"; tools={len(tool_results)}"
        yield "; fake_response_complete"

    @staticmethod
    def _latest_user_text(messages: list[MemoryMessage]) -> str:
        for message in reversed(messages):
            if message.role == "user":
                return message.content
        return ""

    @staticmethod
    def _is_candidate_search(text: str) -> bool:
        return "抗起球" in text or "起球" in text

    @staticmethod
    def _is_brand_analysis(text: str) -> bool:
        keywords = ("分析", "卖什么", "推什么", "主推", "面料")
        return any(keyword in text for keyword in keywords)

    @staticmethod
    def _has_minimum_scope(scope: AgentScope) -> bool:
        return bool(
            scope.brand_name and scope.category_codes and (scope.season_codes or scope.start_date)
        )

    def _extract_scope(self, text: str, memory: MemorySnapshot | None) -> AgentScope:
        base_payload: dict[str, Any] = dict(memory.latest_scope_json or {}) if memory else {}
        normalizer = load_catalog_normalizer()

        for brand in normalizer.taxonomy.brands:
            if self._contains_any(text, [brand.code, brand.display_name, *brand.aliases]):
                base_payload["brand_name"] = brand.display_name
                break

        categories: list[str] = list(base_payload.get("category_codes") or [])
        for category in normalizer.taxonomy.categories:
            if self._contains_any(text, [category.code, category.display_name, *category.aliases]):
                if category.code not in categories:
                    categories.append(category.code)
        base_payload["category_codes"] = categories

        seasons: list[str] = list(base_payload.get("season_codes") or [])
        for season in normalizer.taxonomy.seasons:
            if self._contains_any(text, [season.code, season.display_name, *season.aliases]):
                if season.code not in seasons:
                    seasons.append(season.code)
        base_payload["season_codes"] = seasons

        return AgentScope.model_validate(base_payload)

    @staticmethod
    def _contains_any(text: str, values: list[str]) -> bool:
        normalized_text = text.casefold().replace(" ", "")
        return any(value.casefold().replace(" ", "") in normalized_text for value in values)

    @staticmethod
    def _clarify_plan(scope: AgentScope, question: str) -> AgentPlan:
        return AgentPlan(
            action="clarify",
            scope=scope,
            reason="当前查询范围不足，不能安全调用数据 Tool。",
            clarification_question=question,
        )
