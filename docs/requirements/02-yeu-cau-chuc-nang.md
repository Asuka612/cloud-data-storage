# 02. TÀI LIỆU ĐẶC TẢ YÊU CẦU CHỨC NĂNG
## Hệ thống lưu trữ dữ liệu trên nền tảng điện toán đám mây

**Phiên bản tài liệu:** 1.0  
**Trạng thái:** Bản dự thảo  
**Tên dự án:** Cloud Data Storage System

---

# 1. GIỚI THIỆU

## 1.1. Mục đích

Tài liệu này mô tả các yêu cầu chức năng của hệ thống lưu trữ dữ liệu trên nền tảng điện toán đám mây.

Mục đích của tài liệu là xác định các chức năng mà hệ thống cần cung cấp cho từng nhóm người dùng, bao gồm quản lý tài khoản, quản lý tập tin, quản lý dung lượng lưu trữ, đăng ký gói dịch vụ, tính phí và thanh toán.

Tài liệu được sử dụng làm cơ sở cho các công việc tiếp theo:
- Thiết kế kiến trúc tổng thể của hệ thống.
- Thiết kế cơ sở dữ liệu.
- Xây dựng các giao diện lập trình ứng dụng (API).
- Phát triển giao diện người dùng.
- Triển khai và kiểm thử các chức năng.

## 1.2. Phạm vi yêu cầu

Các yêu cầu chức năng được chia thành những nhóm chính:

1. Quản lý tài khoản và xác thực người dùng.
2. Quản lý tập tin.
3. Quản lý dung lượng lưu trữ.
4. Quản lý gói dịch vụ.
5. Quản lý tính phí và thanh toán.
6. Quản trị hệ thống.

## 1.3. Giải thích thuật ngữ

| Thuật ngữ | Giải thích |
|---|---|
| Người dùng | Người sử dụng dịch vụ lưu trữ |
| Quản trị viên | Người quản lý và vận hành hệ thống |
| Lưu trữ đám mây | Hình thức lưu trữ dữ liệu trên hạ tầng điện toán đám mây |
| Siêu dữ liệu | Thông tin mô tả một tập tin |
| Hạn mức lưu trữ | Dung lượng tối đa người dùng được phép sử dụng |
| Gói dịch vụ | Gói lưu trữ mà người dùng đăng ký |
| Đăng ký dịch vụ | Thông tin về gói dịch vụ người dùng đã đăng ký |
| Tính phí | Quá trình xác định chi phí sử dụng dịch vụ |
| Hóa đơn | Thông tin về khoản tiền người dùng cần thanh toán |
| Giao dịch | Hoạt động thanh toán được ghi nhận trong hệ thống |

---

# 2. CÁC ĐỐI TƯỢNG SỬ DỤNG HỆ THỐNG

Hệ thống dự kiến có ba nhóm người dùng chính và một thành phần hỗ trợ thanh toán bên ngoài.

## 2.1. Khách truy cập

Là những người chưa đăng nhập vào hệ thống.

Các quyền hạn:
- Truy cập trang giới thiệu dịch vụ.
- Xem thông tin các gói lưu trữ.
- Đăng ký tài khoản mới.
- Đăng nhập vào hệ thống.

## 2.2. Người dùng đã đăng ký

Là những người đã có tài khoản và đăng nhập thành công.

Các quyền hạn:
- Xem và cập nhật thông tin cá nhân.
- Tải tập tin lên hệ thống.
- Tải tập tin từ hệ thống về thiết bị.
- Xem danh sách và thông tin tập tin.
- Xóa tập tin.
- Theo dõi dung lượng lưu trữ đã sử dụng.
- Xem và đăng ký các gói dịch vụ.
- Theo dõi thời hạn sử dụng gói dịch vụ.
- Xem hóa đơn và lịch sử thanh toán.

## 2.3. Quản trị viên

Là người chịu trách nhiệm quản lý và giám sát hoạt động của hệ thống.

Các quyền hạn:
- Xem và quản lý danh sách người dùng.
- Theo dõi trạng thái tài khoản.
- Khóa hoặc mở khóa tài khoản.
- Tạo và chỉnh sửa các gói dịch vụ.
- Quản lý giá và hạn mức lưu trữ.
- Theo dõi hóa đơn và giao dịch.
- Theo dõi tình trạng hoạt động của hệ thống.

## 2.4. Cổng thanh toán

Là hệ thống bên ngoài hỗ trợ xử lý các giao dịch thanh toán khi được tích hợp.

