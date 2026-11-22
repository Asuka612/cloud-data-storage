# 03. TÀI LIỆU ĐẶC TẢ YÊU CẦU PHI CHỨC NĂNG
## Hệ thống lưu trữ dữ liệu trên nền tảng điện toán đám mây

**Phiên bản tài liệu:** 1.0  
**Trạng thái:** Bản dự thảo  
**Tên dự án:** Cloud Data Storage System

---

# 1. GIỚI THIỆU

## 1.1. Mục đích

Tài liệu này mô tả các yêu cầu phi chức năng của hệ thống Cloud Data Storage.

Các yêu cầu phi chức năng xác định những tiêu chí về chất lượng, hiệu suất, bảo mật, độ tin cậy và khả năng vận hành của hệ thống.

Mục đích của tài liệu là xác định các tiêu chuẩn mà hệ thống cần đáp ứng bên cạnh những chức năng đã được mô tả trong tài liệu đặc tả yêu cầu chức năng.

Tài liệu được sử dụng làm cơ sở cho:
- Thiết kế kiến trúc hệ thống.
- Lựa chọn công nghệ và nền tảng triển khai.
- Xây dựng các cơ chế bảo mật và quản lý dữ liệu.
- Kiểm thử hiệu suất và chất lượng dịch vụ.
- Đánh giá khả năng đáp ứng của hệ thống sau khi triển khai.

## 1.2. Phạm vi

Các yêu cầu phi chức năng được chia thành những nhóm sau:

1. Yêu cầu về bảo mật.
2. Yêu cầu về hiệu suất.
3. Yêu cầu về tính sẵn sàng và độ tin cậy.
4. Yêu cầu về khả năng mở rộng.
5. Yêu cầu về tính toàn vẹn và nhất quán dữ liệu.
6. Yêu cầu về khả năng sử dụng.
7. Yêu cầu về khả năng tương thích.
8. Yêu cầu về sao lưu và phục hồi.
9. Yêu cầu về khả năng bảo trì và phát triển.
10. Yêu cầu về giám sát và chất lượng dịch vụ.

---

# 2. YÊU CẦU VỀ BẢO MẬT

## 2.1. Xác thực người dùng

**Mã yêu cầu:** NFR-SEC-01

- Hệ thống phải xác thực người dùng trước khi cho phép truy cập các chức năng yêu cầu đăng nhập.
- Thông tin đăng nhập phải được kiểm tra ở phía Backend.
- Mật khẩu phải được lưu trữ dưới dạng mã băm an toàn, không lưu dưới dạng văn bản thuần.
- Hệ thống phải có cơ chế bảo vệ phiên đăng nhập hoặc thông tin xác thực của người dùng.

## 2.2. Phân quyền truy cập

**Mã yêu cầu:** NFR-SEC-02

- Hệ thống phải thực hiện kiểm tra quyền truy cập đối với các chức năng và tài nguyên.
- Người dùng không được phép truy cập dữ liệu thuộc tài khoản khác khi không có quyền.
- Các chức năng quản trị chỉ được phép sử dụng bởi tài khoản có quyền quản trị.
- Việc kiểm tra quyền phải được thực hiện ở phía Backend, không chỉ dựa vào giao diện người dùng.

## 2.3. Bảo vệ dữ liệu

**Mã yêu cầu:** NFR-SEC-03

- Dữ liệu cá nhân và thông tin tài khoản phải được bảo vệ khỏi truy cập trái phép.
- Hệ thống cần sử dụng kết nối bảo mật khi triển khai truy cập qua Internet.
- Thông tin xác thực và các khóa truy cập dịch vụ phải được quản lý an toàn.
- Không đưa mật khẩu, khóa bí mật hoặc thông tin nhạy cảm vào mã nguồn công khai.

## 2.4. Bảo mật tập tin

**Mã yêu cầu:** NFR-SEC-04

