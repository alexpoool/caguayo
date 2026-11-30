"""Construcción explícita del proveedor; no se conecta al importar el módulo."""
from src.agent.domain.contracts import GenerationOptions, LLMConfigurationError, LLMProvider
from src.agent.infrastructure.llama_cpp_provider import LlamaCppProvider
from src.agent.infrastructure.mock_provider import MockLLMProvider
from src.core.config import Settings, settings


def create_llm_provider(config: Settings = settings) -> LLMProvider:
    if config.LLM_PROVIDER == "llama.cpp":
        return LlamaCppProvider(base_url=config.LLM_BASE_URL, model=config.LLM_MODEL,
                                timeout_seconds=config.LLM_TIMEOUT_SECONDS,
                                max_input_chars=config.LLM_MAX_INPUT_CHARS)
    if config.LLM_PROVIDER == "mock":
        return MockLLMProvider(max_input_chars=config.LLM_MAX_INPUT_CHARS)
    raise LLMConfigurationError("Proveedor LLM no soportado; use llama.cpp o mock.")


def generation_options(config: Settings = settings) -> GenerationOptions:
    return GenerationOptions(temperature=config.LLM_TEMPERATURE, max_tokens=config.LLM_MAX_TOKENS)
