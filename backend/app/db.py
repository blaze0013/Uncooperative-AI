from datetime import datetime, timezone
import json
import sqlite3
import threading
from app.config import DATABASE_PATH


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class EventStore:
    def __init__(self, path: str = DATABASE_PATH) -> None:
        self.connection = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        with self.connection:
            self.connection.executescript('''
                CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, challenge_id TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP, state_json TEXT,
                    title TEXT, code TEXT, updated_at TEXT);
                CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, session_id TEXT, seq INTEGER,
                    type TEXT, payload_json TEXT, ts TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(session_id, seq));
                CREATE TABLE IF NOT EXISTS mastery (session_id TEXT, concept TEXT, p_known REAL,
                    PRIMARY KEY(session_id, concept));
            ''')
            cols = {row[1] for row in self.connection.execute('PRAGMA table_info(sessions)').fetchall()}
            if 'title' not in cols:
                self.connection.execute('ALTER TABLE sessions ADD COLUMN title TEXT')
            if 'code' not in cols:
                self.connection.execute('ALTER TABLE sessions ADD COLUMN code TEXT')
            if 'updated_at' not in cols:
                self.connection.execute('ALTER TABLE sessions ADD COLUMN updated_at TEXT')

    def save(self, session_id: str, challenge_id: str, state: dict, events: list[dict], mastery: dict,
             title: str | None = None, code: str | None = None) -> None:
        now = _utc_now_iso()
        with self.lock, self.connection:
            self.connection.execute(
                'INSERT INTO sessions(id, challenge_id, state_json, title, code, updated_at) VALUES(?,?,?,?,?,?) '
                'ON CONFLICT(id) DO UPDATE SET '
                'state_json=excluded.state_json, '
                'title=COALESCE(excluded.title, sessions.title), '
                'code=COALESCE(excluded.code, sessions.code), '
                'updated_at=excluded.updated_at',
                (session_id, challenge_id, json.dumps(state), title, code, now),
            )
            self.connection.executemany(
                'INSERT OR IGNORE INTO events(session_id,seq,type,payload_json) VALUES(?,?,?,?)',
                [(session_id, e['seq'], e['type'], json.dumps(e)) for e in events],
            )
            self.connection.executemany(
                'INSERT OR REPLACE INTO mastery VALUES(?,?,?)',
                [(session_id, concept, value.p_known) for concept, value in mastery.items()],
            )

    def events(self, session_id: str) -> list[dict]:
        with self.lock:
            rows = self.connection.execute(
                'SELECT payload_json FROM events WHERE session_id=? ORDER BY seq',
                (session_id,),
            ).fetchall()
        return [json.loads(row[0]) for row in rows]

    def list_sessions(self) -> list[dict]:
        with self.lock:
            rows = self.connection.execute(
                'SELECT id, challenge_id, state_json, title, updated_at, created_at '
                'FROM sessions ORDER BY COALESCE(updated_at, created_at) DESC, rowid DESC'
            ).fetchall()
        result = []
        for sid, challenge_id, state_json, title, updated_at, created_at in rows:
            state = json.loads(state_json) if state_json else {}
            result.append({
                'id': sid,
                'challenge_id': challenge_id,
                'state': state,
                'title': title,
                'updated_at': updated_at or created_at,
            })
        return result

    def get_session(self, session_id: str) -> dict | None:
        with self.lock:
            row = self.connection.execute(
                'SELECT id, challenge_id, state_json, title, code, updated_at, created_at '
                'FROM sessions WHERE id=?',
                (session_id,),
            ).fetchone()
        if not row:
            return None
        sid, challenge_id, state_json, title, code, updated_at, created_at = row
        return {
            'id': sid,
            'challenge_id': challenge_id,
            'state': json.loads(state_json) if state_json else {},
            'title': title,
            'code': code,
            'updated_at': updated_at or created_at,
        }

    def rename_session(self, session_id: str, title: str) -> bool:
        with self.lock, self.connection:
            cur = self.connection.execute(
                'UPDATE sessions SET title=?, updated_at=? WHERE id=?',
                (title, _utc_now_iso(), session_id),
            )
            return cur.rowcount > 0

    def delete_session(self, session_id: str) -> bool:
        with self.lock, self.connection:
            cur = self.connection.execute('DELETE FROM sessions WHERE id=?', (session_id,))
            self.connection.execute('DELETE FROM events WHERE session_id=?', (session_id,))
            self.connection.execute('DELETE FROM mastery WHERE session_id=?', (session_id,))
            return cur.rowcount > 0

    def close(self) -> None:
        self.connection.close()
