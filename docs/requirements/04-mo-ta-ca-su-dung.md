# 04. TÀI LIỆU MÔ TẢ CA SỬ DỤNG
## Hệ thống lưu trữ dữ liệu trên nền tảng điện toán đám mây

**Phiên bản tài liệu:** 1.0  
**Trạng thái:** Bản dự thảo  
**Tên dự án:** Cloud Data Storage System

---

# 1. GIỚI THIỆU

## 1.1. Mục đích

Tài liệu này mô tả các ca sử dụng của hệ thống Cloud Data Storage, thể hiện cách các đối tượng tương tác với hệ thống để thực hiện những chức năng được xác định trong tài liệu yêu cầu chức năng.

Tài liệu nhằm:
- Xác định các đối tượng tương tác với hệ thống.
- Mô tả trình tự thực hiện các chức năng.
- Xác định điều kiện trước và sau khi thực hiện chức năng.
- Mô tả các tình huống ngoại lệ có thể xảy ra.
- Làm cơ sở để xây dựng sơ đồ Use Case, sơ đồ tuần tự và kiểm thử hệ thống.

## 1.2. Phạm vi

Tài liệu tập trung mô tả các nhóm chức năng:

1. Quản lý tài khoản.
2. Quản lý tập tin.
3. Quản lý dung lượng lưu trữ.
4. Quản lý gói dịch vụ.
5. Tính phí và thanh toán.
6. Quản trị hệ thống.

## 1.3. Quy ước

Mỗi ca sử dụng được mô tả theo cấu trúc:

| Thành phần | Ý nghĩa |
|---|---|
| Mã ca sử dụng | Mã định danh của chức năng |
| Tên ca sử dụng | Tên chức năng được mô tả |
| Tác nhân | Đối tượng tham gia |
| Điều kiện trước | Những điều kiện cần có trước khi thực hiện |
| Điều kiện kích hoạt | Sự kiện bắt đầu chức năng |
| Luồng chính | Các bước thực hiện bình thường |
| Luồng thay thế | Các trường hợp xử lý khác |
| Điều kiện sau | Trạng thái hệ thống sau khi hoàn tất |

---

# 2. CÁC TÁC NHÂN

Hệ thống có các tác nhân sau:

## 2.1. Khách truy cập

Người chưa đăng nhập vào hệ thống.

Có thể:
- Xem thông tin dịch vụ.
- Xem các gói lưu trữ.
- Đăng ký tài khoản.
- Đăng nhập.

## 2.2. Người dùng

Người đã đăng nhập và có quyền sử dụng dịch vụ.

Có thể:
- Quản lý thông tin cá nhân.
- Quản lý tập tin.
- Theo dõi dung lượng lưu trữ.
- Đăng ký và quản lý gói dịch vụ.
- Xem hóa đơn và lịch sử thanh toán.

## 2.3. Quản trị viên

Người chịu trách nhiệm quản lý hệ thống.

Có thể:
- Quản lý tài khoản.
- Quản lý gói dịch vụ.
- Theo dõi hóa đơn và giao dịch.
- Giám sát hoạt động của hệ thống.

## 2.4. Cổng thanh toán

Hệ thống bên ngoài hỗ trợ xử lý giao dịch thanh toán nếu được tích hợp.

Có nhiệm vụ:
- Tiếp nhận yêu cầu thanh toán.
- Xử lý giao dịch.
- Trả kết quả giao dịch.
- Cung cấp trạng thái thanh toán.

---

# 3. MÔ TẢ CHI TIẾT CÁC CA SỬ DỤNG

## 3.1. Nhóm quản lý tài khoản

### UC-01: Đăng ký tài khoản

**Yêu cầu liên quan:** YC-01

**Tác nhân:** Khách truy cập.

**Mục đích:** Cho phép khách truy cập tạo tài khoản mới để sử dụng dịch vụ lưu trữ.

**Điều kiện trước:**
- Khách truy cập chưa đăng nhập.
- Hệ thống đang hoạt động.

**Điều kiện kích hoạt:** Khách truy cập chọn chức năng đăng ký.

**Luồng chính:**
1. Người dùng mở trang đăng ký.
2. Hệ thống hiển thị biểu mẫu đăng ký.
3. Người dùng nhập tên, email, mật khẩu và xác nhận mật khẩu.
4. Người dùng gửi thông tin đăng ký.
5. Hệ thống kiểm tra tính hợp lệ của dữ liệu.
6. Hệ thống kiểm tra email đã tồn tại hay chưa.
7. Hệ thống xử lý mật khẩu theo cơ chế bảo mật.
8. Hệ thống tạo tài khoản mới.
9. Hệ thống thông báo đăng ký thành công.

