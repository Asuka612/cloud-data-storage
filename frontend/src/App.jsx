
import { useCallback, useEffect, useRef, useState } from "react";
import {
  BrowserRouter,
  NavLink,
  Navigate,
  Route,
  Routes,
  Link,
  useLocation,
} from "react-router-dom";
import "./App.css";

// =====================================================
// 1. HELPER FUNCTIONS
// =====================================================

function formatBytes(bytes = 0) {
  if (bytes === 0) return "0 B";

  const units = ["B", "KB", "MB", "GB", "TB"];
  const index = Math.min(
    Math.floor(Math.log(bytes) / Math.log(1024)),
    units.length - 1
  );

  return `${(bytes / Math.pow(1024, index)).toFixed(index === 0 ? 0 : 2)} ${units[index]}`;
}

function formatDate(value) {
  if (!value) return "—";

  return new Date(value).toLocaleString("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getFileIcon(filename = "") {
  const extension = filename.split(".").pop()?.toLowerCase();

  if (["jpg", "jpeg", "png", "gif", "webp", "svg"].includes(extension))
    return "🖼️";
  if (extension === "pdf") return "📕";
  if (["doc", "docx"].includes(extension)) return "📘";
  if (["xls", "xlsx", "csv"].includes(extension)) return "📗";
  if (["zip", "rar", "7z"].includes(extension)) return "📦";
  if (["mp4", "mov", "avi"].includes(extension)) return "🎬";

  return "📄";
}

async function getErrorMessage(response) {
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

// =====================================================
// 2. COMMON COMPONENTS
// =====================================================

function Sidebar() {
  return (
    <aside className="sidebar">
      <Link to="/" className="brand">
        <div className="brand-icon">C</div>
        <div>
          <h2>CloudVault</h2>
          <span>DATA STORAGE</span>
        </div>
      </Link>

      <div className="sidebar-label">KHÔNG GIAN LÀM VIỆC</div>

      <nav className="sidebar-nav">
        <NavLink
          to="/"
          end
          className={({ isActive }) =>
            `nav-item ${isActive ? "active" : ""}`
          }
        >
          <span>▦</span>
          Tổng quan
        </NavLink>

        <NavLink
          to="/files"
          className={({ isActive }) =>
            `nav-item ${isActive ? "active" : ""}`
          }
        >
          <span>▤</span>
          Tập tin của tôi
        </NavLink>

        <NavLink
          to="/storage"
          className={({ isActive }) =>
            `nav-item ${isActive ? "active" : ""}`
          }
        >
          <span>◫</span>
          Dung lượng
        </NavLink>
      </nav>

      <div className="sidebar-bottom">
        <div className="storage-mini">
          <div className="storage-mini-icon">☁</div>
          <div>
            <strong>Lưu trữ Cloud</strong>
            <span>Đang hoạt động</span>
          </div>
          <span className="online-dot"></span>
        </div>

        <div className="profile">
          <div className="avatar">U</div>
          <div>
            <strong>Người dùng</strong>
            <span>Tài khoản khách</span>
          </div>
        </div>
      </div>
    </aside>
  );
}

function PageHeader({ onRefresh }) {
  const location = useLocation();

  const pageInfo = {
    "/": {
      breadcrumb: "Không gian làm việc / Tổng quan",
      title: "Tổng quan lưu trữ",
      description: "Theo dõi tình trạng lưu trữ và hoạt động tập tin của bạn.",
    },
    "/files": {
      breadcrumb: "Không gian làm việc / Tập tin",
      title: "Tập tin của tôi",
      description: "Quản lý, tải lên, tải xuống và xóa tập tin trên Cloud.",
    },
    "/storage": {
      breadcrumb: "Không gian làm việc / Dung lượng",
      title: "Quản lý dung lượng",
      description: "Theo dõi và kiểm tra không gian lưu trữ của hệ thống.",
    },
  };

  const currentPage = pageInfo[location.pathname] || pageInfo["/"];

  return (
    <header className="topbar">
      <div>
        <div className="breadcrumb">{currentPage.breadcrumb}</div>
        <h1>{currentPage.title}</h1>
        <p>{currentPage.description}</p>
      </div>

      <button className="refresh-button" onClick={onRefresh}>
        ↻ <span>Làm mới</span>
      </button>
    </header>
  );
}

function Notification({ message, onClose }) {
  if (!message) return null;

  return (
    <div className={`message ${message.type}`}>
      <span>{message.type === "success" ? "✓" : "!"}</span>
      {message.text}
      <button onClick={onClose}>×</button>
    </div>
  );
}

function StatisticsCards({ files, usage }) {
  return (
    <section className="stats-grid">
      <div className="stat-card">
        <div className="stat-heading">
          <span>DUNG LƯỢNG ĐÃ DÙNG</span>
          <div className="stat-icon blue">◫</div>
        </div>
        <h2>{usage ? formatBytes(usage.used_bytes) : "—"}</h2>
        <p>Không gian lưu trữ đang sử dụng</p>
      </div>

      <div className="stat-card">
        <div className="stat-heading">
          <span>TỔNG TẬP TIN</span>
          <div className="stat-icon purple">▤</div>
        </div>
        <h2>{files.length}</h2>
        <p>Tập tin đang được lưu trữ</p>
      </div>

      <div className="stat-card">
        <div className="stat-heading">
          <span>DUNG LƯỢNG CÒN LẠI</span>
          <div className="stat-icon green">✓</div>
        </div>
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
        <div>
          <h3>Không gian lưu trữ</h3>
          <p>Theo dõi mức sử dụng dung lượng Cloud.</p>
        </div>
        <strong>{usage ? usage.quota : "—"} tổng cộng</strong>
      </div>

      <div className="progress-track">
        <div
          className="progress-fill"
          style={{ width: `${percentage}%` }}
        ></div>
      </div>

      <div className="progress-info">
        <span>
          Đã sử dụng: <strong>{usage ? usage.used : "—"}</strong>
        </span>
        <strong>{percentage.toFixed(2)}%</strong>
      </div>
    </section>
  );
}

// =====================================================
// 3. FILE UPLOAD COMPONENT
// =====================================================

function UploadPanel({ onUpload, uploading }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef(null);

  const selectFile = (file) => {
    if (file) setSelectedFile(file);
  };

  const submitUpload = async () => {
    if (!selectedFile) return;

    const success = await onUpload(selectedFile);

    if (success) {
      setSelectedFile(null);
      if (inputRef.current) inputRef.current.value = "";
    }
  };

  return (
    <section className="upload-card">
      <div className="section-heading">
        <div>
          <h3>Tải tập tin lên Cloud</h3>
          <p>Chọn tập tin từ máy tính để lưu trữ trực tuyến.</p>
        </div>
        <span className="upload-cloud-icon">☁</span>
      </div>

      <div
        className={`drop-zone ${dragging ? "dragging" : ""}`}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          selectFile(event.dataTransfer.files[0]);
        }}
        onClick={() => inputRef.current?.click()}
      >
        <input
          ref={inputRef}
          type="file"
          hidden
          onChange={(event) => selectFile(event.target.files[0])}
        />

        <div className="upload-icon">↑</div>
        <strong>Kéo và thả tập tin vào đây</strong>
        <span>hoặc nhấn để chọn tập tin từ máy tính</span>
        <small>Hỗ trợ các định dạng tập tin thông thường</small>
      </div>

      {selectedFile && (
        <div className="selected-file">
          <span>{getFileIcon(selectedFile.name)}</span>
          <div>
            <strong>{selectedFile.name}</strong>
            <small>{formatBytes(selectedFile.size)}</small>
          </div>
          <button
            className="remove-selection"
            onClick={() => {
              setSelectedFile(null);
              if (inputRef.current) inputRef.current.value = "";
            }}
          >
            ×
          </button>
        </div>
      )}

      <div className="upload-footer">
        <span>
          {selectedFile
            ? `Đã chọn: ${selectedFile.name}`
            : "Chưa chọn tập tin"}
        </span>

        <button
          className="primary-button"
          onClick={submitUpload}
          disabled={!selectedFile || uploading}
        >
          {uploading ? "Đang tải lên..." : "↑  Tải lên Cloud"}
        </button>
      </div>
    </section>
  );
}

