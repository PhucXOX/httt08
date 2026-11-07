# HTTT08 - Ứng dụng Quản lý Tuyển dụng Nhân sự

## Chạy dự án
Yêu cầu Python 3.10+.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Truy cập http://127.0.0.1:5000

## Tài khoản admin thử nghiệm
- Email: `admin@httt08.local`
- Mật khẩu mặc định: `Admin@12345`

**Đổi mật khẩu admin qua biến môi trường `ADMIN_PASSWORD` trước khi chạy lần đầu.** Nếu cơ sở dữ liệu đã tạo, biến này không đổi mật khẩu tài khoản hiện tại. Đặt biến `SECRET_KEY` mạnh trước khi triển khai.

## Chức năng
- Đăng ký / đăng nhập, 3 vai trò: admin, nhà tuyển dụng, ứng viên
- Nhà tuyển dụng: CRUD tin tuyển dụng, xem và tải CV, cập nhật trạng thái, lịch phỏng vấn, kết quả
- Ứng viên: tìm việc theo từ khóa/địa điểm, xem chi tiết, ứng tuyển bằng CV, theo dõi hồ sơ
- Admin: thống kê, quản lý tài khoản và tin tuyển dụng
- SQLite tự khởi tạo file `recruitment.db` khi chạy

## Cấu trúc
- `app.py`: toàn bộ backend Python Flask và cấu trúc SQLite
- `templates/`: giao diện HTML Jinja2
- `static/style.css`: giao diện CSS
- `uploads/`: CV được tải lên

## Lưu ý bảo mật
Đây là bản demo phục vụ học tập, chưa phù hợp để đưa lên Internet công khai. Cần bổ sung CSRF protection, kiểm tra nội dung thực tế của tệp tải lên, quét mã độc, giới hạn đăng nhập, HTTPS, chính sách lưu trữ CV, cấu hình session an toàn, phân quyền sâu và chạy production server thay vì Flask debug. Không đưa dữ liệu cá nhân thật vào bản demo.

## Tạo CSDL bằng code Python
```bash
python init_db.py
```
Tạo `recruitment.db` (3 bảng users/jobs/applications), tài khoản admin và dữ liệu mẫu. (Cấu trúc nằm trong `database.py`.)
