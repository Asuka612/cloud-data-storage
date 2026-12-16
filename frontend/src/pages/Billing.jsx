import { useCallback, useEffect, useState } from "react";
import { useApiFetch } from "../authContext";
import { formatBytes, formatDate, getErrorMessage } from "../utils";
import "./Billing.css";

function formatPrice(value) {
  return new Intl.NumberFormat("vi-VN", {
    style: "currency",
    currency: "VND",
    maximumFractionDigits: 0,
  }).format(Number(value) || 0);
}

function getStatusLabel(status) {
  const labels = {
    ACTIVE: "Đang hoạt động",
    PENDING: "Chờ thanh toán",
    PAID: "Đã thanh toán",
    UNPAID: "Chưa thanh toán",
    SUCCESS: "Thành công",
    FAILED: "Thất bại",
    CANCELLED: "Đã hủy",
    EXPIRED: "Đã hết hạn",
  };

  return labels[status] || status;
}

function StatusBadge({ status }) {
  return (
    <span className={`billing-status billing-status-${status.toLowerCase()}`}>
      {getStatusLabel(status)}
    </span>
  );
}

function CurrentPlan({ current }) {
  if (!current) {
    return (
      <section className="billing-current-card billing-current-empty">
        <div className="billing-current-icon">☁</div>
        <div>
          <span className="billing-eyebrow">GÓI HIỆN TẠI</span>
          <h2>Chưa có gói dịch vụ hoạt động</h2>
          <p>Chọn một gói bên dưới để bắt đầu sử dụng Cloud Storage.</p>
        </div>
      </section>
    );
  }

  const { subscription, plan } = current;

  return (
    <section className="billing-current-card">
      <div className="billing-current-icon">☁</div>
      <div className="billing-current-info">
        <span className="billing-eyebrow">GÓI HIỆN TẠI</span>
        <div className="billing-current-title">
          <h2>{plan.name}</h2>
          <StatusBadge status={subscription.status} />
        </div>
        <p>{plan.description}</p>
      </div>
      <div className="billing-current-details">
        <div>
          <span>Dung lượng</span>
          <strong>{formatBytes(plan.storage_limit_bytes)}</strong>
        </div>
        <div>
          <span>Thời hạn</span>
          <strong>
            {plan.duration_days > 0
              ? `${plan.duration_days} ngày`
              : "Vĩnh viễn"}
          </strong>
        </div>
        <div>
          <span>Ngày kết thúc</span>
          <strong>
            {subscription.end_date
              ? formatDate(subscription.end_date)
              : "Không hết hạn"}
          </strong>
        </div>
      </div>
    </section>
  );
}

function PlanCard({
  plan,
  isCurrent,
  disabledReason,
  isLoading,
  onChoose,
}) {
  const isFree = Number(plan.price) === 0;
  const isDisabled = isCurrent || Boolean(disabledReason);

  let buttonText = isFree ? "Chọn gói Free" : "Chọn gói này";
  if (isCurrent) buttonText = "Gói hiện tại";
  else if (isLoading) buttonText = "Đang xử lý...";
  else if (disabledReason === "pending") buttonText = "Đóng checkout đang chờ trước";
  else if (disabledReason === "downgrade") buttonText = "Không thể chuyển xuống";
  else if (disabledReason === "not-higher") buttonText = "Không cao hơn gói hiện tại";
  else if (disabledReason === "busy") buttonText = "Đang xử lý...";

  return (
    <article className={`billing-plan-card ${isCurrent ? "is-current" : ""}`}>
      <div className="billing-plan-heading">
        <div>
          <span className="billing-eyebrow">GÓI LƯU TRỮ</span>
          <h3>{plan.name}</h3>
        </div>
        {isCurrent && <StatusBadge status="ACTIVE" />}
      </div>

      <div className="billing-plan-price">
        <strong>{isFree ? "Miễn phí" : formatPrice(plan.price)}</strong>
        {!isFree && <span>/ {plan.duration_days} ngày</span>}
      </div>

      <p className="billing-plan-description">{plan.description}</p>

      <ul className="billing-plan-features">
        <li>
          <span>✓</span>
          {formatBytes(plan.storage_limit_bytes)} dung lượng lưu trữ
        </li>
        <li>
          <span>✓</span>
          {isFree ? "Sử dụng vĩnh viễn" : `Thời hạn ${plan.duration_days} ngày`}
        </li>
      </ul>

      <button
        className={`billing-plan-button ${isCurrent ? "is-current" : ""}`}
        type="button"
        disabled={isDisabled || isLoading}
        onClick={() => onChoose(plan)}
      >
        {buttonText}
      </button>
    </article>
  );
}

