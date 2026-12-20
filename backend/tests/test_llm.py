import json
import logging
import httpx
import pytest
from fastapi.testclient import TestClient

from app.challenges import load_challenges
from app.config import validate_llm_config
from app.core.claim_extractor import extract
from app.core.session import Session
from app.db import EventStore
from app.llm import get_llm
from app.llm.anthropic_llm import AnthropicLLM
from app.llm.chain_llm import ChainLLM
from app.llm.mock_llm import MockLLM
from app.llm.openai_compat_llm import OpenAICompatLLM
from app.main import app
from app.schemas import ClaimSpec, ClientEvent
from pydantic import TypeAdapter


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


class FailingAdapter:
    def __init__(self, exc: Exception) -> None:
        self.exc = exc
        self.calls = 0

    async def complete_json(self, system: str, user: str, schema: dict) -> dict:
        self.calls += 1
        raise self.exc

    async def complete_text(self, system: str, user: str, max_tokens: int = 300) -> str:
        self.calls += 1
        raise self.exc


class StaticAdapter:
    def __init__(self, claim: dict | None = None, text: str = 'Which input tests that?') -> None:
        self.claim = claim or {
            'claim_text': '',
            'family': 'bounds',
            'predicate': {'name': 'no_index_error', 'params': {}, 'negated': False},
            'domain': {'classes': ['singleton'], 'max_cases': 40, 'seed': 7},
            'confidence': 1.0,
        }
        self.text = text
        self.calls = 0

    async def complete_json(self, system: str, user: str, schema: dict) -> dict:
        self.calls += 1
        return self.claim

    async def complete_text(self, system: str, user: str, max_tokens: int = 300) -> str:
        self.calls += 1
        return self.text


async def test_chain_primary_fails_then_fallback_succeeds() -> None:
    req = httpx.Request('POST', 'https://api.groq.com/openai/v1/chat/completions')
    resp = httpx.Response(503, request=req)
    groq = FailingAdapter(httpx.HTTPStatusError('503', request=req, response=resp))
    gemini = StaticAdapter(text='What happens for an empty list?')
    chain = ChainLLM([('groq', groq), ('gemini', gemini), ('mock', MockLLM())], timeout=2.0)

    parsed = await extract('it never goes out of bounds', chain)
    assert isinstance(parsed, ClaimSpec)
    assert chain.active_provider == 'gemini'
    assert chain.fell_back_to_mock is False
    reply = await chain.complete_text('sys', 'user')
    assert reply == 'What happens for an empty list?'


async def test_chain_both_fail_uses_mock() -> None:
    groq = FailingAdapter(httpx.ReadTimeout('timed out'))
    gemini = FailingAdapter(httpx.ConnectError('offline'))
    chain = ChainLLM([('groq', groq), ('gemini', gemini), ('mock', MockLLM())], timeout=2.0)

    parsed = await extract('it never goes out of bounds', chain)
    assert isinstance(parsed, ClaimSpec)
    assert chain.active_provider == 'mock'
    assert chain.fell_back_to_mock is True


async def test_chain_invalid_json_retries_once_then_falls_back() -> None:
    class BadJsonAdapter:
        def __init__(self) -> None:
            self.prompts: list[str] = []

        async def complete_json(self, system: str, user: str, schema: dict) -> dict:
            self.prompts.append(system)
            return {'not': 'a claim'}

        async def complete_text(self, system: str, user: str, max_tokens: int = 300) -> str:
            return 'ok'

    bad = BadJsonAdapter()
    gemini = StaticAdapter()
    chain = ChainLLM([('groq', bad), ('gemini', gemini), ('mock', MockLLM())], timeout=2.0)
    parsed = await extract('it never goes out of bounds', chain)
    assert isinstance(parsed, ClaimSpec)
    assert len(bad.prompts) == 2
    assert 'Return only a JSON object, no prose, no code fences.' in bad.prompts[1]
    assert chain.active_provider == 'gemini'