Nhiệm vụ:
- Tiếp nhận yêu cầu thanh toán.
- Xử lý giao dịch.
- Trả về kết quả giao dịch.
- Cung cấp thông tin trạng thái thanh toán cho hệ thống.

Nếu không có điều kiện tích hợp cổng thanh toán thực tế, chức năng này có thể được triển khai dưới dạng mô phỏng.

---

# 3. CÁC YÊU CẦU CHỨC NĂNG

Mỗi yêu cầu chức năng được gán một mã định danh để thuận tiện cho việc quản lý, phát triển và kiểm thử.

## 3.1. Quản lý tài khoản và xác thực người dùng

### YC-01: Đăng ký tài khoản

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống phải cho phép khách truy cập tạo tài khoản mới.

Yêu cầu:
- Cho phép nhập tên người dùng.
- Cho phép nhập địa chỉ email.
- Cho phép nhập mật khẩu.
- Cho phép xác nhận mật khẩu.
- Kiểm tra tính hợp lệ của thông tin đăng ký.
- Kiểm tra địa chỉ email đã được sử dụng hay chưa.
- Tạo tài khoản khi thông tin hợp lệ.

**Kết quả mong đợi:** Tài khoản được tạo thành công và người dùng có thể sử dụng tài khoản để đăng nhập.

### YC-02: Đăng nhập

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống phải cho phép người dùng đăng nhập bằng thông tin tài khoản.

Yêu cầu:
- Nhập địa chỉ email và mật khẩu.
- Kiểm tra thông tin xác thực.
- Xác định vai trò của người đăng nhập.
- Tạo phiên đăng nhập hoặc thông tin xác thực phù hợp.
- Hiển thị thông báo khi đăng nhập thất bại.

**Kết quả mong đợi:** Người dùng được đăng nhập thành công và truy cập giao diện tương ứng với vai trò của mình.

### YC-03: Đăng xuất

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống phải cung cấp chức năng đăng xuất.

Yêu cầu:
- Kết thúc phiên đăng nhập.
- Xóa hoặc vô hiệu hóa thông tin xác thực phía người dùng.
- Chuyển người dùng về trang chủ hoặc trang đăng nhập.

### YC-04: Quản lý thông tin cá nhân

**Mức độ ưu tiên:** Nên có.

Hệ thống cho phép người dùng xem và cập nhật thông tin cá nhân.

Yêu cầu:
- Xem thông tin tài khoản.
- Cập nhật tên hiển thị.
- Thay đổi mật khẩu.
- Xem thông tin gói dịch vụ hiện tại.

### YC-05: Phân quyền người dùng

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống phải phân quyền dựa trên vai trò của người dùng.

Yêu cầu:
- Khách truy cập chỉ được sử dụng các chức năng công khai.
- Người dùng chỉ được truy cập dữ liệu và chức năng được cấp quyền.
- Quản trị viên được phép sử dụng các chức năng quản trị.
- Ngăn chặn việc truy cập trái phép vào các chức năng không được cấp quyền.

---

## 3.2. Quản lý tập tin

### YC-06: Xem danh sách tập tin

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống cho phép người dùng xem danh sách các tập tin đã lưu trữ.

Thông tin hiển thị:
- Tên tập tin.
- Loại tập tin.
- Kích thước.
- Ngày tải lên.
- Trạng thái lưu trữ.

### YC-07: Tải tập tin lên

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống cho phép người dùng tải tập tin từ thiết bị cá nhân lên hệ thống lưu trữ đám mây.

Yêu cầu:
- Người dùng lựa chọn tập tin cần tải lên.
- Kiểm tra trạng thái đăng nhập.
- Kiểm tra dung lượng tập tin.
- Kiểm tra dung lượng lưu trữ còn lại.
- Kiểm tra các điều kiện tải lên được hệ thống quy định.
- Thực hiện lưu trữ tập tin.
- Ghi nhận siêu dữ liệu của tập tin.
- Cập nhật dung lượng đã sử dụng.

**Kết quả mong đợi:** Tập tin được lưu trữ thành công và xuất hiện trong danh sách tập tin của người dùng.

### YC-08: Tải tập tin xuống

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống cho phép người dùng tải tập tin đã lưu trữ về thiết bị cá nhân.

Yêu cầu:
- Xác định tập tin cần tải xuống.
- Kiểm tra quyền truy cập.
- Truy xuất tập tin từ hệ thống lưu trữ.
- Cung cấp tập tin cho người dùng tải về.

