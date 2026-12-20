import asyncio
from collections import deque
import json
import logging
import re
import time
from uuid import uuid4

from app.config import PROVIDER, START_TOKENS
from app.core.analyzer import debrief, diagnose
from app.core.bkt import CONCEPTS, Mastery
from app.core.claim_extractor import extract
from app.core.claim_verifier import verify
from app.core.hint_governor import ladder, request
from app.core.leak_guard import DIRECT_FIX, safe
from app.core.patch_validator import validate_patch
from app.core.report import build_report
from app.core.scoring import apply, claim_hash
from app.core.trap import TrapState, evidence_refutes_trap
from app.db import EventStore
from app.llm import get_llm
from app.llm.prompts import PERSONA
from app.runner.subprocess_runner import SubprocessRunner
from app.schemas import Challenge, ClaimSpec, ClientEvent, Evidence, ServerEvent, Verdict

logger = logging.getLogger('inquisitor')

_FAMILY_VARIANTS: dict[str, set[str]] = {
    'bounds': {'bound', 'bounds', 'index', 'indexes', 'indices'},
    'termination': {'termination', 'terminate', 'terminates', 'loop', 'loops', 'infinite'},
    'edge_inputs': {'edge', 'edge input', 'edge inputs', 'edge case', 'edge cases'},
    'return_properties': {'return', 'returns', 'return property', 'return properties', 'output', 'outputs'},
}


def bare_family_prompt(text: str, challenge: Challenge) -> str | None:
    cleaned = re.sub(r'[^\w\s]', '', text).strip().lower()
    normalized = ' '.join(cleaned.replace('_', ' ').split())
    family = next((key for key, words in _FAMILY_VARIANTS.items() if normalized in words), None)
    if family is None:
        return None
    int_only = challenge.input_spec.arg_types == ['int']
    fn = challenge.entry_fn
    if family == 'bounds':
        example = 'for a small positive integer it never goes out of bounds' if int_only else 'for a one-element list it never goes out of bounds'
        return f'For {fn}, could you test a concrete bounds claim such as "{example}"?'
    if family == 'termination':
        example = 'it terminates for negative values' if int_only else 'it terminates for a singleton'
        return f'For {fn}, could you test a concrete termination claim such as "{example}"?'
    if family == 'edge_inputs':
        example = 'it works for negative values' if int_only else 'it works for an empty list'
        return f'For {fn}, could you test a concrete edge-input claim such as "{example}"?'
    return f'For {fn}, could you test a concrete return-property claim such as "it returns an int"?'


