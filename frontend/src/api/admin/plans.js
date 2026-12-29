// Đường dẫn gốc của các API quản lý gói dịch vụ (khớp 1:1 với backend/app/api/admin/plans.py)
const BASE = "/api/admin/plans";

export function createPlansApi(request) {
  return {
    // Lấy danh sách tất cả gói dịch vụ (lọc theo trạng thái kích hoạt và từ khóa tìm kiếm)
    listPlans: (query) => request("GET", BASE, { query }),

    // Lấy thông tin chi tiết một gói dịch vụ theo mã gói
    getPlanDetail: (planId) =>
      request("GET", `${BASE}/${encodeURIComponent(planId)}`),

    // Kiểm tra số lượng người dùng bị vượt dung lượng nếu hạ hạn mức của gói xuống mức mới
    checkPlanQuotaImpact: (planId, newStorageQuotaBytes) =>
      request("GET", `${BASE}/${encodeURIComponent(planId)}/quota-impact`, {
        query: { new_storage_quota_bytes: newStorageQuotaBytes },
      }),

    // Tạo gói dịch vụ mới
    createPlan: (body) => request("POST", BASE, { body }),

    // Cập nhật một phần thông tin gói dịch vụ (chỉ gửi các trường có thay đổi)
    updatePlan: (planId, body) =>
      request("PATCH", `${BASE}/${encodeURIComponent(planId)}`, { body }),

    // Bật hoặc tạm ngừng cung cấp gói dịch vụ (gửi { is_active })
    updatePlanStatus: (planId, body) =>
      request("PATCH", `${BASE}/${encodeURIComponent(planId)}/status`, { body }),

    // Xóa gói dịch vụ theo mã gói
    deletePlan: (planId) =>
      request("DELETE", `${BASE}/${encodeURIComponent(planId)}`),
  };
}
