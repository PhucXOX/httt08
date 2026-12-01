"""Toàn bộ cơ sở dữ liệu (CSDL) của HTTT08 được tạo bằng code Python tại đây."""
import os
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash

BASE = Path(__file__).resolve().parent
DB = Path(os.environ.get('DB_PATH', BASE / 'recruitment.db'))

SCHEMA = '''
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
    cv_file TEXT NOT NULL, cover_letter TEXT,
    status TEXT NOT NULL DEFAULT 'Đã nộp',
    interview_at TEXT, interview_location TEXT, result_note TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(job_id, candidate_id));
'''


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA foreign_keys=ON')
    return con


def init_db():
    """Tạo bảng + tài khoản admin nếu chưa có."""
    with db() as con:
        con.executescript(SCHEMA)
        if not con.execute("SELECT id FROM users WHERE role='admin'").fetchone():
            con.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)',
                        ('Quản trị viên', 'admin@httt08.local',
                         generate_password_hash(os.environ.get('ADMIN_PASSWORD', 'Admin@12345')), 'admin'))


def seed_demo():
    """Dữ liệu mẫu để demo (chỉ chạy khi chưa có tin tuyển dụng)."""
    with db() as con:
        if con.execute('SELECT COUNT(*) FROM jobs').fetchone()[0]:
            return
        pw = generate_password_hash('Demo@12345')
        con.execute('INSERT OR IGNORE INTO users(name,email,password,role) VALUES(?,?,?,?)',
                    ('Công ty ABC', 'employer@demo.local', pw, 'employer'))
        con.execute('INSERT OR IGNORE INTO users(name,email,password,role) VALUES(?,?,?,?)',
                    ('Nguyễn Văn A', 'candidate@demo.local', pw, 'candidate'))
        emp = con.execute("SELECT id FROM users WHERE email='employer@demo.local'").fetchone()[0]
        jobs = [
            ('Lập trình viên Python', 'Công ty ABC', 'TP. Hồ Chí Minh', '15-25 triệu',
             'Phát triển backend Flask/Django, làm việc với SQL.', 'Biết Python, SQL, Git.', '2026-12-31'),
            ('Nhân viên Nhân sự', 'Công ty ABC', 'Hà Nội', '10-15 triệu',
             'Tuyển dụng, quản lý hồ sơ nhân sự, tổ chức phỏng vấn.', 'Giao tiếp tốt, Excel cơ bản.', '2026-12-15'),
            ('Thực tập sinh Phân tích dữ liệu', 'Công ty ABC', 'Đà Nẵng', 'Thỏa thuận',
             'Hỗ trợ làm báo cáo, trực quan hóa dữ liệu.', 'Sinh viên năm cuối ngành HTTT/CNTT.', ''),
        ]
        con.executemany('INSERT INTO jobs(employer_id,title,company,location,salary,description,requirements,deadline) '
                        'VALUES(?,?,?,?,?,?,?,?)', [(emp, *j) for j in jobs])


if __name__ == '__main__':
    init_db()
    seed_demo()
    print('Đã tạo CSDL:', DB)