- Hệ thống phải kiểm tra quyền sở hữu trước khi người dùng truy cập, tải xuống hoặc xóa tập tin.
- Tập tin tải lên phải được kiểm tra theo các quy tắc và giới hạn do hệ thống quy định.
- Hệ thống cần hạn chế các tập tin không hợp lệ hoặc có nguy cơ gây mất an toàn.
- Đường dẫn và thông tin lưu trữ nội bộ không được cung cấp trực tiếp cho người dùng nếu không cần thiết.

---

# 3. YÊU CẦU VỀ HIỆU SUẤT

## 3.1. Thời gian phản hồi

**Mã yêu cầu:** NFR-PER-01

- Các thao tác thông thường như đăng nhập, xem danh sách tập tin và xem thông tin tài khoản cần có thời gian phản hồi hợp lý.
- Các yêu cầu từ giao diện đến Backend cần được xử lý hiệu quả.
- Hệ thống cần hạn chế thời gian chờ không cần thiết trong quá trình sử dụng.

Mục tiêu kiểm thử đề xuất: Các thao tác API thông thường phản hồi trong vòng 3 giây trong môi trường kiểm thử có điều kiện mạng và tài nguyên phù hợp.

## 3.2. Hiệu suất tải tập tin

**Mã yêu cầu:** NFR-PER-02

- Hệ thống phải hỗ trợ tải lên và tải xuống tập tin theo giới hạn được quy định.
- Quá trình truyền dữ liệu cần ổn định.
- Hệ thống phải thông báo trạng thái khi quá trình tải tập tin thành công hoặc thất bại.
- Hiệu suất truyền tải phụ thuộc vào kích thước tập tin, băng thông mạng và năng lực của hệ thống lưu trữ.

## 3.3. Xử lý nhiều yêu cầu

**Mã yêu cầu:** NFR-PER-03

- Hệ thống cần hỗ trợ nhiều người dùng thực hiện các thao tác đồng thời trong phạm vi tài nguyên triển khai.
- Các thao tác của người dùng không được làm ảnh hưởng đến dữ liệu của tài khoản khác.
- Hệ thống cần hạn chế tình trạng quá tải khi có nhiều yêu cầu được gửi cùng lúc.

---

# 4. YÊU CẦU VỀ TÍNH SẴN SÀNG VÀ ĐỘ TIN CẬY

## 4.1. Tính sẵn sàng

**Mã yêu cầu:** NFR-AVL-01

- Hệ thống cần có khả năng phục vụ người dùng khi các thành phần cần thiết đang hoạt động bình thường.
- Các dịch vụ quan trọng như Backend, Database và Cloud Storage cần được kiểm tra trạng thái hoạt động.
- Hệ thống cần thông báo khi xảy ra sự cố ảnh hưởng đến việc sử dụng dịch vụ.

## 4.2. Độ tin cậy

**Mã yêu cầu:** NFR-REL-01

- Hệ thống phải đảm bảo các thao tác lưu trữ và truy xuất tập tin được thực hiện chính xác.
- Không được ghi nhận tải lên thành công khi tập tin chưa được lưu trữ thành công.
- Các lỗi xảy ra trong quá trình xử lý phải được ghi nhận và thông báo phù hợp.
- Thông tin tập tin và dung lượng sử dụng cần được duy trì nhất quán.

## 4.3. Khả năng phục hồi dịch vụ

**Mã yêu cầu:** NFR-REL-02

- Hệ thống cần có khả năng khởi động lại các dịch vụ sau khi xảy ra lỗi trong phạm vi môi trường triển khai.
- Các thành phần cần có cơ chế kiểm tra trạng thái hoạt động.
- Dữ liệu đã được lưu trữ thành công cần có khả năng được truy xuất lại sau khi dịch vụ được phục hồi.

---

# 5. YÊU CẦU VỀ KHẢ NĂNG MỞ RỘNG

## 5.1. Mở rộng dung lượng lưu trữ

**Mã yêu cầu:** NFR-SCA-01

