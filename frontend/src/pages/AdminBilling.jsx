import { useCallback, useEffect, useState } from "react";
import { useApiFetch } from "../authContext";
import { formatBytes, formatDate, getErrorMessage } from "../utils";
import "./AdminBilling.css";

function money(amount) {
  if (amount == null) return "—";
  return new Intl.NumberFormat("vi-VN", {
    style: "currency",
    currency: "VND",
    maximumFractionDigits: 0,
  }).format(amount);
}

function rawValue(value) {
  if (value == null) return "—";
  return typeof value === "string" ? value : JSON.stringify(value, null, 2);
}

export default function AdminBillingPage() {
  const apiFetch = useApiFetch();
  const [summary, setSummary] = useState(null);
  const [invoices, setInvoices] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    setError("");
    try {
      const paths = [
        "/api/admin/billing/summary",
        "/api/admin/billing/invoices",
        "/api/admin/billing/transactions",
        "/api/admin/billing/events",
      ];
      const responses = await Promise.all(paths.map((path) => apiFetch(path)));
      const failedResponse = responses.find((response) => !response.ok);
      if (failedResponse) throw new Error(await getErrorMessage(failedResponse));
      const [summaryResult, invoiceResult, transactionResult, eventResult] =
        await Promise.all(responses.map((response) => response.json()));
      setSummary(summaryResult);
      setInvoices(invoiceResult.items || []);
      setTransactions(transactionResult.items || []);
      setEvents(eventResult.items || []);
    } catch (loadError) {
      setError(loadError.message);
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    const timer = window.setTimeout(loadDashboard, 0);
    return () => window.clearTimeout(timer);
  }, [loadDashboard]);

  return (
    <div className="page-content admin-billing-page">
      <div className="admin-billing-heading">
        <div>
          <h2>Tổng quan thanh toán</h2>
          <p>Doanh thu, hóa đơn và sự kiện thanh toán trong hệ thống.</p>
        </div>
        <button onClick={loadDashboard} disabled={loading}>Làm mới</button>
      </div>

      {error && <div className="billing-alert">{error}</div>}

      <section className="admin-billing-summary">
        <article>
          <span>Tổng doanh thu</span>
          <strong>{money(summary?.total_revenue_vnd)}</strong>
        </article>
        <article>
          <span>Đã thanh toán</span>
          <strong>{summary?.counts?.paid ?? "—"}</strong>
        </article>
        <article>
          <span>Đang chờ</span>
          <strong>{summary?.counts?.pending ?? "—"}</strong>
        </article>
        <article>
          <span>Thất bại</span>
          <strong>{summary?.counts?.failed ?? "—"}</strong>
        </article>
        <article>
          <span>Sự kiện bị từ chối</span>
          <strong>{summary?.rejected_events ?? "—"}</strong>
        </article>
      </section>

      {loading && <p className="admin-billing-empty">Đang tải dữ liệu thanh toán...</p>}

      <section className="admin-billing-panel">
        <h3>Hóa đơn</h3>
        <div className="admin-billing-table-wrap">
          <table>
            <thead><tr><th>Mã hóa đơn</th><th>Người dùng</th><th>Số tiền</th><th>Dung lượng gói</th><th>Trạng thái</th><th>Ngày tạo</th></tr></thead>
            <tbody>
              {invoices.map((invoice) => (
                <tr key={invoice.invoice_id}>
                  <td>{invoice.invoice_id}</td>
                  <td>{invoice.user_id || invoice.email || "—"}</td>
                  <td>{money(invoice.amount)}</td>
                  <td>{invoice.quota_bytes == null ? "—" : formatBytes(invoice.quota_bytes)}</td>
                  <td>{invoice.status || "—"}</td>
                  <td>{formatDate(invoice.created_at)}</td>
                </tr>
              ))}
              {!loading && invoices.length === 0 && <tr><td colSpan="6">Không có hóa đơn.</td></tr>}
            </tbody>
          </table>
        </div>
      </section>

      <section className="admin-billing-panel">
        <h3>Giao dịch</h3>
        <div className="admin-billing-table-wrap">
          <table>
            <thead><tr><th>Mã giao dịch</th><th>Mã hóa đơn</th><th>Mã giao dịch nhà cung cấp</th><th>Số tiền</th><th>Trạng thái</th><th>Ngày tạo</th></tr></thead>
            <tbody>
              {transactions.map((transaction) => (
                <tr key={transaction.transaction_id || transaction.id}>
                  <td>{transaction.transaction_id || transaction.id || "—"}</td>
                  <td>{transaction.invoice_id || "—"}</td>
                  <td>{transaction.provider_txn_id || "—"}</td>
                  <td>{money(transaction.amount)}</td>
                  <td>{transaction.status || "—"}</td>
                  <td>{formatDate(transaction.created_at)}</td>
                </tr>
              ))}
              {!loading && transactions.length === 0 && <tr><td colSpan="6">Không có giao dịch.</td></tr>}
            </tbody>
          </table>
        </div>
      </section>

      <section className="admin-billing-panel">
        <h3>Sự kiện thanh toán</h3>
        <div className="admin-event-list">
          {events.map((event, index) => (
            <article className="admin-event" key={event.event_id || event.id || index}>
              <div className="admin-event-heading">
                <strong>{event.event_type || event.type || event.event_id || event.id || `Sự kiện ${index + 1}`}</strong>
                <span>{event.process_status || "—"}</span>
              </div>
              <div className="admin-event-signature">
                <strong>Chữ ký:</strong> {rawValue(event.signature_received ?? event.signature)}
                {" · "}
                <strong>Hợp lệ:</strong> {rawValue(event.signature_valid)}
              </div>
              <details>
                <summary>Nội dung thô</summary>
                <pre>{rawValue(event.raw_payload ?? event.payload)}</pre>
              </details>
            </article>
          ))}
          {!loading && events.length === 0 && <p className="admin-billing-empty">Không có sự kiện thanh toán.</p>}
        </div>
      </section>
    </div>
  );
}
