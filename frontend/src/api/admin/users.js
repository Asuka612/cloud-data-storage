// Đường dẫn gốc của các API quản lý người dùng (khớp 1:1 với backend/app/api/admin/users.py)
const BASE = "/api/admin/users";

export function createUsersApi(request) {
  return {
    // Lấy danh sách người dùng
    // Tham số lọc: từ khóa tìm kiếm (search), vai trò (role), trạng thái (status), phân trang (skip, limit)
    listUsers: (query) => request("GET", BASE, { query }),

    // Lấy thông tin chi tiết một người dùng theo mã (dung lượng, gói hiện tại, tệp gần đây)
    getUserDetail: (userId) =>
      request("GET", `${BASE}/${encodeURIComponent(userId)}`),

    // Cập nhật trạng thái tài khoản người dùng (hoạt động: "active" hoặc khóa: "locked")
    updateUserStatus: (userId, body) =>
      request("PATCH", `${BASE}/${encodeURIComponent(userId)}/status`, { body }),

    // Thay đổi vai trò tài khoản (người dùng thường: "user" hoặc quản trị viên: "admin")
    updateUserRole: (userId, body) =>
      request("PATCH", `${BASE}/${encodeURIComponent(userId)}/role`, { body }),

    // Đặt lại mật khẩu mới cho người dùng (gửi { new_password })
    resetUserPassword: (userId, body) =>
      request("POST", `${BASE}/${encodeURIComponent(userId)}/reset-password`, { body }),

    // Gán hoặc chuyển đổi gói dịch vụ lưu trữ cho người dùng (gửi { plan_id })
    assignUserPlan: (userId, body) =>
      request("PATCH", `${BASE}/${encodeURIComponent(userId)}/plan`, { body }),
  };
}