- Hệ thống cần hỗ trợ mở rộng dung lượng lưu trữ khi nhu cầu sử dụng tăng lên.
- Việc mở rộng dung lượng không nên yêu cầu thay đổi toàn bộ kiến trúc ứng dụng.
- Hệ thống cần hỗ trợ quản lý dung lượng theo từng người dùng.

## 5.2. Mở rộng số lượng người dùng

**Mã yêu cầu:** NFR-SCA-02

- Kiến trúc hệ thống cần cho phép bổ sung tài nguyên khi số lượng người dùng tăng.
- Các thành phần Frontend, Backend, Database và Storage cần được tổ chức hợp lý để thuận tiện nâng cấp.
- Việc tăng tài nguyên cần có khả năng thực hiện mà không ảnh hưởng không cần thiết đến dữ liệu hiện có.

## 5.3. Khả năng mở rộng chức năng

**Mã yêu cầu:** NFR-SCA-03

- Hệ thống cần có cấu trúc cho phép bổ sung chức năng mới.
- Các module cần được tổ chức để hạn chế sự phụ thuộc không cần thiết.
- Có thể mở rộng các chức năng như chia sẻ tập tin, đồng bộ dữ liệu hoặc bổ sung gói dịch vụ trong tương lai.

---

# 6. YÊU CẦU VỀ TÍNH TOÀN VẸN VÀ NHẤT QUÁN DỮ LIỆU

## 6.1. Tính toàn vẹn dữ liệu

**Mã yêu cầu:** NFR-DAT-01

- Dữ liệu tập tin phải được lưu trữ và truy xuất chính xác.
- Thông tin siêu dữ liệu phải liên kết đúng với tập tin tương ứng.
- Không được cho phép người dùng sửa đổi dữ liệu thuộc tài khoản khác trái phép.

## 6.2. Tính nhất quán dữ liệu

**Mã yêu cầu:** NFR-DAT-02

- Thông tin tập tin trong Database phải phù hợp với trạng thái lưu trữ thực tế.
- Dung lượng đã sử dụng phải được cập nhật khi có thay đổi.
- Thông tin hóa đơn, giao dịch và gói dịch vụ phải được liên kết chính xác.
- Hệ thống cần xử lý các trường hợp phát sinh lỗi giữa quá trình lưu trữ và cập nhật dữ liệu.

## 6.3. Kiểm soát dung lượng

**Mã yêu cầu:** NFR-DAT-03

- Dung lượng sử dụng phải được tính toán thống nhất.
- Hệ thống phải tránh tình trạng ghi nhận trùng hoặc thiếu dung lượng.
- Các thao tác tải lên và xóa tập tin cần được kiểm tra để hạn chế sai lệch dữ liệu thống kê.

---

# 7. YÊU CẦU VỀ KHẢ NĂNG SỬ DỤNG

## 7.1. Giao diện người dùng

**Mã yêu cầu:** NFR-USA-01

- Giao diện cần được thiết kế rõ ràng và dễ sử dụng.
- Các chức năng chính phải được bố trí hợp lý.
- Người dùng có thể dễ dàng tìm kiếm và quản lý các chức năng lưu trữ.
- Giao diện cần hiển thị rõ dung lượng đã sử dụng và dung lượng còn lại.

## 7.2. Thông báo và phản hồi

**Mã yêu cầu:** NFR-USA-02

- Hệ thống cần cung cấp thông báo khi thao tác thành công hoặc thất bại.
- Các lỗi cần có nội dung dễ hiểu.
- Quá trình tải tập tin cần hiển thị trạng thái xử lý khi phù hợp.
- Hệ thống cần cung cấp thông báo khi người dùng vượt quá hạn mức lưu trữ.

## 7.3. Khả năng tiếp cận

**Mã yêu cầu:** NFR-USA-03

