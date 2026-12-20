import logging
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / '.env')
logger = logging.getLogger('inquisitor')

_raw_provider = (os.getenv('LLM_PROVIDER', 'mock') or 'mock').strip().lower()
if _raw_provider in ('groq', 'gemini', 'chain'):
    PROVIDER = _raw_provider
elif _raw_provider in ('anthropic', 'openai'):
    PROVIDER = _raw_provider if os.getenv('LLM_API_KEY') else 'mock'
else:
    PROVIDER = 'mock'

LLM_TIMEOUT_SECONDS = max(1.0, float(os.getenv('LLM_TIMEOUT_SECONDS', '8')))
START_TOKENS = max(0, int(os.getenv('START_TOKENS', '8')))
FRONTEND_ORIGIN = os.getenv('FRONTEND_ORIGIN', 'http://localhost:5173')
DATABASE_PATH = os.getenv('DB_PATH') or os.getenv('DATABASE_PATH', 'inquisitor.db')

DEFAULT_GROQ_BASE_URL = 'https://api.groq.com/openai/v1'
DEFAULT_GEMINI_BASE_URL = 'https://generativelanguage.googleapis.com/v1beta/openai/'


def validate_llm_config() -> None:
    provider = (os.getenv('LLM_PROVIDER', 'mock') or 'mock').strip().lower()
    if provider == 'groq':
        if not os.getenv('GROQ_API_KEY', '').strip():
            raise RuntimeError('Missing required environment variable: GROQ_API_KEY')
        if not os.getenv('GROQ_MODEL', '').strip():
            raise RuntimeError('Missing required environment variable: GROQ_MODEL')
    elif provider == 'gemini':
        if not os.getenv('GEMINI_API_KEY', '').strip():
            raise RuntimeError('Missing required environment variable: GEMINI_API_KEY')
        if not os.getenv('GEMINI_MODEL', '').strip():
            raise RuntimeError('Missing required environment variable: GEMINI_MODEL')
    elif provider == 'chain':
        groq_key = os.getenv('GROQ_API_KEY', '').strip()
        groq_model = os.getenv('GROQ_MODEL', '').strip()
        gemini_key = os.getenv('GEMINI_API_KEY', '').strip()
        gemini_model = os.getenv('GEMINI_MODEL', '').strip()
        if groq_key and not groq_model:
            raise RuntimeError('Missing required environment variable: GROQ_MODEL')
        if gemini_key and not gemini_model:
            raise RuntimeError('Missing required environment variable: GEMINI_MODEL')
        groq_ok = bool(groq_key and groq_model)
        gemini_ok = bool(gemini_key and gemini_model)
        if not groq_ok and not gemini_ok:
            raise RuntimeError(
                'LLM_PROVIDER=chain requires GROQ_API_KEY/GROQ_MODEL or GEMINI_API_KEY/GEMINI_MODEL.'
            )
        if not groq_ok:
            logger.warning('{"type":"llm_config","unconfigured":"groq"}')
        if not gemini_ok:
            logger.warning('{"type":"llm_config","unconfigured":"gemini"}')
