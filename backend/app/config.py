import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / '.env')
PROVIDER = os.getenv('LLM_PROVIDER', 'mock') if os.getenv('LLM_API_KEY') else 'mock'
START_TOKENS = max(0, int(os.getenv('START_TOKENS', '8')))
FRONTEND_ORIGIN = os.getenv('FRONTEND_ORIGIN', 'http://localhost:5173')
DATABASE_PATH = os.getenv('DB_PATH') or os.getenv('DATABASE_PATH', 'inquisitor.db')