- Giao diện cần hiển thị phù hợp trên máy tính và các kích thước màn hình phổ biến.
- Các thành phần giao diện cần có cách bố trí thống nhất.
- Nội dung và thông báo cần rõ ràng, dễ đọc.

---

# 8. YÊU CẦU VỀ KHẢ NĂNG TƯƠNG THÍCH

## 8.1. Trình duyệt

**Mã yêu cầu:** NFR-COM-01

Hệ thống cần hỗ trợ các trình duyệt phổ biến:
- Google Chrome.
- Microsoft Edge.
- Mozilla Firefox.

Các chức năng chính cần được kiểm tra trên những trình duyệt được lựa chọn.

## 8.2. Khả năng tích hợp

**Mã yêu cầu:** NFR-COM-02

- Các thành phần trong hệ thống cần có khả năng giao tiếp thông qua những giao diện và API phù hợp.
- Backend cần hỗ trợ kết nối với Database và nền tảng lưu trữ.
- Hệ thống cần có khả năng tích hợp với dịch vụ thanh toán thử nghiệm nếu được sử dụng.
- Việc thay đổi một thành phần không nên gây ảnh hưởng không cần thiết đến những thành phần còn lại.

---

# 9. YÊU CẦU VỀ SAO LƯU VÀ PHỤC HỒI

## 9.1. Sao lưu dữ liệu

**Mã yêu cầu:** NFR-BCK-01

- Hệ thống cần có phương án sao lưu dữ liệu quan trọng.
- Các thông tin tài khoản, metadata, gói dịch vụ và giao dịch cần được xem xét trong kế hoạch sao lưu.
- Cấu hình quan trọng của hệ thống cần được lưu trữ an toàn.
- Dữ liệu sao lưu cần được bảo vệ khỏi truy cập trái phép.

## 9.2. Phục hồi dữ liệu

**Mã yêu cầu:** NFR-BCK-02

- Hệ thống cần có phương án khôi phục dữ liệu từ bản sao lưu.
- Sau khi phục hồi, cần kiểm tra tính toàn vẹn của dữ liệu.
- Cần kiểm tra khả năng truy xuất tập tin và thông tin metadata sau quá trình phục hồi.

---

# 10. YÊU CẦU VỀ KHẢ NĂNG BẢO TRÌ

## 10.1. Tổ chức hệ thống

**Mã yêu cầu:** NFR-MNT-01

- Mã nguồn cần được tổ chức theo các thành phần và chức năng riêng biệt.
- Frontend, Backend, Database và Storage cần có cấu trúc rõ ràng.
- Hạn chế sự phụ thuộc không cần thiết giữa các module.

## 10.2. Khả năng cập nhật

**Mã yêu cầu:** NFR-MNT-02

- Hệ thống cần thuận tiện cho việc sửa lỗi và bổ sung chức năng.
- Các cấu hình triển khai cần được quản lý rõ ràng.
- Việc cập nhật một module cần hạn chế ảnh hưởng đến các thành phần khác.

## 10.3. Tài liệu và mã nguồn

**Mã yêu cầu:** NFR-MNT-03

- Mã nguồn cần có cách đặt tên thống nhất và dễ đọc.
- Các chức năng quan trọng cần có mô tả hoặc chú thích phù hợp.
- Cần duy trì tài liệu kỹ thuật và hướng dẫn triển khai.
- Mã nguồn được quản lý và theo dõi thay đổi thông qua Git.

---

# 11. YÊU CẦU VỀ GIÁM SÁT VÀ CHẤT LƯỢNG DỊCH VỤ

## 11.1. Giám sát hoạt động

**Mã yêu cầu:** NFR-MON-01

- Hệ thống cần ghi nhận các lỗi xảy ra trong quá trình hoạt động.
- Các dịch vụ quan trọng cần có khả năng kiểm tra trạng thái.
- Cần theo dõi các hoạt động liên quan đến đăng nhập, tải tập tin và thanh toán.
- Nhật ký hoạt động không được lưu trữ mật khẩu hoặc thông tin xác thực nhạy cảm.

