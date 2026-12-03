"""Chạy: python init_db.py  -> tạo bảng + tài khoản admin."""
from database import init_db, DB, IS_PG

init_db()
print('Đã khởi tạo CSDL tại:', 'PostgreSQL (DATABASE_URL)' if IS_PG else DB)
print('Admin: admin@httt08.local / Admin@12345 (hoặc mật khẩu đặt trong biến ADMIN_PASSWORD)')