### YC-09: Xóa tập tin

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống cho phép người dùng xóa các tập tin không còn nhu cầu sử dụng.

Yêu cầu:
- Xác định tập tin cần xóa.
- Kiểm tra quyền sở hữu.
- Thực hiện xóa tập tin khỏi hệ thống lưu trữ.
- Cập nhật thông tin siêu dữ liệu.
- Cập nhật dung lượng đã sử dụng.

### YC-10: Xem thông tin chi tiết tập tin

**Mức độ ưu tiên:** Nên có.

Hệ thống cho phép người dùng xem thông tin chi tiết của từng tập tin.

Thông tin bao gồm:
- Tên tập tin.
- Kích thước.
- Định dạng.
- Thời gian tải lên.
- Thời gian cập nhật.
- Thông tin chủ sở hữu.

---

## 3.3. Quản lý dung lượng lưu trữ

### YC-11: Theo dõi dung lượng sử dụng

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống phải theo dõi dung lượng lưu trữ đã sử dụng của từng người dùng.

Yêu cầu:
- Tính tổng dung lượng các tập tin đang lưu trữ.
- Xác định dung lượng tối đa theo gói dịch vụ.
- Tính dung lượng còn lại.
- Cập nhật khi người dùng tải tập tin lên hoặc xóa tập tin.

### YC-12: Quản lý hạn mức lưu trữ

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống phải giới hạn dung lượng lưu trữ dựa trên gói dịch vụ của người dùng.

Yêu cầu:
- Kiểm tra dung lượng trước khi tải tập tin lên.
- Từ chối tải lên nếu vượt quá hạn mức cho phép.
- Cập nhật hạn mức khi gói dịch vụ thay đổi.
- Hiển thị tình trạng sử dụng dung lượng.

### YC-13: Hiển thị thông tin lưu trữ

**Mức độ ưu tiên:** Nên có.

Hệ thống cung cấp giao diện hiển thị tình trạng lưu trữ của người dùng.

Thông tin bao gồm:
- Tổng dung lượng được cấp.
- Dung lượng đã sử dụng.
- Dung lượng còn lại.
- Tỷ lệ sử dụng dung lượng.

---

## 3.4. Quản lý gói dịch vụ

### YC-14: Xem danh sách gói dịch vụ

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống cho phép người dùng xem danh sách các gói dịch vụ hiện có.

Thông tin hiển thị:
- Tên gói dịch vụ.
- Giá dịch vụ.
- Dung lượng lưu trữ.
- Thời hạn sử dụng.
- Các quyền lợi đi kèm.

### YC-15: Đăng ký gói dịch vụ

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống cho phép người dùng đăng ký gói dịch vụ lưu trữ.

Yêu cầu:
- Lựa chọn gói dịch vụ.
- Hiển thị giá và thời hạn sử dụng.
- Tạo thông tin đăng ký dịch vụ.
- Chuyển sang quy trình thanh toán nếu gói yêu cầu thanh toán.
- Kích hoạt gói sau khi hệ thống xác nhận thanh toán thành công.

### YC-16: Quản lý gói dịch vụ đã đăng ký

**Mức độ ưu tiên:** Nên có.

Hệ thống cho phép người dùng theo dõi thông tin gói dịch vụ hiện tại.

Yêu cầu:
- Xem gói dịch vụ đang sử dụng.
- Xem ngày bắt đầu.
- Xem ngày hết hạn.
- Theo dõi trạng thái đăng ký.
- Hỗ trợ thay đổi hoặc hủy gói theo chính sách của hệ thống.

---

## 3.5. Quản lý tính phí và thanh toán

### YC-17: Tính toán chi phí dịch vụ

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống phải tính toán chi phí dựa trên gói dịch vụ người dùng đăng ký.

Yêu cầu:
- Xác định gói dịch vụ.
- Xác định mức giá.
- Xác định thời hạn thanh toán.
- Tính tổng số tiền cần thanh toán.
- Lưu thông tin tính phí.

### YC-18: Quản lý hóa đơn

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống cho phép tạo và quản lý hóa đơn thanh toán.

Thông tin hóa đơn:
- Mã hóa đơn.
- Người dùng.
- Gói dịch vụ.
- Số tiền.
- Ngày tạo hóa đơn.
- Trạng thái thanh toán.

Người dùng có thể xem danh sách hóa đơn và thông tin chi tiết của từng hóa đơn.

