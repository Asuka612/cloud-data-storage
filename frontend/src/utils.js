// Các hàm dùng chung cho toàn bộ giao diện

export function formatBytes(bytes = 0) {
  if (!bytes) return "0 B";

  const units = ["B", "KB", "MB", "GB", "TB"];
  const index = Math.min(
    Math.floor(Math.log(bytes) / Math.log(1024)),
    units.length - 1
  );

  return `${(bytes / Math.pow(1024, index)).toFixed(index === 0 ? 0 : 2)} ${units[index]}`;
}

// Backend trả datetime UTC không kèm múi giờ (vd "2026-12-24T10:00:00"),
// nếu không thêm "Z" trình duyệt sẽ hiểu nhầm thành giờ địa phương.
export function parseApiDate(value) {
  if (!value) return null;

  const hasTimezone = /([zZ]|[+-]\d{2}:?\d{2})$/.test(value);
  return new Date(hasTimezone ? value : `${value}Z`);
}

export function formatDate(value) {
  const date = parseApiDate(value);
  if (!date) return "—";

  return date.toLocaleString("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

// Backend trả Decimal dưới dạng chuỗi, vd "149000.00"
export function formatCurrency(value) {
  const amount = Number(value ?? 0);

  return amount.toLocaleString("vi-VN", {
    style: "currency",
    currency: "VND",
    maximumFractionDigits: 0,
  });
}

// Chuyển "yyyy-mm-dd" (giờ địa phương) sang datetime UTC không múi giờ cho query API
export function toApiDateTime(dateString, endOfDay = false) {
  if (!dateString) return undefined;

  const [year, month, day] = dateString.split("-").map(Number);
  const date = endOfDay
    ? new Date(year, month - 1, day, 23, 59, 59)
    : new Date(year, month - 1, day, 0, 0, 0);

  return date.toISOString().slice(0, 19);
}

export function getFileIcon(filename = "") {
  const extension = filename.split(".").pop()?.toLowerCase();

  if (["jpg", "jpeg", "png", "gif", "webp", "svg"].includes(extension)) return "🖼️";
  if (extension === "pdf") return "📕";
  if (["doc", "docx"].includes(extension)) return "📘";
  if (["xls", "xlsx", "csv"].includes(extension)) return "📗";
  if (["zip", "rar", "7z"].includes(extension)) return "📦";
  if (["mp4", "mov", "avi"].includes(extension)) return "🎬";

  return "📄";
}

export async function getErrorMessage(response) {
  try {
    const result = await response.json();
    const detail = result.detail;

    if (typeof detail === "string") return detail;
    if (detail?.message) return detail.message;

    // Lỗi validate của Pydantic: [{ loc, msg, type }]
    if (Array.isArray(detail) && detail.length) {
      const rawMsg = detail[0].msg || "Dữ liệu không hợp lệ";
      return rawMsg.replace(/^Value error,\s*/i, "");
    }

    return "Có lỗi xảy ra, vui lòng thử lại.";
  } catch {
    return `Có lỗi xảy ra (HTTP ${response.status})`;
  }
}
