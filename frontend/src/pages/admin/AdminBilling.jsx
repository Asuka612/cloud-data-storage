import { useEffect, useState } from "react";
import { useAdminApi } from "../../api/admin";
import { useDebounce } from "../../hooks/useDebounce";
import { formatBytes, formatCurrency, formatDate, toApiDateTime } from "../../utils";
import { StatusBadge } from "./components/Badge";
import Modal from "./components/Modal";
import PaginationBar from "./components/PaginationBar";
import "./Admin.css";

// Số bản ghi hiển thị trên mỗi trang trong các bảng hóa đơn, giao dịch, đăng ký
const PAGE_LIMIT = 15;

// Danh sách 4 thẻ (tab) quản lý tài chính của khu vực quản trị
const TABS = [
  { key: "revenue", label: "Doanh thu" },
  { key: "invoices", label: "Hóa đơn" },
  { key: "payments", label: "Giao dịch" },
  { key: "subscriptions", label: "Đăng ký gói" },
];

// Định dạng đối tượng Date thành chuỗi YYYY-MM-DD cho ô chọn ngày
function toLocalDateInput(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

// Tính khoảng ngày nhanh theo mốc chọn sẵn: 7 ngày qua, tháng này, năm nay hoặc toàn thời gian
function getPresetRange(presetKey) {
  const today = new Date();
  const to = toLocalDateInput(today);

  if (presetKey === "7d") {
    const from = new Date(today);
    from.setDate(today.getDate() - 6);
    return { date_from: toLocalDateInput(from), date_to: to };
  }

  if (presetKey === "month") {
    const from = new Date(today.getFullYear(), today.getMonth(), 1);
    return { date_from: toLocalDateInput(from), date_to: to };
  }

  if (presetKey === "year") {
    const from = new Date(today.getFullYear(), 0, 1);
    return { date_from: toLocalDateInput(from), date_to: to };
  }

  return { date_from: "", date_to: "" };
}

// Bao dấu ngoặc kép an toàn cho từng ô dữ liệu khi xuất tệp CSV
function csvCell(value) {
  const text = String(value ?? "");
  if (/[",\r\n]/.test(text)) {
    return `"${text.replace(/"/g, '""')}"`;
  }
  return text;
}

// Tạo nội dung tệp báo cáo doanh thu CSV (tổng quan, theo gói, theo tháng và chi tiết giao dịch)
function buildRevenueCsv({ revenue, payments, dateFrom, dateTo }) {
  const rows = [];
  const periodLabel =
    dateFrom || dateTo
      ? `${dateFrom || "Bắt đầu"} đến ${dateTo || "Hiện tại"}`
      : "Toàn thời gian";

  rows.push(["BÁO CÁO DOANH THU CLOUDVAULT"]);
  rows.push(["Khoảng thời gian", periodLabel]);
  rows.push(["Ngày xuất", new Date().toLocaleString("vi-VN")]);
  rows.push([]);

  rows.push(["TỔNG QUAN DOANH THU"]);
  rows.push(["Chỉ số", "Giá trị"]);
  rows.push(["Tổng doanh thu (VND)", Number(revenue?.total_revenue ?? 0)]);
  rows.push(["Giao dịch thành công", revenue?.total_succeeded_payments ?? 0]);
  rows.push(["Giao dịch đang chờ", revenue?.total_pending_payments ?? 0]);
  rows.push(["Giao dịch thất bại", revenue?.total_failed_payments ?? 0]);
  rows.push(["Hóa đơn đã thanh toán", revenue?.total_paid_invoices ?? 0]);
  rows.push(["Hóa đơn chờ xử lý", revenue?.total_pending_invoices ?? 0]);
  rows.push([]);

  rows.push(["DOANH THU THEO GÓI DỊCH VỤ"]);
  rows.push(["Gói dịch vụ", "Số giao dịch", "Doanh thu (VND)"]);
  if (revenue?.by_plan?.length) {
    for (const item of revenue.by_plan) {
      rows.push([item.plan_name, item.payment_count, Number(item.total_revenue)]);
    }
  } else {
    rows.push(["Chưa có dữ liệu", 0, 0]);
  }
  rows.push([]);

  rows.push(["DOANH THU THEO THÁNG"]);
  rows.push(["Tháng", "Số giao dịch", "Doanh thu (VND)"]);
  if (revenue?.by_month?.length) {
    for (const item of revenue.by_month) {
      rows.push([item.month, item.payment_count, Number(item.total_revenue)]);
    }
  } else {
    rows.push(["Chưa có dữ liệu", 0, 0]);
  }
  rows.push([]);

  rows.push(["CHI TIẾT GIAO DỊCH TRONG KỲ"]);
  rows.push([
    "Mã giao dịch",
    "Mã hóa đơn",
    "Người dùng",
    "Email",
    "Gói dịch vụ",
    "Phương thức",
    "Số tiền (VND)",
    "Trạng thái",
    "Thời gian",
  ]);
  for (const pay of payments) {
    rows.push([
      pay.transaction_reference,
      pay.invoice_number,
      pay.username,
      pay.email,
      pay.plan_name,
      pay.payment_method,
      Number(pay.amount),
      pay.status,
      formatDate(pay.paid_at || pay.created_at),
    ]);
  }

  // Thêm UTF-8 BOM để mở trực tiếp trên Excel không bị lỗi font tiếng Việt
  return "\uFEFF" + rows.map((row) => row.map(csvCell).join(",")).join("\r\n");
}

// Trang Hóa đơn & Doanh thu: quản lý báo cáo doanh thu, hóa đơn, giao dịch thanh toán và lượt đăng ký gói
export default function AdminBilling({ refreshTick, onNotify }) {
  const { billing, plans: plansApi } = useAdminApi();
  const [activeTab, setActiveTab] = useState("revenue");
  const [planOptions, setPlanOptions] = useState([]);
  const [localTick, setLocalTick] = useState(0);
  const [actingSubId, setActingSubId] = useState(null);
  const effectiveRefresh = refreshTick + localTick;

  // State tab Doanh thu (GET /api/admin/revenue)
  const [revDates, setRevDates] = useState({ date_from: "", date_to: "" });
  const [activePreset, setActivePreset] = useState("");
  const [revenue, setRevenue] = useState(null);
  const [loadingRev, setLoadingRev] = useState(true);
  const [exportingCsv, setExportingCsv] = useState(false);
  const [monthViewMode, setMonthViewMode] = useState("chart"); // "chart" | "table"

  // State tab Hóa đơn (GET /api/admin/invoices + detail)
  const [invFilters, setInvFilters] = useState({ status: "", search: "", date_from: "", date_to: "", skip: 0 });
  const [invPage, setInvPage] = useState({ total: 0, skip: 0, limit: PAGE_LIMIT, items: [] });
  const [loadingInv, setLoadingInv] = useState(true);
  const [invModal, setInvModal] = useState({ open: false, loading: false, data: null });

  // State tab Giao dịch (GET /api/admin/payments + detail)
  const [payFilters, setPayFilters] = useState({
    status: "",
    payment_method: "",
    search: "",
    date_from: "",
    date_to: "",
    skip: 0,
  });
  const [payPage, setPayPage] = useState({ total: 0, skip: 0, limit: PAGE_LIMIT, items: [] });
  const [loadingPay, setLoadingPay] = useState(true);
  const [payModal, setPayModal] = useState({ open: false, loading: false, data: null });

  // State tab Đăng ký gói (GET /api/admin/subscriptions)
  const [subFilters, setSubFilters] = useState({ status: "", plan_id: "", skip: 0 });
  const [subPage, setSubPage] = useState({ total: 0, skip: 0, limit: PAGE_LIMIT, items: [] });
  const [loadingSub, setLoadingSub] = useState(true);

  const debouncedInvSearch = useDebounce(invFilters.search, 250);
  const debouncedPaySearch = useDebounce(payFilters.search, 250);
  const debouncedPayMethod = useDebounce(payFilters.payment_method, 250);

  // Tải danh sách gói cho bộ lọc tab Đăng ký gói
  useEffect(() => {
    let cancelled = false;
    plansApi
      .listPlans()
      .then((res) => {
        if (!cancelled) setPlanOptions(res.items || []);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [plansApi]);

  // Tải doanh thu
  useEffect(() => {
    if (activeTab !== "revenue") return;
    let cancelled = false;

    async function load() {
      try {
        const data = await billing.getRevenueSummary({
          date_from: toApiDateTime(revDates.date_from, false),
          date_to: toApiDateTime(revDates.date_to, true),
        });
        if (!cancelled) {
          setRevenue(data);
          setLoadingRev(false);
        }
      } catch (error) {
        if (!cancelled) {
          setLoadingRev(false);
          onNotify({ type: "error", text: `Không thể tải doanh thu: ${error.message}` });
        }
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [activeTab, billing, revDates, effectiveRefresh, onNotify]);

  // Tải hóa đơn
  useEffect(() => {
    if (activeTab !== "invoices") return;
    let cancelled = false;

    async function load() {
      try {
        const data = await billing.listInvoices({
          status: invFilters.status || undefined,
          search: debouncedInvSearch.trim() || undefined,
          date_from: toApiDateTime(invFilters.date_from, false),
          date_to: toApiDateTime(invFilters.date_to, true),
          skip: invFilters.skip,
          limit: PAGE_LIMIT,
        });
        if (!cancelled) {
          setInvPage(data);
          setLoadingInv(false);
        }
      } catch (error) {
        if (!cancelled) {
          setLoadingInv(false);
          onNotify({ type: "error", text: `Không thể tải danh sách hóa đơn: ${error.message}` });
        }
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [
    activeTab,
    billing,
    invFilters.status,
    debouncedInvSearch,
    invFilters.date_from,
    invFilters.date_to,
    invFilters.skip,
    effectiveRefresh,
    onNotify,
  ]);

  // Tải giao dịch
  useEffect(() => {
    if (activeTab !== "payments") return;
    let cancelled = false;

    async function load() {
      try {
        const data = await billing.listPayments({
          status: payFilters.status || undefined,
          payment_method: debouncedPayMethod.trim() || undefined,
          search: debouncedPaySearch.trim() || undefined,
          date_from: toApiDateTime(payFilters.date_from, false),
          date_to: toApiDateTime(payFilters.date_to, true),
          skip: payFilters.skip,
          limit: PAGE_LIMIT,
        });
        if (!cancelled) {
          setPayPage(data);
          setLoadingPay(false);
        }
      } catch (error) {
        if (!cancelled) {
          setLoadingPay(false);
          onNotify({ type: "error", text: `Không thể tải giao dịch: ${error.message}` });
        }
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [
    activeTab,
    billing,
    payFilters.status,
    debouncedPayMethod,
    debouncedPaySearch,
    payFilters.date_from,
    payFilters.date_to,
    payFilters.skip,
    effectiveRefresh,
    onNotify,
  ]);

  // Tải đăng ký gói
  useEffect(() => {
    if (activeTab !== "subscriptions") return;
    let cancelled = false;

    async function load() {
      try {
        const data = await billing.listSubscriptions({
          status: subFilters.status || undefined,
          plan_id: subFilters.plan_id || undefined,
          skip: subFilters.skip,
          limit: PAGE_LIMIT,
        });
        if (!cancelled) {
          setSubPage(data);
          setLoadingSub(false);
        }
      } catch (error) {
        if (!cancelled) {
          setLoadingSub(false);
          onNotify({ type: "error", text: `Không thể tải danh sách đăng ký: ${error.message}` });
        }
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [activeTab, billing, subFilters, effectiveRefresh, onNotify]);

  // Duyệt lượt đăng ký gói đang chờ xử lý (kích hoạt gói + đánh dấu hóa đơn đã thanh toán + ghi giao dịch)
  const handleApproveSub = async ({ subscription_id: subId, email, plan_name: planName }) => {
    const ok = window.confirm(
      `Duyệt yêu cầu nâng cấp gói "${planName}" cho "${email}"?\n\nHệ thống sẽ kích hoạt gói ngay, đánh dấu hóa đơn đã thanh toán và ghi nhận giao dịch thành công.`
    );
    if (!ok) return;

    setActingSubId(subId);
    try {
      await billing.approveSubscription(subId);
      onNotify({ type: "success", text: `Đã duyệt gói ${planName} cho ${email}.` });
      setLocalTick((t) => t + 1);
    } catch (error) {
      onNotify({ type: "error", text: `Không thể duyệt yêu cầu: ${error.message}` });
    } finally {
      setActingSubId(null);
    }
  };

  // Hủy lượt đăng ký gói đang chờ xử lý (kèm hủy hóa đơn chờ liên quan nếu có)
  const handleCancelSub = async ({ subscription_id: subId, email, plan_name: planName }) => {
    const ok = window.confirm(
      `Hủy yêu cầu đăng ký gói "${planName}" của "${email}"?\n\nHóa đơn chờ thanh toán liên quan (nếu có) cũng sẽ chuyển sang "Đã hủy".`
    );
    if (!ok) return;

    setActingSubId(subId);
    try {
      await billing.cancelSubscription(subId);
      onNotify({ type: "success", text: `Đã hủy yêu cầu gói ${planName} của ${email}.` });
      setLocalTick((t) => t + 1);
    } catch (error) {
      onNotify({ type: "error", text: `Không thể hủy yêu cầu: ${error.message}` });
    } finally {
      setActingSubId(null);
    }
  };

  // Áp dụng nhanh khoảng thời gian chọn sẵn cho báo cáo doanh thu
  const applyRevenuePreset = (presetKey) => {
    setLoadingRev(true);
    setActivePreset(presetKey);
    setRevDates(getPresetRange(presetKey));
  };

  // Tải danh sách giao dịch trong kỳ và xuất báo cáo doanh thu thành tệp CSV tải về máy
  const handleExportCsv = async () => {
    setExportingCsv(true);

    try {
      const paymentRes = await billing.listPayments({
        date_from: toApiDateTime(revDates.date_from, false),
        date_to: toApiDateTime(revDates.date_to, true),
        skip: 0,
        limit: 100,
      });

      const csvContent = buildRevenueCsv({
        revenue,
        payments: paymentRes.items || [],
        dateFrom: revDates.date_from,
        dateTo: revDates.date_to,
      });

      const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      const suffix = revDates.date_from || revDates.date_to
        ? `${revDates.date_from || "all"}_${revDates.date_to || "now"}`
        : "toan-thoi-gian";

      link.href = url;
      link.download = `bao-cao-doanh-thu_${suffix}.csv`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);

      onNotify({ type: "success", text: "Đã xuất báo cáo doanh thu (.csv)." });
    } catch (error) {
      onNotify({ type: "error", text: `Không thể xuất báo cáo: ${error.message}` });
    } finally {
      setExportingCsv(false);
    }
  };

  const openInvoiceDetail = async (invoiceId) => {
    setInvModal({ open: true, loading: true, data: null });
    try {
      const detail = await billing.getInvoiceDetail(invoiceId);
      setInvModal({ open: true, loading: false, data: detail });
    } catch (error) {
      setInvModal({ open: false, loading: false, data: null });
      onNotify({ type: "error", text: error.message });
    }
  };

  const openPaymentDetail = async (paymentId) => {
    setPayModal({ open: true, loading: true, data: null });
    try {
      const detail = await billing.getPaymentDetail(paymentId);
      setPayModal({ open: true, loading: false, data: detail });
    } catch (error) {
      setPayModal({ open: false, loading: false, data: null });
      onNotify({ type: "error", text: error.message });
    }
  };

  const maxMonthlyRevenue = revenue?.by_month?.length
    ? Math.max(...revenue.by_month.map((m) => Number(m.total_revenue) || 0), 1)
    : 1;

  return (
    <div className="page-content">
      <div className="admin-tabs">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            type="button"
            className={`admin-tab ${activeTab === tab.key ? "active" : ""}`}
            onClick={() => setActiveTab(tab.key)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: DOANH THU */}
      {activeTab === "revenue" && (
        <>
          <div className="admin-card">
            <div className="admin-card-header">
              <div>
                <h3>Tổng hợp doanh thu</h3>
                <p>Lọc theo khoảng thời gian để đối soát giao dịch và xuất báo cáo.</p>
              </div>

              <button
                type="button"
                className="primary-button"
                disabled={loadingRev || exportingCsv}
                onClick={handleExportCsv}
              >
                {exportingCsv ? "Đang xuất..." : "↓ Xuất báo cáo CSV"}
              </button>
            </div>

            <div className="billing-filter-bar">
              <div className="date-range-group">
                <label className="date-range-label">
                  <span>Từ ngày</span>
                  <input
                    type="date"
                    className="admin-input"
                    value={revDates.date_from}
                    onChange={(e) => {
                      setLoadingRev(true);
                      setActivePreset("");
                      setRevDates((prev) => ({ ...prev, date_from: e.target.value }));
                    }}
                  />
                </label>

                <span className="date-range-sep">–</span>

                <label className="date-range-label">
                  <span>Đến ngày</span>
                  <input
                    type="date"
                    className="admin-input"
                    value={revDates.date_to}
                    onChange={(e) => {
                      setLoadingRev(true);
                      setActivePreset("");
                      setRevDates((prev) => ({ ...prev, date_to: e.target.value }));
                    }}
                  />
                </label>
              </div>

              <div className="preset-group">
                <button
                  type="button"
                  className={`admin-btn ${activePreset === "7d" ? "active" : ""}`}
                  onClick={() => applyRevenuePreset("7d")}
                >
                  7 ngày qua
                </button>
                <button
                  type="button"
                  className={`admin-btn ${activePreset === "month" ? "active" : ""}`}
                  onClick={() => applyRevenuePreset("month")}
                >
                  Tháng này
                </button>
                <button
                  type="button"
                  className={`admin-btn ${activePreset === "year" ? "active" : ""}`}
                  onClick={() => applyRevenuePreset("year")}
                >
                  Năm nay
                </button>
                {(revDates.date_from || revDates.date_to) && (
                  <button
                    type="button"
                    className="admin-btn"
                    onClick={() => applyRevenuePreset("")}
                  >
                    Xóa lọc
                  </button>
                )}
              </div>
            </div>
          </div>

          <section className="admin-stats-grid">
            <div className="stat-card">
              <div className="stat-heading">
                <span>DOANH THU GHI NHẬN</span>
                <div className="stat-icon green">₫</div>
              </div>
              <h2>{loadingRev ? "—" : formatCurrency(revenue?.total_revenue)}</h2>
              <p>Tổng các giao dịch thành công</p>
            </div>

            <div className="stat-card">
              <div className="stat-heading">
                <span>GIAO DỊCH THÀNH CÔNG</span>
                <div className="stat-icon blue">✓</div>
              </div>
              <h2>{loadingRev ? "—" : revenue?.total_succeeded_payments ?? 0}</h2>
              <p>{revenue ? `${revenue.total_pending_payments} đang chờ` : "Đang tải..."}</p>
            </div>

            <div className="stat-card">
              <div className="stat-heading">
                <span>GIAO DỊCH THẤT BẠI</span>
                <div className="stat-icon red">!</div>
              </div>
              <h2>{loadingRev ? "—" : revenue?.total_failed_payments ?? 0}</h2>
              <p>Cần theo dõi khi tăng đột biến</p>
            </div>

            <div className="stat-card">
              <div className="stat-heading">
                <span>HÓA ĐƠN</span>
                <div className="stat-icon purple">▤</div>
              </div>
              <h2>{loadingRev ? "—" : revenue?.total_paid_invoices ?? 0}</h2>
              <p>{revenue ? `Đã thanh toán · ${revenue.total_pending_invoices} chờ` : "Đang tải..."}</p>
            </div>
          </section>

          <div className="admin-two-col">
            {/* Doanh thu theo gói dịch vụ */}
            <section className="admin-card">
              <div className="admin-card-header">
                <div>
                  <h3>Doanh thu theo gói dịch vụ</h3>
                  <p>Phân bổ doanh thu theo từng gói lưu trữ.</p>
                </div>
              </div>

              {loadingRev ? (
                <div className="admin-empty-box">Đang tải dữ liệu...</div>
              ) : !revenue?.by_plan?.length ? (
                <div className="admin-empty-box">
                  <div className="admin-empty-icon">◈</div>
                  <strong>Chưa có doanh thu theo gói</strong>
                  <span>Số liệu sẽ hiển thị khi có giao dịch nâng cấp gói thành công.</span>
                </div>
              ) : (
                <div className="table-wrapper">
                  <table style={{ minWidth: 380 }}>
                    <thead>
                      <tr>
                        <th>GÓI DỊCH VỤ</th>
                        <th>SỐ GIAO DỊCH</th>
                        <th>DOANH THU</th>
                      </tr>
                    </thead>
                    <tbody>
                      {revenue.by_plan.map((row) => (
                        <tr key={row.plan_id}>
                          <td><strong>{row.plan_name}</strong></td>
                          <td>{row.payment_count}</td>
                          <td><strong>{formatCurrency(row.total_revenue)}</strong></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            {/* Doanh thu theo tháng (Biểu đồ cột / Bảng) */}
            <section className="admin-card">
              <div className="admin-card-header">
                <div>
                  <h3>Doanh thu theo tháng</h3>
                  <p>Biến động doanh thu qua từng tháng.</p>
                </div>

                <div className="view-toggle">
                  <button
                    type="button"
                    className={monthViewMode === "chart" ? "active" : ""}
                    onClick={() => setMonthViewMode("chart")}
                  >
                    Biểu đồ
                  </button>
                  <button
                    type="button"
                    className={monthViewMode === "table" ? "active" : ""}
                    onClick={() => setMonthViewMode("table")}
                  >
                    Bảng
                  </button>
                </div>
              </div>

              {loadingRev ? (
                <div className="admin-empty-box">Đang tải dữ liệu...</div>
              ) : !revenue?.by_month?.length ? (
                <div className="admin-empty-box">
                  <div className="admin-empty-icon">▤</div>
                  <strong>Chưa có dữ liệu theo tháng</strong>
                  <span>Biểu đồ và bảng doanh thu sẽ tự cập nhật khi có giao dịch trong kỳ.</span>
                </div>
              ) : monthViewMode === "chart" ? (
                <div className="bar-chart">
                  {revenue.by_month.map((row) => {
                    const amount = Number(row.total_revenue) || 0;
                    const heightPct = Math.max(6, Math.round((amount / maxMonthlyRevenue) * 100));

                    return (
                      <div
                        className="bar-col"
                        key={row.month}
                        title={`Tháng ${row.month}: ${formatCurrency(amount)} (${row.payment_count} giao dịch)`}
                      >
                        <span className="bar-value">{formatCurrency(amount)}</span>
                        <div className="bar-track">
                          <div className="bar-fill" style={{ height: `${heightPct}%` }} />
                        </div>
                        <span className="bar-label">{row.month}</span>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="table-wrapper">
                  <table style={{ minWidth: 380 }}>
                    <thead>
                      <tr>
                        <th>THÁNG</th>
                        <th>SỐ GIAO DỊCH</th>
                        <th>DOANH THU</th>
                      </tr>
                    </thead>
                    <tbody>
                      {revenue.by_month.map((row) => (
                        <tr key={row.month}>
                          <td className="mono-text"><strong>{row.month}</strong></td>
                          <td>{row.payment_count}</td>
                          <td><strong>{formatCurrency(row.total_revenue)}</strong></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        </>
      )}

      {/* TAB 2: HÓA ĐƠN */}
      {activeTab === "invoices" && (
        <section className="admin-card">
          <div className="admin-card-header">
            <div>
              <h3>Danh sách hóa đơn</h3>
              <p>Theo dõi trạng thái thanh toán và chi tiết từng hóa đơn.</p>
            </div>

            <div className="admin-toolbar">
              <div className="search-box">
                <span>⌕</span>
                <input
                  type="text"
                  placeholder="Mã hóa đơn, tên, email..."
                  value={invFilters.search}
                  onChange={(e) => {
                    setLoadingInv(true);
                    setInvFilters((p) => ({ ...p, search: e.target.value, skip: 0 }));
                  }}
                />
              </div>
              <select
                className="admin-select"
                value={invFilters.status}
                onChange={(e) => {
                  setLoadingInv(true);
                  setInvFilters((p) => ({ ...p, status: e.target.value, skip: 0 }));
                }}
              >
                <option value="">Tất cả trạng thái</option>
                <option value="pending">Chờ xử lý</option>
                <option value="paid">Đã thanh toán</option>
                <option value="failed">Thất bại</option>
                <option value="cancelled">Đã hủy</option>
                <option value="refunded">Hoàn tiền</option>
              </select>
              <input
                type="date"
                className="admin-input"
                title="Từ ngày"
                value={invFilters.date_from}
                onChange={(e) => {
                  setLoadingInv(true);
                  setInvFilters((p) => ({ ...p, date_from: e.target.value, skip: 0 }));
                }}
              />
              <input
                type="date"
                className="admin-input"
                title="Đến ngày"
                value={invFilters.date_to}
                onChange={(e) => {
                  setLoadingInv(true);
                  setInvFilters((p) => ({ ...p, date_to: e.target.value, skip: 0 }));
                }}
              />
            </div>
          </div>

          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>MÃ HÓA ĐƠN</th>
                  <th>NGƯỜI DÙNG</th>
                  <th>GÓI DỊCH VỤ</th>
                  <th>SỐ TIỀN</th>
                  <th>NGÀY TẠO</th>
                  <th>HẠN THANH TOÁN</th>
                  <th>TRẠNG THÁI</th>
                  <th>THAO TÁC</th>
                </tr>
              </thead>
              <tbody>
                {loadingInv ? (
                  <tr><td colSpan="8" className="empty-state">Đang tải hóa đơn...</td></tr>
                ) : invPage.items.length === 0 ? (
                  <tr>
                    <td colSpan="8" className="empty-state">
                      <strong>Chưa có hóa đơn nào</strong>
                      <span>Hóa đơn sẽ xuất hiện khi người dùng đăng ký gói dịch vụ.</span>
                    </td>
                  </tr>
                ) : (
                  invPage.items.map((inv) => (
                    <tr key={inv.invoice_id}>
                      <td className="mono-text"><strong>{inv.invoice_number}</strong></td>
                      <td>
                        <div className="user-cell">
                          <strong>{inv.username}</strong>
                          <small>{inv.email}</small>
                        </div>
                      </td>
                      <td><span className="format-tag">{inv.plan_name}</span></td>
                      <td><strong>{formatCurrency(inv.amount)}</strong></td>
                      <td>{formatDate(inv.issued_at)}</td>
                      <td>{formatDate(inv.due_at)}</td>
                      <td><StatusBadge value={inv.status} /></td>
                      <td>
                        <div className="admin-btn-group">
                          <button
                            type="button"
                            className="admin-btn"
                            onClick={() => openInvoiceDetail(inv.invoice_id)}
                          >
                            Chi tiết
                          </button>
                          {inv.status === "pending" && (
                            <>
                              <button
                                type="button"
                                className="admin-btn success"
                                disabled={actingSubId === inv.subscription_id}
                                onClick={() => handleApproveSub(inv)}
                              >
                                {actingSubId === inv.subscription_id ? "Đang xử lý..." : "Duyệt"}
                              </button>
                              <button
                                type="button"
                                className="admin-btn danger"
                                disabled={actingSubId === inv.subscription_id}
                                onClick={() => handleCancelSub(inv)}
                              >
                                Hủy
                              </button>
                            </>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <PaginationBar
            total={invPage.total}
            skip={invPage.skip}
            limit={invPage.limit}
            onChange={(nextSkip) => {
              setLoadingInv(true);
              setInvFilters((p) => ({ ...p, skip: nextSkip }));
            }}
          />
        </section>
      )}

      {/* TAB 3: GIAO DỊCH THANH TOÁN */}
      {activeTab === "payments" && (
        <section className="admin-card">
          <div className="admin-card-header">
            <div>
              <h3>Lịch sử giao dịch thanh toán</h3>
              <p>Kiểm tra mã giao dịch, phương thức và kết quả xử lý.</p>
            </div>

            <div className="admin-toolbar">
              <div className="search-box">
                <span>⌕</span>
                <input
                  type="text"
                  placeholder="Mã GD, mã HĐ, email..."
                  value={payFilters.search}
                  onChange={(e) => {
                    setLoadingPay(true);
                    setPayFilters((p) => ({ ...p, search: e.target.value, skip: 0 }));
                  }}
                />
              </div>
              <select
                className="admin-select"
                value={payFilters.status}
                onChange={(e) => {
                  setLoadingPay(true);
                  setPayFilters((p) => ({ ...p, status: e.target.value, skip: 0 }));
                }}
              >
                <option value="">Tất cả trạng thái</option>
                <option value="succeeded">Thành công</option>
                <option value="pending">Chờ xử lý</option>
                <option value="failed">Thất bại</option>
                <option value="refunded">Hoàn tiền</option>
              </select>
              <input
                type="text"
                className="admin-input"
                placeholder="Phương thức (vd: vnpay)"
                value={payFilters.payment_method}
                onChange={(e) => {
                  setLoadingPay(true);
                  setPayFilters((p) => ({ ...p, payment_method: e.target.value, skip: 0 }));
                }}
              />
              <input
                type="date"
                className="admin-input"
                title="Từ ngày"
                value={payFilters.date_from}
                onChange={(e) => {
                  setLoadingPay(true);
                  setPayFilters((p) => ({ ...p, date_from: e.target.value, skip: 0 }));
                }}
              />
              <input
                type="date"
                className="admin-input"
                title="Đến ngày"
                value={payFilters.date_to}
                onChange={(e) => {
                  setLoadingPay(true);
                  setPayFilters((p) => ({ ...p, date_to: e.target.value, skip: 0 }));
                }}
              />
            </div>
          </div>

          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>MÃ GIAO DỊCH</th>
                  <th>MÃ HÓA ĐƠN</th>
                  <th>NGƯỜI DÙNG</th>
                  <th>PHƯƠNG THỨC</th>
                  <th>SỐ TIỀN</th>
                  <th>TRẠNG THÁI</th>
                  <th>THỜI GIAN</th>
                  <th>THAO TÁC</th>
                </tr>
              </thead>
              <tbody>
                {loadingPay ? (
                  <tr><td colSpan="8" className="empty-state">Đang tải giao dịch...</td></tr>
                ) : payPage.items.length === 0 ? (
                  <tr>
                    <td colSpan="8" className="empty-state">
                      <strong>Chưa có giao dịch thanh toán</strong>
                      <span>Các giao dịch phát sinh sẽ được ghi nhận tại đây.</span>
                    </td>
                  </tr>
                ) : (
                  payPage.items.map((pay) => (
                    <tr key={pay.payment_id}>
                      <td className="mono-text"><strong>{pay.transaction_reference}</strong></td>
                      <td className="mono-text">{pay.invoice_number}</td>
                      <td>
                        <div className="user-cell">
                          <strong>{pay.username}</strong>
                          <small>{pay.email}</small>
                        </div>
                      </td>
                      <td><span className="format-tag">{pay.payment_method}</span></td>
                      <td><strong>{formatCurrency(pay.amount)}</strong></td>
                      <td><StatusBadge value={pay.status} /></td>
                      <td>{formatDate(pay.paid_at || pay.created_at)}</td>
                      <td>
                        <button
                          type="button"
                          className="admin-btn"
                          onClick={() => openPaymentDetail(pay.payment_id)}
                        >
                          Chi tiết
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <PaginationBar
            total={payPage.total}
            skip={payPage.skip}
            limit={payPage.limit}
            onChange={(nextSkip) => {
              setLoadingPay(true);
              setPayFilters((p) => ({ ...p, skip: nextSkip }));
            }}
          />
        </section>
      )}

      {/* TAB 4: ĐĂNG KÝ GÓI */}
      {activeTab === "subscriptions" && (
        <section className="admin-card">
          <div className="admin-card-header">
            <div>
              <h3>Danh sách đăng ký gói dịch vụ</h3>
              <p>Theo dõi thời hạn và trạng thái gói lưu trữ của từng tài khoản.</p>
            </div>

            <div className="admin-toolbar">
              <select
                className="admin-select"
                value={subFilters.plan_id}
                onChange={(e) => {
                  setLoadingSub(true);
                  setSubFilters((p) => ({ ...p, plan_id: e.target.value, skip: 0 }));
                }}
              >
                <option value="">Tất cả gói dịch vụ</option>
                {planOptions.map((plan) => (
                  <option key={plan.plan_id} value={plan.plan_id}>
                    {plan.plan_name}
                  </option>
                ))}
              </select>

              <select
                className="admin-select"
                value={subFilters.status}
                onChange={(e) => {
                  setLoadingSub(true);
                  setSubFilters((p) => ({ ...p, status: e.target.value, skip: 0 }));
                }}
              >
                <option value="">Tất cả trạng thái</option>
                <option value="active">Hoạt động</option>
                <option value="pending">Chờ xử lý</option>
                <option value="expired">Hết hạn</option>
                <option value="cancelled">Đã hủy</option>
              </select>
            </div>
          </div>

          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>NGƯỜI DÙNG</th>
                  <th>GÓI DỊCH VỤ</th>
                  <th>HẠN MỨC</th>
                  <th>NGÀY BẮT ĐẦU</th>
                  <th>NGÀY HẾT HẠN</th>
                  <th>TRẠNG THÁI</th>
                  <th>THAO TÁC</th>
                </tr>
              </thead>
              <tbody>
                {loadingSub ? (
                  <tr><td colSpan="7" className="empty-state">Đang tải danh sách đăng ký...</td></tr>
                ) : subPage.items.length === 0 ? (
                  <tr>
                    <td colSpan="7" className="empty-state">
                      <strong>Chưa có lượt đăng ký gói nào</strong>
                      <span>Các gói người dùng đăng ký sẽ hiển thị tại đây.</span>
                    </td>
                  </tr>
                ) : (
                  subPage.items.map((sub) => (
                    <tr key={sub.subscription_id}>
                      <td>
                        <div className="user-cell">
                          <strong>{sub.username}</strong>
                          <small>{sub.email}</small>
                        </div>
                      </td>
                      <td><span className="format-tag">{sub.plan_name}</span></td>
                      <td>{formatBytes(sub.storage_quota_bytes)}</td>
                      <td>{formatDate(sub.start_at)}</td>
                      <td>{formatDate(sub.end_at)}</td>
                      <td><StatusBadge value={sub.status} /></td>
                      <td>
                        {sub.status === "pending" ? (
                          <div className="admin-btn-group">
                            <button
                              type="button"
                              className="admin-btn success"
                              disabled={actingSubId === sub.subscription_id}
                              onClick={() => handleApproveSub(sub)}
                            >
                              {actingSubId === sub.subscription_id ? "Đang xử lý..." : "Duyệt"}
                            </button>
                            <button
                              type="button"
                              className="admin-btn danger"
                              disabled={actingSubId === sub.subscription_id}
                              onClick={() => handleCancelSub(sub)}
                            >
                              Hủy
                            </button>
                          </div>
                        ) : (
                          "—"
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <PaginationBar
            total={subPage.total}
            skip={subPage.skip}
            limit={subPage.limit}
            onChange={(nextSkip) => {
              setLoadingSub(true);
              setSubFilters((p) => ({ ...p, skip: nextSkip }));
            }}
          />
        </section>
      )}

      {/* Modal chi tiết hóa đơn */}
      {invModal.open && (
        <Modal
          title={`Chi tiết hóa đơn ${invModal.data?.invoice_number || ""}`}
          wide
          onClose={() => setInvModal({ open: false, loading: false, data: null })}
        >
          {invModal.loading ? (
            <div className="recent-empty">Đang tải chi tiết hóa đơn...</div>
          ) : invModal.data ? (
            <>
              <div className="detail-grid">
                <div className="detail-item">
                  <span>Mã hóa đơn</span>
                  <strong className="mono-text">{invModal.data.invoice_number}</strong>
                </div>
                <div className="detail-item">
                  <span>Trạng thái</span>
                  <StatusBadge value={invModal.data.status} />
                </div>
                <div className="detail-item">
                  <span>Khách hàng</span>
                  <strong>{invModal.data.username} ({invModal.data.email})</strong>
                </div>
                <div className="detail-item">
                  <span>Gói dịch vụ</span>
                  <strong>{invModal.data.plan_name}</strong>
                </div>
                <div className="detail-item">
                  <span>Số tiền</span>
                  <strong>{formatCurrency(invModal.data.amount)}</strong>
                </div>
                <div className="detail-item">
                  <span>Ngày tạo / Hạn thanh toán</span>
                  <strong>
                    {formatDate(invModal.data.issued_at)} · {formatDate(invModal.data.due_at)}
                  </strong>
                </div>
              </div>

              <div className="detail-section-title">
                Giao dịch thanh toán liên quan ({invModal.data.payments.length})
              </div>

              <div className="table-wrapper">
                <table style={{ minWidth: 460 }}>
                  <thead>
                    <tr>
                      <th>MÃ GIAO DỊCH</th>
                      <th>PHƯƠNG THỨC</th>
                      <th>SỐ TIỀN</th>
                      <th>TRẠNG THÁI</th>
                      <th>THANH TOÁN LÚC</th>
                    </tr>
                  </thead>
                  <tbody>
                    {invModal.data.payments.length === 0 ? (
                      <tr><td colSpan="5" className="empty-state">Chưa có giao dịch nào cho hóa đơn này.</td></tr>
                    ) : (
                      invModal.data.payments.map((pay) => (
                        <tr key={pay.payment_id}>
                          <td className="mono-text">{pay.transaction_reference}</td>
                          <td>{pay.payment_method}</td>
                          <td>{formatCurrency(pay.amount)}</td>
                          <td><StatusBadge value={pay.status} /></td>
                          <td>{formatDate(pay.paid_at || pay.created_at)}</td>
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

      {/* Modal chi tiết giao dịch */}
      {payModal.open && (
        <Modal
          title="Chi tiết giao dịch thanh toán"
          onClose={() => setPayModal({ open: false, loading: false, data: null })}
        >
          {payModal.loading ? (
            <div className="recent-empty">Đang tải chi tiết giao dịch...</div>
          ) : payModal.data ? (
            <div className="detail-grid">
              <div className="detail-item">
                <span>Mã giao dịch</span>
                <strong className="mono-text">{payModal.data.transaction_reference}</strong>
              </div>
              <div className="detail-item">
                <span>Trạng thái</span>
                <StatusBadge value={payModal.data.status} />
              </div>
              <div className="detail-item">
                <span>Mã hóa đơn</span>
                <strong className="mono-text">{payModal.data.invoice_number}</strong>
              </div>
              <div className="detail-item">
                <span>Phương thức</span>
                <strong>{payModal.data.payment_method}</strong>
              </div>
              <div className="detail-item">
                <span>Khách hàng</span>
                <strong>{payModal.data.username} ({payModal.data.email})</strong>
              </div>
              <div className="detail-item">
                <span>Gói dịch vụ</span>
                <strong>{payModal.data.plan_name}</strong>
              </div>
              <div className="detail-item">
                <span>Số tiền</span>
                <strong>{formatCurrency(payModal.data.amount)}</strong>
              </div>
              <div className="detail-item">
                <span>Thanh toán lúc / Tạo lúc</span>
                <strong>{formatDate(payModal.data.paid_at || payModal.data.created_at)}</strong>
              </div>
            </div>
          ) : null}
        </Modal>
      )}
    </div>
  );
}
