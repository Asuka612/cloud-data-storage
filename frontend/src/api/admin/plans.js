// Map 1:1 với backend/app/api/admin/plans.py
const BASE = "/api/admin/plans";

export function createPlansApi(request) {
  return {
    // GET /api/admin/plans -> PlanListResponse
    // query: is_active, search
    listPlans: (query) => request("GET", BASE, { query }),

    // GET /api/admin/plans/{plan_id} -> PlanResponse
    getPlanDetail: (planId) =>
      request("GET", `${BASE}/${encodeURIComponent(planId)}`),

    // GET /api/admin/plans/{plan_id}/quota-impact -> PlanQuotaImpactResponse
    checkPlanQuotaImpact: (planId, newStorageQuotaBytes) =>
      request("GET", `${BASE}/${encodeURIComponent(planId)}/quota-impact`, {
        query: { new_storage_quota_bytes: newStorageQuotaBytes },
      }),

    // POST /api/admin/plans -> PlanResponse (201)
    // body: PlanCreateRequest
    createPlan: (body) => request("POST", BASE, { body }),

    // PATCH /api/admin/plans/{plan_id} -> PlanResponse
    // body: PlanUpdateRequest (chỉ gửi các trường thay đổi)
    updatePlan: (planId, body) =>
      request("PATCH", `${BASE}/${encodeURIComponent(planId)}`, { body }),

    // PATCH /api/admin/plans/{plan_id}/status -> PlanResponse
    // body: PlanStatusUpdateRequest { is_active }
    updatePlanStatus: (planId, body) =>
      request("PATCH", `${BASE}/${encodeURIComponent(planId)}/status`, { body }),

    // DELETE /api/admin/plans/{plan_id} -> PlanDeleteResponse
    deletePlan: (planId) =>
      request("DELETE", `${BASE}/${encodeURIComponent(planId)}`),
  };
}
