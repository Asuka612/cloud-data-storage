import { useEffect, useState } from "react";
import { useAdminApi } from "../../api/admin";
import { useAuth } from "../../authContext";
import { useDebounce } from "../../hooks/useDebounce";
import { formatBytes, formatDate, getFileIcon } from "../../utils";
import { StatusBadge } from "./components/Badge";
import Modal from "./components/Modal";
import PaginationBar from "./components/PaginationBar";
import "./Admin.css";

// Số người dùng hiển thị trên mỗi trang
const PAGE_LIMIT = 15;

// Lấy tên hiển thị ưu tiên từ username, nếu trống thì lấy phần trước @ của email
function getDisplayName(user) {
  const name = (user?.username || "").trim();
  if (name) return name;

  const emailPrefix = (user?.email || "").split("@")[0]?.trim();
  return emailPrefix || "Chưa cập nhật";
}

// Tạo mật khẩu ngẫu nhiên mạnh (đủ chữ hoa, chữ thường, số và ký tự đặc biệt) dùng Web Crypto API
function generateStrongPassword(length = 12) {
  const upper = "ABCDEFGHJKLMNPQRSTUVWXYZ";
  const lower = "abcdefghijkmnopqrstuvwxyz";
  const digits = "23456789";
  const symbols = "@#$%&*!";
  const all = upper + lower + digits + symbols;

  const pick = (chars) => {
    const buf = new Uint32Array(1);
    window.crypto.getRandomValues(buf);
    return chars[buf[0] % chars.length];
  };

  const chars = [pick(upper), pick(lower), pick(digits), pick(symbols)];
  while (chars.length < length) {
    chars.push(pick(all));
  }

  for (let i = chars.length - 1; i > 0; i -= 1) {
    const buf = new Uint32Array(1);
    window.crypto.getRandomValues(buf);
    const j = buf[0] % (i + 1);
    [chars[i], chars[j]] = [chars[j], chars[i]];
  }

  return chars.join("");
}

