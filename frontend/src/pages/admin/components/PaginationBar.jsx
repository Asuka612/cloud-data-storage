// Thanh phân trang khớp 1:1 với cấu trúc Page[T] { total, skip, limit, items } của backend
export default function PaginationBar({ total, skip, limit, onChange }) {
  // Tính trang hiện tại, tổng số trang và khoảng bản ghi đang hiển thị (từ dòng ... đến dòng ...)
  const currentPage = Math.floor(skip / limit) + 1;
  const totalPages = Math.max(1, Math.ceil(total / limit));
  const from = total === 0 ? 0 : skip + 1;
  const to = Math.min(skip + limit, total);

  return (
    <div className="table-footer">
      <span>
        Hiển thị {from}–{to} / {total} bản ghi
      </span>

      <div className="pagination-controls">
        <button
          type="button"
          disabled={skip === 0}
          onClick={() => onChange(Math.max(0, skip - limit))}
        >
          ← Trước
        </button>

        <span>
          Trang {currentPage} / {totalPages}
        </span>

        <button
          type="button"
          disabled={skip + limit >= total}
          onClick={() => onChange(skip + limit)}
        >
          Sau →
        </button>
      </div>
    </div>
  );
}
