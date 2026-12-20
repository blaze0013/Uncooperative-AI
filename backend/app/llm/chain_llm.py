import asyncio
import json
import logging

import httpx
from pydantic import ValidationError

from app.llm.base import LLM
from app.schemas import ClaimSpec

logger = logging.getLogger('inquisitor')
STRICT_JSON_HINT = '\nReturn only a JSON object, no prose, no code fences.'


def classify_error(exc: Exception) -> str:
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        if code in (401, 403):
            return 'auth'
        if code == 429:
            return 'rate_limit'
        return 'server'
    if isinstance(exc, (httpx.TimeoutException, asyncio.TimeoutError, TimeoutError)):
        return 'timeout'
    if isinstance(exc, httpx.RequestError):
        return 'network'
    if isinstance(exc, (json.JSONDecodeError, ValidationError, ValueError, TypeError)):
        return 'invalid_json'
    return 'server'


class ChainLLM:
    def __init__(self, providers: list[tuple[str, LLM]], timeout: float = 8.0) -> None:
        if not providers:
            raise ValueError('ChainLLM requires at least one provider.')
        self.providers = providers
        self.timeout = timeout
        self.active_provider: str = providers[0][0]
        self.fell_back_to_mock: bool = False

    async def complete_text(self, system: str, user: str, max_tokens: int = 300) -> str:
        for index, (name, adapter) in enumerate(self.providers):
            try:
                if name == 'mock':
                    result = await adapter.complete_text(system, user, max_tokens)
                else:
                    result = await asyncio.wait_for(
                        adapter.complete_text(system, user, max_tokens),
                        timeout=self.timeout,
                    )
                self.active_provider = name
                if index > 0 and name == 'mock':
                    self.fell_back_to_mock = True
                return result
            except Exception as exc:
                category = classify_error(exc)
                logger.warning('{"type":"llm_fallback","provider":"%s","error":"%s"}', name, category)
        raise RuntimeError('All LLM providers in chain failed.')

    async def complete_json(self, system: str, user: str, schema: dict) -> dict:
        validate_claim = 'properties' in schema and 'predicate' in schema['properties']
        for index, (name, adapter) in enumerate(self.providers):
            max_attempts = 1 if name == 'mock' else 2
            for attempt in range(max_attempts):
                prompt = system if attempt == 0 else system + STRICT_JSON_HINT
                try:
                    if name == 'mock':
                        result = await adapter.complete_json(prompt, user, schema)
                    else:
                        result = await asyncio.wait_for(
                            adapter.complete_json(prompt, user, schema),
                            timeout=self.timeout,
                        )
                    if not isinstance(result, dict):
                        raise ValueError('Expected JSON object')
                    if validate_claim:
                        ClaimSpec.model_validate(result)
                    self.active_provider = name
                    if index > 0 and name == 'mock':
                        self.fell_back_to_mock = True
                    return result
                except Exception as exc:
                    category = classify_error(exc)
                    if category == 'invalid_json' and attempt + 1 < max_attempts:
                        continue
                    logger.warning('{"type":"llm_fallback","provider":"%s","error":"%s"}', name, category)
                    break
        raise RuntimeError('All LLM providers in chain failed.')
