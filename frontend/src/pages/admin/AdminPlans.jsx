import { useEffect, useState } from "react";
import { useAdminApi } from "../../api/admin";
import { useDebounce } from "../../hooks/useDebounce";
import { formatBytes, formatCurrency, formatDate } from "../../utils";
import { ActiveBadge, StatusBadge } from "./components/Badge";
import Modal from "./components/Modal";
import "./Admin.css";

// Hằng số quy đổi dung lượng lưu trữ sang byte (GB và MB)
const BYTES_PER_GB = 1024 ** 3;
const BYTES_PER_MB = 1024 ** 2;

// Giá trị mặc định khi mở biểu mẫu tạo gói dịch vụ mới
const EMPTY_FORM = {
  plan_name: "",
  description: "",
  quota_value: "10",
  quota_unit: "GB",
  price: "0",
  billing_cycle: "monthly",
  is_active: true,
};

// Chuyển dung lượng dạng byte sang số lượng + đơn vị (GB/MB) để hiển thị lên form
function bytesToFormQuota(bytes) {
  if (bytes >= BYTES_PER_GB && bytes % BYTES_PER_GB === 0) {
    return { quota_value: String(bytes / BYTES_PER_GB), quota_unit: "GB" };
  }
  return { quota_value: String(Math.max(1, Math.round(bytes / BYTES_PER_MB))), quota_unit: "MB" };
}

// Quy đổi dung lượng người dùng nhập trên form (GB/MB) về đơn vị byte để gửi lên backend
function formQuotaToBytes(value, unit) {
  const num = Number(value);
  if (!Number.isFinite(num) || num <= 0) return 0;
  return Math.round(num * (unit === "GB" ? BYTES_PER_GB : BYTES_PER_MB));
}

