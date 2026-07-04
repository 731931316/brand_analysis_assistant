from app.core.config import Settings
from app.llm.base import LLMAdapter
from app.llm.fake import FakeLLMAdapter
from app.llm.openai_compatible import OpenAICompatibleAdapter


def build_llm_adapter(settings: Settings) -> LLMAdapter:
    provider = settings.llm_provider.strip().casefold()
    if provider in {"fake", "test"}:
        return FakeLLMAdapter()
    if provider in {"deepseek", "openai_compatible", "openai-compatible"}:
        return OpenAICompatibleAdapter(settings=settings)
    return FakeLLMAdapter()


__all__ = ["FakeLLMAdapter", "LLMAdapter", "OpenAICompatibleAdapter", "build_llm_adapter"]
