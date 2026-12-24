// Map 1:1 với backend/app/api/admin/monitoring.py
const BASE = "/api/admin";

export function createMonitoringApi(request) {
  return {
    // GET /api/admin/stats -> SystemStatsResponse
    getSystemStats: () => request("GET", `${BASE}/stats`),

    // GET /api/admin/system/health -> SystemHealthResponse
    getSystemHealth: () => request("GET", `${BASE}/system/health`),

    // GET /api/admin/audit-logs -> Page[AuditLogItem]
    // query: action, resource_type, actor_id, date_from, date_to, skip, limit
    listAuditLogs: (query) => request("GET", `${BASE}/audit-logs`, { query }),
  };
}