function UpgradeConfirmation({ plan, current, onConfirm, onCancel }) {
  if (!plan || !current) return null;

  return (
    <div className="billing-dialog-backdrop" onMouseDown={onCancel}>
      <section
        className="billing-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="billing-upgrade-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <button
          className="billing-dialog-close"
          type="button"
          onClick={onCancel}
          aria-label="Đóng"
        >
          ×
        </button>
        <div className="billing-dialog-icon">↑</div>
        <span className="billing-eyebrow">NÂNG CẤP GÓI</span>
        <h2 id="billing-upgrade-title">Xác nhận chuyển lên gói cao hơn?</h2>
        <p>
          Gói {current.plan.name} còn hiệu lực đến{" "}
          {formatDate(current.subscription.end_date)}. Nếu tiếp tục, gói{" "}
          {plan.name} sẽ thay thế gói hiện tại sau khi thanh toán thành công.
          Thời gian còn lại không được cộng dồn hoặc hoàn lại.
        </p>
        <div className="billing-upgrade-actions">
          <button
            type="button"
            className="billing-upgrade-cancel"
            onClick={onCancel}
          >
            Chọn lại
          </button>
          <button
            type="button"
            className="billing-upgrade-confirm"
            onClick={onConfirm}
          >
            Xác nhận và tiếp tục
          </button>
        </div>
      </section>
    </div>
  );
}

function PaymentDialog({
  invoice,
  error,
  paying,
  onPay,
  onCancel,
}) {
  if (!invoice) return null;

  return (
    <div className="billing-dialog-backdrop" onMouseDown={onCancel}>
      <section
        className="billing-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="billing-dialog-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <button
          className="billing-dialog-close"
          type="button"
          onClick={onCancel}
          disabled={paying}
          aria-label="Đóng"
        >
          ×
        </button>
        <div className="billing-dialog-icon">◇</div>
        <span className="billing-eyebrow">THANH TOÁN MÔ PHỎNG</span>
        <h2 id="billing-dialog-title">Chọn kết quả giao dịch</h2>
        <p>
          Đây là bước mô phỏng để kiểm tra các tình huống thanh toán. Không có
          khoản tiền thật nào được thu.
        </p>

        <div className="billing-dialog-amount">
          <span>Số tiền hóa đơn</span>
          <strong>{formatPrice(invoice.amount)}</strong>
        </div>

        {error && (
          <div className="billing-outcome-note billing-outcome-error">
            {error}
          </div>
        )}

        <div className="billing-payment-actions">
          <button
            type="button"
            className="billing-payment-button payment-success"
            disabled={paying}
            onClick={() => onPay("success")}
          >
            {paying ? "Đang xử lý..." : "✓  Mô phỏng thành công"}
          </button>
          <button
            type="button"
            className="billing-payment-button payment-failed"
            disabled={paying}
            onClick={() => onPay("failed")}
          >
            Mô phỏng thất bại
          </button>
          <button
            type="button"
            className="billing-payment-button payment-cancelled"
            disabled={paying}
            onClick={onCancel}
          >
            Đóng mô phỏng
          </button>
        </div>

        <button
          className="billing-dialog-dismiss"
          type="button"
          disabled={paying}
          onClick={onCancel}
        >
          Đóng thanh toán
        </button>
      </section>
    </div>
  );
}

