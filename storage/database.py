import json
import sqlite3
from pathlib import Path
from schemas import utcnow
from tools.redaction import redact_tree

TABLES = ('incidents', 'files', 'evidence', 'hypotheses', 'observations', 'diagnoses', 'recommendations', 'reasoning_traces', 'usage_records', 'human_decisions')


class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            for table in TABLES:
                db.execute(f'CREATE TABLE IF NOT EXISTS {table} (id INTEGER PRIMARY KEY, incident_id TEXT NOT NULL, timestamp TEXT NOT NULL, payload TEXT NOT NULL)')
                db.execute(f'CREATE INDEX IF NOT EXISTS idx_{table}_incident ON {table}(incident_id)')
            db.execute('PRAGMA user_version = 1')

    def connect(self):
        return sqlite3.connect(self.path, timeout=15)

    def save(self, table, incident_id, payload):
        if table not in TABLES:
            raise ValueError('Unknown storage table.')
        if hasattr(payload, 'model_dump'):
            payload = payload.model_dump(mode='json')
        with self.connect() as db:
            db.execute(f'INSERT INTO {table} (incident_id, timestamp, payload) VALUES (?, ?, ?)', (incident_id, utcnow(), json.dumps(redact_tree(payload), ensure_ascii=False)))

    def load(self, table, incident_id):
        if table not in TABLES:
            raise ValueError('Unknown storage table.')
        with self.connect() as db:
            return [json.loads(row[0]) for row in db.execute(f'SELECT payload FROM {table} WHERE incident_id=? ORDER BY id', (incident_id,))]

    def list_incidents(self):
        with self.connect() as db:
            return [json.loads(row[0]) for row in db.execute('SELECT payload FROM incidents ORDER BY id DESC LIMIT 100')]
