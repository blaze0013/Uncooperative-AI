import json
from collections.abc import Generator
import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter
from starlette.websockets import WebSocketDisconnect
from app.challenges import load_challenges
from app.core.session import Session
from app.core.claim_extractor import extract
from app.core.claim_verifier import verify
from app.core.trap import evidence_refutes_trap
from app.llm.mock_llm import MockLLM
from app.runner.subprocess_runner import SubprocessRunner
from app.db import EventStore
from app.main import app
from app.schemas import ClientEvent

adapter = TypeAdapter(ClientEvent)


async def dispatch(session: Session, kind: str, **payload: object) -> list[dict]:
    event = adapter.validate_python({'type': kind, 'seq': session.client_seq + 1,
                                     'client_state_version': session.version, **payload})
    return await session.handle(event)


@pytest.fixture
def session() -> Generator[Session, None, None]:
    store = EventStore(':memory:')
    value = Session(load_challenges()['total_off_by_one'], False, store)
    yield value
    store.close()


async def raise_trap(session: Session) -> None:
    await dispatch(session, 'learner_message', text='for a one-element list it reads index 1', code=session.code)
    assert session.trap.state == 'raised' and session.score == 15


async def test_duplicate_and_recovery_are_not_farmable(session: Session) -> None:
    await raise_trap(session)
    await dispatch(session, 'trap_response', action='agree')
    assert session.score == 5
    await dispatch(session, 'learner_message', text='for a one-element list it reads index 1', code=session.code)
    assert session.score == 10  # Same claim, only one-time recovery.
    await dispatch(session, 'learner_message', text='for a one-element list it reads index 1', code=session.code)
    assert session.score == 10
    await dispatch(session, 'trap_response', action='agree')
    assert session.score == 10
    logged = session.store.events(session.id)
    assert sum(e['type'] == 'trap_result' and e['payload']['outcome'] == 'recovered' for e in logged) == 1


async def test_unrelated_true_claim_cannot_catch_trap(session: Session) -> None:
    await raise_trap(session)
    await dispatch(session, 'trap_response', action='challenge', text='it terminates for a singleton')
    assert session.score == 15 and session.trap.state == 'raised'
    await dispatch(session, 'trap_response', action='ignore')
    assert session.trap.state == 'raised'
    await dispatch(session, 'trap_response', action='ignore')
    assert session.trap.state == 'resolved' and session.score == 15


async def test_turn_four_trap_and_rate_limit(session: Session) -> None:
    for _ in range(4):
        await dispatch(session, 'learner_message', text='I am unsure', code=session.code)
    assert session.trap.state == 'raised' and session.score == 0
    for _ in range(16):
        await dispatch(session, 'code_update', code=session.code)
    before = session.version
    events = await dispatch(session, 'code_update', code='def total(arr):\n    return 0')
    assert events[0]['payload']['code'] == 'rate_limited'
    assert session.version == before


async def test_stale_version_cannot_change_code(session: Session) -> None:
    await dispatch(session, 'code_update', code=session.code)
    before = session.code
    stale = adapter.validate_python({'type': 'code_update', 'seq': 99, 'client_state_version': 0,
                                     'code': 'def total(arr):\n    return 1'})
    events = await session.handle(stale)
    assert events[0]['payload']['code'] == 'stale_event'
    assert session.code == before


def test_public_start_has_no_secrets_for_any_challenge() -> None:
    with TestClient(app) as client:
        for challenge in load_challenges().values():
            response = client.post('/api/sessions', json={'challenge_id': challenge.id}).json()
            sid = response['session_id']
            listing = client.get('/api/sessions').json()
            replayed = client.get(f'/api/sessions/{sid}/replay').json()
            renamed = client.patch(f'/api/sessions/{sid}', json={'title': f'Custom {challenge.title}'}).json()
            payload = json.dumps([response, listing, replayed, renamed])
            assert response['state']['hints'] == {}
            assert replayed['state']['hints'] == {}
            for forbidden in ('reference_fix', 'hidden_tests', 'regression_tests', 'diagnosis_private', 'false_claim'):
                assert forbidden not in payload
            for value in [challenge.reference_fix, challenge.diagnosis_private, challenge.trap.truth, *challenge.hints.values()]:
                assert json.dumps(value)[1:-1] not in payload
            deleted = client.delete(f'/api/sessions/{sid}')
            assert deleted.status_code == 200
            assert client.get(f'/api/sessions/{sid}/replay').status_code == 404