**Luồng thay thế:**
- 5a. Thông tin không hợp lệ: Hệ thống thông báo lỗi và yêu cầu nhập lại.
- 6a. Email đã tồn tại: Hệ thống thông báo email đã được sử dụng.
- 7a. Xảy ra lỗi khi tạo tài khoản: Hệ thống thông báo đăng ký không thành công.

**Điều kiện sau:**
- Tài khoản mới được tạo thành công.
- Thông tin tài khoản được lưu trong cơ sở dữ liệu.

### UC-02: Đăng nhập

**Yêu cầu liên quan:** YC-02, YC-05

**Tác nhân:** Khách truy cập.

**Mục đích:** Xác thực người dùng và cấp quyền truy cập vào hệ thống.

**Điều kiện trước:**
- Người dùng đã có tài khoản.
- Tài khoản không bị khóa.

**Điều kiện kích hoạt:** Người dùng chọn chức năng đăng nhập.

**Luồng chính:**
1. Người dùng mở trang đăng nhập.
2. Hệ thống hiển thị biểu mẫu đăng nhập.
3. Người dùng nhập email và mật khẩu.
4. Người dùng gửi thông tin đăng nhập.
5. Hệ thống kiểm tra thông tin xác thực.
6. Hệ thống kiểm tra trạng thái tài khoản.
7. Hệ thống xác định vai trò người dùng.
8. Hệ thống tạo phiên đăng nhập hoặc thông tin xác thực.
9. Hệ thống chuyển người dùng đến giao diện tương ứng.

**Luồng thay thế:**
- 5a. Email hoặc mật khẩu không chính xác: Hệ thống thông báo đăng nhập thất bại.
- 6a. Tài khoản bị khóa: Hệ thống từ chối đăng nhập.
- 8a. Xảy ra lỗi xác thực: Hệ thống thông báo lỗi và không tạo phiên đăng nhập.

**Điều kiện sau:**
- Người dùng được xác thực thành công.
- Phiên đăng nhập được thiết lập.

### UC-03: Đăng xuất

**Yêu cầu liên quan:** YC-03

**Tác nhân:** Người dùng, Quản trị viên.

**Mục đích:** Kết thúc phiên làm việc của người dùng.

**Điều kiện trước:**
- Người dùng đã đăng nhập.

**Điều kiện kích hoạt:** Người dùng chọn chức năng đăng xuất.

**Luồng chính:**
1. Người dùng chọn đăng xuất.
2. Hệ thống tiếp nhận yêu cầu.
3. Hệ thống kết thúc phiên đăng nhập hoặc vô hiệu hóa thông tin xác thực.
4. Hệ thống chuyển người dùng về trang đăng nhập.
5. Hệ thống thông báo đăng xuất thành công.

**Điều kiện sau:**
- Phiên đăng nhập hiện tại không còn hiệu lực.
- Người dùng phải xác thực lại khi muốn sử dụng các chức năng yêu cầu đăng nhập.

### UC-04: Quản lý thông tin cá nhân

**Yêu cầu liên quan:** YC-04

**Tác nhân:** Người dùng, Quản trị viên.

**Mục đích:** Cho phép người dùng xem và cập nhật thông tin cá nhân.

**Điều kiện trước:**
- Người dùng đã đăng nhập.

**Điều kiện kích hoạt:** Người dùng truy cập trang thông tin cá nhân.

**Luồng chính:**
1. Người dùng mở trang thông tin cá nhân.
2. Hệ thống truy xuất thông tin tài khoản.
3. Hệ thống hiển thị thông tin hiện tại.
4. Người dùng chọn chỉnh sửa thông tin.
5. Người dùng nhập thông tin mới.
6. Người dùng xác nhận cập nhật.
7. Hệ thống kiểm tra dữ liệu.
8. Hệ thống lưu thông tin mới.
9. Hệ thống thông báo cập nhật thành công.

**Luồng thay thế:**
- 7a. Dữ liệu không hợp lệ: Hệ thống yêu cầu chỉnh sửa.
- 8a. Xảy ra lỗi khi lưu: Hệ thống thông báo cập nhật thất bại.

**Điều kiện sau:**
- Thông tin cá nhân được cập nhật nếu dữ liệu hợp lệ.

---

## 3.2. Nhóm quản lý tập tin

### UC-05: Xem danh sách tập tin

**Yêu cầu liên quan:** YC-06

**Tác nhân:** Người dùng.

