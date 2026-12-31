import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, NavLink, Navigate, Route, Routes, Link, useLocation } from "react-router-dom";
import OverviewPage from "./pages/Overview";
import TrashPage from "./pages/Trash";
import FilesPage from "./pages/Files";
import StoragePage from "./pages/Storage";
import AuthPage from "./pages/Auth";
import BillingPage, { BillingReturnPage } from "./pages/Billing";
import AdminBillingPage from "./pages/AdminBilling";
import { AuthProvider } from "./auth";
import { useApiFetch, useAuth } from "./authContext";
import { getErrorMessage } from "./utils";
import "./App.css";
import AdminLayout from "./layouts/AdminLayout";
function Sidebar() {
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
          to="/trash"
          className={({ isActive }) =>
            `nav-item ${isActive ? "active" : ""}`
          }
        >
          <span>♲</span>
          Thùng rác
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

        <NavLink
          to="/billing"
          className={({ isActive }) =>
            `nav-item ${isActive ? "active" : ""}`
          }
        >
          <span>₫</span>
          Thanh toán
        </NavLink>

        {user?.role === "admin" && (
          <NavLink
            to="/admin/billing"
            className={({ isActive }) =>
              `nav-item ${isActive ? "active" : ""}`
            }
          >
            <span>▧</span>
            Quản trị thanh toán
          </NavLink>
        )}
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
            <span>{user?.role === "admin" ? "Quản trị viên" : "Thành viên"}</span>
          </div>
          <button className="logout-button" onClick={logout} title="Đăng xuất">
            ⏻
          </button>
        </div>
      </div>
    </aside>
  );
}

// Tiêu đề thay đổi theo trang hiện tại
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
    "/billing": {
      breadcrumb: "Không gian làm việc / Thanh toán",
      title: "Gói dịch vụ & hóa đơn",
      description: "Quản lý gói lưu trữ và lịch sử thanh toán của bạn.",
    },
    "/billing/return": {
      breadcrumb: "Không gian làm việc / Thanh toán",
      title: "Kết quả thanh toán",
      description: "Trạng thái hóa đơn được xác nhận từ hệ thống.",
    },
    "/admin/billing": {
      breadcrumb: "Quản trị / Thanh toán",
      title: "Quản trị thanh toán",
      description: "Theo dõi doanh thu, giao dịch và sự kiện thanh toán.",
    },
    "/trash": {
      breadcrumb: "Không gian làm việc / Thùng rác",
      title: "Thùng rác",
      description: "Xem và khôi phục các tập tin đã xóa.",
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

// Thông báo upload / download / delete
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


function CloudStorageApp() {
  const apiFetch = useApiFetch();
  const { user } = useAuth();
  const [files, setFiles] = useState([]);
  const [usage, setUsage] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState(null);

  const loadData = useCallback(async () => {
    try {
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
  }, [apiFetch]);

  useEffect(() => {
    const timer = window.setTimeout(loadData, 0);
    return () => window.clearTimeout(timer);
  }, [loadData]);

  // Upload API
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
      const response = await apiFetch(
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
            path="/trash"
            element={<TrashPage />}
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

          <Route path="/billing" element={<BillingPage />} />
          <Route
            path="/billing/return"
            element={<BillingReturnPage onPaid={loadData} />}
          />
          <Route
            path="/admin/billing"
            element={
              user?.role === "admin"
                ? <AdminBillingPage />
                : <Navigate to="/" replace />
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


// Chỉ cho vào ứng dụng khi đã đăng nhập

function ProtectedApp() {
  const { isAuthenticated, ready, user } = useAuth();

  if (!ready) {
    return <div className="boot-screen">Đang kiểm tra phiên đăng nhập...</div>;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  // Admin không sử dụng giao diện Customer
  if (user?.role === "admin") {
    return <Navigate to="/admin" replace />;
  }

  return <CloudStorageApp />;
}

// Chỉ cho phép Admin truy cập khu vực quản trị
function AdminProtectedApp() {
  const { isAuthenticated, ready, user } = useAuth();

  if (!ready) {
    return <div className="boot-screen">Đang kiểm tra phiên đăng nhập...</div>;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (user?.role !== "admin") {
    return <Navigate to="/" replace />;
  }

  return <AdminLayout />;
}

// Trang đăng nhập / đăng ký
function PublicAuth() {
  const { isAuthenticated, ready, user } = useAuth();

  if (!ready) {
    return <div className="boot-screen">Đang tải...</div>;
  }

  if (isAuthenticated) {
    return (
      <Navigate
        to={user?.role === "admin" ? "/admin" : "/"}
        replace
      />
    );
  }

  return <AuthPage />;
}

// Phân tuyến toàn bộ ứng dụng
function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<PublicAuth />} />

      {/* Khu vực quản trị */}
      <Route path="/admin/*" element={<AdminProtectedApp />} />

      {/* Khu vực khách hàng */}
      <Route path="/*" element={<ProtectedApp />} />
    </Routes>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