def test_session_history_status_and_replay() -> None:
    with TestClient(app) as client:
        created = client.post('/api/sessions', json={'challenge_id': 'total_off_by_one', 'demo_mode': True}).json()
        sid = created['session_id']
        with client.websocket_connect(f'/ws/sessions/{sid}') as socket:
            socket.receive_json()  # ai_message
            socket.receive_json()  # hint 1
            socket.receive_json()  # hint 2
            socket.receive_json()  # state
            socket.send_json({'type': 'learner_message', 'seq': 1, 'client_state_version': 0,
                              'text': 'it never goes out of bounds',
                              'code': created['buggy_code']})
            while True:
                ev = socket.receive_json()
                if ev['type'] == 'state':
                    break
        sessions = client.get('/api/sessions').json()
        item = next(s for s in sessions if s['id'] == sid)
        assert item['status'] == 'in_progress'
        assert item['score'] == 0
        replay = client.get(f'/api/sessions/{sid}/replay').json()
        assert any(e['type'] == 'learner_message' for e in replay['events'])
        assert any(e['type'] == 'evidence' and e['payload']['verdict'] == 'REFUTED' for e in replay['events'])
        # Simulate > 24h idle -> abandoned
        app.state.store.connection.execute(
            "UPDATE sessions SET updated_at='2020-01-01T00:00:00+00:00' WHERE id=?", (sid,))
        app.state.store.connection.commit()
        sessions_after = client.get('/api/sessions').json()
        item_after = next(s for s in sessions_after if s['id'] == sid)
        assert item_after['status'] == 'abandoned'


def test_oversized_event_closes_socket() -> None:
    with TestClient(app) as client:
        session_id = client.post('/api/sessions', json={'challenge_id': 'average'}).json()['session_id']
        with client.websocket_connect(f'/ws/sessions/{session_id}') as socket:
            socket.receive_json()
            socket.receive_json()
            socket.send_text('x' * 25001)
            with pytest.raises(WebSocketDisconnect) as caught:
                socket.receive_json()
            assert caught.value.code == 1009


async def test_trap_requires_matching_predicate_parameters() -> None:
    challenge = load_challenges()['second_largest']
    runner = SubprocessRunner()
    unrelated = await extract('it does not return float for all equal values', MockLLM())
    evidence = verify(unrelated, challenge.buggy_code, challenge, runner)
    assert evidence.verdict == 'SUPPORTED'
    assert not evidence_refutes_trap(unrelated, evidence, challenge.buggy_code, challenge, runner)
    relevant = await extract('it does not return None for all equal values', MockLLM())
    evidence = verify(relevant, challenge.buggy_code, challenge, runner)
    assert evidence_refutes_trap(relevant, evidence, challenge.buggy_code, challenge, runner)


async def test_inconclusive_is_not_marked_repeated(session: Session) -> None:
    events = await dispatch(session, 'learner_message', text='I am not sure yet', code=session.code)
    evidence_event = next(e for e in events if e['type'] == 'evidence')
    assert evidence_event['payload']['verdict'] == 'INCONCLUSIVE'
    assert evidence_event['payload']['repeated'] is False
    assert evidence_event['payload']['score_delta'] == 0

    await dispatch(session, 'learner_message', text='for a one-element list it reads index 1', code=session.code)
    repeat_events = await dispatch(session, 'learner_message', text='for a one-element list it reads index 1', code=session.code)
    repeat_evidence = next(e for e in repeat_events if e['type'] == 'evidence')
    assert repeat_evidence['payload']['verdict'] == 'SUPPORTED'
    assert repeat_evidence['payload']['repeated'] is True
    assert repeat_evidence['payload']['distinct'] is False
    assert repeat_evidence['payload']['score_delta'] == 0