**Mục đích:** Hiển thị các tập tin đang được lưu trữ trong tài khoản.

**Điều kiện trước:**
- Người dùng đã đăng nhập.

**Điều kiện kích hoạt:** Người dùng truy cập khu vực quản lý tập tin.

**Luồng chính:**
1. Người dùng mở trang quản lý tập tin.
2. Hệ thống xác định tài khoản đang đăng nhập.
3. Hệ thống truy xuất danh sách tập tin thuộc tài khoản.
4. Hệ thống lấy thông tin siêu dữ liệu của từng tập tin.
5. Hệ thống hiển thị danh sách tập tin.

**Luồng thay thế:**
- 3a. Người dùng chưa có tập tin: Hệ thống hiển thị danh sách trống.
- 3b. Không thể truy xuất dữ liệu: Hệ thống thông báo lỗi.

**Điều kiện sau:**
- Danh sách tập tin được hiển thị cho người dùng.

### UC-06: Tải tập tin lên

**Yêu cầu liên quan:** YC-07, YC-11, YC-12

**Tác nhân:** Người dùng.

**Mục đích:** Cho phép người dùng lưu tập tin từ thiết bị cá nhân lên hệ thống lưu trữ đám mây.

**Điều kiện trước:**
- Người dùng đã đăng nhập.
- Hệ thống lưu trữ đang hoạt động.
- Người dùng còn dung lượng lưu trữ cho phép.

**Điều kiện kích hoạt:** Người dùng chọn chức năng tải tập tin lên.

**Luồng chính:**
1. Người dùng mở chức năng tải tập tin lên.
2. Hệ thống hiển thị giao diện lựa chọn tập tin.
3. Người dùng chọn tập tin từ thiết bị cá nhân.
4. Hệ thống tiếp nhận tập tin.
5. Hệ thống kiểm tra kích thước và định dạng tập tin.
6. Hệ thống kiểm tra dung lượng lưu trữ còn lại.
7. Hệ thống kiểm tra quyền và điều kiện tải lên.
8. Backend gửi yêu cầu lưu tập tin đến hệ thống lưu trữ.
9. Hệ thống lưu trữ tiếp nhận và lưu tập tin.
10. Backend ghi nhận thông tin siêu dữ liệu vào cơ sở dữ liệu.
11. Hệ thống cập nhật dung lượng đã sử dụng.
12. Hệ thống thông báo tải tập tin thành công.

**Luồng thay thế:**
- 5a. Tập tin không đáp ứng điều kiện: Hệ thống từ chối tải lên.
- 6a. Dung lượng còn lại không đủ: Hệ thống thông báo vượt quá hạn mức.
- 7a. Người dùng không có quyền tải lên: Hệ thống từ chối yêu cầu.
- 9a. Hệ thống lưu trữ gặp lỗi: Hệ thống thông báo tải lên thất bại.
- 10a. Không thể ghi nhận siêu dữ liệu: Hệ thống xử lý lỗi đồng bộ dữ liệu và không thông báo tải lên thành công.
- 11a. Có lỗi khi cập nhật dung lượng: Hệ thống ghi nhận lỗi để xử lý và đối soát dữ liệu.

**Điều kiện sau:**
- Tập tin được lưu trữ thành công.
- Siêu dữ liệu được ghi nhận.
- Dung lượng sử dụng được cập nhật phù hợp.

### UC-07: Tải tập tin xuống

**Yêu cầu liên quan:** YC-08

**Tác nhân:** Người dùng.

**Mục đích:** Cho phép người dùng tải tập tin từ hệ thống lưu trữ về thiết bị cá nhân.

**Điều kiện trước:**
- Người dùng đã đăng nhập.
- Tập tin tồn tại trong hệ thống.
- Người dùng có quyền truy cập tập tin.

**Điều kiện kích hoạt:** Người dùng chọn một tập tin và yêu cầu tải xuống.

**Luồng chính:**
1. Người dùng mở danh sách tập tin.
2. Người dùng chọn tập tin cần tải xuống.
3. Hệ thống kiểm tra quyền truy cập.
4. Hệ thống xác định vị trí lưu trữ tập tin.
5. Backend gửi yêu cầu truy xuất tập tin.
6. Hệ thống lưu trữ trả về dữ liệu tập tin.
7. Hệ thống cung cấp tập tin cho người dùng.
8. Thiết bị người dùng nhận tập tin.

**Luồng thay thế:**
- 3a. Người dùng không có quyền: Hệ thống từ chối truy cập.
- 4a. Tập tin không tồn tại: Hệ thống thông báo không tìm thấy tập tin.
- 6a. Không thể truy xuất dữ liệu: Hệ thống thông báo tải xuống thất bại.

