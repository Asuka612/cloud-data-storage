import { Link } from "react-router-dom";
import { formatBytes, formatDate, getFileIcon } from "../utils";
import "./Overview.css";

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
  const isOverQuota = Boolean(usage && usage.used_bytes > usage.quota_bytes);
  const rawPct =
    usage && usage.quota_bytes > 0
      ? (usage.used_bytes / usage.quota_bytes) * 100
      : usage?.usage_percentage || 0;
  const barWidth = Math.min(100, rawPct);

  return (
    <section className="storage-card">
      <div className="storage-title">
        <div><h3>Không gian lưu trữ</h3><p>Theo dõi mức sử dụng dung lượng Cloud.</p></div>
        <strong>{usage ? `${usage.used} / ${usage.quota}` : "—"}</strong>
      </div>
      <div className="progress-track">
        <div
          className={`progress-fill ${isOverQuota ? "over-quota" : ""}`}
          style={{ width: `${barWidth}%` }}
        ></div>
      </div>
      <div className={`progress-info ${isOverQuota ? "over-quota" : ""}`}>
        <span>
          Đã sử dụng: <strong>{usage ? usage.used : "—"}</strong>
          {isOverQuota ? " (Vượt hạn mức)" : ""}
        </span>
        <strong>{rawPct.toFixed(2)}%</strong>
      </div>
    </section>
  );
}

export default function OverviewPage({ files, usage, loading }) {

  const recentFiles = [...files]
    .sort(
      (a, b) =>
        new Date(b.uploaded_at).getTime() -
        new Date(a.uploaded_at).getTime()
    )
    .slice(0, 5);

  return (
    <div className="page-content">
      <StatisticsCards files={files} usage={usage} />

      <div className="overview-grid">
        <StorageProgress usage={usage} />

        <section className="overview-info-card">
          <div className="overview-info-icon">☁</div>
          <h3>Lưu trữ Cloud của bạn</h3>
          <p>
            Tập tin được lưu trữ trên Cloud Storage và thông tin
            được quản lý trong hệ thống.
          </p>
          <Link to="/storage" className="text-link">
            Xem chi tiết dung lượng →
          </Link>
        </section>
      </div>

      <section className="files-card recent-card">
        <div className="files-heading">
          <div>
            <h3>Tập tin gần đây</h3>
            <p>Các tập tin mới được tải lên hệ thống.</p>
          </div>

          <Link to="/files" className="text-link">
            Xem tất cả →
          </Link>
        </div>

        {loading ? (
          <div className="recent-empty">Đang tải dữ liệu...</div>
        ) : recentFiles.length === 0 ? (
          <div className="recent-empty">
            Chưa có tập tin nào. Hãy bắt đầu tải tập tin lên Cloud.
            <div>
              <Link to="/files" className="primary-button">
                Quản lý tập tin
              </Link>
            </div>
          </div>
        ) : (
          <div className="recent-list">
            {recentFiles.map((file) => (
              <div className="recent-file-row" key={file.file_id}>
                <div className="recent-file-name">
                  <span className="file-type-icon">
                    {getFileIcon(file.file_name)}
                  </span>
                  <div>
                    <strong>{file.file_name}</strong>
                    <small>{formatDate(file.uploaded_at)}</small>
                  </div>
                </div>

                <span>{formatBytes(file.size_bytes)}</span>
              </div>
            ))}
          </div>
        )}

        <div className="recent-footer">
          <Link to="/files" className="text-link">
            Mở trình quản lý tập tin →
          </Link>
        </div>
      </section>
    </div>
  );
}
