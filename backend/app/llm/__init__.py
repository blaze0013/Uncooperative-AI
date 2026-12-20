import os
from app.config import (
    DEFAULT_GEMINI_BASE_URL,
    DEFAULT_GROQ_BASE_URL,
    LLM_TIMEOUT_SECONDS,
    PROVIDER,
)
from app.llm.anthropic_llm import AnthropicLLM
from app.llm.base import LLM
from app.llm.chain_llm import ChainLLM
from app.llm.mock_llm import MockLLM
from app.llm.openai_compat_llm import OpenAICompatLLM


def _build_groq(timeout: float) -> OpenAICompatLLM:
    return OpenAICompatLLM(
        os.getenv('GROQ_API_KEY', '').strip(),
        os.getenv('GROQ_MODEL', '').strip(),
        os.getenv('GROQ_BASE_URL', '').strip() or DEFAULT_GROQ_BASE_URL,
        timeout=timeout,
    )


def _build_gemini(timeout: float) -> OpenAICompatLLM:
    return OpenAICompatLLM(
        os.getenv('GEMINI_API_KEY', '').strip(),
        os.getenv('GEMINI_MODEL', '').strip(),
        os.getenv('GEMINI_BASE_URL', '').strip() or DEFAULT_GEMINI_BASE_URL,
        timeout=timeout,
    )


def get_llm(demo_mode: bool = False) -> LLM:
    if demo_mode:
        return MockLLM()
    provider = (os.getenv('LLM_PROVIDER', PROVIDER) or PROVIDER).strip().lower()
    if provider == 'mock':
        return MockLLM()
    if provider == 'anthropic':
        key = os.getenv('LLM_API_KEY', '')
        if not key:
            return MockLLM()
        return AnthropicLLM(
            key,
            os.getenv('LLM_MODEL') or 'claude-sonnet-4-5',
            os.getenv('LLM_BASE_URL') or 'https://api.anthropic.com/v1',
        )
    if provider == 'openai':
        key = os.getenv('LLM_API_KEY', '')
        if not key:
            return MockLLM()
        return OpenAICompatLLM(
            key,
            os.getenv('LLM_MODEL') or 'gpt-4o-mini',
            os.getenv('LLM_BASE_URL') or 'https://api.openai.com/v1',
            timeout=LLM_TIMEOUT_SECONDS,
        )
    if provider == 'groq':
        return ChainLLM([('groq', _build_groq(LLM_TIMEOUT_SECONDS)), ('mock', MockLLM())], timeout=LLM_TIMEOUT_SECONDS)
    if provider == 'gemini':
        return ChainLLM([('gemini', _build_gemini(LLM_TIMEOUT_SECONDS)), ('mock', MockLLM())], timeout=LLM_TIMEOUT_SECONDS)
    if provider == 'chain':
        providers: list[tuple[str, LLM]] = []
        if os.getenv('GROQ_API_KEY', '').strip() and os.getenv('GROQ_MODEL', '').strip():
            providers.append(('groq', _build_groq(LLM_TIMEOUT_SECONDS)))
        if os.getenv('GEMINI_API_KEY', '').strip() and os.getenv('GEMINI_MODEL', '').strip():
            providers.append(('gemini', _build_gemini(LLM_TIMEOUT_SECONDS)))
        providers.append(('mock', MockLLM()))
        return ChainLLM(providers, timeout=LLM_TIMEOUT_SECONDS)
    return MockLLM()