**Điều kiện sau:**
- Người dùng nhận được tập tin nếu quá trình tải xuống thành công.
- Dữ liệu lưu trữ gốc không bị thay đổi.

### UC-08: Xóa tập tin

**Yêu cầu liên quan:** YC-09, YC-11

**Tác nhân:** Người dùng.

**Mục đích:** Cho phép người dùng xóa tập tin khỏi không gian lưu trữ của mình.

**Điều kiện trước:**
- Người dùng đã đăng nhập.
- Tập tin tồn tại.
- Người dùng có quyền xóa tập tin.

**Điều kiện kích hoạt:** Người dùng chọn chức năng xóa tập tin.

**Luồng chính:**
1. Người dùng mở danh sách tập tin.
2. Người dùng chọn tập tin cần xóa.
3. Hệ thống hiển thị yêu cầu xác nhận.
4. Người dùng xác nhận xóa.
5. Hệ thống kiểm tra quyền sở hữu.
6. Backend gửi yêu cầu xóa đến hệ thống lưu trữ.
7. Hệ thống lưu trữ thực hiện xóa dữ liệu tập tin.
8. Hệ thống cập nhật thông tin siêu dữ liệu.
9. Hệ thống cập nhật dung lượng đã sử dụng.
10. Hệ thống thông báo xóa thành công.

**Luồng thay thế:**
- 3a. Người dùng hủy thao tác: Hệ thống không thực hiện xóa.
- 5a. Người dùng không có quyền: Hệ thống từ chối yêu cầu.
- 7a. Không thể xóa dữ liệu: Hệ thống thông báo lỗi.
- 8a. Không thể cập nhật siêu dữ liệu: Hệ thống ghi nhận lỗi để xử lý đồng bộ.

**Điều kiện sau:**
- Tập tin được xóa thành công.
- Thông tin siêu dữ liệu và dung lượng sử dụng được cập nhật phù hợp.

### UC-09: Xem thông tin chi tiết tập tin

**Yêu cầu liên quan:** YC-10

**Tác nhân:** Người dùng.

**Mục đích:** Cho phép người dùng xem thông tin chi tiết của tập tin.

**Điều kiện trước:**
- Người dùng đã đăng nhập.
- Tập tin tồn tại và người dùng có quyền truy cập.

**Điều kiện kích hoạt:** Người dùng chọn một tập tin trong danh sách.

**Luồng chính:**
1. Người dùng chọn tập tin cần xem.
2. Hệ thống kiểm tra quyền truy cập.
3. Hệ thống truy xuất thông tin siêu dữ liệu.
4. Hệ thống hiển thị tên, kích thước, định dạng và thời gian tải lên.
5. Người dùng xem thông tin chi tiết.

**Luồng thay thế:**
- 2a. Người dùng không có quyền: Hệ thống từ chối truy cập.
- 3a. Không tìm thấy thông tin tập tin: Hệ thống thông báo lỗi.

**Điều kiện sau:**
- Thông tin chi tiết tập tin được hiển thị.

---

## 3.3. Nhóm quản lý dung lượng lưu trữ

### UC-10: Theo dõi dung lượng lưu trữ

**Yêu cầu liên quan:** YC-11, YC-13

**Tác nhân:** Người dùng.

**Mục đích:** Hiển thị tình trạng sử dụng dung lượng lưu trữ của tài khoản.

**Điều kiện trước:**
- Người dùng đã đăng nhập.
- Tài khoản có thông tin hạn mức lưu trữ.

**Điều kiện kích hoạt:** Người dùng truy cập trang tổng quan hoặc khu vực quản lý lưu trữ.

**Luồng chính:**
1. Người dùng mở trang tổng quan.
2. Hệ thống xác định hạn mức lưu trữ của tài khoản.
3. Hệ thống truy xuất thông tin dung lượng đã sử dụng.
4. Hệ thống tính dung lượng còn lại.
5. Hệ thống tính tỷ lệ sử dụng.
6. Hệ thống hiển thị tổng dung lượng, dung lượng đã sử dụng và dung lượng còn lại.

**Luồng thay thế:**
- 3a. Không thể truy xuất dữ liệu: Hệ thống thông báo không thể tải thông tin lưu trữ.

**Điều kiện sau:**
- Thông tin sử dụng dung lượng được hiển thị.

### UC-11: Kiểm tra hạn mức lưu trữ

**Yêu cầu liên quan:** YC-12