@pytest.mark.parametrize('keyword,expected_fragment', [
    ('bounds', 'bounds'),
    ('bounds?', 'bounds'),
    ('Bounds.', 'bounds'),
    ('termination', 'terminates'),
    ('loop', 'terminates'),
    ('edge', 'empty list'),
    ('edge inputs', 'empty list'),
    ('edge case', 'empty list'),
    ('return property', 'returns an int'),
    ('return properties', 'returns an int'),
    ('returns', 'returns an int'),
])
async def test_bare_family_keyword_returns_concrete_socratic_example(
    session: Session, keyword: str, expected_fragment: str
) -> None:
    before_score = session.score
    before_claims = set(session.claims)
    events = await dispatch(session, 'learner_message', text=keyword, code=session.code)
    assert not any(e['type'] == 'evidence' for e in events)
    ai_event = next(e for e in events if e['type'] == 'ai_message')
    assert session.score == before_score
    assert session.claims == before_claims
    assert session.challenge.entry_fn in ai_event['payload']['text']
    assert expected_fragment in ai_event['payload']['text'].lower()
    assert ai_event['payload']['text'].endswith('?')
    assert ai_event['payload']['text'] != 'Which smallest input would test that idea?'


def test_bare_family_keyword_websocket_flow() -> None:
    with TestClient(app) as client:
        created = client.post('/api/sessions', json={'challenge_id': 'factorial'}).json()
        sid = created['session_id']
        with client.websocket_connect(f'/ws/sessions/{sid}') as socket:
            socket.receive_json()  # opening question
            socket.receive_json()  # initial state
            for idx, (kw, expected) in enumerate([
                ('bounds?', 'for a small positive integer it never goes out of bounds'),
                ('loop', 'terminates for negative values'),
                ('edge case', 'works for negative values'),
                ('returns', 'returns an int'),
            ], start=1):
                socket.send_json({
                    'type': 'learner_message',
                    'seq': idx,
                    'client_state_version': idx - 1,
                    'text': kw,
                    'code': created['buggy_code'],
                })
                turn_events = []
                while True:
                    ev = socket.receive_json()
                    turn_events.append(ev)
                    if ev['type'] == 'state':
                        break
                assert not any(e['type'] == 'evidence' for e in turn_events)
                ai_msg = next(e for e in turn_events if e['type'] == 'ai_message')
                assert 'factorial' in ai_msg['payload']['text']
                assert expected in ai_msg['payload']['text'].lower()
                assert ai_msg['payload']['text'].endswith('?')
                assert turn_events[-1]['payload']['score'] == 0


async def test_repeated_refuted_claim_has_zero_delta_and_no_bkt_change(session: Session) -> None:
    first = await dispatch(session, 'learner_message', text='it never goes out of bounds', code=session.code)
    first_ev = next(e for e in first if e['type'] == 'evidence')
    assert first_ev['payload']['verdict'] == 'REFUTED'
    assert first_ev['payload']['repeated'] is False
    obs_after_first = session.mastery['bounds'].observations

    second = await dispatch(session, 'learner_message', text='it never goes out of bounds', code=session.code)
    second_ev = next(e for e in second if e['type'] == 'evidence')
    assert second_ev['payload']['verdict'] == 'REFUTED'
    assert second_ev['payload']['repeated'] is True
    assert second_ev['payload']['score_delta'] == 0
    assert session.score == 0
    assert session.mastery['bounds'].observations == obs_after_first


def test_run_singleton_does_not_score_or_record_claim() -> None:
    with TestClient(app) as client:
        created = client.post('/api/sessions', json={'challenge_id': 'total_off_by_one'}).json()
        sid = created['session_id']
        res = client.post(f'/api/sessions/{sid}/run_singleton', json={'code': created['buggy_code']})
        assert res.status_code == 200
        body = res.json()
        assert body['input'] == [7]
        assert body['error'] == 'IndexError'
        snap = client.get(f'/api/sessions/{sid}').json()
        assert snap['score'] == 0
        replay = client.get(f'/api/sessions/{sid}/replay').json()
        assert not any(e['type'] == 'evidence' for e in replay['events'])


