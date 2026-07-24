import sqlite3
import os
from datetime import datetime, date, timedelta

DB_DIR = os.path.expanduser('~/.daily')
DB_PATH = os.path.join(DB_DIR, 'status.db')


def _ensure_db():
    os.makedirs(DB_DIR, exist_ok=True)


def _connect():
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA foreign_keys=ON')
    return conn


def init():
    conn = _connect()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL COLLATE NOCASE,
            status TEXT DEFAULT 'active',
            path TEXT,
            created_at TEXT DEFAULT (datetime('now', 'localtime'))
        );
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY,
            project_id INTEGER REFERENCES projects(id),
            type TEXT NOT NULL CHECK(type IN ('log','plan','note')),
            message TEXT NOT NULL,
            done INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now', 'localtime'))
        );
        CREATE INDEX IF NOT EXISTS idx_entries_project ON entries(project_id);
        CREATE INDEX IF NOT EXISTS idx_entries_created ON entries(created_at);
    ''')
    conn.commit()
    conn.close()


# --- Projects ---

def _now() -> str:
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def add_project(name: str, path: str | None = None) -> int:
    conn = _connect()
    try:
        cur = conn.execute(
            'INSERT INTO projects (name, path, created_at) VALUES (?, ?, ?)',
            (name.strip(), path, _now())
        )
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError(f"Project '{name}' already exists")
    finally:
        conn.close()


def get_project(name: str) -> dict | None:
    conn = _connect()
    row = conn.execute(
        'SELECT * FROM projects WHERE name = ?', (name.strip(),)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_or_create_project(name: str) -> int:
    proj = get_project(name)
    if proj:
        return proj['id']
    return add_project(name)


def list_projects() -> list[dict]:
    conn = _connect()
    rows = conn.execute('SELECT * FROM projects ORDER BY name').fetchall()
    conn.close()
    return [dict(r) for r in rows]


# --- Entries ---

def find_duplicate_entry(project_id: int, etype: str, message: str, date_str: str) -> dict | None:
    conn = _connect()
    row = conn.execute(
        'SELECT * FROM entries WHERE project_id = ? AND type = ? AND message = ? AND DATE(created_at) = ?',
        (project_id, etype, message.strip(), date_str)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def add_entry(project_id: int, etype: str, message: str) -> int:
    conn = _connect()
    cur = conn.execute(
        'INSERT INTO entries (project_id, type, message, created_at) VALUES (?, ?, ?, ?)',
        (project_id, etype, message.strip(), _now())
    )
    conn.commit()
    conn.close()
    return cur.lastrowid


def get_entries(project_id: int, limit: int = 3, etype: str | None = None, since: str | None = None, done: int | None = None) -> list[dict]:
    conn = _connect()
    parts = ['SELECT e.* FROM entries e WHERE e.project_id = ?']
    params = [project_id]
    if etype:
        parts.append('AND e.type = ?')
        params.append(etype)
    if since:
        parts.append('AND e.created_at >= ?')
        params.append(since)
    if done is not None:
        parts.append('AND e.done = ?')
        params.append(done)
    parts.append('ORDER BY e.created_at DESC LIMIT ?')
    params.append(limit)
    rows = conn.execute(' '.join(parts), params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_entries(limit: int = 3, since: str | None = None) -> list[dict]:
    conn = _connect()
    parts = [
        'SELECT e.*, p.name as project_name FROM entries e'
        ' JOIN projects p ON e.project_id = p.id'
    ]
    params = []
    if since:
        parts.append('WHERE e.created_at >= ?')
        params.append(since)
    parts.append('ORDER BY e.created_at DESC LIMIT ?')
    params.append(limit)
    rows = conn.execute(' '.join(parts), params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_done(entry_id: int, project_id: int) -> bool:
    conn = _connect()
    cur = conn.execute(
        'UPDATE entries SET done = 1 WHERE id = ? AND project_id = ? AND type = \'plan\'',
        (entry_id, project_id)
    )
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def get_entry(entry_id: int) -> dict | None:
    conn = _connect()
    row = conn.execute(
        'SELECT e.*, p.name as project_name FROM entries e'
        ' JOIN projects p ON e.project_id = p.id'
        ' WHERE e.id = ?',
        (entry_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def update_entry(entry_id: int, message: str) -> bool:
    conn = _connect()
    cur = conn.execute(
        'UPDATE entries SET message = ? WHERE id = ?',
        (message.strip(), entry_id)
    )
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def delete_entry(entry_id: int) -> bool:
    conn = _connect()
    cur = conn.execute('DELETE FROM entries WHERE id = ?', (entry_id,))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def mark_undone(entry_id: int, project_id: int) -> bool:
    conn = _connect()
    cur = conn.execute(
        'UPDATE entries SET done = 0 WHERE id = ? AND project_id = ? AND type = \'plan\'',
        (entry_id, project_id)
    )
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def search_entries(keyword: str, project_id: int | None = None, etype: str | None = None, limit: int = 10) -> list[dict]:
    conn = _connect()
    parts = [
        'SELECT e.*, p.name as project_name FROM entries e'
        ' JOIN projects p ON e.project_id = p.id'
        ' WHERE e.message LIKE ?'
    ]
    params = [f'%{keyword}%']
    if project_id is not None:
        parts.append('AND e.project_id = ?')
        params.append(project_id)
    if etype:
        parts.append('AND e.type = ?')
        params.append(etype)
    parts.append('ORDER BY e.created_at DESC LIMIT ?')
    params.append(limit)
    rows = conn.execute(' '.join(parts), params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def week_start() -> str:
    from datetime import timedelta
    t = date.today()
    monday = t - timedelta(days=t.weekday())
    return monday.strftime('%Y-%m-%d') + ' 00:00:00'


def get_week_entries() -> list[dict]:
    return get_all_entries(limit=9999, since=week_start())


def get_week_stats() -> dict:
    entries = get_week_entries()
    entries = [e for e in entries if e['created_at'] >= week_start()]
    total_logs = sum(1 for e in entries if e['type'] == 'log')
    total_plans = sum(1 for e in entries if e['type'] == 'plan')
    total_notes = sum(1 for e in entries if e['type'] == 'note')
    plans_done = sum(1 for e in entries if e['type'] == 'plan' and e['done'])
    projects = {}
    for e in entries:
        pname = e['project_name']
        if pname not in projects:
            projects[pname] = {'logs': 0, 'plans': 0, 'notes': 0, 'plans_done': 0}
        if e['type'] == 'log':
            projects[pname]['logs'] += 1
        elif e['type'] == 'plan':
            projects[pname]['plans'] += 1
            if e['done']:
                projects[pname]['plans_done'] += 1
        elif e['type'] == 'note':
            projects[pname]['notes'] += 1
    return {
        'total_logs': total_logs,
        'total_plans': total_plans,
        'total_notes': total_notes,
        'plans_done': plans_done,
        'projects': projects,
    }


def today_start() -> str:
    return date.today().strftime('%Y-%m-%d') + ' 00:00:00'


def yesterday_start() -> str:
    return (date.today() - timedelta(days=1)).strftime('%Y-%m-%d') + ' 00:00:00'


def yesterday_end() -> str:
    return date.today().strftime('%Y-%m-%d') + ' 00:00:00'