## 11.2. Theo dõi chất lượng dịch vụ

**Mã yêu cầu:** NFR-MON-02

Hệ thống cần được đánh giá dựa trên các tiêu chí chất lượng dịch vụ:

| Tiêu chí | Nội dung đánh giá |
|---|---|
| Tính sẵn sàng | Khả năng truy cập và hoạt động của dịch vụ |
| Độ tin cậy | Tỷ lệ xử lý thành công của các yêu cầu |
| Khả năng mở rộng | Khả năng đáp ứng khi nhu cầu sử dụng tăng |
| Hiệu quả | Năng lực xử lý và thời gian phản hồi |
| Khả năng thích ứng | Khả năng tích hợp với các thành phần khác |
| Khả năng phục hồi | Khả năng khôi phục sau khi xảy ra lỗi |

## 11.3. Thỏa thuận mức độ dịch vụ

**Mã yêu cầu:** NFR-MON-03

Đối với hệ thống cung cấp dịch vụ lưu trữ đám mây, cần xác định những tiêu chí chất lượng và trách nhiệm cung cấp dịch vụ.

Trong phạm vi dự án:
- Xác định các tiêu chí đánh giá chất lượng dịch vụ.
- Theo dõi tình trạng hoạt động của các thành phần.
- Ghi nhận sự cố và kết quả xử lý.
- Xác định những giới hạn dịch vụ dựa trên năng lực hạ tầng triển khai.

Các cam kết chính thức về thời gian hoạt động, thời gian phục hồi và chất lượng dịch vụ chỉ được xác định khi có đủ điều kiện kiểm thử và đo lường.

---

# 12. TIÊU CHÍ KIỂM TRA VÀ ĐÁNH GIÁ

Các yêu cầu phi chức năng sẽ được đánh giá thông qua những hoạt động kiểm thử và quan sát thực tế.

| Nhóm yêu cầu | Phương pháp đánh giá |
|---|---|
| Bảo mật | Kiểm tra đăng nhập, phân quyền và quyền truy cập tập tin |
| Hiệu suất | Đo thời gian phản hồi API và thời gian truyền tập tin |
| Tính sẵn sàng | Kiểm tra trạng thái hoạt động của dịch vụ |
| Độ tin cậy | Thử nghiệm các thao tác lưu trữ và truy xuất |
| Khả năng mở rộng | Kiểm tra khi tăng dung lượng hoặc số lượng yêu cầu |
| Tính toàn vẹn | Đối chiếu dữ liệu trong Database và Storage |
| Khả năng sử dụng | Kiểm tra giao diện và thao tác người dùng |
| Tương thích | Kiểm tra trên các trình duyệt được hỗ trợ |
| Sao lưu và phục hồi | Thực hiện sao lưu và khôi phục thử nghiệm |
| Khả năng bảo trì | Kiểm tra cấu trúc mã nguồn và tài liệu |
| Giám sát | Kiểm tra nhật ký và thông tin trạng thái dịch vụ |

---

# 13. CÁC VẤN ĐỀ CẦN THỐNG NHẤT

Những nội dung dưới đây cần được nhóm xác định trước khi hoàn thiện thiết kế và triển khai:

1. Mục tiêu thời gian phản hồi của các API.
2. Dung lượng tập tin tối đa được phép tải lên.
3. Số lượng người dùng đồng thời cần hỗ trợ trong môi trường kiểm thử.
4. Cơ chế sao lưu dữ liệu và thời gian thực hiện.
5. Cách bảo vệ dữ liệu khi truyền tải và lưu trữ.
6. Cơ chế giám sát và ghi nhận lỗi.
7. Mức độ sẵn sàng và khả năng phục hồi phù hợp với hạ tầng thực tế.

Các chỉ tiêu định lượng sẽ được thống nhất dựa trên công nghệ, tài nguyên triển khai và kết quả kiểm thử của nhóm.