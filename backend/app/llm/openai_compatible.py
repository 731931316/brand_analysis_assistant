import json
import logging
import re
from collections.abc import Iterable
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import status
from pydantic import ValidationError

from app.core.config import Settings
from app.core.errors import AppError, ErrorCode
from app.llm.base import LLMAdapter
from app.schemas.agent import AgentPlan, ToolCallRequest
from app.schemas.memory import MemoryMessage, MemorySnapshot
from app.schemas.tool import ToolDefinition, ToolResult

logger = logging.getLogger("brand_analysis_assistant")


class OpenAICompatibleAdapter(LLMAdapter):
    generates_answers = True

    def __init__(self, *, settings: Settings, api_key: str | None = None) -> None:
        self.settings = settings
        self.api_key = api_key or settings.deepseek_api_key or settings.openai_api_key

    def plan(
        self,
        *,
        messages: list[MemoryMessage],
        tools: list[ToolDefinition],
        memory: MemorySnapshot | None = None,
    ) -> AgentPlan:
        content = self._chat_completion(
            messages=[
                {"role": "system", "content": self._planning_system_prompt(tools, memory)},
                *[
                    {"role": message.role, "content": message.content}
                    for message in messages
                    if message.role in {"user", "assistant", "system"}
                ],
            ],
            response_format={"type": "json_object"},
        )
        try:
            payload = self._parse_json_object(content)
            payload = self._normalize_plan_payload(payload)
            plan = AgentPlan.model_validate(payload)
        except (json.JSONDecodeError, ValidationError) as exc:
            raise AppError(
                code=ErrorCode.LLM_UNAVAILABLE,
                message="模型返回的查询计划无法解析",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                details={"error": str(exc)},
            ) from exc

        return self._normalize_tool_payload(plan)

    def stream_response(
        self,
        *,
        plan: AgentPlan,
        tool_results: list[ToolResult],
    ) -> Iterable[str]:
        yield from self._chat_completion_stream(
            messages=self._answer_messages(plan=plan, tool_results=tool_results)
        )

    def _chat_completion(
        self,
        *,
        messages: list[dict[str, str]],
        response_format: dict[str, str] | None = None,
    ) -> str:
        if not self.api_key:
            raise AppError(
                code=ErrorCode.LLM_UNAVAILABLE,
                message="未配置 DeepSeek API Key",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        payload: dict[str, Any] = {
            "model": self._model_name(),
            "messages": messages,
            "temperature": 0.1,
            "stream": False,
        }
        if response_format is not None:
            payload["response_format"] = response_format

        self._log_llm_payload(payload)
        data = self._post_chat_completion(payload)
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise AppError(
                code=ErrorCode.LLM_UNAVAILABLE,
                message="模型响应结构不符合 OpenAI Compatible 格式",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                details={"error": str(exc)},
            ) from exc
        if not isinstance(content, str) or not content.strip():
            raise AppError(
                code=ErrorCode.LLM_UNAVAILABLE,
                message="模型响应为空",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        self._log_llm_output(content)
        return content

    def _chat_completion_stream(self, *, messages: list[dict[str, str]]) -> Iterable[str]:
        if not self.api_key:
            raise AppError(
                code=ErrorCode.LLM_UNAVAILABLE,
                message="未配置 DeepSeek API Key",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        payload: dict[str, Any] = {
            "model": self._model_name(),
            "messages": messages,
            "temperature": 0.1,
            "stream": True,
        }

        self._log_llm_payload(payload)
        chunks: list[str] = []
        for chunk in self._post_chat_completion_stream(payload):
            chunks.append(chunk)
            yield chunk
        self._log_llm_output("".join(chunks))

    def _model_name(self) -> str:
        if self.settings.llm_model == "fake-model":
            return "deepseek-chat"
        return self.settings.llm_model

    @staticmethod
    def _parse_json_object(content: str) -> dict[str, Any]:
        stripped = content.strip()
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError:
            parsed = json.loads(OpenAICompatibleAdapter._extract_json_text(stripped))
        if not isinstance(parsed, dict):
            raise json.JSONDecodeError("LLM JSON root is not an object", stripped, 0)
        return parsed

    @staticmethod
    def _normalize_plan_payload(payload: dict[str, Any]) -> dict[str, Any]:
        tool_calls = payload.get("tool_calls")
        if not isinstance(tool_calls, list):
            return payload

        normalized_tool_calls: list[dict[str, Any]] = []
        changed = False
        for call in tool_calls:
            if isinstance(call, str):
                normalized_tool_calls.append({"tool_name": call, "payload": {}})
                changed = True
            elif isinstance(call, dict) and "name" in call:
                normalized_tool_calls.append(
                    {
                        "tool_name": call["name"],
                        "payload": OpenAICompatibleAdapter._normalize_tool_arguments(
                            call.get("arguments")
                        ),
                    }
                )
                changed = True
            else:
                normalized_tool_calls.append(call)
        if not changed:
            return payload
        return {**payload, "tool_calls": normalized_tool_calls}

    @staticmethod
    def _normalize_tool_arguments(arguments: Any) -> dict[str, Any]:
        if isinstance(arguments, dict):
            return arguments
        if isinstance(arguments, str) and arguments.strip():
            parsed = json.loads(arguments)
            if isinstance(parsed, dict):
                return parsed
        return {}

    @staticmethod
    def _extract_json_text(content: str) -> str:
        fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", content, flags=re.DOTALL)
        if fenced:
            return fenced.group(1)

        start = content.find("{")
        end = content.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise json.JSONDecodeError("No JSON object found in LLM output", content, 0)
        return content[start : end + 1]

    @staticmethod
    def _log_llm_payload(payload: dict[str, Any]) -> None:
        logger.info(
            "llm_request=%s",
            json.dumps(
                {
                    "model": payload.get("model"),
                    "response_format": payload.get("response_format"),
                    "messages": payload.get("messages"),
                },
                ensure_ascii=False,
            ),
        )

    @staticmethod
    def _log_llm_output(content: str) -> None:
        logger.info("llm_output=%s", content)

    def _post_chat_completion(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = Request(
            url=f"{self.settings.llm_base_url.rstrip('/')}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.settings.llm_timeout_seconds) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise AppError(
                code=ErrorCode.LLM_UNAVAILABLE,
                message="模型服务返回错误",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                details={"status": exc.code},
            ) from exc
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise AppError(
                code=ErrorCode.LLM_UNAVAILABLE,
                message="模型服务不可用",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                details={"error": str(exc)},
            ) from exc

    def _post_chat_completion_stream(self, payload: dict[str, Any]) -> Iterable[str]:
        request = Request(
            url=f"{self.settings.llm_base_url.rstrip('/')}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.settings.llm_timeout_seconds) as response:
                for raw_line in response:
                    line = raw_line.decode("utf-8").strip()
                    if not line or not line.startswith("data:"):
                        continue
                    data = line.removeprefix("data:").strip()
                    if data == "[DONE]":
                        break
                    event = json.loads(data)
                    delta = event.get("choices", [{}])[0].get("delta", {})
                    content = delta.get("content")
                    if isinstance(content, str) and content:
                        yield content
        except HTTPError as exc:
            raise AppError(
                code=ErrorCode.LLM_UNAVAILABLE,
                message="模型服务返回错误",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                details={"status": exc.code},
            ) from exc
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise AppError(
                code=ErrorCode.LLM_UNAVAILABLE,
                message="模型流式响应不可用",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                details={"error": str(exc)},
            ) from exc

    @staticmethod
    def _planning_system_prompt(
        tools: list[ToolDefinition],
        memory: MemorySnapshot | None,
    ) -> str:
        latest_scope = memory.latest_scope_json if memory else {}
        tool_names = [tool.name for tool in tools]
        return (
            "你是品牌分析助手的查询规划器，只输出 JSON。"
            "必须基于用户问题抽取品牌、品类、季节或日期范围，并选择数据工具。"
            "合法品牌只有 Brand A、Brand B、Brand C。"
            "合法 category_codes 只有 knitwear、outerwear、dress。"
            "合法 season_codes 只有 2025FW、2025SS。"
            "追问抗起球、起球改善时，action 使用 candidate_product_search，"
            "candidate_intent_code 使用 anti_pilling_upgrade，并复用 latest_scope。"
            "品牌分析问题使用 brand_analysis。范围不足时使用 clarify。"
            "tool_calls 只允许 query_brand_product_summary 或 search_candidate_products。"
            "payload 必须包含 brand_name、category_codes、season_codes、start_date、end_date；"
            "candidate_product_search 还必须包含 intent_code。"
            f"可用工具：{tool_names}。"
            f"最近确认范围：{json.dumps(latest_scope, ensure_ascii=False)}。"
            "输出必须是可解析 JSON，结构为："
            '{"action":"brand_analysis|candidate_product_search|clarify",'
            '"scope":{"brand_name":null,"category_codes":[],"season_codes":[],'
            '"start_date":null,"end_date":null},'
            '"tool_calls":[],"candidate_intent_code":null,'
            '"reason":"...","clarification_question":null}'
        )

    @staticmethod
    def _answer_system_prompt() -> str:
        return (
            "你是面料开发品牌分析助手。只能基于输入的 tool_results 和规则结果回答，"
            "不得编造外部品牌事实或未提供的统计数字。"
            "如果数据不足，必须明确说明不足。"
            "回答必须使用以下 Markdown 二级标题："
            "## 商品结构\n## 品牌主推方向\n## 面料开发建议\n## 数据依据与限制。"
            "每个标题下先写 1 句结论，再用 Markdown 列表展开依据。"
            "列表只能使用 '- ' 或 '1. ' 这类标准 Markdown 语法；"
            "重点词可以使用 **加粗**；不要使用表格。"
        )

    @staticmethod
    def _answer_messages(
        *,
        plan: AgentPlan,
        tool_results: list[ToolResult],
    ) -> list[dict[str, str]]:
        return [
            {"role": "system", "content": OpenAICompatibleAdapter._answer_system_prompt()},
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "plan": plan.model_dump(mode="json"),
                        "tool_results": [result.model_dump(mode="json") for result in tool_results],
                    },
                    ensure_ascii=False,
                ),
            },
        ]

    @staticmethod
    def _normalize_tool_payload(plan: AgentPlan) -> AgentPlan:
        normalized_calls: list[ToolCallRequest] = []
        for call in plan.tool_calls:
            payload = dict(call.payload)
            payload.setdefault("brand_name", plan.scope.brand_name)
            payload.setdefault("category_codes", plan.scope.category_codes)
            payload.setdefault("season_codes", plan.scope.season_codes)
            payload.setdefault("start_date", plan.scope.start_date)
            payload.setdefault("end_date", plan.scope.end_date)
            if plan.action == "candidate_product_search":
                payload.setdefault("intent_code", plan.candidate_intent_code)
            normalized_calls.append(ToolCallRequest(tool_name=call.tool_name, payload=payload))
        return plan.model_copy(update={"tool_calls": normalized_calls})