// Trang Quản lý gói dịch vụ: tạo mới, chỉnh sửa, kiểm tra ảnh hưởng giảm hạn mức, ngừng/mở lại và xóa gói
export default function AdminPlans({ refreshTick, onNotify }) {
  const { plans: plansApi } = useAdminApi();

  const [plansData, setPlansData] = useState({ total: 0, items: [] });
  const [loading, setLoading] = useState(true);
  const [reloadNonce, setReloadNonce] = useState(0);
  const [filters, setFilters] = useState({ search: "", is_active: "" });
  const debouncedSearch = useDebounce(filters.search, 250);

  const [busyPlanId, setBusyPlanId] = useState(null);

  // Modal tạo / chỉnh sửa gói dịch vụ
  const [modal, setModal] = useState({
    open: false,
    mode: "create", // "create" | "edit"
    original: null,
    form: EMPTY_FORM,
    submitting: false,
  });

  // Modal xác nhận Ngừng / Mở lại / Xóa gói
  const [confirmModal, setConfirmModal] = useState({
    open: false,
    type: null, // "deactivate" | "activate" | "delete"
    plan: null,
    submitting: false,
  });

  // Modal xác nhận giảm hạn mức lưu trữ ảnh hưởng người dùng đang dùng vượt hạn mức
  const [quotaConfirmModal, setQuotaConfirmModal] = useState({
    open: false,
    planId: null,
    planName: "",
    patch: null,
    newQuotaBytes: 0,
    affectedUsersCount: 0,
    submitting: false,
  });

  useEffect(() => {
    let cancelled = false;

    async function loadPlans() {
      try {
        const data = await plansApi.listPlans({
          search: debouncedSearch.trim() || undefined,
          is_active: filters.is_active === "" ? undefined : filters.is_active === "true",
        });

        if (!cancelled) {
          setPlansData(data);
          setLoading(false);
        }
      } catch (error) {
        if (!cancelled) {
          setLoading(false);
          onNotify({ type: "error", text: `Không thể tải danh sách gói dịch vụ: ${error.message}` });
        }
      }
    }

    loadPlans();
    return () => {
      cancelled = true;
    };
  }, [plansApi, debouncedSearch, filters.is_active, refreshTick, reloadNonce, onNotify]);

  // Mở hộp thoại tạo gói dịch vụ mới
  const openCreateModal = () => {
    setModal({
      open: true,
      mode: "create",
      original: null,
      form: EMPTY_FORM,
      submitting: false,
    });
  };

  // Tải dữ liệu mới nhất của gói và mở hộp thoại chỉnh sửa
  const openEditModal = async (planId) => {
    setBusyPlanId(planId);

    try {
      const fresh = await plansApi.getPlanDetail(planId);
      const { quota_value, quota_unit } = bytesToFormQuota(fresh.storage_quota_bytes);

      setModal({
        open: true,
        mode: "edit",
        original: fresh,
        form: {
          plan_name: fresh.plan_name,
          description: fresh.description || "",
          quota_value,
          quota_unit,
          price: fresh.is_default ? "0" : String(Number(fresh.price)),
          billing_cycle: fresh.is_default ? "free" : fresh.billing_cycle,
          is_active: fresh.is_default ? true : fresh.is_active,
        },
        submitting: false,
      });
    } catch (error) {
      onNotify({ type: "error", text: error.message });
    } finally {
      setBusyPlanId(null);
    }
  };

  // Cập nhật từng trường dữ liệu trong form tạo/sửa gói
  const updateForm = (field) => (event) => {
    const value = event.target.type === "checkbox" ? event.target.checked : event.target.value;
    setModal((prev) => ({ ...prev, form: { ...prev.form, [field]: value } }));
  };

  // Xử lý lưu gói mới hoặc cập nhật gói (kiểm tra hợp lệ và cảnh báo nếu giảm hạn mức ảnh hưởng người dùng)
  const handleSubmit = async (event) => {
    event.preventDefault();
    const { mode, original, form } = modal;

    const trimmedName = form.plan_name.trim();
    if (trimmedName.length < 2) {
      onNotify({ type: "error", text: "Tên gói dịch vụ phải có ít nhất 2 ký tự." });
      return;
    }

    const quotaBytes = formQuotaToBytes(form.quota_value, form.quota_unit);
    if (quotaBytes <= 0) {
      onNotify({ type: "error", text: "Dung lượng lưu trữ phải lớn hơn 0." });
      return;
    }

    const priceNum = Number(form.price);
    if (!Number.isFinite(priceNum) || priceNum < 0) {
      onNotify({ type: "error", text: "Giá gói dịch vụ phải lớn hơn hoặc bằng 0." });
      return;
    }

    setModal((prev) => ({ ...prev, submitting: true }));

    try {
      if (mode === "create") {
        await plansApi.createPlan({
          plan_name: trimmedName,
          description: form.description.trim() || null,
          storage_quota_bytes: quotaBytes,
          price: priceNum.toFixed(2),
          billing_cycle: form.billing_cycle,
          is_active: form.is_active,
        });
        onNotify({ type: "success", text: `Đã tạo gói dịch vụ "${trimmedName}".` });
      } else {
        const patch = {};
        const trimmedDesc = form.description.trim() || null;

        if (trimmedName !== original.plan_name) patch.plan_name = trimmedName;
        if (trimmedDesc !== (original.description || null)) patch.description = trimmedDesc;
        if (quotaBytes !== original.storage_quota_bytes) patch.storage_quota_bytes = quotaBytes;
        if (!original.is_default) {
          if (priceNum !== Number(original.price)) patch.price = priceNum.toFixed(2);
          if (form.billing_cycle !== original.billing_cycle) patch.billing_cycle = form.billing_cycle;
          if (form.is_active !== original.is_active) patch.is_active = form.is_active;
        }

        if (Object.keys(patch).length === 0) {
          onNotify({ type: "error", text: "Bạn chưa thay đổi thông tin nào của gói dịch vụ." });
          setModal((prev) => ({ ...prev, submitting: false }));
          return;
        }

        // Nếu giảm hạn mức lưu trữ: kiểm tra số người dùng bị ảnh hưởng trước khi lưu
        if (quotaBytes < original.storage_quota_bytes) {
          const impact = await plansApi.checkPlanQuotaImpact(original.plan_id, quotaBytes);
          if (impact.affected_users_count > 0) {
            setModal((prev) => ({ ...prev, submitting: false }));
            setQuotaConfirmModal({
              open: true,
              planId: original.plan_id,
              planName: trimmedName,
              patch,
              newQuotaBytes: quotaBytes,
              affectedUsersCount: impact.affected_users_count,
              submitting: false,
            });
            return;
          }
        }

        await plansApi.updatePlan(original.plan_id, patch);
        onNotify({ type: "success", text: `Đã cập nhật gói dịch vụ "${trimmedName}".` });
      }

      setModal({ open: false, mode: "create", original: null, form: EMPTY_FORM, submitting: false });
      setReloadNonce((n) => n + 1);
    } catch (error) {
      onNotify({ type: "error", text: error.message });
      setModal((prev) => ({ ...prev, submitting: false }));
    }
  };

  // Xác nhận vẫn tiếp tục giảm hạn mức dung lượng sau khi đã xem số người dùng bị ảnh hưởng
  const handleConfirmQuotaReduction = async () => {
    setQuotaConfirmModal((prev) => ({ ...prev, submitting: true }));

    try {
      await plansApi.updatePlan(quotaConfirmModal.planId, quotaConfirmModal.patch);
      onNotify({
        type: "success",
        text: `Đã cập nhật gói dịch vụ "${quotaConfirmModal.planName}".`,
      });
      setQuotaConfirmModal({
        open: false,
        planId: null,
        planName: "",
        patch: null,
        newQuotaBytes: 0,
        affectedUsersCount: 0,
        submitting: false,
      });
      setModal({ open: false, mode: "create", original: null, form: EMPTY_FORM, submitting: false });
      setReloadNonce((n) => n + 1);
    } catch (error) {
      onNotify({ type: "error", text: error.message });
      setQuotaConfirmModal((prev) => ({ ...prev, submitting: false }));
    }
  };

  const closeConfirmModal = () => {
    setConfirmModal({ open: false, type: null, plan: null, submitting: false });
  };

  // Thực hiện hành động đã xác nhận trong hộp thoại: ngừng cung cấp, mở lại hoặc xóa gói
  const handleConfirmAction = async () => {
    const { type, plan } = confirmModal;
    if (!plan) return;

    setConfirmModal((prev) => ({ ...prev, submitting: true }));
    setBusyPlanId(plan.plan_id);

    try {
      if (type === "deactivate") {
        await plansApi.updatePlanStatus(plan.plan_id, { is_active: false });
        onNotify({
          type: "success",
          text: `Đã ngừng cung cấp gói "${plan.plan_name}". Người dùng hiện tại vẫn giữ nguyên quyền lợi đến hết hạn.`,
        });
      } else if (type === "activate") {
        await plansApi.updatePlanStatus(plan.plan_id, { is_active: true });
        onNotify({
          type: "success",
          text: `Đã mở lại cung cấp gói "${plan.plan_name}".`,
        });
      } else if (type === "delete") {
        const res = await plansApi.deletePlan(plan.plan_id);
        onNotify({ type: "success", text: `${res.message}: ${res.plan_name}` });
      }

      closeConfirmModal();
      setReloadNonce((n) => n + 1);
    } catch (error) {
      onNotify({ type: "error", text: error.message });
      setConfirmModal((prev) => ({ ...prev, submitting: false }));
    } finally {
      setBusyPlanId(null);
    }
  };

  return (
    <div className="page-content">
      <div className="page-intro">
        <div>
          <h2>Quản lý gói lưu trữ</h2>
          <p>Tạo mới, chỉnh sửa giá, hạn mức dung lượng, chu kỳ và trạng thái cung cấp gói.</p>
        </div>

        <button type="button" className="primary-button" onClick={openCreateModal}>
          + Tạo gói dịch vụ
        </button>
      </div>

      <section className="admin-card">
        <div className="admin-card-header">
          <div>
            <h3>Danh sách gói dịch vụ ({plansData.total})</h3>
            <p>Các gói đang cung cấp sẽ hiển thị cho người dùng đăng ký hoặc nâng cấp.</p>
          </div>

          <div className="admin-toolbar">
            <div className="search-box">
              <span>⌕</span>
              <input
                type="text"
                placeholder="Tìm tên hoặc mô tả gói..."
                value={filters.search}
                onChange={(e) => {
                  setLoading(true);
                  setFilters((prev) => ({ ...prev, search: e.target.value }));
                }}
              />
            </div>

            <select
              className="admin-select"
              value={filters.is_active}
              onChange={(e) => {
                setLoading(true);
                setFilters((prev) => ({ ...prev, is_active: e.target.value }));
              }}
            >
              <option value="">Tất cả trạng thái</option>
              <option value="true">Đang cung cấp</option>
              <option value="false">Ngừng cung cấp</option>
            </select>
          </div>
        </div>

        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>TÊN GÓI</th>
                <th>DUNG LƯỢNG</th>
                <th>GIÁ DỊCH VỤ</th>
                <th>CHU KỲ</th>
                <th>ĐANG DÙNG</th>
                <th>TRẠNG THÁI</th>
                <th>CẬP NHẬT</th>
                <th>THAO TÁC</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="8" className="empty-state">Đang tải danh sách gói...</td>
                </tr>
              ) : plansData.items.length === 0 ? (
                <tr>
                  <td colSpan="8" className="empty-state">
                    <strong>Chưa có gói dịch vụ nào</strong>
                    <span>Nhấn &quot;+ Tạo gói dịch vụ&quot; để thêm gói lưu trữ mới.</span>
                  </td>
                </tr>
              ) : (
                plansData.items.map((plan) => {
                  const busy = busyPlanId === plan.plan_id;
                  const disableToggle = busy || (plan.is_default && plan.is_active);
                  const disableDelete = busy || plan.is_default || plan.subscriber_count > 0;

                  const toggleTooltip =
                    plan.is_default && plan.is_active
                      ? "Không thể ngừng cung cấp gói mặc định của hệ thống"
                      : plan.is_active
                        ? "Tạm ngừng cung cấp gói cho người dùng mới"
                        : "Mở lại cung cấp gói dịch vụ";

                  const deleteTooltip = plan.is_default
                    ? "Không thể xóa gói mặc định"
                    : plan.subscriber_count > 0
                      ? `Không thể xóa vì đang có ${plan.subscriber_count} người dùng`
                      : "Xóa gói dịch vụ";

                  return (
                    <tr key={plan.plan_id}>
                      <td>
                        <div className="user-cell">
                          <strong>
                            {plan.plan_name}{" "}
                            {plan.is_default && (
                              <span className="admin-badge info" style={{ marginLeft: 4 }}>
                                Mặc định
                              </span>
                            )}
                          </strong>
                          <small className="plan-desc-text" title={plan.description || ""}>
                            {plan.description || "Không có mô tả"}
                          </small>
                        </div>
                      </td>
                      <td><strong>{plan.storage_quota_formatted}</strong></td>
                      <td>{formatCurrency(plan.price)}</td>
                      <td><StatusBadge value={plan.billing_cycle} /></td>
                      <td>{plan.subscriber_count} người</td>
                      <td><ActiveBadge isActive={plan.is_active} /></td>
                      <td>{formatDate(plan.updated_at)}</td>
                      <td>
                        <div className="admin-btn-group">
                          <button
                            type="button"
                            className="admin-btn"
                            disabled={busy}
                            onClick={() => openEditModal(plan.plan_id)}
                          >
                            Sửa
                          </button>

                          <span title={toggleTooltip}>
                            <button
                              type="button"
                              className={`admin-btn ${plan.is_active ? "danger" : "success"}`}
                              disabled={disableToggle}
                              onClick={() =>
                                setConfirmModal({
                                  open: true,
                                  type: plan.is_active ? "deactivate" : "activate",
                                  plan,
                                  submitting: false,
                                })
                              }
                            >
                              {plan.is_active ? "Ngừng" : "Mở lại"}
                            </button>
                          </span>

                          <span title={deleteTooltip}>
                            <button
                              type="button"
                              className="admin-btn danger"
                              disabled={disableDelete}
                              onClick={() =>
                                setConfirmModal({
                                  open: true,
                                  type: "delete",
                                  plan,
                                  submitting: false,
                                })
                              }
                            >
                              Xóa
                            </button>
                          </span>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Modal tạo / chỉnh sửa gói dịch vụ */}
      {modal.open && (
        <Modal
          title={modal.mode === "create" ? "Tạo gói dịch vụ mới" : `Chỉnh sửa gói "${modal.original?.plan_name}"`}
          onClose={() =>
            setModal({ open: false, mode: "create", original: null, form: EMPTY_FORM, submitting: false })
          }
          footer={
            <>
              <button
                type="button"
                className="admin-btn"
                onClick={() =>
                  setModal({ open: false, mode: "create", original: null, form: EMPTY_FORM, submitting: false })
                }
              >
                Hủy
              </button>
              <button
                type="submit"
                form="plan-form"
                className="primary-button"
                disabled={modal.submitting}
              >
                {modal.submitting
                  ? "Đang lưu..."
                  : modal.mode === "create"
                    ? "Tạo gói"
                    : "Lưu thay đổi"}
              </button>
            </>
          }
        >
          <form id="plan-form" className="admin-form" onSubmit={handleSubmit}>
            <label className="admin-field">
              <span>Tên gói dịch vụ *</span>
              <input
                type="text"
                required
                minLength={2}
                maxLength={100}
                placeholder="Ví dụ: Pro, Enterprise..."
                value={modal.form.plan_name}
                onChange={updateForm("plan_name")}
              />
            </label>

            <label className="admin-field">
              <span>Mô tả</span>
              <textarea
                maxLength={1000}
                placeholder="Mô tả quyền lợi và đối tượng sử dụng..."
                value={modal.form.description}
                onChange={updateForm("description")}
              />
            </label>

            <div className="admin-form-row">
              <label className="admin-field">
                <span>Hạn mức lưu trữ *</span>
                <input
                  type="number"
                  required
                  min="1"
                  step="any"
                  value={modal.form.quota_value}
                  onChange={updateForm("quota_value")}
                />
              </label>

              <label className="admin-field">
                <span>Đơn vị dung lượng</span>
                <select value={modal.form.quota_unit} onChange={updateForm("quota_unit")}>
                  <option value="GB">GB</option>
                  <option value="MB">MB</option>
                </select>
              </label>
            </div>

            <div className="admin-form-row">
              <label
                className="admin-field"
                title={modal.original?.is_default ? "Gói mặc định luôn có giá 0 VND" : ""}
              >
                <span>Giá dịch vụ (VND) *</span>
                <input
                  type="number"
                  required
                  min="0"
                  step="any"
                  disabled={Boolean(modal.original?.is_default)}
                  value={modal.original?.is_default ? "0" : modal.form.price}
                  onChange={updateForm("price")}
                />
              </label>

              <label
                className="admin-field"
                title={modal.original?.is_default ? "Gói mặc định luôn có chu kỳ Miễn phí" : ""}
              >
                <span>Chu kỳ thanh toán</span>
                <select
                  disabled={Boolean(modal.original?.is_default)}
                  value={modal.original?.is_default ? "free" : modal.form.billing_cycle}
                  onChange={updateForm("billing_cycle")}
                >
                  <option value="free">Miễn phí</option>
                  <option value="monthly">Hàng tháng</option>
                  <option value="quarterly">Hàng quý</option>
                  <option value="yearly">Hàng năm</option>
                  <option value="lifetime">Trọn đời</option>
                </select>
              </label>
            </div>

            <label
              className="admin-checkbox"
              title={
                modal.original?.is_default
                  ? "Không thể ngừng cung cấp gói mặc định của hệ thống"
                  : ""
              }
            >
              <input
                type="checkbox"
                checked={modal.form.is_active}
                disabled={Boolean(modal.original?.is_default)}
                onChange={updateForm("is_active")}
              />
              <span>Kích hoạt cung cấp gói ngay</span>
            </label>
          </form>
        </Modal>
      )}

      {/* Modal xác nhận Ngừng / Mở lại / Xóa gói */}
      {confirmModal.open && confirmModal.plan && (
        <Modal
          title={
            confirmModal.type === "deactivate"
              ? `Ngừng cung cấp gói "${confirmModal.plan.plan_name}"`
              : confirmModal.type === "activate"
                ? `Mở lại gói "${confirmModal.plan.plan_name}"`
                : `Xác nhận xóa gói "${confirmModal.plan.plan_name}"`
          }
          onClose={closeConfirmModal}
          footer={
            <>
              <button
                type="button"
                className="admin-btn"
                disabled={confirmModal.submitting}
                onClick={closeConfirmModal}
              >
                Hủy
              </button>
              <button
                type="button"
                className={
                  confirmModal.type === "activate"
                    ? "primary-button"
                    : "admin-btn danger"
                }
                style={
                  confirmModal.type !== "activate"
                    ? { padding: "10px 16px", fontSize: 12 }
                    : undefined
                }
                disabled={confirmModal.submitting}
                onClick={handleConfirmAction}
              >
                {confirmModal.submitting
                  ? "Đang xử lý..."
                  : confirmModal.type === "deactivate"
                    ? "Xác nhận ngừng"
                    : confirmModal.type === "activate"
                      ? "Xác nhận mở lại"
                      : "Xác nhận xóa"}
              </button>
            </>
          }
        >
          {confirmModal.type === "deactivate" && (
            <p style={{ margin: 0, fontSize: 13, lineHeight: 1.6, color: "#334155" }}>
              Hiện có <strong>{confirmModal.plan.subscriber_count}</strong> người đang dùng gói này.
              Ngừng cung cấp sẽ ẩn gói khỏi trang mua mới nhưng người dùng hiện tại vẫn giữ nguyên
              quyền lợi đến hết hạn.
            </p>
          )}

          {confirmModal.type === "activate" && (
            <p style={{ margin: 0, fontSize: 13, lineHeight: 1.6, color: "#334155" }}>
              Gói <strong>{confirmModal.plan.plan_name}</strong> sẽ được mở lại và hiển thị cho
              người dùng mới đăng ký hoặc nâng cấp.
            </p>
          )}

          {confirmModal.type === "delete" && (
            <p style={{ margin: 0, fontSize: 13, lineHeight: 1.6, color: "#334155" }}>
              Bạn có chắc chắn muốn xóa gói <strong>{confirmModal.plan.plan_name}</strong>?
              Nếu gói này từng có lịch sử hóa đơn/giao dịch cũ, hệ thống sẽ tự động ẩn gói (xóa
              mềm) để bảo toàn dữ liệu tài chính.
            </p>
          )}
        </Modal>
      )}

      {/* Modal xác nhận giảm hạn mức lưu trữ */}
      {quotaConfirmModal.open && (
        <Modal
          title="Cảnh báo giảm hạn mức lưu trữ"
          onClose={() =>
            setQuotaConfirmModal({
              open: false,
              planId: null,
              planName: "",
              patch: null,
              newQuotaBytes: 0,
              affectedUsersCount: 0,
              submitting: false,
            })
          }
          footer={
            <>
              <button
                type="button"
                className="admin-btn"
                disabled={quotaConfirmModal.submitting}
                onClick={() =>
                  setQuotaConfirmModal({
                    open: false,
                    planId: null,
                    planName: "",
                    patch: null,
                    newQuotaBytes: 0,
                    affectedUsersCount: 0,
                    submitting: false,
                  })
                }
              >
                Hủy
              </button>
              <button
                type="button"
                className="admin-btn danger"
                style={{ padding: "10px 16px", fontSize: 12 }}
                disabled={quotaConfirmModal.submitting}
                onClick={handleConfirmQuotaReduction}
              >
                {quotaConfirmModal.submitting ? "Đang lưu..." : "Xác nhận tiếp tục"}
              </button>
            </>
          }
        >
          <p style={{ margin: 0, fontSize: 13, lineHeight: 1.6, color: "#334155" }}>
            Hiện có <strong>{quotaConfirmModal.affectedUsersCount}</strong> người dùng đang sử dụng
            vượt quá hạn mức mới (<strong>{formatBytes(quotaConfirmModal.newQuotaBytes)}</strong>).
            Nếu lưu, các tài khoản này vẫn giữ nguyên tệp cũ nhưng sẽ không thể tải thêm tệp mới
            cho đến khi giải phóng dung lượng hoặc nâng cấp gói. Bạn có chắc muốn tiếp tục?
          </p>
        </Modal>
      )}
    </div>
  );
}
