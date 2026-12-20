import json
import sqlite3
import threading
from app.config import DATABASE_PATH


class EventStore:
    def __init__(self, path: str = DATABASE_PATH) -> None:
        self.connection = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        with self.connection:
            self.connection.executescript('''
                CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, challenge_id TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP, state_json TEXT);
                CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, session_id TEXT, seq INTEGER,
                    type TEXT, payload_json TEXT, ts TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(session_id, seq));
                CREATE TABLE IF NOT EXISTS mastery (session_id TEXT, concept TEXT, p_known REAL,
                    PRIMARY KEY(session_id, concept));
            ''')

    def save(self, session_id: str, challenge_id: str, state: dict, events: list[dict], mastery: dict) -> None:
        with self.lock, self.connection:
            self.connection.execute('INSERT INTO sessions(id, challenge_id, state_json) VALUES(?,?,?) '
                                    'ON CONFLICT(id) DO UPDATE SET state_json=excluded.state_json',
                                    (session_id, challenge_id, json.dumps(state)))
            self.connection.executemany('INSERT OR IGNORE INTO events(session_id,seq,type,payload_json) VALUES(?,?,?,?)',
                [(session_id, e['seq'], e['type'], json.dumps(e)) for e in events])
            self.connection.executemany('INSERT OR REPLACE INTO mastery VALUES(?,?,?)',
                [(session_id, concept, value.p_known) for concept, value in mastery.items()])

    def events(self, session_id: str) -> list[dict]:
        with self.lock:
            rows = self.connection.execute('SELECT payload_json FROM events WHERE session_id=? ORDER BY seq', (session_id,)).fetchall()
        return [json.loads(row[0]) for row in rows]

    def close(self) -> None:
        self.connection.close()
