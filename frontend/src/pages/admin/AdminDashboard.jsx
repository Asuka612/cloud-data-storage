import { useEffect, useState } from "react";
import { useAdminApi } from "../../api/admin";
import { useDebounce } from "../../hooks/useDebounce";
import { formatBytes, formatCurrency, formatDate, toApiDateTime } from "../../utils";
import { StatusBadge } from "./components/Badge";
import PaginationBar from "./components/PaginationBar";
import "./Admin.css";

// Số dòng nhật ký hoạt động hiển thị trên mỗi trang
const PAGE_LIMIT = 10;

// Ánh xạ mã hành động nhật ký sang nhãn tiếng Việt và màu sắc hiển thị
const ACTION_META = {
  "auth.login": { label: "Đăng nhập", tone: "success" },
  "auth.login_failed": { label: "Đăng nhập thất bại", tone: "danger" },
  "auth.register": { label: "Đăng ký tài khoản", tone: "success" },
  "file.upload": { label: "Tải tập tin lên", tone: "success" },
  "file.delete": { label: "Xóa tập tin", tone: "danger" },
  "admin.user.status_updated": { label: "Đổi trạng thái tài khoản", tone: "warning" },
  "admin.user.role_updated": { label: "Đổi vai trò tài khoản", tone: "warning" },
  "admin.user.password_reset": { label: "Đặt lại mật khẩu", tone: "warning" },
  "admin.user.plan_updated": { label: "Đổi gói dịch vụ", tone: "warning" },
  "admin.plan.created": { label: "Tạo gói dịch vụ", tone: "success" },
  "admin.plan.updated": { label: "Cập nhật gói dịch vụ", tone: "warning" },
  "admin.plan.status_updated": { label: "Đổi trạng thái gói", tone: "warning" },
  "admin.plan.soft_deleted": { label: "Ẩn gói dịch vụ", tone: "danger" },
  "admin.plan.deleted": { label: "Xóa gói dịch vụ", tone: "danger" },
  "admin.subscription.approved": { label: "Duyệt đăng ký gói", tone: "success" },
  "admin.subscription.cancelled": { label: "Hủy đăng ký gói", tone: "danger" },
  "user.plan.activated": { label: "Chọn gói miễn phí", tone: "success" },
  "user.plan.pending_order_created": { label: "Yêu cầu nâng cấp gói", tone: "warning" },
  "user.plan.pending_order_cancelled": { label: "Hủy yêu cầu gói", tone: "neutral" },
};

// Ánh xạ loại tài nguyên sang tên tiếng Việt
const RESOURCE_LABELS = {
  auth: "Đăng nhập & Xác thực",
  user: "Tài khoản người dùng",
  file: "Tập tin",
  plan: "Gói dịch vụ",
  subscription: "Đăng ký gói",
  invoice: "Hóa đơn",
};

// Ánh xạ tên trường dữ liệu gói dịch vụ sang tiếng Việt
const FIELD_LABELS = {
  plan_name: "tên gói",
  description: "mô tả",
  storage_quota_bytes: "hạn mức",
  price: "giá",
  billing_cycle: "chu kỳ",
  is_active: "trạng thái",
};

// Ánh xạ các giá trị trạng thái/vai trò/chu kỳ sang tiếng Việt
const VALUE_LABELS = {
  active: "Hoạt động",
  locked: "Đã khóa",
  user: "Người dùng",
  admin: "Quản trị viên",
  free: "Miễn phí",
  monthly: "Hàng tháng",
  quarterly: "Hàng quý",
  yearly: "Hàng năm",
  lifetime: "Trọn đời",
};

