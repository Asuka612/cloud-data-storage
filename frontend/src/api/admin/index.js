import { useMemo } from "react";
import { useApiFetch } from "../../authContext";
import { createRequest } from "../client";
import { createBillingApi } from "./billing";
import { createMonitoringApi } from "./monitoring";
import { createPlansApi } from "./plans";
import { createUsersApi } from "./users";

// Hook gom toàn bộ API quản trị theo đúng 4 nhóm của backend:
// người dùng (users), gói dịch vụ (plans), thanh toán (billing) và giám sát (monitoring)
export function useAdminApi() {
  // Lấy hàm gọi API đã tự động gắn sẵn token đăng nhập
  const apiFetch = useApiFetch();

  // Ghi nhớ đối tượng API để không tạo lại mỗi lần giao diện render
  return useMemo(() => {
    const request = createRequest(apiFetch);

    return {
      users: createUsersApi(request),           // Nhóm API quản lý người dùng
      plans: createPlansApi(request),           // Nhóm API quản lý gói dịch vụ
      billing: createBillingApi(request),       // Nhóm API quản lý thanh toán & doanh thu
      monitoring: createMonitoringApi(request), // Nhóm API thống kê, sức khỏe hệ thống & nhật ký
    };
  }, [apiFetch]);
}
