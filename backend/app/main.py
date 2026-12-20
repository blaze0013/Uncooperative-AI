from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import FRONTEND_ORIGIN, PROVIDER, validate_llm_config
from app.api.rest import router as rest_router
from app.api.ws import router as ws_router
from app.db import EventStore


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    validate_llm_config()
    app.state.sessions = {}
    app.state.store = EventStore()
    yield
    app.state.store.close()


app = FastAPI(title='The Inquisitor', lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[FRONTEND_ORIGIN],
                   allow_methods=['GET', 'POST', 'PATCH', 'DELETE'], allow_headers=['Content-Type'])
app.include_router(rest_router)
app.include_router(ws_router)


@app.get('/api/health')
def health() -> dict[str, str]:
    return {'status': 'ok', 'llm_provider': PROVIDER}
