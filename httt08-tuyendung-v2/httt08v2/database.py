"""CSDL của HTTT08 - toàn bộ được tạo và quản lý bằng code Python.

- Có biến môi trường DATABASE_URL  -> dùng PostgreSQL (dữ liệu lưu vĩnh viễn trên máy chủ CSDL,
                                      mở link ở máy nào cũng thấy cùng dữ liệu, không mất khi web khởi động lại)
- Không có DATABASE_URL            -> dùng SQLite (file recruitment.db, để chạy thử trên máy cá nhân)

File CV cũng được lưu trong CSDL (cột applications.cv_data) nên không phụ thuộc ổ đĩa của máy chủ.
"""
import os
import sqlite3
import time
from pathlib import Path
from werkzeug.security import generate_password_hash

BASE = Path(__file__).resolve().parent
DB = Path(os.environ.get('DB_PATH', BASE / 'recruitment.db'))
DATABASE_URL = os.environ.get('DATABASE_URL', '').strip()
IS_PG = DATABASE_URL.startswith(('postgres://', 'postgresql://'))

if IS_PG:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    IntegrityError = psycopg2.IntegrityError
else:
    IntegrityError = sqlite3.IntegrityError

SCHEMA_SQLITE = '''
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin','employer','candidate')),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS jobs(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employer_id INTEGER NOT NULL REFERENCES users(id),
    title TEXT NOT NULL, company TEXT NOT NULL, location TEXT NOT NULL,
    salary TEXT, description TEXT NOT NULL, requirements TEXT, deadline TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS applications(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    candidate_id INTEGER NOT NULL REFERENCES users(id),
    cv_file TEXT NOT NULL, cv_data BLOB, cover_letter TEXT,
    status TEXT NOT NULL DEFAULT 'Đã nộp',
    interview_at TEXT, interview_location TEXT, result_note TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(job_id, candidate_id));
'''

_NOW = "to_char(now() AT TIME ZONE 'UTC','YYYY-MM-DD HH24:MI:SS')"
SCHEMA_PG = f'''
CREATE TABLE IF NOT EXISTS users(
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin','employer','candidate')),
    created_at TEXT DEFAULT {_NOW});
CREATE TABLE IF NOT EXISTS jobs(
    id SERIAL PRIMARY KEY,
    employer_id INTEGER NOT NULL REFERENCES users(id),
    title TEXT NOT NULL, company TEXT NOT NULL, location TEXT NOT NULL,
    salary TEXT, description TEXT NOT NULL, requirements TEXT, deadline TEXT,
    created_at TEXT DEFAULT {_NOW});
CREATE TABLE IF NOT EXISTS applications(
    id SERIAL PRIMARY KEY,
    job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    candidate_id INTEGER NOT NULL REFERENCES users(id),
    cv_file TEXT NOT NULL, cv_data BYTEA, cover_letter TEXT,
    status TEXT NOT NULL DEFAULT 'Đã nộp',
    interview_at TEXT, interview_location TEXT, result_note TEXT,
    created_at TEXT DEFAULT {_NOW},
    UNIQUE(job_id, candidate_id));
'''


class Conn:
    """Lớp bọc để SQLite và PostgreSQL dùng chung một cách viết: execute(sql_với_dấu_?, tham_số)."""

    def __init__(self, raw):
        self.raw = raw

    def execute(self, sql, params=()):
        if IS_PG:
            cur = self.raw.cursor()
            params = tuple(psycopg2.Binary(p) if isinstance(p, (bytes, bytearray)) else p for p in params)
            cur.execute(sql.replace('?', '%s'), params)
            return cur
        return self.raw.execute(sql, params)

    def executescript(self, sql):
        if IS_PG:
            self.raw.cursor().execute(sql)
        else:
            self.raw.executescript(sql)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            self.raw.rollback() if exc_type else self.raw.commit()
        finally:
            self.raw.close()
        return False


def db():
    if IS_PG:
        for attempt in (1, 2):  # CSDL miễn phí có thể "ngủ", thử lại 1 lần khi đánh thức
            try:
                raw = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor, connect_timeout=15)
                break
            except psycopg2.OperationalError:
                if attempt == 2:
                    raise
                time.sleep(2)
        return Conn(raw)
    raw = sqlite3.connect(DB)
    raw.row_factory = sqlite3.Row
    raw.execute('PRAGMA foreign_keys=ON')
    return Conn(raw)


def init_db():
    """Tạo bảng (nếu chưa có), nâng cấp cột cũ, tạo tài khoản admin. Không tạo dữ liệu mẫu."""
    with db() as con:
        if IS_PG:
            con.execute('SELECT pg_advisory_xact_lock(80808)')  # tránh 2 tiến trình cùng tạo bảng
        con.executescript(SCHEMA_PG if IS_PG else SCHEMA_SQLITE)
        if IS_PG:
            con.execute('ALTER TABLE applications ADD COLUMN IF NOT EXISTS cv_data BYTEA')
        elif 'cv_data' not in [r['name'] for r in con.execute('PRAGMA table_info(applications)')]:
            con.execute('ALTER TABLE applications ADD COLUMN cv_data BLOB')
        if not con.execute("SELECT id FROM users WHERE role='admin'").fetchone():
            con.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)',
                        ('Quản trị viên', 'admin@httt08.local',
                         generate_password_hash(os.environ.get('ADMIN_PASSWORD', 'Admin@12345')), 'admin'))


if __name__ == '__main__':
    init_db()
    print('Đã khởi tạo CSDL:', 'PostgreSQL (DATABASE_URL)' if IS_PG else DB)
