# 01. PROJECT OVERVIEW
## Cloud Data Storage System

### 1. Introduction

Cloud Data Storage System là hệ thống cung cấp dịch vụ lưu trữ và quản lý dữ liệu trên nền tảng điện toán đám mây.

Hệ thống cho phép người dùng đăng ký tài khoản, đăng nhập, tải lên, tải xuống, quản lý và truy cập dữ liệu thông qua giao diện web mà không cần trực tiếp quản lý hạ tầng lưu trữ vật lý.

Dự án hướng đến việc xây dựng một nền tảng lưu trữ dữ liệu trực tuyến, cung cấp các gói dịch vụ lưu trữ khác nhau, quản lý dung lượng sử dụng và hỗ trợ các chức năng billing, thanh toán cho người dùng.

### 2. Problem Statement

Trong quá trình sử dụng và quản lý dữ liệu, người dùng thường gặp một số vấn đề:

- Dung lượng lưu trữ trên thiết bị cá nhân có giới hạn.
- Khó truy cập và đồng bộ dữ liệu khi sử dụng nhiều thiết bị.
- Việc quản lý, chia sẻ và bảo vệ dữ liệu có thể gặp nhiều khó khăn.
- Việc đầu tư và vận hành hệ thống lưu trữ riêng đòi hỏi chi phí và kiến thức kỹ thuật.

Hệ thống Cloud Data Storage được xây dựng nhằm cung cấp một giải pháp lưu trữ tập trung, hỗ trợ truy cập dữ liệu trực tuyến và quản lý tài nguyên lưu trữ theo nhu cầu.

### 3. Project Objectives

Các mục tiêu chính của dự án:

- Xây dựng hệ thống lưu trữ dữ liệu trên nền tảng Cloud Computing.
- Cung cấp giao diện web để người dùng quản lý dữ liệu.
- Hỗ trợ đăng ký, đăng nhập và quản lý tài khoản.
- Cung cấp các chức năng upload, download và quản lý file.
- Theo dõi dung lượng lưu trữ của từng người dùng.
- Xây dựng cơ chế quản lý các gói dịch vụ.
- Triển khai chức năng billing, quản lý hóa đơn và thanh toán.
- Đảm bảo tính bảo mật, khả năng mở rộng và độ ổn định của hệ thống trong phạm vi dự án.

### 4. Project Scope

#### 4.1. In Scope

Các chức năng dự kiến triển khai:

**User Management**
- Đăng ký tài khoản.
- Đăng nhập và đăng xuất.
- Quản lý thông tin tài khoản.

**File Management**
- Upload file.
- Download file.
- Xem danh sách file.
- Xóa file.
- Quản lý thông tin và dung lượng file.

**Storage Management**
- Quản lý dung lượng lưu trữ.
- Theo dõi dung lượng đã sử dụng.
- Giới hạn dung lượng theo gói dịch vụ.

**Subscription Management**
- Hiển thị các gói dịch vụ.
- Đăng ký và quản lý gói dịch vụ.
- Theo dõi thời hạn sử dụng gói.

**Billing and Payment**
- Tính toán chi phí dịch vụ.
- Quản lý hóa đơn.
- Ghi nhận giao dịch thanh toán.
- Theo dõi trạng thái thanh toán.

**Administration**
- Quản lý tài khoản người dùng.
- Quản lý các gói dịch vụ.
- Theo dõi tình trạng sử dụng dịch vụ.

#### 4.2. Out of Scope

Những chức năng chưa nằm trong phạm vi triển khai ban đầu:

- Xây dựng trung tâm dữ liệu vật lý riêng.
- Xây dựng hệ thống phân tán quy mô doanh nghiệp.
- Triển khai hệ thống thanh toán tài chính thực tế nếu không có điều kiện tích hợp phù hợp.
- Cam kết mức độ sẵn sàng và hiệu suất ở quy mô thương mại.

### 5. Target Users

**Guest**
- Truy cập trang giới thiệu dịch vụ.
- Đăng ký tài khoản.
- Đăng nhập vào hệ thống.

**Registered User**
- Quản lý tài khoản cá nhân.
- Upload, download và quản lý file.
- Theo dõi dung lượng lưu trữ.
- Đăng ký và quản lý gói dịch vụ.
- Theo dõi hóa đơn và thanh toán.

**Administrator**
- Quản lý người dùng.
- Quản lý gói dịch vụ.
- Theo dõi hoạt động và tình trạng sử dụng hệ thống.
- Quản lý thông tin billing và thanh toán.

### 6. System Overview

Hệ thống dự kiến được tổ chức thành các thành phần chính:

- Frontend: Cung cấp giao diện tương tác với người dùng.
- Backend: Xử lý nghiệp vụ, xác thực, phân quyền và quản lý các yêu cầu.
- Database: Lưu trữ thông tin tài khoản, metadata của file, gói dịch vụ và giao dịch.
- Cloud Storage: Lưu trữ nội dung các file của người dùng.
- Billing and Payment: Quản lý chi phí dịch vụ, hóa đơn và giao dịch thanh toán.

Các thành phần sẽ phối hợp với nhau thông qua những giao diện giao tiếp và API phù hợp.

### 7. Expected Outcomes

Sau khi hoàn thành, dự án hướng đến một hệ thống có khả năng:

- Cung cấp dịch vụ lưu trữ dữ liệu trực tuyến.
- Cho phép người dùng quản lý file thông qua website.
- Quản lý tài khoản và phân quyền người dùng.
- Kiểm soát dung lượng lưu trữ.
- Cung cấp các gói dịch vụ lưu trữ.
- Quản lý billing, hóa đơn và thanh toán.
- Có thể triển khai và vận hành trong môi trường Cloud Computing.

### 8. Constraints and Assumptions

- Dự án được thực hiện trong phạm vi bài tập nhóm môn Điện toán đám mây.
- Hệ thống sử dụng các nền tảng và phần mềm phù hợp với khả năng triển khai của nhóm.
- Cơ chế thanh toán có thể sử dụng môi trường thử nghiệm hoặc mô phỏng giao dịch.
- Khả năng mở rộng và tính sẵn sàng được đánh giá trong phạm vi hạ tầng triển khai thực tế.
- Công nghệ lưu trữ, framework và mô hình triển khai sẽ được xác định trong tài liệu thiết kế kỹ thuật.