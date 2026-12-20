from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Request
from app.challenges import load_challenges
from app.core.domains import build_cases
from app.core.leak_guard import safe
from app.core.session import Session
from app.runner.base import RunRequest
from app.runner.subprocess_runner import SubprocessRunner
from app.schemas import CreateSession, Domain, RenameSession, RunSingletonRequest

router = APIRouter(prefix='/api')


def _parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _derive_status(state: dict, updated_at: str | None) -> str:
    if state.get('phase') in ('DEBRIEF', 'REPORT'):
        return 'solved'
    dt = _parse_ts(updated_at)
    if dt and (datetime.now(timezone.utc) - dt).total_seconds() > 86400:
        return 'abandoned'
    return 'in_progress'


def rehydrate_session(app: object, session_id: str) -> Session | None:
    sessions = app.state.sessions  # type: ignore[attr-defined]
    existing = sessions.get(session_id)
    if existing:
        return existing
    if len(sessions) >= 500:
        return None
    store = app.state.store  # type: ignore[attr-defined]
    record = store.get_session(session_id)
    if not record:
        return None
    challenge = load_challenges().get(record['challenge_id'])
    if not challenge:
        return None
    events = store.events(session_id)
    session = Session.from_stored(record, events, challenge, store)
    sessions[session.id] = session
    return session


def get_session(request: Request, session_id: str) -> Session:
    session = rehydrate_session(request.app, session_id)
    if not session:
        raise HTTPException(404, 'Session not found; start a new investigation.')
    return session


@router.get('/challenges')
def challenges() -> list[dict]:
    return [{key: getattr(c, key) for key in ('id', 'title', 'difficulty', 'concepts', 'description')}
            for c in load_challenges().values()]


@router.get('/sessions')
def list_sessions(request: Request) -> list[dict]:
    catalog = load_challenges()
    rows = request.app.state.store.list_sessions()
    result = []
    for row in rows:
        challenge = catalog.get(row['challenge_id'])
        state = row['state']
        result.append({
            'id': row['id'],
            'challenge_id': row['challenge_id'],
            'title': row['title'] or (challenge.title if challenge else row['challenge_id']),
            'status': _derive_status(state, row['updated_at']),
            'score': int(state.get('score', 0)),
            'concepts': challenge.concepts if challenge else [],
            'updated_at': row['updated_at'],
        })
    return result


@router.post('/sessions', status_code=201)
def create_session(body: CreateSession, request: Request) -> dict:
    challenge = load_challenges().get(body.challenge_id)
    if not challenge:
        raise HTTPException(404, 'Challenge not found.')
    if body.demo_mode and challenge.id != 'total_off_by_one':
        raise HTTPException(422, 'Demo mode uses Sum of a list.')
    if len(request.app.state.sessions) >= 500:
        raise HTTPException(429, 'Prototype session capacity reached.')
    session = Session(challenge, body.demo_mode, request.app.state.store)
    request.app.state.sessions[session.id] = session
    return {'session_id': session.id, 'buggy_code': challenge.buggy_code, 'entry_fn': challenge.entry_fn,
            'prompt': safe(challenge.opening_question, challenge), 'state': session.public()}


@router.get('/sessions/{session_id}')
def snapshot(session_id: str, request: Request) -> dict:
    return get_session(request, session_id).public()


@router.get('/sessions/{session_id}/replay')
def replay(session_id: str, request: Request) -> dict:
    record = request.app.state.store.get_session(session_id)
    if not record:
        raise HTTPException(404, 'Session not found; start a new investigation.')
    catalog = load_challenges()
    challenge = catalog.get(record['challenge_id'])
    state = record['state']
    events = request.app.state.store.events(session_id)
    report_payload = next((e['payload'] for e in reversed(events) if e['type'] == 'report'), None)
    status = _derive_status(state, record['updated_at'])
    if state.get('phase') == 'INQUIRY':
        rehydrate_session(request.app, session_id)
    can_reconnect = session_id in request.app.state.sessions and state.get('phase') == 'INQUIRY'
    return {
        'session_id': record['id'],
        'challenge_id': record['challenge_id'],
        'title': record['title'] or (challenge.title if challenge else record['challenge_id']),
        'status': status,
        'entry_fn': challenge.entry_fn if challenge else 'solution',
        'code': record['code'] if record['code'] is not None else (challenge.buggy_code if challenge else ''),
        'state': state,
        'events': events,
        'report': report_payload,
        'can_reconnect': can_reconnect,
    }


@router.patch('/sessions/{session_id}')
def rename_session(session_id: str, body: RenameSession, request: Request) -> dict:
    title = body.title.strip()
    if not title:
        raise HTTPException(422, 'Title cannot be empty.')
    updated = request.app.state.store.rename_session(session_id, title)
    if not updated:
        raise HTTPException(404, 'Session not found.')
    live = request.app.state.sessions.get(session_id)
    if live:
        live.title = title
    return {'id': session_id, 'title': title}


@router.delete('/sessions/{session_id}')
def delete_session(session_id: str, request: Request) -> dict:
    deleted = request.app.state.store.delete_session(session_id)
    request.app.state.sessions.pop(session_id, None)
    if not deleted:
        raise HTTPException(404, 'Session not found.')
    return {'deleted': True, 'id': session_id}


@router.get('/sessions/{session_id}/report')
def report(session_id: str, request: Request) -> dict:
    return get_session(request, session_id).report()


@router.post('/sessions/{session_id}/run_singleton')
def run_singleton(session_id: str, body: RunSingletonRequest, request: Request) -> dict:
    session = get_session(request, session_id)
    cases = build_cases(Domain(classes=['singleton'], max_cases=1), session.challenge)[:1]
    result = SubprocessRunner().run_cases(
        RunRequest(code=body.code, entry_fn=session.challenge.entry_fn, cases=cases)
    )
    if result.infra_error or not result.cases:
        return {
            'input': cases[0][0] if cases and len(cases[0]) == 1 else (cases[0] if cases else [7]),
            'output': None,
            'error': result.infra_error or 'Execution failed.',
        }
    case = result.cases[0]
    return {
        'input': case.input[0] if len(case.input) == 1 else case.input,
        'output': case.output,
        'error': case.error,
    }