// Chuyển chuỗi JSON chi tiết nhật ký sang đối tượng JS (trả về null nếu không hợp lệ)
function parseDetailJson(raw) {
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

// Xác định nhãn và màu hiển thị cho hành động nhật ký
function getActionBadge(action, rawDetail) {
  const obj = parseDetailJson(rawDetail);

  // Tách riêng màu & nhãn cho Khóa (đỏ) và Mở khóa (xanh lá)
  if (action === "admin.user.status_updated" && obj) {
    if (obj.to === "locked") {
      return { label: "Khóa tài khoản", tone: "danger" };
    }
    if (obj.to === "active") {
      return { label: "Mở khóa tài khoản", tone: "success" };
    }
  }

  return ACTION_META[action] || { label: action, tone: "info" };
}

// Định dạng danh sách các trường thay đổi của gói dịch vụ thành câu tiếng Việt dễ đọc
function formatPlanChanges(changes, updatedFields) {
  if (changes && typeof changes === "object" && Object.keys(changes).length > 0) {
    const items = [];

    for (const [field, diff] of Object.entries(changes)) {
      if (field === "storage_quota_bytes") {
        items.push(`Hạn mức: ${formatBytes(Number(diff.from))} → ${formatBytes(Number(diff.to))}`);
      } else if (field === "price") {
        items.push(`Giá: ${formatCurrency(diff.from)} → ${formatCurrency(diff.to)}`);
      } else if (field === "billing_cycle") {
        const fromLabel = VALUE_LABELS[diff.from] || diff.from;
        const toLabel = VALUE_LABELS[diff.to] || diff.to;
        items.push(`Chu kỳ: ${fromLabel} → ${toLabel}`);
      } else if (field === "plan_name") {
        items.push(`Tên gói: ${diff.from} → ${diff.to}`);
      } else if (field === "description") {
        items.push("Cập nhật mô tả");
      } else if (field === "is_active") {
        const fromText = diff.from === "True" || diff.from === true ? "Đang cung cấp" : "Ngừng cung cấp";
        const toText = diff.to === "True" || diff.to === true ? "Đang cung cấp" : "Ngừng cung cấp";
        items.push(`Trạng thái: ${fromText} → ${toText}`);
      }
    }

    if (items.length) return items.join(", ");
  }

  if (Array.isArray(updatedFields) && updatedFields.length > 0) {
    const names = updatedFields.map((f) => FIELD_LABELS[f] || f).join(", ");
    return `Cập nhật: ${names}`;
  }

  return "";
}

// Chuyển dữ liệu chi tiết thô của một dòng nhật ký thành mô tả tiếng Việt ngắn gọn
function formatAuditDetail(action, raw) {
  if (!raw) return "—";
  const obj = parseDetailJson(raw);
  if (!obj) return raw;

  if (action === "admin.plan.status_updated") {
    const fromText = obj.from ? "Đang cung cấp" : "Ngừng cung cấp";
    const toText = obj.to ? "Đang cung cấp" : "Ngừng cung cấp";
    return obj.plan_name
      ? `Gói ${obj.plan_name}: ${fromText} → ${toText}`
      : `${fromText} → ${toText}`;
  }

  if (action === "admin.plan.updated") {
    const summary = formatPlanChanges(obj.changes, obj.updated_fields);
    if (obj.plan_name && summary) return `Gói ${obj.plan_name} (${summary})`;
    return obj.plan_name ? `Gói ${obj.plan_name}` : summary || "—";
  }

  if (action === "admin.plan.created") {
    const parts = [];
    if (obj.plan_name) parts.push(`Gói ${obj.plan_name}`);
    if (obj.storage_quota_bytes) parts.push(formatBytes(Number(obj.storage_quota_bytes)));
    if (obj.price !== undefined) parts.push(formatCurrency(obj.price));
    return parts.join(" · ") || "—";
  }

  if (action === "admin.plan.deleted" || action === "admin.plan.soft_deleted") {
    return obj.plan_name ? `Gói ${obj.plan_name}` : "—";
  }

  if (action === "admin.user.status_updated" || action === "admin.user.role_updated") {
    const parts = [];
    if (obj.email) parts.push(obj.email);
    if (obj.from !== undefined && obj.to !== undefined) {
      const fromText = VALUE_LABELS[obj.from] || String(obj.from);
      const toText = VALUE_LABELS[obj.to] || String(obj.to);
      parts.push(`${fromText} → ${toText}`);
    }
    return parts.join(" · ") || "—";
  }

  const parts = [];
  if (obj.email) parts.push(obj.email);
  if (obj.plan_name) parts.push(`Gói ${obj.plan_name}`);
  if (obj.invoice_number) parts.push(`HĐ: ${obj.invoice_number}`);
  if (obj.amount !== undefined) parts.push(formatCurrency(obj.amount));
  if (obj.file_name) parts.push(`Tập tin: ${obj.file_name}`);
  if (obj.reason === "wrong_password") parts.push("Sai mật khẩu");
  if (obj.reason === "account_locked") parts.push("Tài khoản đã bị khóa");

  return parts.length ? parts.join(" · ") : "—";
}

// Trang Tổng quan quản trị: hiển thị thẻ KPI hệ thống, sức khỏe hạ tầng và nhật ký hoạt động
export default function AdminDashboard({ refreshTick, onNotify }) {
  const { monitoring } = useAdminApi();

  const [stats, setStats] = useState(null);
  const [health, setHealth] = useState(null);
  const [loadingOverview, setLoadingOverview] = useState(true);

  const [logsPage, setLogsPage] = useState({ total: 0, skip: 0, limit: PAGE_LIMIT, items: [] });
  const [loadingLogs, setLoadingLogs] = useState(true);
  const [filters, setFilters] = useState({
    action: "",
    resource_type: "",
    date_from: "",
    date_to: "",
    skip: 0,
  });
  const debouncedAction = useDebounce(filters.action, 250);

  // Tải thống kê + trạng thái hệ thống độc lập (để khi MySQL tắt vẫn hiện trạng thái lỗi đỏ)
  useEffect(() => {
    let cancelled = false;

    async function loadOverview() {
      const [statsResult, healthResult] = await Promise.allSettled([
        monitoring.getSystemStats(),
        monitoring.getSystemHealth(),
      ]);

      if (cancelled) return;

      if (healthResult.status === "fulfilled") {
        setHealth(healthResult.value);
      }

      if (statsResult.status === "fulfilled") {
        setStats(statsResult.value);
      } else {
        onNotify({
          type: "error",
          text: `Không thể tải thống kê (kiểm tra kết nối MySQL): ${statsResult.reason?.message || "Lỗi máy chủ"}`,
        });
      }

      setLoadingOverview(false);
    }

    loadOverview();
    return () => {
      cancelled = true;
    };
  }, [monitoring, refreshTick, onNotify]);

  // Tải nhật ký hoạt động (10 dòng mỗi trang)
  useEffect(() => {
    let cancelled = false;

    async function loadLogs() {
      try {
        const data = await monitoring.listAuditLogs({
          action: debouncedAction.trim() || undefined,
          resource_type: filters.resource_type || undefined,
          date_from: toApiDateTime(filters.date_from, false),
          date_to: toApiDateTime(filters.date_to, true),
          skip: filters.skip,
          limit: PAGE_LIMIT,
        });

        if (!cancelled) {
          setLogsPage(data);
          setLoadingLogs(false);
        }
      } catch (error) {
        if (!cancelled) {
          setLoadingLogs(false);
          onNotify({ type: "error", text: `Không thể tải nhật ký hoạt động: ${error.message}` });
        }
      }
    }

    loadLogs();
    return () => {
      cancelled = true;
    };
  }, [
    monitoring,
    debouncedAction,
    filters.resource_type,
    filters.date_from,
    filters.date_to,
    filters.skip,
    refreshTick,
    onNotify,
  ]);

  // Cập nhật bộ lọc nhật ký và đưa về trang đầu tiên (skip = 0)
  const updateFilter = (patch) => {
    setLoadingLogs(true);
    setFilters((prev) => ({ ...prev, ...patch, skip: 0 }));
  };

  return (
    <div className="page-content">
      {/* 4 thẻ KPI tổng quan từ GET /api/admin/stats */}
      <section className="admin-stats-grid">
        <div className="stat-card">
          <div className="stat-heading">
            <span>NGƯỜI DÙNG</span>
            <div className="stat-icon blue">☺</div>
          </div>
          <h2>{loadingOverview ? "—" : stats?.total_users ?? 0}</h2>
          <p>
            {stats
              ? `${stats.active_users} hoạt động · ${stats.locked_users} bị khóa · +${stats.new_users_last_7_days} (7 ngày)`
              : "Đang tải..."}
          </p>
        </div>

        <div className="stat-card">
          <div className="stat-heading">
            <span>LƯU TRỮ TOÀN HỆ THỐNG</span>
            <div className="stat-icon purple">☁</div>
          </div>
          <h2>{loadingOverview ? "—" : stats?.total_used_formatted ?? "0 B"}</h2>
          <p>{stats ? `${stats.total_files} tập tin đang lưu trữ` : "Đang tải..."}</p>
        </div>

        <div className="stat-card">
          <div className="stat-heading">
            <span>GÓI & ĐĂNG KÝ</span>
            <div className="stat-icon green">◈</div>
          </div>
          <h2>{loadingOverview ? "—" : stats?.active_subscriptions ?? 0}</h2>
          <p>
            {stats
              ? `${stats.active_plans}/${stats.total_plans} gói đang cung cấp`
              : "Đang tải..."}
          </p>
        </div>

        <div className="stat-card">
          <div className="stat-heading">
            <span>TỔNG DOANH THU</span>
            <div className="stat-icon amber">₫</div>
          </div>
          <h2>{loadingOverview ? "—" : formatCurrency(stats?.total_revenue)}</h2>
          <p>
            {stats
              ? `${stats.paid_invoices} đã thanh toán · ${stats.pending_invoices} chờ xử lý`
              : "Đang tải..."}
          </p>
        </div>
      </section>

      <div className="admin-two-col">
        {/* Trạng thái hệ thống từ GET /api/admin/system/health */}
        <section className="admin-card">
          <div className="admin-card-header">
            <div>
              <h3>Trạng thái hệ thống</h3>
              <p>
                {health
                  ? `Kiểm tra lúc ${formatDate(health.checked_at)}`
                  : "Kiểm tra kết nối Cơ sở dữ liệu và Cloud Storage."}
              </p>
            </div>
            {health && <StatusBadge value={health.status} />}
          </div>

          <div className="admin-card-body">
            {loadingOverview ? (
              <div className="recent-empty">Đang kiểm tra kết nối...</div>
            ) : health ? (
              <div className="health-grid">
                <div className="health-box">
                  <div className="health-box-top">
                    <strong>Cơ sở dữ liệu (MySQL)</strong>
                    <StatusBadge value={health.database.status} />
                  </div>
                  <p>{health.database.detail}</p>
                  <small>Độ trễ: {health.database.latency_ms} ms</small>
                </div>

                <div className="health-box">
                  <div className="health-box-top">
                    <strong>Cloud Storage (Silo)</strong>
                    <StatusBadge value={health.storage.status} />
                  </div>
                  <p>{health.storage.detail}</p>
                  <small>Độ trễ: {health.storage.latency_ms} ms</small>
                </div>
              </div>
            ) : (
              <div className="recent-empty">Không có dữ liệu trạng thái.</div>
            )}
          </div>
        </section>

        {/* Top 5 người dùng sử dụng nhiều dung lượng nhất */}
        <section className="admin-card">
          <div className="admin-card-header">
            <div>
              <h3>Top sử dụng dung lượng</h3>
              <p>5 tài khoản chiếm dung lượng lưu trữ lớn nhất.</p>
            </div>
          </div>

          <div className="table-wrapper">
            <table style={{ minWidth: 420 }}>
              <thead>
                <tr>
                  <th>NGƯỜI DÙNG</th>
                  <th>TẬP TIN</th>
                  <th>ĐÃ DÙNG</th>
                </tr>
              </thead>
              <tbody>
                {loadingOverview ? (
                  <tr>
                    <td colSpan="3" className="empty-state">Đang tải dữ liệu...</td>
                  </tr>
                ) : !stats?.top_storage_users?.length ? (
                  <tr>
                    <td colSpan="3" className="empty-state">Chưa có dữ liệu lưu trữ.</td>
                  </tr>
                ) : (
                  stats.top_storage_users.map((item) => (
                    <tr key={item.user_id}>
                      <td>
                        <div className="user-cell">
                          <strong>{item.username}</strong>
                          <small>{item.email}</small>
                        </div>
                      </td>
                      <td>{item.file_count}</td>
                      <td><strong>{item.used_formatted}</strong></td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>
      </div>

      {/* Nhật ký hoạt động từ GET /api/admin/audit-logs */}
      <section className="admin-card">
        <div className="admin-card-header">
          <div>
            <h3>Nhật ký hoạt động</h3>
            <p>Theo dõi đăng nhập, tải tập tin và thao tác quản trị hệ thống.</p>
          </div>

          <div className="admin-toolbar">
            <div className="search-box">
              <span>⌕</span>
              <input
                type="text"
                placeholder="Tìm theo hành động, email..."
                value={filters.action}
                onChange={(e) => updateFilter({ action: e.target.value })}
              />
            </div>

            <select
              className="admin-select"
              value={filters.resource_type}
              onChange={(e) => updateFilter({ resource_type: e.target.value })}
            >
              <option value="">Tất cả đối tượng</option>
              <option value="auth">Đăng nhập & Xác thực</option>
              <option value="user">Tài khoản người dùng</option>
              <option value="file">Tập tin</option>
              <option value="plan">Gói dịch vụ</option>
              <option value="subscription">Đăng ký gói</option>
              <option value="invoice">Hóa đơn</option>
            </select>

            <input
              type="date"
              className="admin-input"
              title="Từ ngày"
              value={filters.date_from}
              onChange={(e) => updateFilter({ date_from: e.target.value })}
            />
            <input
              type="date"
              className="admin-input"
              title="Đến ngày"
              value={filters.date_to}
              onChange={(e) => updateFilter({ date_to: e.target.value })}
            />
            {(filters.action || filters.resource_type || filters.date_from || filters.date_to) && (
              <button
                type="button"
                className="admin-btn"
                onClick={() => updateFilter({ action: "", resource_type: "", date_from: "", date_to: "" })}
              >
                Xóa lọc
              </button>
            )}
          </div>
        </div>

        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>THỜI GIAN</th>
                <th>NGƯỜI THỰC HIỆN</th>
                <th>HÀNH ĐỘNG</th>
                <th>ĐỐI TƯỢNG</th>
                <th>CHI TIẾT</th>
              </tr>
            </thead>
            <tbody>
              {loadingLogs ? (
                <tr>
                  <td colSpan="5" className="empty-state">Đang tải nhật ký...</td>
                </tr>
              ) : logsPage.items.length === 0 ? (
                <tr>
                  <td colSpan="5" className="empty-state">
                    <strong>Chưa có nhật ký phù hợp</strong>
                    <span>Thử thay đổi bộ lọc hoặc thực hiện thao tác trong hệ thống.</span>
                  </td>
                </tr>
              ) : (
                logsPage.items.map((log) => {
                  const badge = getActionBadge(log.action, log.detail);
                  const detailText = formatAuditDetail(log.action, log.detail);

                  return (
                    <tr key={log.log_id}>
                      <td>{formatDate(log.created_at)}</td>
                      <td>
                        {log.actor_email ? (
                          <div className="user-cell">
                            <strong>{log.actor_username}</strong>
                            <small>{log.actor_email}</small>
                          </div>
                        ) : (
                          "—"
                        )}
                      </td>
                      <td>
                        <span className={`admin-badge ${badge.tone}`} title={log.action}>
                          {badge.label}
                        </span>
                      </td>
                      <td>{RESOURCE_LABELS[log.resource_type] || log.resource_type}</td>
                      <td>
                        <div className="audit-detail" title={detailText}>
                          {detailText}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        <PaginationBar
          total={logsPage.total}
          skip={logsPage.skip}
          limit={logsPage.limit}
          onChange={(nextSkip) => {
            setLoadingLogs(true);
            setFilters((prev) => ({ ...prev, skip: nextSkip }));
          }}
        />
      </section>
    </div>
  );
}
