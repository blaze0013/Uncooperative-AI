from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import FRONTEND_ORIGIN, PROVIDER

app = FastAPI(title='The Inquisitor')
app.add_middleware(CORSMiddleware, allow_origins=[FRONTEND_ORIGIN],
                   allow_methods=['GET', 'POST'], allow_headers=['Content-Type'])


@app.get('/api/health')
def health() -> dict[str, str]:
    return {'status': 'ok', 'llm_provider': PROVIDER}