// =====================================================
// 4. FILE TABLE COMPONENT
// =====================================================

function FilesTable({ files, loading, onDownload, onDelete }) {
  const [search, setSearch] = useState("");

  const filteredFiles = files.filter((file) =>
    file.file_name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <section className="files-card">
      <div className="files-heading">
        <div>
          <h3>Tất cả tập tin</h3>
          <p>Danh sách các tập tin đang được lưu trữ.</p>
        </div>

        <div className="search-box">
          <span>⌕</span>
          <input
            type="text"
            placeholder="Tìm kiếm tập tin..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>
      </div>

      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>TÊN TẬP TIN</th>
              <th>ĐỊNH DẠNG</th>
              <th>DUNG LƯỢNG</th>
              <th>NGÀY TẢI LÊN</th>
              <th>THAO TÁC</th>
            </tr>
          </thead>

          <tbody>
            {loading ? (
              <tr>
                <td colSpan="5" className="empty-state">
                  Đang tải dữ liệu...
                </td>
              </tr>
            ) : filteredFiles.length === 0 ? (
              <tr>
                <td colSpan="5" className="empty-state">
                  <div className="empty-icon">▤</div>
                  <strong>Chưa có tập tin nào</strong>
                  <span>
                    {search
                      ? "Không tìm thấy tập tin phù hợp."
                      : "Hãy tải tập tin đầu tiên lên Cloud."}
                  </span>
                </td>
              </tr>
            ) : (
              filteredFiles.map((file) => (
                <tr key={file.file_id}>
                  <td>
                    <div className="file-name">
                      <span className="file-type-icon">
                        {getFileIcon(file.file_name)}
                      </span>
                      <strong>{file.file_name}</strong>
                    </div>
                  </td>

                  <td>
                    <span className="format-tag">
                      {file.mime_type || "Unknown"}
                    </span>
                  </td>

                  <td>{formatBytes(file.size_bytes)}</td>
                  <td>{formatDate(file.uploaded_at)}</td>

                  <td>
                    <div className="file-actions">
                      <button
                        title="Tải xuống"
                        className="action-download"
                        onClick={() => onDownload(file)}
                      >
                        ↓
                      </button>

                      <button
                        title="Xóa tập tin"
                        className="action-delete"
                        onClick={() => onDelete(file)}
                      >
                        ×
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="table-footer">
        <span>
          Hiển thị {filteredFiles.length} / {files.length} tập tin
        </span>
        <span>Cloud Data Storage</span>
      </div>
    </section>
  );
}

// =====================================================
// 5. PAGE 1: OVERVIEW
// =====================================================

function OverviewPage({ files, usage, loading }) {
  const navigate = useLocation();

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

// =====================================================
// 6. PAGE 2: FILE MANAGEMENT
// =====================================================

function FilesPage({
  files,
  loading,
  uploading,
  onUpload,
  onDownload,
  onDelete,
}) {
  return (
    <div className="page-content">
      <div className="page-intro">
        <div>
          <h2>Quản lý tập tin</h2>
          <p>
            Tải lên, tìm kiếm, tải xuống và xóa các tập tin của bạn.
          </p>
        </div>

        <div className="file-count">
          {files.length} tập tin
        </div>
      </div>

      <UploadPanel onUpload={onUpload} uploading={uploading} />

      <FilesTable
        files={files}
        loading={loading}
        onDownload={onDownload}
        onDelete={onDelete}
      />
    </div>
  );
}

// =====================================================
// 7. PAGE 3: STORAGE MANAGEMENT
// =====================================================

function StoragePage({ files, usage }) {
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

// =====================================================
// 8. MAIN APPLICATION
// =====================================================

function CloudStorageApp() {
  const [files, setFiles] = useState([]);
  const [usage, setUsage] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState(null);

  const loadData = useCallback(async () => {
    try {
      const [filesResponse, usageResponse] = await Promise.all([
        fetch("/api/files"),
        fetch("/api/storage/usage"),
      ]);

      if (!filesResponse.ok) {
        throw new Error(await getErrorMessage(filesResponse));
      }

      if (!usageResponse.ok) {
        throw new Error(await getErrorMessage(usageResponse));
      }

      const filesResult = await filesResponse.json();
      const usageResult = await usageResponse.json();

      setFiles(filesResult.data || []);
      setUsage(usageResult.data || null);
    } catch (error) {
      setMessage({
        type: "error",
        text: `Không thể tải dữ liệu: ${error.message}`,
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Upload API
  const handleUpload = async (selectedFile) => {
    setUploading(true);
    setMessage(null);

    try {
      const formData = new FormData();
      formData.append("upload", selectedFile);

      const response = await fetch("/api/files/upload", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const result = await response.json();

      setMessage({
        type: "success",
        text: `Đã tải lên thành công: ${result.data.file_name}`,
      });

      await loadData();
      return true;
    } catch (error) {
      setMessage({
        type: "error",
        text: error.message,
      });
      return false;
    } finally {
      setUploading(false);
    }
  };

  // Download API
  const handleDownload = async (file) => {
    try {
      const response = await fetch(
        `/api/files/${encodeURIComponent(file.file_id)}/download`
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = url;
      link.download = file.file_name;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.setTimeout(() => URL.revokeObjectURL(url), 1000);

      setMessage({
        type: "success",
        text: `Đang tải xuống ${file.file_name}`,
      });
    } catch (error) {
      setMessage({
        type: "error",
        text: error.message,
      });
    }
  };

  // Delete API
  const handleDelete = async (file) => {
    const confirmed = window.confirm(
      `Bạn có chắc chắn muốn xóa "${file.file_name}" không?`
    );

    if (!confirmed) return;

    try {
      const response = await fetch(
        `/api/files/${encodeURIComponent(file.file_id)}`,
        { method: "DELETE" }
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      setMessage({
        type: "success",
        text: `Đã xóa ${file.file_name}`,
      });

      await loadData();
    } catch (error) {
      setMessage({
        type: "error",
        text: error.message,
      });
    }
  };

  return (
    <div className="app-layout">
      <Sidebar />

      <main className="main-content">
        <PageHeader onRefresh={loadData} />

        <Notification
          message={message}
          onClose={() => setMessage(null)}
        />

        <Routes>
          <Route
            path="/"
            element={
              <OverviewPage
                files={files}
                usage={usage}
                loading={loading}
              />
            }
          />

          <Route
            path="/files"
            element={
              <FilesPage
                files={files}
                loading={loading}
                uploading={uploading}
                onUpload={handleUpload}
                onDownload={handleDownload}
                onDelete={handleDelete}
              />
            }
          />

          <Route
            path="/storage"
            element={
              <StoragePage
                files={files}
                usage={usage}
              />
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>

        <footer className="footer">
          CloudVault · Cloud Data Storage System
          <span>Được xây dựng với React và FastAPI</span>
        </footer>
      </main>
    </div>
  );
}

// =====================================================
// 9. APP ENTRY
// =====================================================

function App() {
  return (
    <BrowserRouter>
      <CloudStorageApp />
    </BrowserRouter>
  );
}

export default App;