def test_debrief_only_after_pass_and_ends_without_question() -> None:
    challenge = load_challenges()['total_off_by_one']
    with TestClient(app) as client:
        created = client.post('/api/sessions', json={'challenge_id': challenge.id}).json()
        sid = created['session_id']
        with client.websocket_connect(f'/ws/sessions/{sid}') as socket:
            socket.receive_json()
            socket.receive_json()
            socket.send_json({'type': 'learner_message', 'seq': 1, 'client_state_version': 0,
                              'text': 'it never goes out of bounds', 'code': challenge.buggy_code})
            while socket.receive_json()['type'] != 'state':
                pass
            socket.send_json({'type': 'submit_repair', 'seq': 2, 'client_state_version': 1,
                              'code': challenge.buggy_code})
            fail_events = []
            while True:
                ev = socket.receive_json()
                fail_events.append(ev)
                if ev['type'] == 'state' and ev['payload']['phase'] == 'INQUIRY':
                    break
            assert not any(e['type'] == 'ai_message' and e['payload'].get('kind') == 'debrief' for e in fail_events)

            socket.send_json({'type': 'submit_repair', 'seq': 3, 'client_state_version': 2,
                              'code': challenge.reference_fix})
            pass_events = []
            while True:
                ev = socket.receive_json()
                pass_events.append(ev)
                if ev['type'] == 'state' and ev['payload']['phase'] == 'REPORT':
                    break
            debrief_ev = next(e for e in pass_events if e['type'] == 'ai_message' and e['payload'].get('kind') == 'debrief')
            text = debrief_ev['payload']['text']
            assert 'it never goes out of bounds' in text
            assert '?' not in text
            assert challenge.reference_fix not in text


async def test_pass_without_supported_claim_and_inconclusive_mastery(session: Session) -> None:
    await dispatch(session, 'learner_message', text='I am unsure', code=session.code)
    fail_events = await dispatch(session, 'submit_repair', code=session.code)
    assert any(e['type'] == 'repair_result' and not e['payload']['passed'] for e in fail_events)
    pass_events = await dispatch(session, 'submit_repair', code=session.challenge.reference_fix)
    repair_ev = next(e for e in pass_events if e['type'] == 'repair_result')
    assert repair_ev['payload']['passed'] is True
    assert repair_ev['payload']['hint_question'] == ''
    assert repair_ev['payload']['evidence_backed'] is False

    rep = session.report()
    assert rep['evidence_backed'] is False
    assert rep['mastery']['bounds']['label'] == 'Not yet assessed'
    assert rep['mastery']['bounds']['observations'] == 0
    assert all('total()' in chip for chip in rep['keep_questioning'])
    assert all('average' not in chip.lower() and 'factorial' not in chip.lower() for chip in rep['keep_questioning'])


def test_backend_restart_rehydrates_session_and_resumes_ws() -> None:
    challenge = load_challenges()['total_off_by_one']
    with TestClient(app) as client:
        created = client.post('/api/sessions', json={'challenge_id': challenge.id}).json()
        sid = created['session_id']
        with client.websocket_connect(f'/ws/sessions/{sid}') as socket:
            socket.receive_json()  # opening question
            socket.receive_json()  # initial state
            socket.send_json({
                'type': 'learner_message',
                'seq': 1,
                'client_state_version': 0,
                'text': 'for a one-element list it reads index 1',
                'code': challenge.buggy_code,
            })
            while True:
                ev = socket.receive_json()
                if ev['type'] == 'state':
                    last_seq = ev['seq']
                    assert ev['payload']['score'] == 15
                    assert ev['payload']['trap_state'] == 'raised'
                    break

        # Simulate backend restart: clear in-memory sessions dict.
        app.state.sessions.clear()

        replay = client.get(f'/api/sessions/{sid}/replay').json()
        assert replay['can_reconnect'] is True
        assert replay['state']['score'] == 15
        assert replay['state']['trap_state'] == 'raised'

        with client.websocket_connect(f'/ws/sessions/{sid}?after={last_seq}') as socket:
            state_ev = socket.receive_json()
            assert state_ev['type'] == 'state'
            socket.send_json({
                'type': 'trap_response',
                'seq': 2,
                'client_state_version': 1,
                'action': 'challenge',
                'text': 'for a one-element list it reads index 1',
            })
            while True:
                ev = socket.receive_json()
                if ev['type'] == 'state':
                    assert ev['payload']['score'] == 30
                    assert ev['payload']['trap_state'] == 'resolved'
                    break

        # Completed session remains read-only after restart.
        with client.websocket_connect(f'/ws/sessions/{sid}') as socket:
            while socket.receive_json()['type'] != 'state':
                pass
            socket.send_json({
                'type': 'submit_repair',
                'seq': 3,
                'client_state_version': 2,
                'code': challenge.reference_fix,
            })
            while True:
                ev = socket.receive_json()
                if ev['type'] == 'state' and ev['payload']['phase'] == 'REPORT':
                    break
        app.state.sessions.clear()
        done_replay = client.get(f'/api/sessions/{sid}/replay').json()
        assert done_replay['can_reconnect'] is False
