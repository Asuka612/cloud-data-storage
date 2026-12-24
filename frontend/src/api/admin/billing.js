// Map 1:1 với backend/app/api/admin/billing.py
const BASE = "/api/admin";

export function createBillingApi(request) {
  return {
    // GET /api/admin/subscriptions -> Page[SubscriptionItem]
    // query: status, user_id, plan_id, skip, limit
    listSubscriptions: (query) =>
      request("GET", `${BASE}/subscriptions`, { query }),

    // GET /api/admin/invoices -> Page[InvoiceItem]
    // query: status, user_id, search, date_from, date_to, skip, limit
    listInvoices: (query) => request("GET", `${BASE}/invoices`, { query }),

    // GET /api/admin/invoices/{invoice_id} -> InvoiceDetailResponse
    getInvoiceDetail: (invoiceId) =>
      request("GET", `${BASE}/invoices/${encodeURIComponent(invoiceId)}`),

    // GET /api/admin/payments -> Page[PaymentItem]
    // query: status, payment_method, user_id, search, date_from, date_to, skip, limit
    listPayments: (query) => request("GET", `${BASE}/payments`, { query }),

    // GET /api/admin/payments/{payment_id} -> PaymentItem
    getPaymentDetail: (paymentId) =>
      request("GET", `${BASE}/payments/${encodeURIComponent(paymentId)}`),

    // GET /api/admin/revenue -> RevenueResponse
    // query: date_from, date_to
    getRevenueSummary: (query) => request("GET", `${BASE}/revenue`, { query }),
  };
}