**Tác nhân:** Người dùng, Hệ thống.

**Mục đích:** Đảm bảo người dùng không tải tập tin vượt quá dung lượng được cấp.

**Điều kiện trước:**
- Người dùng đã đăng nhập.
- Tài khoản có hạn mức lưu trữ hợp lệ.

**Điều kiện kích hoạt:** Người dùng thực hiện yêu cầu tải tập tin lên.

**Luồng chính:**
1. Hệ thống nhận thông tin kích thước tập tin.
2. Hệ thống truy xuất hạn mức lưu trữ của người dùng.
3. Hệ thống xác định dung lượng đã sử dụng.
4. Hệ thống tính dung lượng còn lại.
5. Hệ thống so sánh kích thước tập tin với dung lượng còn lại.
6. Nếu dung lượng đáp ứng, hệ thống cho phép tiếp tục quá trình tải lên.

**Luồng thay thế:**
- 5a. Dung lượng không đủ: Hệ thống từ chối tải lên và thông báo lý do.

**Điều kiện sau:**
- Hệ thống xác định được người dùng có đủ dung lượng để tải tập tin hay không.

---

## 3.4. Nhóm quản lý gói dịch vụ

### UC-12: Xem danh sách gói dịch vụ

**Yêu cầu liên quan:** YC-14

**Tác nhân:** Khách truy cập, Người dùng.

**Mục đích:** Hiển thị các gói lưu trữ mà hệ thống đang cung cấp.

**Điều kiện trước:**
- Hệ thống có thông tin về các gói dịch vụ.

**Điều kiện kích hoạt:** Người dùng truy cập trang gói dịch vụ.

**Luồng chính:**
1. Người dùng mở trang gói dịch vụ.
2. Hệ thống truy xuất danh sách các gói đang được cung cấp.
3. Hệ thống lấy thông tin giá, dung lượng và thời hạn.
4. Hệ thống hiển thị danh sách gói dịch vụ.

**Luồng thay thế:**
- 2a. Không có gói dịch vụ khả dụng: Hệ thống thông báo hiện chưa có gói được cung cấp.

**Điều kiện sau:**
- Người dùng có thể xem và so sánh các gói dịch vụ.

### UC-13: Đăng ký gói dịch vụ

**Yêu cầu liên quan:** YC-15, YC-16, YC-17

**Tác nhân:** Người dùng.

**Mục đích:** Cho phép người dùng đăng ký một gói dịch vụ lưu trữ.

**Điều kiện trước:**
- Người dùng đã đăng nhập.
- Gói dịch vụ đang được cung cấp.

**Điều kiện kích hoạt:** Người dùng chọn đăng ký một gói dịch vụ.

**Luồng chính:**
1. Người dùng mở danh sách gói dịch vụ.
2. Người dùng chọn gói muốn đăng ký.
3. Hệ thống hiển thị thông tin gói, giá và thời hạn.
4. Người dùng xác nhận lựa chọn.
5. Hệ thống kiểm tra trạng thái gói dịch vụ.
6. Hệ thống tạo thông tin đăng ký.
7. Hệ thống xác định chi phí cần thanh toán.
8. Hệ thống chuyển người dùng sang quy trình thanh toán nếu gói yêu cầu thanh toán.
9. Sau khi thanh toán được xác nhận thành công, hệ thống kích hoạt gói dịch vụ.
10. Hệ thống cập nhật hạn mức lưu trữ tương ứng.
11. Hệ thống thông báo kết quả đăng ký.

**Luồng thay thế:**
- 5a. Gói dịch vụ không còn khả dụng: Hệ thống thông báo và yêu cầu chọn gói khác.
- 6a. Không thể tạo thông tin đăng ký: Hệ thống thông báo lỗi.
- 8a. Người dùng hủy thanh toán: Gói trả phí chưa được kích hoạt.
- 9a. Thanh toán thất bại: Hệ thống ghi nhận trạng thái giao dịch và không kích hoạt gói trả phí.

**Điều kiện sau:**
- Thông tin đăng ký được ghi nhận.
- Gói dịch vụ được kích hoạt khi đáp ứng điều kiện thanh toán.

---

## 3.5. Nhóm tính phí và thanh toán

### UC-14: Tính toán chi phí dịch vụ

**Yêu cầu liên quan:** YC-17

**Tác nhân:** Người dùng, Hệ thống.

**Mục đích:** Xác định số tiền người dùng cần thanh toán khi đăng ký dịch vụ.

**Điều kiện trước:**
- Người dùng đã chọn một gói dịch vụ.
- Gói dịch vụ có thông tin giá và thời hạn.

