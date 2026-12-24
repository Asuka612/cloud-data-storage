// Map 1:1 với backend/app/api/admin/users.py
const BASE = "/api/admin/users";

export function createUsersApi(request) {
  return {
    // GET /api/admin/users  -> Page[AdminUserItem]
    // query: search, role, status, skip, limit
    listUsers: (query) => request("GET", BASE, { query }),

    // GET /api/admin/users/{user_id} -> AdminUserDetailResponse
    getUserDetail: (userId) =>
      request("GET", `${BASE}/${encodeURIComponent(userId)}`),

    // PATCH /api/admin/users/{user_id}/status -> UserResponse
    // body: UpdateUserStatusRequest { status: "active" | "locked" }
    updateUserStatus: (userId, body) =>
      request("PATCH", `${BASE}/${encodeURIComponent(userId)}/status`, { body }),

    // PATCH /api/admin/users/{user_id}/role -> UserResponse
    // body: UpdateUserRoleRequest { role: "user" | "admin" }
    updateUserRole: (userId, body) =>
      request("PATCH", `${BASE}/${encodeURIComponent(userId)}/role`, { body }),

    // POST /api/admin/users/{user_id}/reset-password -> MessageResponse
    // body: AdminResetPasswordRequest { new_password }
    resetUserPassword: (userId, body) =>
      request("POST", `${BASE}/${encodeURIComponent(userId)}/reset-password`, { body }),

    // PATCH /api/admin/users/{user_id}/plan -> AdminUserActiveSubscription
    // body: AdminAssignPlanRequest { plan_id }
    assignUserPlan: (userId, body) =>
      request("PATCH", `${BASE}/${encodeURIComponent(userId)}/plan`, { body }),
  };
}
