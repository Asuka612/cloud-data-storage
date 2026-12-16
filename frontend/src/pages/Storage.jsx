import { formatBytes } from "../utils";
import { Link } from "react-router-dom";
import "./Storage.css";

function StatisticsCards({ files, usage }) {
  return (
    <section className="stats-grid">
      <div className="stat-card">
        <div className="stat-heading"><span>DUNG LƯỢNG ĐÃ DÙNG</span><div className="stat-icon blue">◫</div></div>
        <h2>{usage ? formatBytes(usage.used_bytes) : "—"}</h2>
        <p>Không gian lưu trữ đang sử dụng</p>
      </div>
      <div className="stat-card">
        <div className="stat-heading"><span>TỔNG TẬP TIN</span><div className="stat-icon purple">▤</div></div>
        <h2>{files.length}</h2>
        <p>Tập tin đang được lưu trữ</p>
      </div>
      <div className="stat-card">
        <div className="stat-heading"><span>DUNG LƯỢNG CÒN LẠI</span><div className="stat-icon green">✓</div></div>
        <h2>{usage ? formatBytes(usage.remaining_bytes) : "—"}</h2>
        <p>Dung lượng có thể tiếp tục sử dụng</p>
      </div>
    </section>
  );
}

function StorageProgress({ usage }) {
  const percentage = Math.min(usage?.usage_percentage || 0, 100);
  return (
    <section className="storage-card">
      <div className="storage-title">
        <div><h3>Không gian lưu trữ</h3><p>Theo dõi mức sử dụng dung lượng Cloud.</p></div>
        <strong>{usage ? usage.quota : "—"} tổng cộng</strong>
      </div>
      <div className="progress-track"><div className="progress-fill" style={{ width: `${percentage}%` }}></div></div>
      <div className="progress-info">
        <span>Đã sử dụng: <strong>{usage ? usage.used : "—"}</strong></span>
        <strong>{percentage.toFixed(2)}%</strong>
      </div>
    </section>
  );
}

export default function StoragePage({ files, usage }) {
  return (
    <div className="page-content">
      <div className="page-intro">
        <div>
          <h2>Tình trạng lưu trữ</h2>
          <p>
            Thông tin dung lượng được lấy trực tiếp từ Backend.
          </p>
        </div>
      </div>

      <StatisticsCards files={files} usage={usage} />

      <StorageProgress usage={usage} />

      {usage && usage.used_bytes > usage.quota_bytes && (
        <section className="storage-limit-warning" role="status">
          <strong>Dung lượng đang dùng vượt hạn mức {usage.plan_name}.</strong>
          <p>
            Tập tin hiện có vẫn được giữ. Bạn vẫn có thể tải xuống hoặc xóa tập tin,
            nhưng cần giải phóng dung lượng hoặc chọn gói lớn hơn để tải tệp mới.
          </p>
          <Link to="/billing">Xem các gói dịch vụ →</Link>
        </section>
      )}

      <section className="files-card storage-details-card">
        <div className="files-heading">
          <div>
            <h3>Chi tiết dung lượng</h3>
            <p>Thông tin sử dụng không gian lưu trữ Cloud.</p>
          </div>
        </div>

        <div className="storage-detail-grid">
          <div className="storage-detail-item">
            <span>Dung lượng tối đa</span>
            <strong>
              {usage ? usage.quota : "—"}
            </strong>
          </div>

          <div className="storage-detail-item">
            <span>Gói đang áp dụng</span>
            <strong>
              {usage ? usage.plan_name : "—"}
            </strong>
          </div>

          <div className="storage-detail-item">
            <span>Đã sử dụng</span>
            <strong>
              {usage ? usage.used : "—"}
            </strong>
          </div>

          <div className="storage-detail-item">
            <span>Còn trống</span>
            <strong className="remaining-value">
              {usage ? usage.remaining : "—"}
            </strong>
          </div>

          <div className="storage-detail-item">
            <span>Số tập tin đang lưu</span>
            <strong>{files.length}</strong>
          </div>
        </div>
      </section>

      <section className="storage-note">
        <strong>Thông tin về lưu trữ</strong>
        <p>
          Nội dung tập tin được lưu trong Cloud Storage.
          Thông tin Metadata của tập tin được lưu trong MySQL.
          Dung lượng sử dụng được tính từ các tập tin chưa bị xóa.
        </p>
      </section>
    </div>
  );
}