### YC-19: Xử lý thanh toán

**Mức độ ưu tiên:** Bắt buộc.

Hệ thống phải cung cấp chức năng xử lý thanh toán.

Yêu cầu:
- Tạo yêu cầu thanh toán.
- Ghi nhận giao dịch.
- Tiếp nhận kết quả thanh toán.
- Cập nhật trạng thái giao dịch.
- Kích hoạt gói dịch vụ khi giao dịch thành công.
- Ghi nhận giao dịch thất bại khi thanh toán không thành công.

Cơ chế thanh toán có thể sử dụng môi trường thử nghiệm hoặc mô phỏng giao dịch tùy theo điều kiện triển khai của nhóm.

### YC-20: Xem lịch sử thanh toán

**Mức độ ưu tiên:** Nên có.

Hệ thống cho phép người dùng xem lịch sử các giao dịch đã thực hiện.

Thông tin bao gồm:
- Mã giao dịch.
- Thời gian giao dịch.
- Số tiền.
- Gói dịch vụ.
- Trạng thái giao dịch.

### Quy tắc thống nhất cho bản mô phỏng thanh toán

- Chỉ mô phỏng thanh toán để trình bày và kiểm thử; không kết nối cổng thanh toán thật và không yêu cầu thông tin thẻ.
- Khi thanh toán gói trả phí, giao diện cho người dùng chọn kết quả thành công hoặc thất bại; người dùng cũng có thể đóng mô phỏng trước khi chọn kết quả.
- Mỗi lần mô phỏng thành công hoặc thất bại tạo một giao dịch với phương thức `mock`.
- Nếu thất bại, giao dịch được ghi nhận là `FAILED`, hóa đơn và đăng ký kết thúc ở trạng thái thất bại. Người dùng có thể chọn lại gói từ đầu để tạo checkout mới; gói hiện tại không bị thay đổi.
- Nếu đóng mô phỏng trước khi chọn kết quả, checkout đang chờ được đóng và không tạo giao dịch; người dùng có thể chọn gói khác.
- Chỉ khi thành công, hóa đơn được đánh dấu đã thanh toán và gói mới được kích hoạt. Nếu người dùng đang có gói trả phí, gói đó kết thúc tại thời điểm gói mới được kích hoạt; không hoàn tiền hoặc cộng dồn thời gian còn lại.
- Mỗi người dùng chỉ có một gói hoạt động tại một thời điểm.
- Không thể tạo giao dịch cho gói đang sử dụng hoặc chuyển sang gói có giá bằng hay thấp hơn gói hiện tại. Chỉ gói có giá cao hơn mới được chọn khi đang có gói hoạt động.
- Khi chọn gói có giá cao hơn trong lúc gói trả phí hiện tại còn thời hạn, giao diện phải yêu cầu xác nhận trước khi tạo checkout.
- Gói Free có giá 0, được kích hoạt không cần thanh toán và không hết hạn. Sau khi gói trả phí hết hạn, người dùng có thể chọn Free hoặc gói khác.
- Gia hạn là thủ công; hệ thống không tự động tạo giao dịch khi gói hết hạn.
- Khi dung lượng đang dùng vượt hạn mức hiện tại, các tập tin vẫn được giữ; người dùng vẫn có thể xem, tải xuống và xóa tập tin nhưng không thể tải lên tập tin mới.

---

## 3.6. Quản trị hệ thống

### YC-21: Quản lý người dùng

**Mức độ ưu tiên:** Bắt buộc.

Quản trị viên có thể:
- Xem danh sách người dùng.
- Xem thông tin tài khoản.
- Theo dõi trạng thái tài khoản.
- Khóa hoặc mở khóa tài khoản theo quyền được cấp.

### YC-22: Quản lý gói dịch vụ

**Mức độ ưu tiên:** Bắt buộc.

Quản trị viên có thể:
- Tạo gói dịch vụ mới.
- Chỉnh sửa thông tin gói dịch vụ.
- Cập nhật giá dịch vụ.
- Cập nhật dung lượng lưu trữ.
- Cập nhật thời hạn sử dụng.
- Kích hoạt hoặc ngừng cung cấp gói dịch vụ.

### YC-23: Theo dõi hóa đơn và thanh toán

**Mức độ ưu tiên:** Nên có.

Quản trị viên có thể:
- Xem danh sách hóa đơn.
- Theo dõi trạng thái giao dịch.
- Xem lịch sử thanh toán.
- Theo dõi doanh thu được ghi nhận từ hệ thống.

