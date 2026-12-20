from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import TypeAdapter, ValidationError
from app.api.rest import rehydrate_session
from app.config import FRONTEND_ORIGIN
from app.schemas import ClientEvent

router = APIRouter()
adapter = TypeAdapter(ClientEvent)


@router.websocket('/ws/sessions/{session_id}')
async def session_socket(socket: WebSocket, session_id: str, after: int = 0) -> None:
    origin = socket.headers.get('origin')
    if origin and origin != FRONTEND_ORIGIN:
        await socket.close(code=1008)
        return
    session = rehydrate_session(socket.app, session_id)
    if not session or after < 0 or after > session.server_seq:
        await socket.close(code=1008)
        return
    await socket.accept()
    try:
        async with session.lock:
            for event in session.events:
                if event['seq'] > after:
                    await socket.send_json(event)
            if after > 0:
                await socket.send_json(session.emit('state', session.public()))
                session.persist()
        while True:
            raw = await socket.receive_text()
            if len(raw.encode('utf-8')) > 25000:
                await socket.close(code=1009)
                return
            async with session.lock:
                try:
                    event = adapter.validate_json(raw)
                except (ValidationError, ValueError):
                    start = len(session.events)
                    session.error('invalid', 'The event does not match the supported schema.')
                    session.emit('state', session.public())
                    session.persist()
                    outgoing = session.events[start:]
                else:
                    outgoing = await session.handle(event)
                for response in outgoing:
                    await socket.send_json(response)
    except WebSocketDisconnect:
        return
