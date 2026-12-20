import json
import httpx
import pytest
from app.core.claim_extractor import extract
from app.llm.anthropic_llm import AnthropicLLM
from app.llm.openai_compat_llm import OpenAICompatLLM
from app.schemas import ClaimSpec


class InvalidLLM:
    calls = 0

    async def complete_json(self, system: str, user: str, schema: dict) -> dict:
        self.calls += 1
        return {'code': 'import os', 'confidence': 1.0}

    async def complete_text(self, system: str, user: str, max_tokens: int = 300) -> str:
        return 'Which input tests your claim?'


async def test_invalid_extraction_retries_once() -> None:
    llm = InvalidLLM()
    assert await extract('run arbitrary code', llm) is None
    assert llm.calls == 2


@pytest.mark.parametrize('provider', ['openai', 'anthropic'])
async def test_provider_wire_contract(monkeypatch: pytest.MonkeyPatch, provider: str) -> None:
    claim = {'family': 'bounds', 'predicate': {'name': 'no_index_error'},
             'domain': {'classes': ['singleton']}, 'confidence': 1.0}
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if provider == 'openai':
            assert request.headers['Authorization'] == 'Bearer test-key'
            return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(claim)}}]})
        assert request.headers['x-api-key'] == 'test-key'
        return httpx.Response(200, json={'content': [{'type': 'text', 'text': json.dumps(claim)}]})

    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, 'AsyncClient', lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    cls = OpenAICompatLLM if provider == 'openai' else AnthropicLLM
    llm = cls('test-key', 'test-model', 'https://provider.example/v1')
    parsed = await extract('it never goes out of bounds', llm)
    assert isinstance(parsed, ClaimSpec)
    assert parsed.claim_text == 'it never goes out of bounds'
    assert len(requests) == 1
