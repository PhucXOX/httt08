# HTTT08 - Ứng dụng Quản lý Tuyển dụng Nhân sự (JobConnect)

Flask + CSDL quan hệ. Toàn bộ backend và CSDL được viết bằng Python.

## Lưu dữ liệu ở đâu?
| Cách chạy | Biến môi trường | Nơi lưu dữ liệu |
|---|---|---|
| Trên mạng (Render) | `DATABASE_URL` = chuỗi kết nối PostgreSQL (ví dụ Neon) | PostgreSQL: lưu vĩnh viễn, mở ở máy nào cũng thấy cùng dữ liệu |
| Chạy thử trên máy | không đặt | SQLite, file `recruitment.db` |

File CV được lưu ngay trong CSDL (cột `applications.cv_data`), không phụ thuộc ổ đĩa máy chủ.
Không có dữ liệu mẫu: lần chạy đầu chỉ tạo bảng và 1 tài khoản admin.

## Chạy trên máy
```bash
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py                 # http://127.0.0.1:5000
```

## Tài khoản admin
- Email: `admin@httt08.local`
- Mật khẩu: `Admin@12345` hoặc giá trị biến `ADMIN_PASSWORD` tại lần chạy đầu tiên (tài khoản đã tạo thì đổi biến không làm đổi mật khẩu).

## Biến môi trường
- `SECRET_KEY`: chuỗi bí mật dài, cố định
- `ADMIN_PASSWORD`: mật khẩu admin lúc tạo
- `DATABASE_URL`: chuỗi kết nối PostgreSQL

## Cấu trúc
- `app.py`: route, phân quyền, nghiệp vụ
- `database.py`: kết nối và cấu trúc bảng (SQLite hoặc PostgreSQL), tạo CSDL bằng code
- `init_db.py`: chạy `python init_db.py` để tạo bảng và admin
- `templates/`, `static/`: giao diện

## Lưu ý bảo mật
Bản demo phục vụ học tập. Cần bổ sung CSRF, kiểm tra nội dung thật của tệp tải lên, giới hạn đăng nhập, HTTPS và cấu hình session an toàn trước khi dùng thật. Không đưa dữ liệu cá nhân thật vào bản demo.
