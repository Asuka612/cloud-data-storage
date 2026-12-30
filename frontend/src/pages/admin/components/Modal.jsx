import { useEffect } from "react";

// Hộp thoại nổi (Modal) dùng chung cho các thao tác xem chi tiết, chỉnh sửa và xác nhận trong trang quản trị
export default function Modal({ title, wide = false, onClose, footer, children }) {
  // Cho phép nhấn phím Esc để đóng nhanh hộp thoại
  useEffect(() => {
    const onKeyDown = (event) => {
      if (event.key === "Escape") onClose();
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className={`modal-dialog ${wide ? "wide" : ""}`}
        onClick={(event) => event.stopPropagation()}
      >
        <div className="modal-header">
          <h3>{title}</h3>
          <button
            type="button"
            className="modal-close"
            onClick={onClose}
            aria-label="Đóng"
          >
            ×
          </button>
        </div>

        <div className="modal-body">{children}</div>

        {footer && <div className="modal-footer">{footer}</div>}
      </div>
    </div>
  );
}