**Điều kiện kích hoạt:** Người dùng xác nhận đăng ký gói hoặc yêu cầu thanh toán.

**Luồng chính:**
1. Hệ thống tiếp nhận thông tin gói dịch vụ.
2. Hệ thống truy xuất giá và thời hạn của gói.
3. Hệ thống xác định các khoản phí áp dụng nếu có.
4. Hệ thống tính tổng số tiền cần thanh toán.
5. Hệ thống hiển thị thông tin chi phí cho người dùng.
6. Người dùng xác nhận tiếp tục thanh toán.

**Luồng thay thế:**
- 2a. Không tìm thấy thông tin giá: Hệ thống thông báo không thể xác định chi phí.
- 4a. Có lỗi khi tính toán: Hệ thống không tạo yêu cầu thanh toán.

**Điều kiện sau:**
- Tổng chi phí được xác định và hiển thị.

### UC-15: Thanh toán dịch vụ

**Yêu cầu liên quan:** YC-19

**Tác nhân:** Người dùng, Cổng thanh toán.

**Mục đích:** Thực hiện thanh toán cho gói dịch vụ đã đăng ký.

**Điều kiện trước:**
- Người dùng đã đăng nhập.
- Có thông tin gói dịch vụ cần thanh toán.
- Có thông tin số tiền cần thanh toán.

**Điều kiện kích hoạt:** Người dùng xác nhận thanh toán.

**Luồng chính:**
1. Người dùng xác nhận yêu cầu thanh toán.
2. Hệ thống tạo thông tin giao dịch.
3. Hệ thống tạo hóa đơn tương ứng.
4. Hệ thống gửi yêu cầu thanh toán đến cổng thanh toán nếu được tích hợp.
5. Cổng thanh toán tiếp nhận yêu cầu.
6. Người dùng thực hiện thanh toán.
7. Cổng thanh toán xử lý giao dịch.
8. Cổng thanh toán trả kết quả giao dịch.
9. Hệ thống kiểm tra và xác nhận kết quả thanh toán.
10. Hệ thống cập nhật trạng thái giao dịch.
11. Nếu thanh toán thành công, hệ thống kích hoạt gói dịch vụ.
12. Hệ thống cập nhật thông tin hóa đơn.
13. Hệ thống thông báo kết quả cho người dùng.

**Luồng thay thế:**
- 4a. Không kết nối được cổng thanh toán: Hệ thống ghi nhận lỗi và thông báo người dùng.
- 7a. Giao dịch thất bại: Hệ thống ghi nhận trạng thái thất bại.
- 8a. Chưa nhận được kết quả: Hệ thống giữ giao dịch ở trạng thái chờ xác nhận.
- 9a. Kết quả không hợp lệ: Hệ thống không kích hoạt gói dịch vụ.
- 11a. Gói dịch vụ chưa được thanh toán thành công: Không thay đổi trạng thái kích hoạt của gói trả phí.

**Điều kiện sau:**
- Giao dịch được ghi nhận.
- Hóa đơn được cập nhật.
- Gói dịch vụ được kích hoạt khi thanh toán thành công.

### UC-16: Xem hóa đơn và lịch sử thanh toán

**Yêu cầu liên quan:** YC-18, YC-20

**Tác nhân:** Người dùng.

**Mục đích:** Cho phép người dùng theo dõi hóa đơn và các giao dịch đã thực hiện.

**Điều kiện trước:**
- Người dùng đã đăng nhập.

**Điều kiện kích hoạt:** Người dùng truy cập khu vực hóa đơn hoặc lịch sử thanh toán.

**Luồng chính:**
1. Người dùng mở trang hóa đơn.
2. Hệ thống xác định tài khoản đang đăng nhập.
3. Hệ thống truy xuất danh sách hóa đơn thuộc tài khoản.
4. Hệ thống truy xuất thông tin giao dịch tương ứng.
5. Hệ thống hiển thị mã hóa đơn, số tiền, ngày tạo và trạng thái thanh toán.
6. Người dùng chọn một hóa đơn để xem chi tiết.

**Luồng thay thế:**
- 3a. Người dùng chưa có hóa đơn: Hệ thống hiển thị danh sách trống.
- 4a. Chưa có giao dịch: Hệ thống hiển thị thông tin phù hợp.

**Điều kiện sau:**
- Người dùng xem được hóa đơn và lịch sử thanh toán của tài khoản mình.

---

## 3.6. Nhóm quản trị hệ thống

### UC-17: Quản lý người dùng

