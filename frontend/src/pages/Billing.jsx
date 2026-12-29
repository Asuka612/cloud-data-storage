import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useApiFetch } from "../authContext";
import { formatBytes, formatDate, getErrorMessage } from "../utils";
import "./Billing.css";

function money(amount, currency = "VND") {
  if (amount == null) return "—";
  return new Intl.NumberFormat("vi-VN", {
    style: "currency",
    currency: currency || "VND",
    maximumFractionDigits: 0,
  }).format(amount);
}

function displayStatus(status = "") {
  const normalized = status.toLowerCase();
  if (normalized === "paid") return "Đã thanh toán";
  if (["failed", "rejected", "expired", "cancelled"].includes(normalized)) {
    return "Thất bại";
  }
  return "Chờ thanh toán";
}

export default function BillingPage() {
  const apiFetch = useApiFetch();
  const [plans, setPlans] = useState([]);
  const [invoices, setInvoices] = useState([]);
  const [subscription, setSubscription] = useState(null);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState("");
  const [error, setError] = useState("");

  const loadBilling = useCallback(async () => {
    setError("");
    try {
      const [subscriptionResponse, plansResponse, invoicesResponse] = await Promise.all([
        apiFetch("/api/billing/subscription"),
        apiFetch("/api/billing/plans"),
        apiFetch("/api/billing/invoices"),
      ]);
      if (!subscriptionResponse.ok) {
        throw new Error(await getErrorMessage(subscriptionResponse));
      }
      if (!plansResponse.ok) throw new Error(await getErrorMessage(plansResponse));
      if (!invoicesResponse.ok) throw new Error(await getErrorMessage(invoicesResponse));
      const [subscriptionResult, plansResult, invoicesResult] = await Promise.all([
        subscriptionResponse.json(),
        plansResponse.json(),
        invoicesResponse.json(),
      ]);
      setSubscription(subscriptionResult);
      setPlans(plansResult.items || []);
      setInvoices(invoicesResult.items || []);
    } catch (loadError) {
      setError(loadError.message);
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    const timer = window.setTimeout(loadBilling, 0);
    return () => window.clearTimeout(timer);
  }, [loadBilling]);

  const checkout = async (planCode) => {
    setWorking(planCode);
    setError("");
    try {
      const response = await apiFetch("/api/billing/checkout", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Idempotency-Key": crypto.randomUUID(),
        },
        body: JSON.stringify({ plan_code: planCode }),
      });
      if (!response.ok) throw new Error(await getErrorMessage(response));
      const result = await response.json();
      if (result.checkout_url) {
        window.location.assign(result.checkout_url);
      } else if (result.status?.toLowerCase() === "paid") {
        await loadBilling();
        setWorking("");
      } else {
        throw new Error("Không nhận được liên kết thanh toán");
      }
    } catch (checkoutError) {
      setError(checkoutError.message);
      setWorking("");
    }
  };

  const retryPayment = async (invoiceId) => {
    setWorking(invoiceId);
    setError("");
    try {
      const response = await apiFetch(
        `/api/billing/invoices/${encodeURIComponent(invoiceId)}/checkout`,
        {
          method: "POST",
          headers: { "Idempotency-Key": crypto.randomUUID() },
        }
      );
      if (!response.ok) throw new Error(await getErrorMessage(response));
      const result = await response.json();
      if (result.checkout_url) {
        window.location.assign(result.checkout_url);
        return;
      }
      throw new Error("Hóa đơn này không có liên kết thanh toán khả dụng");
    } catch (retryError) {
      setError(retryError.message);
    } finally {
      setWorking("");
    }
  };

  return (
    <div className="page-content billing-page">
      {error && <div className="billing-alert">{error}</div>}

      <section className="billing-section current-plan">
        <div>
          <h2>Gói hiện tại</h2>
          <p>
            {subscription
              ? `${subscription.plan_name || subscription.plan_code} · ${formatBytes(subscription.quota_bytes)}`
              : loading
                ? "Đang tải thông tin gói..."
                : "Không thể tải thông tin gói hiện tại."}
          </p>
        </div>
        {subscription?.end_date && subscription.plan_code !== "free" && (
          <span>Hiệu lực đến {formatDate(subscription.end_date)}</span>
        )}
      </section>

      <section className="billing-section">
        <div className="billing-section-heading">
          <div>
            <h2>Các gói lưu trữ</h2>
            <p>Chọn gói phù hợp để mở rộng dung lượng CloudVault.</p>
          </div>
          <button className="billing-refresh" onClick={loadBilling} disabled={loading}>
            Làm mới
          </button>
        </div>
        {loading ? (
          <p className="billing-empty">Đang tải các gói...</p>
        ) : plans.length === 0 ? (
          <p className="billing-empty">Hiện chưa có gói dịch vụ.</p>
        ) : (
          <div className="plan-grid">
            {plans.map((plan) => (
              <article className="plan-card" key={plan.plan_code}>
                <h3>{plan.name}</h3>
                <p>{plan.description || "Gói dung lượng CloudVault"}</p>
                <strong className="plan-price">{money(plan.price_vnd, plan.currency)}</strong>
                <div className="plan-facts">
                  <span>{formatBytes(plan.storage_limit_bytes)} dung lượng</span>
                  <span>
                    {plan.plan_code === "free"
                      ? "Vĩnh viễn"
                      : `${plan.billing_days} ngày`}
                  </span>
                </div>
                <button
                  className="billing-primary"
                  onClick={() => checkout(plan.plan_code)}
                  disabled={working !== "" || subscription?.plan_code === plan.plan_code}
                >
                  {subscription?.plan_code === plan.plan_code
                    ? "Đang sử dụng"
                    : working === plan.plan_code
                      ? "Đang chuyển đến thanh toán..."
                      : "Chọn gói"}
                </button>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="billing-section">
        <div className="billing-section-heading">
          <div>
            <h2>Lịch sử hóa đơn</h2>
            <p>Trạng thái và giao dịch thanh toán của bạn.</p>
          </div>
        </div>
        {loading ? (
          <p className="billing-empty">Đang tải hóa đơn...</p>
        ) : invoices.length === 0 ? (
          <p className="billing-empty">Bạn chưa có hóa đơn nào.</p>
        ) : (
          <div className="billing-table-wrap">
            <table className="billing-table">
              <thead>
                <tr>
                  <th>Mã hóa đơn</th>
                  <th>Số tiền</th>
                  <th>Trạng thái</th>
                  <th>Ngày tạo</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {invoices.map((invoice) => {
                  const unpaid = ["unpaid", "pending"].includes(
                    (invoice.status || "").toLowerCase()
                  );
                  return (
                    <tr key={invoice.invoice_id}>
                      <td>{invoice.invoice_id}</td>
                      <td>{money(invoice.amount, invoice.currency)}</td>
                      <td>{displayStatus(invoice.status)}</td>
                      <td>{formatDate(invoice.created_at)}</td>
                      <td>
                        {unpaid && (
                          <button
                            className="billing-secondary"
                            onClick={() => retryPayment(invoice.invoice_id)}
                            disabled={working !== ""}
                          >
                            {working === invoice.invoice_id ? "Đang xử lý..." : "Thanh toán lại"}
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export function BillingReturnPage({ onPaid }) {
  const [searchParams] = useSearchParams();
  const invoiceId = searchParams.get("invoice_id") || "";
  const apiFetch = useApiFetch();
  const [status, setStatus] = useState("waiting");
  const [invoice, setInvoice] = useState(null);
  const [timedOut, setTimedOut] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let stopped = false;
    let timeoutId;
    const startedAt = Date.now();

    if (!invoiceId) {
      const errorId = window.setTimeout(
        () => {
          setStatus("waiting");
          setInvoice(null);
          setTimedOut(false);
          setError("Thiếu mã hóa đơn trong liên kết trả về.");
        },
        0
      );
      return () => {
        stopped = true;
        window.clearTimeout(errorId);
      };
    }

    const pollInvoice = async () => {
      if (stopped) return;
      try {
        const response = await apiFetch(
          `/api/billing/invoices/${encodeURIComponent(invoiceId)}`
        );
        if (!response.ok) throw new Error(await getErrorMessage(response));
        const result = await response.json();
        if (stopped) return;
        const apiStatus = (result.status || "").toLowerCase();
        setInvoice(result);
        setError("");
        if (apiStatus === "paid") {
          setStatus("paid");
          await onPaid();
          return;
        }
        if (["failed", "rejected", "expired", "cancelled"].includes(apiStatus)) {
          setStatus("failed");
          return;
        }
        setStatus("waiting");
      } catch (pollError) {
        if (!stopped) setError(pollError.message);
      }

      if (stopped) return;
      if (Date.now() - startedAt >= 20000) {
        setTimedOut(true);
        return;
      }
      timeoutId = window.setTimeout(pollInvoice, 1500);
    };

    timeoutId = window.setTimeout(() => {
      if (stopped) return;
      setStatus("waiting");
      setInvoice(null);
      setTimedOut(false);
      setError("");
      pollInvoice();
    }, 0);
    return () => {
      stopped = true;
      window.clearTimeout(timeoutId);
    };
  }, [apiFetch, invoiceId, onPaid]);

  return (
    <div className="page-content billing-page">
      <section className={`billing-return-card ${status}`}>
        <div className="return-icon">{status === "paid" ? "✓" : status === "failed" ? "!" : "…"}</div>
        <h2>
          {status === "paid"
            ? "Thanh toán thành công"
            : status === "failed"
              ? "Thanh toán thất bại"
              : "Đang xác nhận thanh toán"}
        </h2>
        <p>
          {status === "paid"
            ? "Hóa đơn đã được xác nhận từ hệ thống."
            : status === "failed"
              ? "Hệ thống ghi nhận hóa đơn chưa được thanh toán."
              : timedOut
                ? "Chưa có kết quả cuối cùng. Bạn có thể kiểm tra lại trong lịch sử hóa đơn."
                : "Đang kiểm tra trạng thái hóa đơn với hệ thống thanh toán."}
        </p>
        {invoiceId && <small>Mã hóa đơn: {invoiceId}</small>}
        {invoice && <small>Trạng thái hệ thống: {invoice.status}</small>}
        {error && <div className="billing-alert">{error}</div>}
      </section>
    </div>
  );
}
