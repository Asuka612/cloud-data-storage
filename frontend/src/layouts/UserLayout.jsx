import { useCallback, useEffect, useState } from "react";
import { Link, NavLink, Navigate, Route, Routes, useLocation } from "react-router-dom";
import OverviewPage from "../pages/Overview";
import FilesPage from "../pages/Files";
import StoragePage from "../pages/Storage";
import PlansPage from "../pages/Plans";
import { useApiFetch, useAuth } from "../authContext";
import { getErrorMessage } from "../utils";
import TrashPage from "../pages/Trash";
const USER_PAGE_INFO = {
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
  "/plans": {
    breadcrumb: "Không gian làm việc / Gói dịch vụ",
    title: "Gói dịch vụ",
    description: "Xem các gói lưu trữ và chọn gói phù hợp với nhu cầu của bạn.",
  },
  "/trash": {
    breadcrumb: "Không gian làm việc / Thùng rác",
    title: "Thùng rác",
    description: "Xem và khôi phục các tập tin đã xóa.",
  },
};

function UserSidebar() {
  const { user, logout } = useAuth();
  const initial = (user?.username || "U").trim().charAt(0).toUpperCase();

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
          className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
        >
          <span>▦</span>
          Tổng quan
        </NavLink>

        <NavLink
          to="/files"
          className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
        >
          <span>▤</span>
          Tập tin của tôi
        </NavLink>
        <NavLink
          to="/trash"
          className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
        >
          <span>♲</span>
          Thùng rác
        </NavLink>
        <NavLink
          to="/storage"
          className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
        >
          <span>◫</span>
          Dung lượng
        </NavLink>

        <NavLink
          to="/plans"
          className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
        >
          <span>◈</span>
          Gói dịch vụ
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
          <div className="avatar">{initial}</div>
          <div>
            <strong>{user?.username || "Người dùng"}</strong>
            <span>Thành viên</span>
          </div>
          <button className="logout-button" onClick={logout} title="Đăng xuất">
            ⏻
          </button>
        </div>
      </div>
    </aside>
  );
}

export default function UserLayout() {
  const apiFetch = useApiFetch();
  const location = useLocation();
  const [files, setFiles] = useState([]);
  const [usage, setUsage] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState(null);

  const currentPage = USER_PAGE_INFO[location.pathname] || USER_PAGE_INFO["/"];

  const fetchUserWorkspace = useCallback(async () => {
    const [filesResponse, usageResponse] = await Promise.all([
      apiFetch("/api/files"),
      apiFetch("/api/storage/usage"),
    ]);

    if (!filesResponse.ok) {
      throw new Error(await getErrorMessage(filesResponse));
    }

    if (!usageResponse.ok) {
      throw new Error(await getErrorMessage(usageResponse));
    }

    const [filesResult, usageResult] = await Promise.all([
      filesResponse.json(),
      usageResponse.json(),
    ]);

    return {
      files: filesResult.data || [],
      usage: usageResult.data || null,
    };
  }, [apiFetch]);

  const loadData = useCallback(async () => {
    try {
      const result = await fetchUserWorkspace();
      setFiles(result.files);
      setUsage(result.usage);
    } catch (error) {
      setMessage({
        type: "error",
        text: `Không thể tải dữ liệu: ${error.message}`,
      });
    } finally {
      setLoading(false);
    }
  }, [fetchUserWorkspace]);

  useEffect(() => {
    let cancelled = false;

    async function init() {
      try {
        const result = await fetchUserWorkspace();
        if (!cancelled) {
          setFiles(result.files);
          setUsage(result.usage);
        }
      } catch (error) {
        if (!cancelled) {
          setMessage({
            type: "error",
            text: `Không thể tải dữ liệu: ${error.message}`,
          });
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    init();
    return () => {
      cancelled = true;
    };
  }, [fetchUserWorkspace]);

  const handleUpload = async (selectedFile) => {
    setUploading(true);
    setMessage(null);

    try {
      const formData = new FormData();
      formData.append("upload", selectedFile);

      const response = await apiFetch("/api/files/upload", {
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
      setMessage({ type: "error", text: error.message });
      return false;
    } finally {
      setUploading(false);
    }
  };

  const handleDownload = async (file) => {
    try {
      const response = await apiFetch(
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
      setMessage({ type: "error", text: error.message });
    }
  };

  const handleDelete = async (file) => {
    const confirmed = window.confirm(
      `Bạn có chắc chắn muốn xóa "${file.file_name}" không?`
    );

    if (!confirmed) return;

    try {
      const response = await apiFetch(
        `/api/files/${encodeURIComponent(file.file_id)}`,
        { method: "DELETE" }
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      setMessage({ type: "success", text: `Đã xóa ${file.file_name}` });
      await loadData();
    } catch (error) {
      setMessage({ type: "error", text: error.message });
    }
  };

  return (
    <div className="app-layout">
      <UserSidebar />

      <main className="main-content">
        <header className="topbar">
          <div>
            <div className="breadcrumb">{currentPage.breadcrumb}</div>
            <h1>{currentPage.title}</h1>
            <p>{currentPage.description}</p>
          </div>

          <button className="refresh-button" onClick={loadData}>
            ↻ <span>Làm mới</span>
          </button>
        </header>

        {usage && usage.used_bytes > usage.quota_bytes && (
          <div className="over-quota-banner" role="alert">
            <span>⚠️</span>
            <div>
              <strong>Dung lượng lưu trữ đã vượt quá hạn mức ({usage.used} / {usage.quota}).</strong>{" "}
              Các tệp cũ vẫn được giữ nguyên và có thể tải xuống, nhưng bạn không thể tải thêm tệp
              mới cho đến khi xóa bớt tệp hoặc{" "}
              <Link to="/plans" className="text-link">
                nâng cấp gói dịch vụ
              </Link>
              .
            </div>
          </div>
        )}

        {message && (
          <div className={`message ${message.type}`}>
            <span>{message.type === "success" ? "✓" : "!"}</span>
            {message.text}
            <button onClick={() => setMessage(null)}>×</button>
          </div>
        )}

        <Routes>
          <Route
            path="/"
            element={<OverviewPage files={files} usage={usage} loading={loading} />}
          />
          <Route
  path="/trash"
  element={<TrashPage />}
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
            element={<StoragePage files={files} usage={usage} />}
          />
          <Route
            path="/plans"
            element={
              <PlansPage
                usage={usage}
                onNotify={setMessage}
                onPlanChanged={loadData}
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