**Yêu cầu liên quan:** YC-21

**Tác nhân:** Quản trị viên.

**Mục đích:** Cho phép quản trị viên quản lý các tài khoản trong hệ thống.

**Điều kiện trước:**
- Quản trị viên đã đăng nhập.
- Tài khoản có quyền quản trị.

**Điều kiện kích hoạt:** Quản trị viên truy cập trang quản lý người dùng.

**Luồng chính:**
1. Quản trị viên mở trang quản lý người dùng.
2. Hệ thống kiểm tra quyền quản trị.
3. Hệ thống truy xuất danh sách tài khoản.
4. Hệ thống hiển thị thông tin người dùng.
5. Quản trị viên chọn một tài khoản.
6. Hệ thống hiển thị thông tin chi tiết.
7. Quản trị viên chọn thao tác quản lý.
8. Hệ thống thực hiện thao tác được yêu cầu.
9. Hệ thống thông báo kết quả.

**Luồng thay thế:**
- 2a. Không có quyền quản trị: Hệ thống từ chối truy cập.
- 3a. Không có tài khoản phù hợp: Hệ thống hiển thị thông báo.
- 8a. Thao tác không hợp lệ: Hệ thống từ chối và thông báo lỗi.

**Điều kiện sau:**
- Thông tin hoặc trạng thái tài khoản được cập nhật nếu thao tác hợp lệ.

### UC-18: Quản lý gói dịch vụ

**Yêu cầu liên quan:** YC-22

**Tác nhân:** Quản trị viên.

**Mục đích:** Cho phép quản trị viên tạo và quản lý các gói lưu trữ.

**Điều kiện trước:**
- Quản trị viên đã đăng nhập.
- Quản trị viên có quyền quản lý gói dịch vụ.

**Điều kiện kích hoạt:** Quản trị viên truy cập trang quản lý gói dịch vụ.

**Luồng chính:**
1. Quản trị viên mở trang quản lý gói dịch vụ.
2. Hệ thống kiểm tra quyền quản trị.
3. Hệ thống hiển thị danh sách gói hiện có.
4. Quản trị viên chọn tạo mới hoặc chỉnh sửa gói.
5. Quản trị viên nhập thông tin tên gói, giá, dung lượng và thời hạn.
6. Hệ thống kiểm tra tính hợp lệ của dữ liệu.
7. Hệ thống lưu thông tin gói dịch vụ.
8. Hệ thống cập nhật danh sách gói.
9. Hệ thống thông báo kết quả.

**Luồng thay thế:**
- 2a. Không có quyền quản trị: Hệ thống từ chối truy cập.
- 6a. Thông tin không hợp lệ: Hệ thống yêu cầu chỉnh sửa.
- 7a. Lỗi khi lưu dữ liệu: Hệ thống thông báo thao tác thất bại.

**Điều kiện sau:**
- Thông tin gói dịch vụ được cập nhật.

### UC-19: Theo dõi hóa đơn và giao dịch

**Yêu cầu liên quan:** YC-23

**Tác nhân:** Quản trị viên.

**Mục đích:** Cho phép quản trị viên theo dõi các hóa đơn và giao dịch trong hệ thống.

**Điều kiện trước:**
- Quản trị viên đã đăng nhập.
- Có quyền truy cập chức năng quản trị thanh toán.

**Điều kiện kích hoạt:** Quản trị viên mở trang theo dõi thanh toán.

**Luồng chính:**
1. Quản trị viên truy cập trang quản lý thanh toán.
2. Hệ thống kiểm tra quyền truy cập.
3. Hệ thống truy xuất danh sách hóa đơn.
4. Hệ thống truy xuất danh sách giao dịch.
5. Hệ thống tổng hợp thông tin thanh toán.
6. Hệ thống hiển thị trạng thái giao dịch và thông tin hóa đơn.
7. Quản trị viên chọn giao dịch cần xem.
8. Hệ thống hiển thị thông tin chi tiết.

**Luồng thay thế:**
- 2a. Không có quyền quản trị: Hệ thống từ chối truy cập.
- 3a. Chưa có hóa đơn hoặc giao dịch: Hệ thống hiển thị danh sách trống.
- 4a. Không thể truy xuất dữ liệu: Hệ thống thông báo lỗi.

**Điều kiện sau:**
- Quản trị viên xem được thông tin hóa đơn và giao dịch trong hệ thống.

---

# 4. TỔNG HỢP CÁC CA SỬ DỤNG