async def test_401_falls_back_without_leaking_key_or_crashing(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    secret_key = 'gsk_super_secret_test_key_12345'
    monkeypatch.setenv('LLM_PROVIDER', 'chain')
    monkeypatch.setenv('GROQ_API_KEY', secret_key)
    monkeypatch.setenv('GROQ_MODEL', 'llama-test')
    monkeypatch.setenv('GEMINI_API_KEY', 'gem_secret_67890')
    monkeypatch.setenv('GEMINI_MODEL', 'gemini-test')

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, request=request, json={'error': {'message': f'bad key {secret_key}'}})

    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, 'AsyncClient', lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))

    caplog.set_level(logging.INFO)
    adapter = TypeAdapter(ClientEvent)
    store = EventStore(':memory:')
    try:
        session = Session(load_challenges()['total_off_by_one'], False, store)
        with TestClient(app) as client:
            app.state.sessions[session.id] = session
            event = adapter.validate_python({
                'type': 'learner_message',
                'seq': 1,
                'client_state_version': 0,
                'text': 'it never goes out of bounds',
                'code': session.code,
            })
            emitted = await session.handle(event)
            state_ev = next(e for e in reversed(emitted) if e['type'] == 'state')
            assert state_ev['payload']['provider'] == 'mock'
            assert any(e['type'] == 'error' and e['payload']['code'] == 'provider_fallback' for e in emitted)
            replay = client.get(f'/api/sessions/{session.id}/replay').json()
            serialized = json.dumps([emitted, replay, session.public()])
            assert secret_key not in serialized
            assert 'gem_secret_67890' not in serialized
            assert secret_key not in caplog.text
            assert 'gem_secret_67890' not in caplog.text
    finally:
        store.close()


async def test_leak_guard_blocks_leaking_provider_reply() -> None:
    challenge = load_challenges()['total_off_by_one']
    leaking = StaticAdapter(text=f'Here is the fix:\n```python\n{challenge.reference_fix}\n```')
    chain = ChainLLM([('groq', leaking), ('mock', MockLLM())], timeout=2.0)
    store = EventStore(':memory:')
    try:
        session = Session(challenge, False, store)
        session.llm = chain
        adapter = TypeAdapter(ClientEvent)
        event = adapter.validate_python({
            'type': 'learner_message',
            'seq': 1,
            'client_state_version': 0,
            'text': 'it never goes out of bounds',
            'code': session.code,
        })
        emitted = await session.handle(event)
        ai_ev = next(e for e in emitted if e['type'] == 'ai_message')
        assert challenge.reference_fix not in ai_ev['payload']['text']
        assert '```' not in ai_ev['payload']['text']
    finally:
        store.close()


def test_missing_key_or_model_fails_at_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('LLM_PROVIDER', 'groq')
    monkeypatch.setenv('GROQ_API_KEY', 'gsk_do_not_print_me')
    monkeypatch.delenv('GROQ_MODEL', raising=False)
    with pytest.raises(RuntimeError) as exc:
        validate_llm_config()
    assert 'GROQ_MODEL' in str(exc.value)
    assert 'gsk_do_not_print_me' not in str(exc.value)

    monkeypatch.setenv('LLM_PROVIDER', 'gemini')
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    monkeypatch.setenv('GEMINI_MODEL', 'gemini-2.0-flash')
    with pytest.raises(RuntimeError) as exc2:
        validate_llm_config()
    assert 'GEMINI_API_KEY' in str(exc2.value)


def test_demo_mode_uses_mock_even_when_chain_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('LLM_PROVIDER', 'chain')
    monkeypatch.setenv('GROQ_API_KEY', 'gsk_test')
    monkeypatch.setenv('GROQ_MODEL', 'llama-test')
    llm = get_llm(demo_mode=True)
    assert isinstance(llm, MockLLM)
