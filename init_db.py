"""Chạy: python init_db.py  -> tạo recruitment.db (bảng + admin + dữ liệu mẫu)."""
from database import init_db, seed_demo, DB

init_db()
seed_demo()
print('Đã tạo CSDL tại:', DB)
print('Admin: admin@httt08.local / Admin@12345 (hoặc biến ADMIN_PASSWORD)')
print('Demo : employer@demo.local và candidate@demo.local / Demo@12345')