// Trang Quản lý người dùng: tìm kiếm, xem chi tiết, khóa/mở khóa, đổi vai trò, đặt lại mật khẩu và đổi gói
export default function AdminUsers({ refreshTick, onNotify }) {
  const { users: usersApi, plans: plansApi } = useAdminApi();
  const { user: currentAdmin } = useAuth();

  const [pageData, setPageData] = useState({ total: 0, skip: 0, limit: PAGE_LIMIT, items: [] });
  const [loading, setLoading] = useState(true);
  const [reloadNonce, setReloadNonce] = useState(0);
  const [activePlans, setActivePlans] = useState([]);
  const [filters, setFilters] = useState({
    search: "",
    role: "",
    status: "",
    skip: 0,
  });
  const debouncedSearch = useDebounce(filters.search, 250);

  const [busyUserId, setBusyUserId] = useState(null);

  // Menu dropdown "⋮" định vị fixed để không bị cắt bởi overflow của bảng
  const [openMenu, setOpenMenu] = useState(null); // { user, top, left }

  // Modal xem chi tiết user (GET /api/admin/users/{user_id})
  const [detailModal, setDetailModal] = useState({ open: false, loading: false, data: null });

  // Modal đặt lại mật khẩu (POST /api/admin/users/{user_id}/reset-password)
  const [resetModal, setResetModal] = useState({
    open: false,
    user: null,
    password: "",
    showPassword: false,
    copied: false,
    done: false,
    submitting: false,
  });

  // Modal đổi gói dịch vụ (PATCH /api/admin/users/{user_id}/plan)
  const [planModal, setPlanModal] = useState({ open: false, user: null, planId: "", submitting: false });

  useEffect(() => {
    let cancelled = false;
    plansApi
      .listPlans({ is_active: true })
      .then((res) => {
        if (!cancelled) setActivePlans(res.items || []);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [plansApi, refreshTick]);

  useEffect(() => {
    let cancelled = false;

    async function loadUsers() {
      try {
        const data = await usersApi.listUsers({
          search: debouncedSearch.trim() || undefined,
          role: filters.role || undefined,
          status: filters.status || undefined,
          skip: filters.skip,
          limit: PAGE_LIMIT,
        });

        if (!cancelled) {
          setPageData(data);
          setLoading(false);
        }
      } catch (error) {
        if (!cancelled) {
          setLoading(false);
          onNotify({ type: "error", text: `Không thể tải danh sách người dùng: ${error.message}` });
        }
      }
    }

    loadUsers();
    return () => {
      cancelled = true;
    };
  }, [usersApi, debouncedSearch, filters.role, filters.status, filters.skip, refreshTick, reloadNonce, onNotify]);

  // Đóng dropdown menu khi click ngoài, cuộn trang hoặc nhấn Escape
  useEffect(() => {
    if (!openMenu) return;

    const close = () => setOpenMenu(null);
    const onKeyDown = (event) => {
      if (event.key === "Escape") close();
    };

    window.addEventListener("click", close);
    window.addEventListener("scroll", close, true);
    window.addEventListener("resize", close);
    window.addEventListener("keydown", onKeyDown);

    return () => {
      window.removeEventListener("click", close);
      window.removeEventListener("scroll", close, true);
      window.removeEventListener("resize", close);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [openMenu]);

  // Cập nhật bộ lọc tìm kiếm/vai trò/trạng thái và quay lại trang đầu
  const updateFilter = (patch) => {
    setLoading(true);
    setFilters((prev) => ({ ...prev, ...patch, skip: 0 }));
  };

  // Mở hoặc đóng menu thao tác nhanh "⋮" và tự tính vị trí để không tràn khỏi màn hình
  const toggleRowMenu = (event, item) => {
    event.stopPropagation();

    if (openMenu?.user?.user_id === item.user_id) {
      setOpenMenu(null);
      return;
    }

    const rect = event.currentTarget.getBoundingClientRect();
    const menuWidth = 168;
    const menuHeight = 128;
    const left = Math.max(12, Math.min(rect.right - menuWidth, window.innerWidth - menuWidth - 12));
    const openUpward = rect.bottom + menuHeight + 12 > window.innerHeight;
    const top = openUpward ? Math.max(12, rect.top - menuHeight - 6) : rect.bottom + 6;

    setOpenMenu({ user: item, top, left });
  };

  // Mở hộp thoại xem chi tiết một người dùng (gọi API lấy dung lượng, gói và tệp gần đây)
  const openDetail = async (userId) => {
    setDetailModal({ open: true, loading: true, data: null });

    try {
      const detail = await usersApi.getUserDetail(userId);
      setDetailModal({ open: true, loading: false, data: detail });
    } catch (error) {
      setDetailModal({ open: false, loading: false, data: null });
      onNotify({ type: "error", text: error.message });
    }
  };

  // Xử lý khóa hoặc mở khóa tài khoản người dùng sau khi xác nhận
  const handleToggleStatus = async (item) => {
    const nextStatus = item.status === "active" ? "locked" : "active";
    const actionLabel = nextStatus === "locked" ? "khóa" : "mở khóa";

    if (!window.confirm(`Bạn có chắc muốn ${actionLabel} tài khoản "${item.email}"?`)) {
      return;
    }

    setBusyUserId(item.user_id);

    try {
      await usersApi.updateUserStatus(item.user_id, { status: nextStatus });
      onNotify({
        type: "success",
        text: `Đã ${actionLabel} tài khoản ${item.email}.`,
      });
      setReloadNonce((n) => n + 1);
    } catch (error) {
      onNotify({ type: "error", text: error.message });
    } finally {
      setBusyUserId(null);
    }
  };

  // Xử lý cấp quyền quản trị viên hoặc hạ về người dùng thường
  const handleToggleRole = async (item) => {
    setOpenMenu(null);
    const nextRole = item.role === "admin" ? "user" : "admin";
    const actionLabel = nextRole === "admin" ? "cấp quyền Quản trị viên" : "hạ về Người dùng";

    if (!window.confirm(`Bạn có chắc muốn ${actionLabel} cho "${item.email}"?`)) {
      return;
    }

    setBusyUserId(item.user_id);

    try {
      await usersApi.updateUserRole(item.user_id, { role: nextRole });
      onNotify({
        type: "success",
        text: `Đã cập nhật vai trò của ${item.email} thành ${nextRole === "admin" ? "Quản trị viên" : "Người dùng"}.`,
      });
      setReloadNonce((n) => n + 1);
    } catch (error) {
      onNotify({ type: "error", text: error.message });
    } finally {
      setBusyUserId(null);
    }
  };

  // Mở hộp thoại đặt lại mật khẩu cho người dùng được chọn
  const openResetModal = (item) => {
    setOpenMenu(null);
    setResetModal({
      open: true,
      user: item,
      password: "",
      showPassword: false,
      copied: false,
      done: false,
      submitting: false,
    });
  };

  const closeResetModal = () => {
    setResetModal({
      open: false,
      user: null,
      password: "",
      showPassword: false,
      copied: false,
      done: false,
      submitting: false,
    });
  };

  // Sinh mật khẩu mạnh ngẫu nhiên và hiển thị sẵn trên ô nhập
  const handleGeneratePassword = () => {
    const generated = generateStrongPassword(12);
    setResetModal((prev) => ({
      ...prev,
      password: generated,
      showPassword: true,
      copied: false,
    }));
  };

  // Sao chép mật khẩu mới vào bộ nhớ tạm (clipboard)
  const handleCopyPassword = async () => {
    if (!resetModal.password) return;
    try {
      await navigator.clipboard.writeText(resetModal.password);
      setResetModal((prev) => ({ ...prev, copied: true }));
    } catch {
      onNotify({ type: "error", text: "Không thể sao chép tự động, vui lòng bôi đen và copy thủ công." });
    }
  };

  const submitResetPassword = async (event) => {
    event.preventDefault();
    const { user, password } = resetModal;

    if (password.length < 8) {
      onNotify({ type: "error", text: "Mật khẩu mới phải có ít nhất 8 ký tự." });
      return;
    }

    if (new TextEncoder().encode(password).length > 72) {
      onNotify({ type: "error", text: "Mật khẩu không được vượt quá 72 byte." });
      return;
    }

    setResetModal((prev) => ({ ...prev, submitting: true }));

    try {
      const res = await usersApi.resetUserPassword(user.user_id, { new_password: password });
      onNotify({ type: "success", text: `${res.message} (${user.email})` });
      setResetModal((prev) => ({ ...prev, submitting: false, done: true, showPassword: true }));
    } catch (error) {
      onNotify({ type: "error", text: error.message });
      setResetModal((prev) => ({ ...prev, submitting: false }));
    }
  };

  const openPlanModal = (item) => {
    setOpenMenu(null);
    const matched = activePlans.find((p) => p.plan_name === item.active_plan_name);
    setPlanModal({
      open: true,
      user: item,
      planId: matched?.plan_id || activePlans[0]?.plan_id || "",
      submitting: false,
    });
  };

  const submitAssignPlan = async (event) => {
    event.preventDefault();
    if (!planModal.planId) {
      onNotify({ type: "error", text: "Vui lòng chọn gói dịch vụ." });
      return;
    }

    setPlanModal((prev) => ({ ...prev, submitting: true }));

    try {
      const sub = await usersApi.assignUserPlan(planModal.user.user_id, {
        plan_id: planModal.planId,
      });
      onNotify({
        type: "success",
        text: `Đã gán gói "${sub.plan_name}" cho ${planModal.user.email}.`,
      });
      setPlanModal({ open: false, user: null, planId: "", submitting: false });
      setReloadNonce((n) => n + 1);
    } catch (error) {
      onNotify({ type: "error", text: error.message });
      setPlanModal((prev) => ({ ...prev, submitting: false }));
    }
  };

  const menuIsSelf = openMenu?.user?.user_id === currentAdmin?.user_id;

  return (
    <div className="page-content">
      <section className="admin-card">
        <div className="admin-card-header">
          <div>
            <h3>Danh sách tài khoản ({pageData.total})</h3>
            <p>Tìm kiếm, lọc và quản lý trạng thái, phân quyền, gói lưu trữ của người dùng.</p>
          </div>

          <div className="admin-toolbar">
            <div className="search-box">
              <span>⌕</span>
              <input
                type="text"
                placeholder="Tìm theo tên hoặc email..."
                value={filters.search}
                onChange={(e) => updateFilter({ search: e.target.value })}
              />
            </div>

            <select
              className="admin-select"
              value={filters.role}
              onChange={(e) => updateFilter({ role: e.target.value })}
            >
              <option value="">Tất cả vai trò</option>
              <option value="user">Người dùng</option>
              <option value="admin">Quản trị viên</option>
            </select>

            <select
              className="admin-select"
              value={filters.status}
              onChange={(e) => updateFilter({ status: e.target.value })}
            >
              <option value="">Tất cả trạng thái</option>
              <option value="active">Hoạt động</option>
              <option value="locked">Đã khóa</option>
            </select>

            {(filters.search || filters.role || filters.status) && (
              <button
                type="button"
                className="admin-btn"
                onClick={() => updateFilter({ search: "", role: "", status: "" })}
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
                <th>NGƯỜI DÙNG</th>
                <th>VAI TRÒ</th>
                <th>TRẠNG THÁI</th>
                <th>GÓI HIỆN TẠI</th>
                <th>TẬP TIN</th>
                <th>DUNG LƯỢNG</th>
                <th>NGÀY TẠO</th>
                <th>THAO TÁC</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="8" className="empty-state">Đang tải danh sách người dùng...</td>
                </tr>
              ) : pageData.items.length === 0 ? (
                <tr>
                  <td colSpan="8" className="empty-state">
                    <strong>Không tìm thấy người dùng</strong>
                    <span>Thử điều chỉnh từ khóa tìm kiếm hoặc bộ lọc.</span>
                  </td>
                </tr>
              ) : (
                pageData.items.map((item) => {
                  const isSelf = item.user_id === currentAdmin?.user_id;
                  const busy = busyUserId === item.user_id;
                  const displayName = getDisplayName(item);

                  const rawPct =
                    item.quota_bytes > 0 ? (item.used_bytes / item.quota_bytes) * 100 : 0;
                  const barWidth = Math.min(100, rawPct);
                  const barTone =
                    item.used_bytes > item.quota_bytes
                      ? "over-quota"
                      : rawPct >= 80
                        ? "warning"
                        : "";

                  return (
                    <tr key={item.user_id}>
                      <td>
                        <div className="user-cell">
                          <strong>
                            {displayName} {isSelf ? "(Bạn)" : ""}
                          </strong>
                          <small>{item.email}</small>
                        </div>
                      </td>
                      <td><StatusBadge value={item.role} /></td>
                      <td><StatusBadge value={item.status} /></td>
                      <td>
                        {item.active_plan_name ? (
                          <span className="format-tag">{item.active_plan_name}</span>
                        ) : item.role === "admin" ? (
                          <span className="admin-badge purple">Hệ thống</span>
                        ) : (
                          <span className="format-tag">Free</span>
                        )}
                      </td>
                      <td>{item.file_count}</td>
                      <td>
                        <div className="storage-cell">
                          <div className="storage-cell-text">
                            {formatBytes(item.used_bytes)} / {formatBytes(item.quota_bytes)}
                          </div>
                          <div className="mini-progress-track">
                            <div
                              className={`mini-progress-fill ${barTone}`}
                              style={{ width: `${barWidth}%` }}
                            />
                          </div>
                        </div>
                      </td>
                      <td>{formatDate(item.created_at)}</td>
                      <td>
                        <div className="admin-btn-group">
                          <button
                            type="button"
                            className="admin-btn"
                            onClick={() => openDetail(item.user_id)}
                          >
                            Chi tiết
                          </button>

                          <span title={isSelf ? "Bạn không thể tự khóa tài khoản của chính mình" : ""}>
                            <button
                              type="button"
                              className={`admin-btn ${item.status === "active" ? "danger" : "success"}`}
                              disabled={busy || (isSelf && item.status === "active")}
                              onClick={() => handleToggleStatus(item)}
                            >
                              {item.status === "active" ? "Khóa" : "Mở khóa"}
                            </button>
                          </span>

                          <button
                            type="button"
                            className="admin-btn action-menu-trigger"
                            title="Thêm thao tác"
                            aria-label="Thêm thao tác"
                            disabled={busy}
                            onClick={(e) => toggleRowMenu(e, item)}
                          >
                            ⋮
                          </button>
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
          total={pageData.total}
          skip={pageData.skip}
          limit={pageData.limit}
          onChange={(nextSkip) => {
            setLoading(true);
            setFilters((prev) => ({ ...prev, skip: nextSkip }));
          }}
        />
      </section>

      {/* Dropdown menu "⋮" cho các thao tác phụ */}
      {openMenu && (
        <div
          className="action-menu-popover"
          style={{ top: openMenu.top, left: openMenu.left }}
          onClick={(e) => e.stopPropagation()}
        >
          <span
            title={
              menuIsSelf && openMenu.user.role === "admin"
                ? "Bạn không thể tự hạ quyền quản trị của chính mình"
                : ""
            }
          >
            <button
              type="button"
              className="action-menu-item"
              disabled={menuIsSelf && openMenu.user.role === "admin"}
              onClick={() => handleToggleRole(openMenu.user)}
            >
              <span>⇄</span>
              {openMenu.user.role === "admin" ? "Hạ về Người dùng" : "Nâng lên Admin"}
            </button>
          </span>

          <button
            type="button"
            className="action-menu-item"
            disabled={activePlans.length === 0}
            onClick={() => openPlanModal(openMenu.user)}
          >
            <span>◈</span>
            Đổi gói dịch vụ
          </button>

          <button
            type="button"
            className="action-menu-item"
            onClick={() => openResetModal(openMenu.user)}
          >
            <span>🔑</span>
            Đổi mật khẩu
          </button>
        </div>
      )}

      {/* Modal chi tiết người dùng */}
      {detailModal.open && (
        <Modal
          title="Chi tiết tài khoản"
          wide
          onClose={() => setDetailModal({ open: false, loading: false, data: null })}
        >
          {detailModal.loading ? (
            <div className="recent-empty">Đang tải thông tin chi tiết...</div>
          ) : detailModal.data ? (
            <>
              <div className="detail-grid">
                <div className="detail-item">
                  <span>Họ và tên</span>
                  <strong>{getDisplayName(detailModal.data)}</strong>
                </div>
                <div className="detail-item">
                  <span>Email</span>
                  <strong>{detailModal.data.email}</strong>
                </div>
                <div className="detail-item">
                  <span>Vai trò / Trạng thái</span>
                  <div className="admin-btn-group">
                    <StatusBadge value={detailModal.data.role} />
                    <StatusBadge value={detailModal.data.status} />
                  </div>
                </div>
                <div className="detail-item">
                  <span>Ngày tạo / Cập nhật</span>
                  <strong>
                    {formatDate(detailModal.data.created_at)} · {formatDate(detailModal.data.updated_at)}
                  </strong>
                </div>
                <div className="detail-item">
                  <span>Dung lượng sử dụng / Còn lại</span>
                  <strong>
                    {detailModal.data.used_formatted} / {detailModal.data.quota_formatted} (Còn{" "}
                    {detailModal.data.remaining_formatted} · {detailModal.data.usage_percentage}%)
                  </strong>
                </div>
                <div className="detail-item">
                  <span>Gói dịch vụ đang dùng</span>
                  <strong>
                    {detailModal.data.active_subscription
                      ? `${detailModal.data.active_subscription.plan_name} (Hết hạn: ${formatDate(
                          detailModal.data.active_subscription.end_at
                        )})`
                      : detailModal.data.role === "admin"
                        ? "Hệ thống (Quản trị viên)"
                        : "Free (Mặc định)"}
                  </strong>
                </div>
              </div>

              <div className="progress-track">
                <div
                  className={`progress-fill ${
                    detailModal.data.used_bytes > detailModal.data.quota_bytes ? "over-quota" : ""
                  }`}
                  style={{ width: `${Math.min(detailModal.data.usage_percentage, 100)}%` }}
                />
              </div>

              <div className="detail-section-title">
                Tập tin gần đây ({detailModal.data.recent_files.length} / {detailModal.data.file_count})
              </div>

              <div className="table-wrapper">
                <table style={{ minWidth: 480 }}>
                  <thead>
                    <tr>
                      <th>TÊN TẬP TIN</th>
                      <th>ĐỊNH DẠNG</th>
                      <th>KÍCH THƯỚC</th>
                      <th>NGÀY TẢI LÊN</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detailModal.data.recent_files.length === 0 ? (
                      <tr>
                        <td colSpan="4" className="empty-state">Người dùng chưa có tập tin nào.</td>
                      </tr>
                    ) : (
                      detailModal.data.recent_files.map((file) => (
                        <tr key={file.file_id}>
                          <td>
                            {getFileIcon(file.file_name)} {file.file_name}
                          </td>
                          <td><span className="format-tag">{file.mime_type || "—"}</span></td>
                          <td>{formatBytes(file.size_bytes)}</td>
                          <td>{formatDate(file.uploaded_at)}</td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </>
          ) : null}
        </Modal>
      )}

      {/* Modal đặt lại mật khẩu */}
      {resetModal.open && (
        <Modal
          title={`Đặt lại mật khẩu — ${resetModal.user?.email}`}
          onClose={closeResetModal}
          footer={
            resetModal.done ? (
              <button type="button" className="primary-button" onClick={closeResetModal}>
                Đóng
              </button>
            ) : (
              <>
                <button type="button" className="admin-btn" onClick={closeResetModal}>
                  Hủy
                </button>
                <button
                  type="submit"
                  form="reset-password-form"
                  className="primary-button"
                  disabled={resetModal.submitting}
                >
                  {resetModal.submitting ? "Đang lưu..." : "Xác nhận đổi mật khẩu"}
                </button>
              </>
            )
          }
        >
          {resetModal.done ? (
            <div className="password-success-box">
              <strong>✓ Đặt lại mật khẩu thành công!</strong>
              <p style={{ margin: "8px 0 0" }}>
                Mật khẩu mới cho <strong>{resetModal.user?.email}</strong> là:
                <code>{resetModal.password}</code>
                <button
                  type="button"
                  className="admin-btn"
                  onClick={handleCopyPassword}
                >
                  {resetModal.copied ? "✓ Đã sao chép" : "Sao chép"}
                </button>
              </p>
            </div>
          ) : (
            <form id="reset-password-form" className="admin-form" onSubmit={submitResetPassword}>
              <label className="admin-field">
                <span>Mật khẩu mới (tối thiểu 8 ký tự)</span>
                <div className="password-input-row">
                  <input
                    type={resetModal.showPassword ? "text" : "password"}
                    required
                    minLength={8}
                    placeholder="Nhập mật khẩu mới hoặc tạo ngẫu nhiên..."
                    value={resetModal.password}
                    onChange={(e) =>
                      setResetModal((prev) => ({
                        ...prev,
                        password: e.target.value,
                        copied: false,
                      }))
                    }
                  />
                  <button
                    type="button"
                    className="admin-btn"
                    onClick={() =>
                      setResetModal((prev) => ({ ...prev, showPassword: !prev.showPassword }))
                    }
                  >
                    {resetModal.showPassword ? "Ẩn" : "Hiện"}
                  </button>
                </div>
              </label>

              <div className="password-tools">
                <button
                  type="button"
                  className="admin-btn"
                  onClick={handleGeneratePassword}
                >
                  ⚡ Tạo mật khẩu ngẫu nhiên
                </button>

                <button
                  type="button"
                  className="admin-btn"
                  disabled={!resetModal.password}
                  onClick={handleCopyPassword}
                >
                  {resetModal.copied ? "✓ Đã sao chép" : "📋 Copy mật khẩu"}
                </button>
              </div>
            </form>
          )}
        </Modal>
      )}

      {/* Modal gán / đổi gói dịch vụ */}
      {planModal.open && (
        <Modal
          title={`Đổi gói dịch vụ — ${planModal.user?.email}`}
          onClose={() => setPlanModal({ open: false, user: null, planId: "", submitting: false })}
          footer={
            <>
              <button
                type="button"
                className="admin-btn"
                onClick={() =>
                  setPlanModal({ open: false, user: null, planId: "", submitting: false })
                }
              >
                Hủy
              </button>
              <button
                type="submit"
                form="assign-plan-form"
                className="primary-button"
                disabled={planModal.submitting}
              >
                {planModal.submitting ? "Đang lưu..." : "Xác nhận đổi gói"}
              </button>
            </>
          }
        >
          <form id="assign-plan-form" className="admin-form" onSubmit={submitAssignPlan}>
            <label className="admin-field">
              <span>Chọn gói dịch vụ đang cung cấp</span>
              <select
                required
                value={planModal.planId}
                onChange={(e) => setPlanModal((prev) => ({ ...prev, planId: e.target.value }))}
              >
                {activePlans.map((plan) => (
                  <option key={plan.plan_id} value={plan.plan_id}>
                    {plan.plan_name} — {plan.storage_quota_formatted}
                  </option>
                ))}
              </select>
            </label>
          </form>
        </Modal>
      )}
    </div>
  );
}
