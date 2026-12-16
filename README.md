# cloud-data-storage

Cloud Data Storage System – Group project for Cloud Computing.

## Chạy toàn bộ dự án trên Windows

Nếu database đang có schema người dùng cũ, đồng bộ một lần trước khi khởi chạy:

```powershell
.\backend\venv\Scripts\python.exe .\backend\migrations\sync_legacy_users.py
```

Migration tạo bản sao lưu database trong `%LOCALAPPDATA%\CloudDataStorage\backups` trước khi thay đổi schema và giữ nguyên các bản ghi người dùng/tập tin hiện có.

Nếu database chưa có các bảng billing, `init_db.py` sẽ tạo chúng và thêm các gói mặc định còn thiếu. Với database hiện tại, nới độ dài trạng thái giao dịch một lần:

```powershell
.\backend\venv\Scripts\python.exe .\backend\migrations\sync_billing_schema.py
```

Lệnh này tạo bản sao lưu trước khi đổi schema.

Mở PowerShell tại thư mục gốc dự án:

```powershell
.\start-backend.cmd
```

Script sẽ bật MySQL và Silo bằng Docker Compose, kiểm tra kết nối database, sau đó chạy backend/API và frontend:

- Website: `http://127.0.0.1:5173`
- API: `http://127.0.0.1:8000`
- Tài liệu API: `http://127.0.0.1:8000/docs`

Sau khi khởi động, cửa sổ PowerShell tiếp tục hiển thị log mới của backend và frontend. Log truy cập API gồm method, đường dẫn và mã trạng thái phản hồi (ví dụ `GET /api/files 200 OK`); không ghi nội dung request/response để tránh lộ mật khẩu, token hoặc dữ liệu tệp. Nhấn `Ctrl+C` chỉ dừng theo dõi log, không dừng các dịch vụ. Dùng `.\stop-backend.cmd` để tắt toàn bộ dự án.

## API mô phỏng thanh toán

Trong website, mở mục **Gói dịch vụ** ở thanh điều hướng để xem các gói, chọn gói và thử các kết quả thanh toán mô phỏng.

Hạn mức trong trang Dung lượng và khi tải tệp lên lấy từ gói đang có hiệu lực. Nếu gói hết hạn hoặc chưa được chọn, tài khoản dùng hạn mức Free; các tệp hiện có vẫn được giữ và tải xuống/xóa như bình thường.

- `GET /api/billing/plans`: xem các gói đang hoạt động.
- `GET /api/billing/subscriptions/me`: xem gói hiện tại.
- `POST /api/billing/subscriptions`: tạo đăng ký từ `plan_id`. Gói Free được kích hoạt ngay; gói trả phí tạo hóa đơn chưa thanh toán.
- `POST /api/billing/invoices/{invoice_id}/mock-payment`: gửi `{"result":"success"}` hoặc `{"result":"failed"}`. Thất bại được lưu vào lịch sử và người dùng bắt đầu checkout mới nếu muốn thử lại.
- `POST /api/billing/invoices/{invoice_id}/cancel`: đóng checkout đang chờ mà không tạo giao dịch; người dùng có thể chọn gói khác.
- `GET /api/billing/invoices` và `GET /api/billing/transactions`: xem hóa đơn và lịch sử giao dịch của tài khoản đang đăng nhập.

Các API ngoài danh sách gói yêu cầu đăng nhập. Đây chỉ là thanh toán mô phỏng, không thu thập thông tin thẻ.

## Chạy kiểm thử backend

Trong PowerShell tại thư mục gốc dự án:

```powershell
Set-Location .\backend
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Kiểm thử billing dùng SQLite trong bộ nhớ riêng, không sửa dữ liệu MySQL của dự án.

Để tạm dừng toàn bộ:

```powershell
.\stop-backend.cmd
```

Lệnh dừng tắt frontend, backend, MySQL và Silo; dữ liệu trong các Docker volumes được giữ nguyên. Các script cần file cấu hình `.env`, `backend\.env`, môi trường Python tại `backend\venv` và dependencies frontend tại `frontend\node_modules`.
