const STATUS_MAP = {
  // User status
  active: { label: "Hoạt động", tone: "success" },
  locked: { label: "Đã khóa", tone: "danger" },

  // User role
  admin: { label: "Quản trị viên", tone: "purple" },
  user: { label: "Người dùng", tone: "neutral" },

  // Subscription / Invoice / Payment status
  pending: { label: "Chờ xử lý", tone: "warning" },
  paid: { label: "Đã thanh toán", tone: "success" },
  succeeded: { label: "Thành công", tone: "success" },
  failed: { label: "Thất bại", tone: "danger" },
  cancelled: { label: "Đã hủy", tone: "neutral" },
  refunded: { label: "Hoàn tiền", tone: "info" },
  expired: { label: "Hết hạn", tone: "neutral" },

  // System health
  healthy: { label: "Ổn định", tone: "success" },
  degraded: { label: "Cảnh báo", tone: "danger" },
  ok: { label: "Kết nối tốt", tone: "success" },
  error: { label: "Lỗi kết nối", tone: "danger" },

  // Plan billing_cycle
  free: { label: "Miễn phí", tone: "neutral" },
  monthly: { label: "Hàng tháng", tone: "info" },
  quarterly: { label: "Hàng quý", tone: "info" },
  yearly: { label: "Hàng năm", tone: "purple" },
  lifetime: { label: "Trọn đời", tone: "success" },
};

export function StatusBadge({ value }) {
  const entry = STATUS_MAP[value] || { label: value || "—", tone: "neutral" };
  return <span className={`admin-badge ${entry.tone}`}>{entry.label}</span>;
}

export function ActiveBadge({ isActive }) {
  return (
    <span className={`admin-badge ${isActive ? "success" : "neutral"}`}>
      {isActive ? "Đang cung cấp" : "Ngừng cung cấp"}
    </span>
  );
}
