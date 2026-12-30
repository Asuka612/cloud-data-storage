// Đường dẫn gốc của các API quản trị thanh toán (khớp 1:1 với backend/app/api/admin/billing.py)
const BASE = "/api/admin";

export function createBillingApi(request) {
  return {
    // Lấy danh sách các gói đăng ký của người dùng
    // Tham số lọc: trạng thái (status), mã người dùng (user_id), mã gói (plan_id), phân trang (skip, limit)
    listSubscriptions: (query) =>
      request("GET", `${BASE}/subscriptions`, { query }),

    // Duyệt yêu cầu đăng ký gói đang chờ xử lý (kích hoạt gói + đánh dấu hóa đơn đã thanh toán)
    approveSubscription: (subscriptionId) =>
      request("POST", `${BASE}/subscriptions/${encodeURIComponent(subscriptionId)}/approve`),

    // Hủy yêu cầu đăng ký gói đang chờ xử lý (hủy luôn hóa đơn chờ liên quan nếu có)
    cancelSubscription: (subscriptionId) =>
      request("POST", `${BASE}/subscriptions/${encodeURIComponent(subscriptionId)}/cancel`),

    // Lấy danh sách hóa đơn
    // Tham số lọc: trạng thái, mã người dùng, từ khóa tìm kiếm, từ ngày, đến ngày, phân trang
    listInvoices: (query) => request("GET", `${BASE}/invoices`, { query }),

    // Lấy thông tin chi tiết một hóa đơn theo mã hóa đơn (kèm lịch sử thanh toán liên quan)
    getInvoiceDetail: (invoiceId) =>
      request("GET", `${BASE}/invoices/${encodeURIComponent(invoiceId)}`),

    // Lấy danh sách giao dịch thanh toán
    // Tham số lọc: trạng thái, phương thức thanh toán, mã người dùng, từ khóa, khoảng ngày, phân trang
    listPayments: (query) => request("GET", `${BASE}/payments`, { query }),

    // Lấy thông tin chi tiết một giao dịch thanh toán theo mã giao dịch
    getPaymentDetail: (paymentId) =>
      request("GET", `${BASE}/payments/${encodeURIComponent(paymentId)}`),

    // Lấy báo cáo tổng quan doanh thu (tổng tiền, theo gói dịch vụ và theo tháng)
    // Tham số lọc: từ ngày (date_from), đến ngày (date_to)
    getRevenueSummary: (query) => request("GET", `${BASE}/revenue`, { query }),
  };
}
