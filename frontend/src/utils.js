// Các hàm dùng chung cho 3 trang

export function formatBytes(bytes = 0) {
  if (bytes === 0) return "0 B";

  const units = ["B", "KB", "MB", "GB", "TB"];
  const index = Math.min(
    Math.floor(Math.log(bytes) / Math.log(1024)),
    units.length - 1
  );

  return `${(bytes / Math.pow(1024, index)).toFixed(index === 0 ? 0 : 2)} ${units[index]}`;
}

export function formatDate(value) {
  if (!value) return "—";

  return new Date(value).toLocaleString("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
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

    return JSON.stringify(detail || result);
  } catch {
    return `Có lỗi xảy ra (HTTP ${response.status})`;
  }
}
// Định dạng tiền tệ Việt Nam
export function formatCurrency(value) {
  if (value == null || value === "") return "—";

  const amount = Number(value);

  if (!Number.isFinite(amount)) return "—";

  return new Intl.NumberFormat("vi-VN", {
    style: "currency",
    currency: "VND",
    maximumFractionDigits: 0,
  }).format(amount);
}

// Chuyển ngày lọc thành datetime để gửi lên API
export function toApiDateTime(value, endOfDay = false) {
  if (!value) return undefined;

  return `${value}T${endOfDay ? "23:59:59" : "00:00:00"}`;
}