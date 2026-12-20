import atexit
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).parent))
_fd, _test_db = tempfile.mkstemp(prefix='inquisitor_test_', suffix='.db')
os.close(_fd)
os.environ['LLM_PROVIDER'] = 'mock'
os.environ['DB_PATH'] = _test_db
os.environ['DATABASE_PATH'] = _test_db


def _cleanup_test_db() -> None:
    try:
        Path(_test_db).unlink(missing_ok=True)
    except OSError:
        pass


atexit.register(_cleanup_test_db)
