// Đường dẫn gốc của các API giám sát hệ thống (khớp 1:1 với backend/app/api/admin/monitoring.py)
const BASE = "/api/admin";

export function createMonitoringApi(request) {
  return {
    // Lấy số liệu thống kê tổng quan hệ thống (người dùng, tệp, dung lượng, doanh thu...)
    getSystemStats: () => request("GET", `${BASE}/stats`),

    // Kiểm tra tình trạng sức khỏe hệ thống (kết nối CSDL MySQL và kho lưu trữ MinIO)
    getSystemHealth: () => request("GET", `${BASE}/system/health`),

    // Lấy danh sách nhật ký thao tác quản trị (lọc theo hành động, loại tài nguyên, người thực hiện, khoảng ngày, phân trang)
    listAuditLogs: (query) => request("GET", `${BASE}/audit-logs`, { query }),
  };
}