export default function BillingPage({ refreshKey }) {
  const apiFetch = useApiFetch();
  const [plans, setPlans] = useState([]);
  const [current, setCurrent] = useState(null);
  const [invoices, setInvoices] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busyPlanId, setBusyPlanId] = useState(null);
  const [paying, setPaying] = useState(false);
  const [selectedInvoice, setSelectedInvoice] = useState(null);
  const [upgradePlan, setUpgradePlan] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState(null);

  const loadBilling = useCallback(async () => {
    try {
      const responses = await Promise.all([
        apiFetch("/api/billing/plans"),
        apiFetch("/api/billing/subscriptions/me"),
        apiFetch("/api/billing/invoices"),
        apiFetch("/api/billing/transactions"),
      ]);

      for (const response of responses) {
        if (!response.ok) {
          throw new Error(await getErrorMessage(response));
        }
      }

      const [plansResult, currentResult, invoicesResult, transactionsResult] =
        await Promise.all(responses.map((response) => response.json()));

      setError("");
      setPlans(plansResult);
      setCurrent(currentResult);
      setInvoices(invoicesResult);
      setTransactions(transactionsResult);
    } catch (requestError) {
      setError(`Không thể tải thông tin thanh toán: ${requestError.message}`);
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    void Promise.resolve().then(loadBilling);
  }, [loadBilling, refreshKey]);

  const openPayment = (invoice) => {
    setError("");
    setSelectedInvoice(invoice);
  };

  const startCheckout = async (plan) => {
    setError("");
    setNotice(null);
    setBusyPlanId(plan.id);

    try {
      const response = await apiFetch("/api/billing/subscriptions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ plan_id: plan.id }),
      });

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const result = await response.json();
      if (!result.invoice) {
        setNotice({
          type: "success",
          text: `Đã kích hoạt gói ${plan.name}.`,
        });
        await loadBilling();
        return;
      }

      openPayment(result.invoice);
      await loadBilling();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusyPlanId(null);
    }
  };

  const handleChoosePlan = (plan) => {
    const endDate = current?.subscription.end_date;
    const hasRemainingTime =
      endDate && new Date(endDate).getTime() > Date.now();
    const isUpgrade =
      activePlan && Number(plan.price) > Number(activePlan.price);

    if (isUpgrade && hasRemainingTime) {
      setUpgradePlan(plan);
      return;
    }

    void startCheckout(plan);
  };

  const confirmUpgrade = () => {
    const plan = upgradePlan;
    setUpgradePlan(null);
    if (plan) void startCheckout(plan);
  };

  const handlePay = async (result) => {
    if (!selectedInvoice) return;

    setPaying(true);
    setError("");
    setNotice(null);

    try {
      const response = await apiFetch(
        `/api/billing/invoices/${encodeURIComponent(selectedInvoice.id)}/mock-payment`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ result }),
        }
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const payment = await response.json();

      if (payment.transaction.status === "SUCCESS") {
        setSelectedInvoice(null);
        setNotice({
          type: "success",
          text: "Thanh toán mô phỏng thành công. Gói mới đã được kích hoạt.",
        });
      } else {
        setSelectedInvoice(null);
        setNotice({
          type: "warning",
          text: "Giao dịch thất bại đã được ghi nhận. Chọn lại gói để bắt đầu thanh toán mới.",
        });
      }

      await loadBilling();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setPaying(false);
    }
  };

  const handleCancel = async () => {
    if (!selectedInvoice || paying) return;

    setPaying(true);
    setError("");
    setNotice(null);

    try {
      const response = await apiFetch(
        `/api/billing/invoices/${encodeURIComponent(selectedInvoice.id)}/cancel`,
        { method: "POST" }
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      setSelectedInvoice(null);
      setNotice({
        type: "success",
        text: "Đã đóng mô phỏng thanh toán. Bạn có thể chọn gói khác.",
      });
      await loadBilling();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setPaying(false);
    }
  };

  const pendingInvoice = invoices.find((invoice) => invoice.status === "UNPAID");
  const activePlan = current?.plan;

  return (
    <div className="page-content billing-page">
      <div className="page-intro">
        <div>
          <h2>Gói dịch vụ và thanh toán</h2>
          <p>Chọn dung lượng phù hợp và xem lịch sử thanh toán mô phỏng.</p>
        </div>
        <span className="billing-demo-label">MÔ PHỎNG · KHÔNG THU TIỀN THẬT</span>
      </div>

      {error && <div className="billing-alert billing-alert-error">{error}</div>}
      {notice && (
        <div className={`billing-alert billing-alert-${notice.type}`}>
          {notice.text}
        </div>
      )}

      {loading ? (
        <div className="billing-loading">Đang tải thông tin gói dịch vụ...</div>
      ) : (
        <>
          <CurrentPlan current={current} />

          {pendingInvoice && (
            <section className="billing-pending-banner">
              <div>
                <strong>Bạn có hóa đơn chưa thanh toán</strong>
                <p>
                  Mở hoặc đóng mô phỏng đang chờ trước khi chọn gói khác.
                </p>
              </div>
              <button
                type="button"
                onClick={() => openPayment(pendingInvoice)}
              >
                Mở thanh toán đang chờ
              </button>
            </section>
          )}

          <section className="billing-plans-section">
            <div className="billing-section-heading">
              <div>
                <h2>Các gói dịch vụ</h2>
                <p>Gói trả phí có hiệu lực theo số ngày hiển thị trên từng gói.</p>
              </div>
            </div>

            {plans.length === 0 ? (
              <div className="billing-empty">Hiện chưa có gói dịch vụ nào.</div>
            ) : (
              <div className="billing-plan-grid">
                {plans.map((plan) => {
                  const isCurrent = current?.plan.id === plan.id;
                  const isNotHigher =
                    activePlan &&
                    !isCurrent &&
                    Number(plan.price) <= Number(activePlan.price);
                  let disabledReason = null;
                  if (pendingInvoice) disabledReason = "pending";
                  else if (
                    isNotHigher &&
                    Number(plan.price) < Number(activePlan.price)
                  ) {
                    disabledReason = "downgrade";
                  } else if (isNotHigher) disabledReason = "not-higher";
                  else if (busyPlanId) disabledReason = "busy";

                  return (
                    <PlanCard
                      key={plan.id}
                      plan={plan}
                      isCurrent={isCurrent}
                      disabledReason={disabledReason}
                      isLoading={busyPlanId === plan.id}
                      onChoose={handleChoosePlan}
                    />
                  );
                })}
              </div>
            )}
          </section>

          <section className="billing-history-section">
            <div className="billing-section-heading">
              <div>
                <h2>Hóa đơn</h2>
                <p>Hóa đơn Free không được tạo vì gói này miễn phí.</p>
              </div>
            </div>

            {invoices.length === 0 ? (
              <div className="billing-empty">Bạn chưa có hóa đơn nào.</div>
            ) : (
              <div className="billing-table-wrap">
                <table className="billing-table">
                  <thead>
                    <tr>
                      <th>NGÀY TẠO</th>
                      <th>SỐ TIỀN</th>
                      <th>TRẠNG THÁI</th>
                      <th>THAO TÁC</th>
                    </tr>
                  </thead>
                  <tbody>
                    {invoices.map((invoice) => (
                      <tr key={invoice.id}>
                        <td>{formatDate(invoice.created_at)}</td>
                        <td>{formatPrice(invoice.amount)}</td>
                        <td><StatusBadge status={invoice.status} /></td>
                        <td>
                          {invoice.status === "UNPAID" ? (
                            <button
                              className="billing-table-action"
                              type="button"
                              onClick={() => {
                                openPayment(invoice);
                              }}
                            >
                              Thử thanh toán
                            </button>
                          ) : (
                            <span className="billing-no-action">—</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section className="billing-history-section">
            <div className="billing-section-heading">
              <div>
                <h2>Lịch sử giao dịch</h2>
                <p>Mỗi lần thử thanh toán được lưu thành một giao dịch.</p>
              </div>
            </div>

            {transactions.length === 0 ? (
              <div className="billing-empty">Bạn chưa có giao dịch nào.</div>
            ) : (
              <div className="billing-table-wrap">
                <table className="billing-table">
                  <thead>
                    <tr>
                      <th>THỜI GIAN</th>
                      <th>SỐ TIỀN</th>
                      <th>PHƯƠNG THỨC</th>
                      <th>KẾT QUẢ</th>
                    </tr>
                  </thead>
                  <tbody>
                    {transactions.map((transaction) => (
                      <tr key={transaction.id}>
                        <td>{formatDate(transaction.created_at)}</td>
                        <td>{formatPrice(transaction.amount)}</td>
                        <td>Mô phỏng</td>
                        <td><StatusBadge status={transaction.status} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}

      <PaymentDialog
        invoice={selectedInvoice}
        error={error}
        paying={paying}
        onPay={handlePay}
        onCancel={handleCancel}
      />
      <UpgradeConfirmation
        plan={upgradePlan}
        current={current}
        onConfirm={confirmUpgrade}
        onCancel={() => setUpgradePlan(null)}
      />
    </div>
  );
}
