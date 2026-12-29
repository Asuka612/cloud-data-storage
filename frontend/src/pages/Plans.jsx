import { useCallback, useEffect, useState } from "react";
import { useApiFetch } from "../authContext";
import { formatCurrency, formatDate, getErrorMessage } from "../utils";
import "./Plans.css";

const CYCLE_LABEL = {
  free: "Miễn phí",
  monthly: "/ tháng",
  quarterly: "/ quý",
  yearly: "/ năm",
  lifetime: "Trọn đời",
};

const CYCLE_TEXT = {
  free: "Miễn phí",
  monthly: "Hàng tháng",
  quarterly: "Hàng quý",
  yearly: "Hàng năm",
  lifetime: "Trọn đời",
};

function formatPlanPrice(price, billingCycle) {
  const amount = Number(price ?? 0);
  if (amount <= 0 || billingCycle === "free") {
    return { main: "Miễn phí", suffix: "" };
  }
  return {
    main: formatCurrency(amount),
    suffix: CYCLE_LABEL[billingCycle] || "",
  };
}

export default function PlansPage({ usage, onNotify, onPlanChanged }) {
  const apiFetch = useApiFetch();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submittingId, setSubmittingId] = useState(null);
  const [cancelling, setCancelling] = useState(false);

  const loadPlans = useCallback(async () => {
    try {
      const response = await apiFetch("/api/plans");
      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }
      setData(await response.json());
    } catch (error) {
      onNotify?.({
        type: "error",
        text: `Không thể tải danh sách gói dịch vụ: ${error.message}`,
      });
    } finally {
      setLoading(false);
    }
  }, [apiFetch, onNotify]);

  useEffect(() => {
    let cancelled = false;

    async function init() {
      try {
        const response = await apiFetch("/api/plans");
        if (!response.ok) {
          throw new Error(await getErrorMessage(response));
        }
        const result = await response.json();
        if (!cancelled) {
          setData(result);
        }
      } catch (error) {
        if (!cancelled) {
          onNotify?.({
            type: "error",
            text: `Không thể tải danh sách gói dịch vụ: ${error.message}`,
          });
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    init();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, onNotify]);

  const handleSelectPlan = async (plan) => {
    const isFree = Number(plan.price ?? 0) <= 0 || plan.billing_cycle === "free";
    const confirmText = isFree
      ? `Chuyển sang gói ${plan.plan_name} (${plan.storage_quota_formatted}) ngay bây giờ?`
      : `Chọn gói ${plan.plan_name} (${plan.storage_quota_formatted} — ${formatCurrency(plan.price)})?\n\nHệ thống sẽ tạo hóa đơn ở trạng thái "Chờ thanh toán". Phần thanh toán sẽ được hoàn thiện sau.`;

    if (!window.confirm(confirmText)) return;

    setSubmittingId(plan.plan_id);
    try {
      const response = await apiFetch(
        `/api/plans/${encodeURIComponent(plan.plan_id)}/select`,
        { method: "POST" }
      );
      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }
      const result = await response.json();

      onNotify?.({
        type: "success",
        text: result.message,
      });

      await loadPlans();
      if (result.action === "activated") {
        await onPlanChanged?.();
      }
    } catch (error) {
      onNotify?.({ type: "error", text: error.message });
    } finally {
      setSubmittingId(null);
    }
  };

  const handleCancelPending = async () => {
    if (!window.confirm("Bạn muốn hủy yêu cầu chọn gói đang chờ thanh toán này?")) {
      return;
    }

    setCancelling(true);
    try {
      const response = await apiFetch("/api/plans/pending", {
        method: "DELETE",
      });
      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }
      const result = await response.json();
      onNotify?.({ type: "success", text: result.message });
      await loadPlans();
    } catch (error) {
      onNotify?.({ type: "error", text: error.message });
    } finally {
      setCancelling(false);
    }
  };

  const currentSub = data?.current_subscription || null;
  const pendingInvoice = data?.pending_invoice || null;
  const plans = data?.plans || [];

  return (
    <div className="page-content">
      {/* Tóm tắt gói đang sử dụng */}
      <section className="plans-current-card">
        <div className="plans-current-info">
          <span className="plans-eyebrow">GÓI ĐANG SỬ DỤNG</span>
          <h2>{loading ? "—" : currentSub?.plan_name || "Chưa gán gói"}</h2>
          <p>
            {currentSub
              ? `Hạn mức ${currentSub.storage_quota_formatted} · Chu kỳ: ${CYCLE_TEXT[currentSub.billing_cycle] || currentSub.billing_cycle}` +
                (currentSub.end_at ? ` · Hết hạn: ${formatDate(currentSub.end_at)}` : " · Không giới hạn thời hạn")
              : "Tài khoản chưa có gói dịch vụ hoạt động, đang dùng hạn mức mặc định của hệ thống."}
          </p>
        </div>

        <div className="plans-current-quota">
          <span>Đã sử dụng</span>
          <strong>
            {usage ? `${usage.used} / ${usage.quota}` : "—"}
          </strong>
        </div>
      </section>

      {/* Thông báo hóa đơn đang chờ thanh toán */}
      {pendingInvoice && (
        <section className="plans-pending-banner" role="status">
          <div className="plans-pending-main">
            <span className="plans-pending-badge">Chờ thanh toán</span>
            <div>
              <strong>
                Gói {pendingInvoice.plan_name} — {formatCurrency(pendingInvoice.amount)}
              </strong>
              <p>
                Mã hóa đơn: <code>{pendingInvoice.invoice_number}</code> · Tạo lúc{" "}
                {formatDate(pendingInvoice.issued_at)}
                {pendingInvoice.due_at ? ` · Hạn: ${formatDate(pendingInvoice.due_at)}` : ""}.
                Chức năng thanh toán trực tuyến đang được tích hợp; gói hiện tại của bạn vẫn giữ nguyên.
              </p>
            </div>
          </div>

          <button
            type="button"
            className="plans-cancel-btn"
            onClick={handleCancelPending}
            disabled={cancelling}
          >
            {cancelling ? "Đang hủy..." : "Hủy yêu cầu"}
          </button>
        </section>
      )}

      {/* Danh sách các gói dịch vụ */}
      <section className="plans-section">
        <div className="plans-section-heading">
          <h3>Chọn gói lưu trữ phù hợp</h3>
          <p>
            Dữ liệu gói dịch vụ được đồng bộ trực tiếp từ hệ thống quản trị. Gói miễn phí kích hoạt
            ngay; gói trả phí tạo hóa đơn chờ thanh toán.
          </p>
        </div>

        {loading ? (
          <div className="plans-empty">Đang tải danh sách gói dịch vụ...</div>
        ) : plans.length === 0 ? (
          <div className="plans-empty">Hiện chưa có gói dịch vụ nào đang mở đăng ký.</div>
        ) : (
          <div className="plans-grid">
            {plans.map((plan) => {
              const priceDisplay = formatPlanPrice(plan.price, plan.billing_cycle);
              const isFree = Number(plan.price ?? 0) <= 0 || plan.billing_cycle === "free";
              const currentIsPaid = Boolean(
                currentSub &&
                  Number(currentSub.price ?? 0) > 0 &&
                  currentSub.billing_cycle !== "free"
              );
              const isBlockedDowngrade = isFree && currentIsPaid && !plan.is_current;
              const isBusy = submittingId === plan.plan_id;
              const isDisabled =
                plan.is_current || plan.is_pending || isBlockedDowngrade || Boolean(submittingId);

              let buttonLabel = isFree ? "Chuyển sang gói này" : "Chọn gói này";
              if (plan.is_current) buttonLabel = "Đang sử dụng";
              else if (plan.is_pending) buttonLabel = "Đang chờ thanh toán";
              else if (isBlockedDowngrade) buttonLabel = "Gói trả phí đang còn hạn";
              else if (isBusy) buttonLabel = "Đang xử lý...";

              return (
                <article
                  key={plan.plan_id}
                  className={`plan-card ${plan.is_current ? "current" : ""} ${plan.is_pending ? "pending" : ""}`}
                >
                  <div className="plan-card-top">
                    <h4>{plan.plan_name}</h4>
                    {plan.is_current ? (
                      <span className="plan-tag current">Hiện tại</span>
                    ) : plan.is_pending ? (
                      <span className="plan-tag pending">Chờ thanh toán</span>
                    ) : plan.is_default ? (
                      <span className="plan-tag default">Mặc định</span>
                    ) : null}
                  </div>

                  <p className="plan-description">
                    {plan.description || "Gói lưu trữ dữ liệu trên CloudVault."}
                  </p>

                  <div className="plan-price">
                    <strong>{priceDisplay.main}</strong>
                    {priceDisplay.suffix && <span>{priceDisplay.suffix}</span>}
                  </div>

                  <ul className="plan-features">
                    <li>
                      <span>✓</span> Dung lượng lưu trữ{" "}
                      <strong>{plan.storage_quota_formatted}</strong>
                    </li>
                    <li>
                      <span>✓</span> Chu kỳ: {CYCLE_TEXT[plan.billing_cycle] || plan.billing_cycle}
                    </li>
                    <li>
                      <span>✓</span> Lưu trữ an toàn trên Object Storage chuẩn S3
                    </li>
                    <li>
                      <span>✓</span> Kiểm tra toàn vẹn tập tin SHA-256
                    </li>
                  </ul>

                  <button
                    type="button"
                    className={`plan-select-btn ${plan.is_current ? "current" : ""} ${plan.is_pending ? "pending" : ""}`}
                    onClick={() => handleSelectPlan(plan)}
                    disabled={isDisabled}
                  >
                    {buttonLabel}
                  </button>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
