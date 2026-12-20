import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
os.environ['LLM_PROVIDER'] = 'mock'
os.environ['DATABASE_PATH'] = ':memory:'