| Mã | Tên ca sử dụng | Tác nhân chính | Yêu cầu liên quan |
|---|---|---|---|
| UC-01 | Đăng ký tài khoản | Khách truy cập | YC-01 |
| UC-02 | Đăng nhập | Khách truy cập | YC-02, YC-05 |
| UC-03 | Đăng xuất | Người dùng, Quản trị viên | YC-03 |
| UC-04 | Quản lý thông tin cá nhân | Người dùng | YC-04 |
| UC-05 | Xem danh sách tập tin | Người dùng | YC-06 |
| UC-06 | Tải tập tin lên | Người dùng | YC-07, YC-11, YC-12 |
| UC-07 | Tải tập tin xuống | Người dùng | YC-08 |
| UC-08 | Xóa tập tin | Người dùng | YC-09, YC-11 |
| UC-09 | Xem chi tiết tập tin | Người dùng | YC-10 |
| UC-10 | Theo dõi dung lượng | Người dùng | YC-11, YC-13 |
| UC-11 | Kiểm tra hạn mức | Người dùng, Hệ thống | YC-12 |
| UC-12 | Xem gói dịch vụ | Khách truy cập, Người dùng | YC-14 |
| UC-13 | Đăng ký gói dịch vụ | Người dùng | YC-15, YC-16, YC-17 |
| UC-14 | Tính chi phí | Người dùng, Hệ thống | YC-17 |
| UC-15 | Thanh toán dịch vụ | Người dùng, Cổng thanh toán | YC-19 |
| UC-16 | Xem hóa đơn và lịch sử | Người dùng | YC-18, YC-20 |
| UC-17 | Quản lý người dùng | Quản trị viên | YC-21 |
| UC-18 | Quản lý gói dịch vụ | Quản trị viên | YC-22 |
| UC-19 | Theo dõi hóa đơn và giao dịch | Quản trị viên | YC-23 |

---

# 5. CÁC QUY TẮC XỬ LÝ CHUNG

## 5.1. Xác thực và phân quyền

- Các chức năng quản lý dữ liệu cá nhân yêu cầu người dùng đã đăng nhập.
- Các chức năng quản trị yêu cầu tài khoản có quyền quản trị.
- Backend phải kiểm tra quyền truy cập trước khi xử lý yêu cầu.
- Người dùng không được truy cập dữ liệu của tài khoản khác trái phép.

## 5.2. Quản lý tập tin

- Mỗi tập tin phải được liên kết với tài khoản sở hữu.
- Mọi thao tác tải lên, tải xuống và xóa đều phải kiểm tra quyền.
- Dung lượng phải được kiểm tra trước khi tải tập tin lên.
- Thông tin siêu dữ liệu phải phù hợp với dữ liệu lưu trữ thực tế.

## 5.3. Quản lý giao dịch

- Mỗi yêu cầu thanh toán phải được gắn với một hóa đơn hoặc yêu cầu đăng ký tương ứng.
- Giao dịch phải có mã định danh để theo dõi.
- Chỉ xác nhận thanh toán thành công khi có kết quả hợp lệ.
- Không kích hoạt gói dịch vụ trả phí khi giao dịch chưa được xác nhận thành công.

---

# 6. CÁC VẤN ĐỀ CẦN THỐNG NHẤT

Những vấn đề sau cần được nhóm thống nhất trước khi hoàn thiện thiết kế và triển khai:

1. Có hỗ trợ chia sẻ tập tin giữa các tài khoản hay không?
2. Có hỗ trợ tạo thư mục và tổ chức tập tin theo thư mục hay không?
3. Có cho phép đăng ký nhiều gói dịch vụ cùng lúc hay chỉ một gói cho mỗi tài khoản?
4. Khi gói dịch vụ hết hạn, dung lượng vượt hạn mức sẽ được xử lý như thế nào?
5. Người dùng có được tự động gia hạn gói dịch vụ hay không?
6. Cổng thanh toán sẽ được tích hợp thực tế hay mô phỏng?
7. Tài khoản Admin được tạo sẵn hay được đăng ký theo cơ chế riêng?

Các quyết định cuối cùng sẽ được cập nhật trong tài liệu yêu cầu chức năng và thiết kế kiến trúc khi nhóm thống nhất phạm vi triển khai.

---

# 7. TÀI LIỆU LIÊN QUAN

- 01. Tổng quan dự án.
- 02. Tài liệu đặc tả yêu cầu chức năng.
- 03. Tài liệu đặc tả yêu cầu phi chức năng.

Tài liệu này là cơ sở để xây dựng sơ đồ Use Case, sơ đồ tuần tự và các tài liệu thiết kế kỹ thuật tiếp theo.