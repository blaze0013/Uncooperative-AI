from fastapi import APIRouter, HTTPException, Request
from app.challenges import load_challenges
from app.core.leak_guard import safe
from app.core.session import Session
from app.schemas import CreateSession

router = APIRouter(prefix='/api')


def get_session(request: Request, session_id: str) -> Session:
    session = request.app.state.sessions.get(session_id)
    if not session:
        raise HTTPException(404, 'Session not found; start a new investigation.')
    return session


@router.get('/challenges')
def challenges() -> list[dict]:
    return [{key: getattr(c, key) for key in ('id', 'title', 'difficulty', 'concepts', 'description')}
            for c in load_challenges().values()]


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


@router.get('/sessions/{session_id}/report')
def report(session_id: str, request: Request) -> dict:
    return get_session(request, session_id).report()