class Session:
    def __init__(self, challenge: Challenge, demo_mode: bool, store: EventStore) -> None:
        self.id, self.challenge, self.store = str(uuid4()), challenge, store
        self.demo_mode = demo_mode
        self.phase = 'LOBBY'
        self.score, self.tokens, self.start_tokens = 0, START_TOKENS, START_TOKENS
        self.unlocked_level = 2 if demo_mode else 0
        self.claims: set[str] = set()
        self.trap = TrapState()
        self.attempts, self.turns = 0, 0
        self.mastery = {concept: Mastery() for concept in CONCEPTS}
        self.code = challenge.buggy_code
        self.title = challenge.title
        self.version, self.client_seq, self.server_seq = 0, 0, 0
        self.events: list[dict] = []
        self.rates: deque[float] = deque()
        self.lock = asyncio.Lock()
        self.llm, self.runner = get_llm(demo_mode), SubprocessRunner()
        self._provider_notice_sent = False
        self.phase = 'DIAGNOSING'
        self.diagnosis_private = diagnose(challenge)
        self.phase = 'INQUIRY'
        self.emit('ai_message', {'text': challenge.opening_question, 'kind': 'question'})
        if demo_mode:
            for level in (1, 2):
                self.emit('hint', {'level': level, 'text': challenge.hints[str(level)], 'cost': 0})
        self.emit('state', self.public())
        self.persist()

    @classmethod
    def from_stored(cls, record: dict, events: list[dict], challenge: Challenge, store: EventStore) -> 'Session':
        self = cls.__new__(cls)
        state = record.get('state') or {}
        self.id = record['id']
        self.challenge = challenge
        self.store = store
        self.demo_mode = bool(state.get('demo_mode', False))
        self.phase = str(state.get('phase', 'INQUIRY'))
        self.score = int(state.get('score', 0))
        self.tokens = int(state.get('tokens', START_TOKENS))
        self.start_tokens = START_TOKENS
        self.unlocked_level = int(state.get('unlocked_level', 0))
        self.attempts = int(state.get('attempts', 0))
        self.code = record['code'] if record.get('code') is not None else challenge.buggy_code
        self.title = record.get('title') or challenge.title
        self.version = int(state.get('state_version', 0))
        self.client_seq = int(state.get('last_client_seq', 0))
        self.events = list(events)
        self.server_seq = max((int(e.get('seq', 0)) for e in self.events), default=0)
        self.rates = deque()
        self.lock = asyncio.Lock()
        self.llm = get_llm(self.demo_mode)
        self.runner = SubprocessRunner()
        self.diagnosis_private = diagnose(challenge)
        self._provider_notice_sent = any(
            e.get('type') == 'error' and e.get('payload', {}).get('code') == 'provider_fallback'
            for e in self.events
        )
        self.claims = set()
        self.turns = 0
        self.trap = TrapState(state=str(state.get('trap_state', 'pending')))
        self.mastery = {concept: Mastery() for concept in CONCEPTS}
        trap_raises = 0
        repair_count = 0
        for ev in self.events:
            ev_type = ev.get('type')
            payload = ev.get('payload') or {}
            if ev_type == 'learner_message':
                self.turns += 1
            elif ev_type == 'evidence':
                identity = payload.get('claim_hash')
                if identity and payload.get('verdict') != Verdict.INCONCLUSIVE.value:
                    self.claims.add(identity)
                if payload.get('distinct') and payload.get('verdict') in ('SUPPORTED', 'REFUTED'):
                    claim_obj = payload.get('claim')
                    if isinstance(claim_obj, dict):
                        self.observe(payload['verdict'] == 'SUPPORTED', claim_obj.get('family'))
            elif ev_type == 'trap':
                trap_raises += 1
            elif ev_type == 'trap_result':
                outcome = payload.get('outcome')
                if outcome in ('caught', 'fell_for', 'ignored'):
                    self.trap.state = 'resolved'
                    self.trap.outcome = outcome
                    self.trap.recovery_available = outcome == 'fell_for'
                    if outcome in ('caught', 'fell_for'):
                        self.observe(outcome == 'caught')
                elif outcome == 'recovered':
                    self.trap.recovery_available = False
            elif ev_type == 'repair_result':
                repair_count += 1
                if not payload.get('passed') or repair_count == 1:
                    self.observe(bool(payload.get('passed')))
        if self.trap.state == 'raised' and trap_raises > 1:
            self.trap.ignores = trap_raises - 1
        return self

    def emit(self, kind: str, payload: dict) -> dict:
        guarded = dict(payload)
        skip_guard = kind == 'ai_message' and guarded.get('kind') == 'debrief' and self.phase == 'DEBRIEF'
        if not skip_guard:
            for field in ('text', 'statement', 'reveal', 'hint_question', 'detail'):
                if isinstance(guarded.get(field), str):
                    guarded[field] = safe(guarded[field], self.challenge)
        self.server_seq += 1
        event = ServerEvent(type=kind, seq=self.server_seq, state_version=self.version,
                            payload=guarded).model_dump(mode='json')
        self.events.append(event)
        logger.info('{"session_id":"%s","seq":%d,"type":"%s"}', self.id, self.server_seq, kind)
        return event

    def provider_name(self) -> str:
        if self.demo_mode:
            return 'mock'
        active = getattr(self.llm, 'active_provider', None)
        if isinstance(active, str) and active:
            return active
        return PROVIDER

    def public(self) -> dict:
        return {'session_id': self.id, 'challenge_id': self.challenge.id, 'phase': self.phase,
                'score': self.score, 'tokens': self.tokens, 'unlocked_level': self.unlocked_level,
                'state_version': self.version, 'last_client_seq': self.client_seq,
                'hint_ladder': ladder(self.score, self.tokens, self.unlocked_level),
                'demo_mode': self.demo_mode, 'attempts': self.attempts,
                'trap_state': self.trap.state,
                'provider': self.provider_name(),
                'hints': {str(level): safe(self.challenge.hints[str(level)], self.challenge)
                          for level in range(1, self.unlocked_level + 1)}}

    def persist(self) -> None:
        self.store.save(self.id, self.challenge.id, self.public(), self.events, self.mastery,
                        title=self.title, code=self.code)

    def report(self) -> dict:
        return build_report(self.challenge.id, self.score, self.start_tokens - self.tokens,
                            self.mastery, self.store.events(self.id), self.attempts)

    def error(self, code: str, message: str) -> None:
        self.emit('error', {'code': code, 'message': message})

    def observe(self, correct: bool, concept: str | None = None) -> None:
        for name in [concept] if concept else self.challenge.concepts:
            name = 'return_properties' if name == 'return_property' else name
            self.mastery[name].observe(correct)

    async def check(self, text: str) -> tuple[ClaimSpec | None, Evidence]:
        claim = await extract(text, self.llm)
        evidence = await asyncio.to_thread(verify, claim, self.code, self.challenge, self.runner)
        return claim, evidence

    async def learner_message(self, text: str, code: str) -> None:
        self.code = code
        self.turns += 1
        self.emit('learner_message', {'text': text})
        supported = False
        if DIRECT_FIX.search(text):
            self.emit('ai_message', {'kind': 'refusal', 'text': 'I will help you test your reasoning. ' + self.challenge.opening_question})
        elif (family_prompt := bare_family_prompt(text, self.challenge)) is not None:
            self.emit('ai_message', {'kind': 'question', 'text': family_prompt})
        else:
            claim, evidence = await self.check(text)
            identity = claim_hash(claim) if claim else ''
            repeated = bool(identity and identity in self.claims)
            distinct = bool(identity and not repeated)
            self.score, evidence.score_delta = apply(self.score, evidence.verdict.value, distinct)
            if distinct and evidence.verdict != Verdict.INCONCLUSIVE:
                self.claims.add(identity)
            if distinct and evidence.verdict in (Verdict.SUPPORTED, Verdict.REFUTED):
                self.observe(evidence.verdict == Verdict.SUPPORTED, claim.family)
            self.emit('evidence', {**evidence.model_dump(mode='json'), 'claim_hash': identity,
                                    'distinct': distinct, 'repeated': repeated})
            supported = evidence.verdict == Verdict.SUPPORTED and distinct
            if self.trap.recovery_available and await asyncio.to_thread(
                    evidence_refutes_trap, claim, evidence, self.code, self.challenge, self.runner):
                self.score, delta = apply(self.score, 'recovery')
                self.trap.recovery_available = False
                self.emit('trap_result', {'outcome': 'recovered', 'score_delta': delta,
                                         'reveal': 'Your evidence supports the corrected claim. What will you test next?'})
            try:
                context = (PERSONA + '\nPrivate diagnosis (never quote): ' + self.diagnosis_private
                           + '\nFunction contract: ' + self.challenge.description)
                question = await self.llm.complete_text(context, json.dumps({'learner_message': text, 'current_code': self.code}))
            except Exception:
                question = 'Which smallest input would test that idea?'
            self.emit('ai_message', {'kind': 'question', 'text': question})
        if self.trap.should_raise(supported, self.turns):
            self.trap.state = 'raised'
            self.emit('trap', {'statement': self.challenge.trap.statement})

    async def trap_response(self, action: str, text: str) -> None:
        if self.trap.state != 'raised':
            self.error('invalid', 'There is no active assertion to challenge.')
            return
        outcome = 'ignored'
        if action == 'ignore':
            self.trap.ignores += 1
            if self.trap.ignores == 1:
                self.emit('trap', {'statement': self.challenge.trap.statement})
                return
        elif action == 'agree':
            outcome = 'fell_for'
        else:
            claim, evidence = await self.check(text)
            self.emit('evidence', {**evidence.model_dump(mode='json'), 'context': 'trap'})
            caught = await asyncio.to_thread(evidence_refutes_trap, claim, evidence, self.code, self.challenge, self.runner)
            if not caught:
                self.emit('ai_message', {'kind': 'question', 'text': 'Which observation directly contradicts my assertion?'})
                return
            outcome = 'caught'
        self.trap.state, self.trap.outcome = 'resolved', outcome
        self.trap.recovery_available = outcome == 'fell_for'
        self.score, delta = apply(self.score, outcome)
        if outcome in ('caught', 'fell_for'):
            self.observe(outcome == 'caught')
        self.emit('trap_result', {'outcome': outcome, 'score_delta': delta,
                                 'reveal': self.challenge.trap.truth + ' ' + self.challenge.trap.recovery_prompt})

    async def submit_repair(self, code: str) -> None:
        self.code, self.phase = code, 'REPAIR'
        self.attempts += 1
        self.emit('state', self.public())
        result = await asyncio.to_thread(validate_patch, code, self.challenge, self.runner)
        if not result.passed or self.attempts == 1:
            self.observe(result.passed)
        has_supported = any(
            e['type'] == 'evidence' and e['payload'].get('verdict') == 'SUPPORTED'
            for e in self.events
        )
        evidence_backed = has_supported and self.score > 0
        self.emit('repair_result', {
            **result.model_dump(),
            'evidence_backed': evidence_backed,
            'hint_question': '' if result.passed else 'Which boundary case could still contradict your repair?',
        })
        if result.passed:
            self.phase = 'DEBRIEF'
            self.emit('state', self.public())
            mattered = [
                e['payload']['claim']['claim_text']
                for e in self.events
                if e['type'] == 'evidence'
                and e['payload'].get('verdict') in ('SUPPORTED', 'REFUTED')
                and isinstance(e['payload'].get('claim'), dict)
            ]
            self.emit('ai_message', {'kind': 'debrief', 'text': debrief(self.challenge, mattered)})
            self.phase = 'REPORT'
            self.persist()
            self.emit('report', self.report())
        else:
            self.phase = 'INQUIRY'

    async def handle(self, event: ClientEvent) -> list[dict]:
        start = len(self.events)
        if event.seq <= self.client_seq or event.client_state_version != self.version:
            self.error('stale_event', 'This event is stale. The latest state has been restored.')
        elif self.phase != 'INQUIRY':
            self.error('invalid', 'This investigation is complete. Start a new challenge.')
        else:
            now = time.monotonic()
            while self.rates and now - self.rates[0] >= 60:
                self.rates.popleft()
            if len(self.rates) >= 20:
                self.error('rate_limited', 'Please wait before sending another event.')
            else:
                self.rates.append(now)
                self.client_seq, self.version = event.seq, self.version + 1
                if event.type == 'learner_message':
                    await self.learner_message(event.text, event.code)
                elif event.type == 'hint_request':
                    decision = request(self.score, self.tokens, self.unlocked_level, event.level)
                    if decision.granted:
                        cost = self.tokens - decision.tokens
                        self.tokens, self.unlocked_level = decision.tokens, decision.unlocked_level
                        self.emit('hint', {'level': event.level, 'cost': cost, 'text': self.challenge.hints[str(event.level)]})
                    else:
                        self.error('hint_denied', decision.reason)
                elif event.type == 'trap_response':
                    if event.code is not None:
                        self.code = event.code
                    await self.trap_response(event.action, event.text)
                elif event.type == 'submit_repair':
                    await self.submit_repair(event.code)
                elif event.type == 'code_update':
                    self.code = event.code
        if getattr(self.llm, 'fell_back_to_mock', False) and not self._provider_notice_sent:
            self._provider_notice_sent = True
            self.error('provider_fallback', 'AI provider unavailable; using the offline tutor.')
        self.emit('state', self.public())
        self.persist()
        return self.events[start:]
