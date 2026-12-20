import os
from app.config import PROVIDER
from app.llm.anthropic_llm import AnthropicLLM
from app.llm.base import LLM
from app.llm.mock_llm import MockLLM
from app.llm.openai_compat_llm import OpenAICompatLLM


def get_llm(demo_mode: bool = False) -> LLM:
    if demo_mode or PROVIDER == 'mock':
        return MockLLM()
    key = os.getenv('LLM_API_KEY', '')
    if PROVIDER == 'anthropic':
        return AnthropicLLM(key, os.getenv('LLM_MODEL') or 'claude-sonnet-4-5',
                            os.getenv('LLM_BASE_URL') or 'https://api.anthropic.com/v1')
    return OpenAICompatLLM(key, os.getenv('LLM_MODEL') or 'gpt-4o-mini',
                           os.getenv('LLM_BASE_URL') or 'https://api.openai.com/v1')
