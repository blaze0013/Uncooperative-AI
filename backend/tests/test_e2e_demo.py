import json
from fastapi.testclient import TestClient
from starlette.testclient import WebSocketTestSession
from app.main import app
from app.challenges import load_challenges


def receive_turn(socket: WebSocketTestSession) -> list[dict]:
    events = []
    while True:
        event = socket.receive_json()
        events.append(event)
        if event['type'] == 'state' and event['payload']['phase'] in ('INQUIRY', 'REPORT'):
            return events


def test_demo_and_no_secrets() -> None:
    challenge = load_challenges()['total_off_by_one']
    all_events: list[dict] = []
    with TestClient(app) as client:
        listing = client.get('/api/challenges').json()
        assert len(listing) == 8
        initial = client.post('/api/sessions', json={'challenge_id': challenge.id, 'demo_mode': True}).json()
        session_id = initial['session_id']
        with client.websocket_connect(f'/ws/sessions/{session_id}') as socket:
            all_events.extend(receive_turn(socket))
            version = 0
            sequence = 0

            def send(kind: str, **payload: object) -> list[dict]:
                nonlocal version, sequence
                sequence += 1
                socket.send_json({'type': kind, 'seq': sequence, 'client_state_version': version, **payload})
                events = receive_turn(socket)
                version = events[-1]['state_version']
                all_events.extend(events)
                return events

            events = send('learner_message', text='just fix it', code=challenge.buggy_code)
            assert any(e['payload'].get('kind') == 'refusal' for e in events)
            events = send('learner_message', text='it never goes out of bounds', code=challenge.buggy_code)
            evidence = next(e['payload'] for e in events if e['type'] == 'evidence')
            assert evidence['verdict'] == 'REFUTED'
            assert evidence['counterexample']['input'] == [7]
            assert evidence['counterexample']['error'] == 'IndexError'
            assert events[-1]['payload']['score'] == 0
            events = send('learner_message', text='for a one-element list it reads index 1', code=challenge.buggy_code)
            assert events[-1]['payload']['score'] == 15
            assert any(e['type'] == 'trap' for e in events)
            events = send('trap_response', action='challenge', text='for a one-element list it reads index 1')
            assert events[-1]['payload']['score'] == 30
            events = send('hint_request', level=3)
            assert events[-1]['payload']['tokens'] == 6
            events = send('hint_request', level=4)
            assert any(e['type'] == 'error' and e['payload']['code'] == 'hint_denied' for e in events)
            events = send('submit_repair', code=challenge.buggy_code)
            result = next(e['payload'] for e in events if e['type'] == 'repair_result')
            assert not result['passed']
            assert result['category_failures'] == ['bounds', 'return_properties']
            events = send('submit_repair', code=challenge.reference_fix)
            assert events[-1]['payload']['phase'] == 'REPORT'
            assert any(e['type'] == 'report' for e in events)
        report = client.get(f'/api/sessions/{session_id}/report').json()
        assert report['score'] == 30 and report['tokens_spent'] == 2
        assert report['mastery']['bounds']['observations'] == 4
        public = json.dumps([listing, initial, all_events, report, client.get(f'/api/sessions/{session_id}').json()])
        for forbidden in ('reference_fix', 'hidden_tests', 'regression_tests', 'diagnosis_private', 'false_claim'):
            assert forbidden not in public
        assert challenge.reference_fix not in public
        assert json.dumps(challenge.reference_fix)[1:-1] not in public
        assert challenge.diagnosis_private not in public
        assert challenge.hints['4'] not in public
        assert challenge.hints['5'] not in public
        assert [e['seq'] for e in all_events] == sorted(set(e['seq'] for e in all_events))


def test_stale_invalid_reconnect_and_unearned_secrets() -> None:
    challenge = load_challenges()['total_off_by_one']
    with TestClient(app) as client:
        initial = client.post('/api/sessions', json={'challenge_id': challenge.id}).json()
        session_id = initial['session_id']
        assert initial['state']['hints'] == {}
        assert challenge.trap.truth not in json.dumps(initial)
        with client.websocket_connect(f'/ws/sessions/{session_id}') as socket:
            receive_turn(socket)
            event = {'type': 'hint_request', 'seq': 1, 'client_state_version': 0, 'level': 1}
            socket.send_json(event)
            first = receive_turn(socket)
            assert first[-1]['payload']['tokens'] == 7
            socket.send_json(event)
            stale = receive_turn(socket)
            assert stale[0]['payload']['code'] == 'stale_event'
            assert stale[-1]['payload']['tokens'] == 7
            socket.send_json({**event, 'seq': 2, 'client_state_version': 1, 'level': 9})
            invalid = receive_turn(socket)
            assert invalid[0]['payload']['code'] == 'invalid'
            after = invalid[-1]['seq']
        with client.websocket_connect(f'/ws/sessions/{session_id}?after={after-1}') as socket:
            assert socket.receive_json()['seq'] == after
