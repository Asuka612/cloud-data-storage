// Bảng ánh xạ mã trạng thái tiếng Anh sang nhãn tiếng Việt và màu hiển thị
const STATUS_MAP = {
  // Trạng thái tài khoản người dùng
  active: { label: "Hoạt động", tone: "success" },
  locked: { label: "Đã khóa", tone: "danger" },

  // Vai trò người dùng
  admin: { label: "Quản trị viên", tone: "purple" },
  user: { label: "Người dùng", tone: "neutral" },

  // Trạng thái gói đăng ký / hóa đơn / giao dịch thanh toán
  pending: { label: "Chờ xử lý", tone: "warning" },
  paid: { label: "Đã thanh toán", tone: "success" },
  succeeded: { label: "Thành công", tone: "success" },
  failed: { label: "Thất bại", tone: "danger" },
  cancelled: { label: "Đã hủy", tone: "neutral" },
  refunded: { label: "Hoàn tiền", tone: "info" },
  expired: { label: "Hết hạn", tone: "neutral" },

  // Tình trạng sức khỏe hệ thống
  healthy: { label: "Ổn định", tone: "success" },
  degraded: { label: "Cảnh báo", tone: "danger" },
  ok: { label: "Kết nối tốt", tone: "success" },
  error: { label: "Lỗi kết nối", tone: "danger" },

  // Chu kỳ thanh toán của gói dịch vụ
  free: { label: "Miễn phí", tone: "neutral" },
  monthly: { label: "Hàng tháng", tone: "info" },
  quarterly: { label: "Hàng quý", tone: "info" },
  yearly: { label: "Hàng năm", tone: "purple" },
  lifetime: { label: "Trọn đời", tone: "success" },
};

// Nhãn trạng thái dùng chung (tự đổi sang tiếng Việt theo STATUS_MAP)
export function StatusBadge({ value }) {
  const entry = STATUS_MAP[value] || { label: value || "—", tone: "neutral" };
  return <span className={`admin-badge ${entry.tone}`}>{entry.label}</span>;
}

// Nhãn hiển thị gói dịch vụ đang cung cấp hay đã tạm ngừng
export function ActiveBadge({ isActive }) {
  return (
    <span className={`admin-badge ${isActive ? "success" : "neutral"}`}>
      {isActive ? "Đang cung cấp" : "Ngừng cung cấp"}
    </span>
  );
}