---

# 4. CÁC QUY TẮC NGHIỆP VỤ

Các quy tắc nghiệp vụ xác định những điều kiện mà hệ thống phải tuân thủ trong quá trình hoạt động.

### QN-01: Quyền sở hữu tập tin

Mỗi tập tin phải được liên kết với một tài khoản sở hữu.

Người dùng chỉ được phép truy cập và thao tác trên những tập tin thuộc quyền sở hữu hoặc được cấp quyền truy cập.

### QN-02: Hạn mức lưu trữ

Tổng dung lượng các tập tin đang được lưu trữ không được vượt quá hạn mức được cấp cho người dùng.

### QN-03: Tính toán dung lượng

Dung lượng đã sử dụng được tính dựa trên tổng kích thước các tập tin đang được lưu trữ của người dùng.

### QN-04: Kích hoạt gói dịch vụ

Gói dịch vụ trả phí chỉ được kích hoạt sau khi hệ thống xác nhận giao dịch thanh toán thành công.

### QN-05: Tính chính xác của hóa đơn

Thông tin thanh toán phải được liên kết với hóa đơn và gói dịch vụ tương ứng.

### QN-06: Đồng bộ dữ liệu lưu trữ

Khi thực hiện tải tập tin lên hoặc xóa tập tin, thông tin siêu dữ liệu và dung lượng sử dụng phải được cập nhật phù hợp với trạng thái lưu trữ thực tế.

### QN-07: Phân quyền truy cập

Mỗi nhóm người dùng chỉ được thực hiện những chức năng mà hệ thống cho phép theo vai trò đã được cấp.

---

# 5. MỨC ĐỘ ƯU TIÊN CỦA YÊU CẦU

Các yêu cầu chức năng được phân loại thành ba mức độ ưu tiên:

| Mức độ | Ý nghĩa |
|---|---|
| Bắt buộc | Những chức năng cần phải hoàn thành để sản phẩm hoạt động theo yêu cầu chính |
| Nên có | Những chức năng quan trọng, cần ưu tiên triển khai sau nhóm chức năng bắt buộc |
| Có thể bổ sung | Những chức năng mở rộng nếu còn thời gian và điều kiện thực hiện |

Nhóm sẽ ưu tiên hoàn thành các chức năng bắt buộc trước, sau đó tiếp tục triển khai các chức năng còn lại.

---

# 6. TIÊU CHÍ NGHIỆM THU CHỨC NĂNG

Hệ thống được xem là đáp ứng những yêu cầu chức năng cốt lõi khi đạt được các tiêu chí sau:

1. Người dùng có thể đăng ký tài khoản và đăng nhập thành công.
2. Hệ thống phân biệt được quyền của người dùng và quản trị viên.
3. Người dùng có thể tải tập tin lên, tải tập tin xuống và xóa tập tin.
4. Tập tin sau khi tải lên được lưu trữ và có thể truy xuất lại.
5. Hệ thống theo dõi chính xác dung lượng sử dụng trong các trường hợp được kiểm thử.
6. Người dùng không thể tải tập tin vượt quá hạn mức lưu trữ.
7. Người dùng có thể xem và đăng ký gói dịch vụ.
8. Hệ thống có thể tạo hóa đơn và ghi nhận giao dịch.
9. Trạng thái gói dịch vụ được cập nhật theo kết quả thanh toán.
10. Quản trị viên có thể quản lý người dùng và các gói dịch vụ.

---

# 7. CÁC VẤN ĐỀ CẦN THỐNG NHẤT

Những nội dung dưới đây cần được nhóm thảo luận và thống nhất trước khi hoàn thiện thiết kế kỹ thuật:

1. Nền tảng lưu trữ dữ liệu sẽ được lựa chọn.
2. Mô hình lưu trữ được sử dụng: File Storage hay Object Storage.
3. Cách kết nối nền tảng lưu trữ với Backend.
4. Các loại gói dịch vụ và hạn mức dung lượng tương ứng.
5. Chính sách tính phí và thời hạn đăng ký.
6. Hình thức thanh toán: mô phỏng giao dịch hay tích hợp cổng thanh toán thử nghiệm.
7. Phạm vi chức năng chia sẻ tập tin và quản lý thư mục.

Các quyết định sau khi được thống nhất sẽ được cập nhật trong tài liệu thiết kế kiến trúc và tài liệu lựa chọn công nghệ của dự án.