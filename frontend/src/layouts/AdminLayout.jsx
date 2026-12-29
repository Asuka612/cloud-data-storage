import { useCallback, useState } from "react";
import { Link, NavLink, Navigate, Route, Routes, useLocation } from "react-router-dom";
import AdminDashboard from "../pages/admin/AdminDashboard";
import AdminUsers from "../pages/admin/AdminUsers";
import AdminPlans from "../pages/admin/AdminPlans";
import AdminBilling from "../pages/admin/AdminBilling";
import { useAuth } from "../authContext";

// Thông tin tiêu đề, đường dẫn điều hướng và mô tả tương ứng với từng trang con trong khu vực quản trị
const ADMIN_PAGE_INFO = {
  "/admin": {
    breadcrumb: "Quản trị hệ thống / Tổng quan",
    title: "Tổng quan quản trị",
    description: "Thống kê toàn hệ thống, kiểm tra hạ tầng và nhật ký hoạt động.",
  },
  "/admin/users": {
    breadcrumb: "Quản trị hệ thống / Người dùng",
    title: "Quản lý người dùng",
    description: "Theo dõi tài khoản, phân quyền, khóa/mở khóa và đặt lại mật khẩu.",
  },
  "/admin/plans": {
    breadcrumb: "Quản trị hệ thống / Gói dịch vụ",
    title: "Quản lý gói dịch vụ",
    description: "Tạo, cập nhật giá, hạn mức lưu trữ và trạng thái các gói lưu trữ.",
  },
  "/admin/billing": {
    breadcrumb: "Quản trị hệ thống / Hóa đơn & Doanh thu",
    title: "Hóa đơn & Doanh thu",
    description: "Theo dõi lượt đăng ký, hóa đơn thanh toán, giao dịch và doanh thu.",
  },
};

// Thanh menu điều hướng bên trái dành riêng cho quản trị viên
function AdminSidebar() {
  const { user, logout } = useAuth();
  const initial = (user?.username || "A").trim().charAt(0).toUpperCase();

  return (
    <aside className="sidebar">
      <Link to="/admin" className="brand">
        <div className="brand-icon">A</div>
        <div>
          <h2>CloudVault</h2>
          <span>ADMIN CONSOLE</span>
        </div>
      </Link>

      <div className="sidebar-label">QUẢN TRỊ HỆ THỐNG</div>

      <nav className="sidebar-nav">
        <NavLink
          to="/admin"
          end
          className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
        >
          <span>◉</span>
          Tổng quan quản trị
        </NavLink>

        <NavLink
          to="/admin/users"
          className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
        >
          <span>☺</span>
          Người dùng
        </NavLink>

        <NavLink
          to="/admin/plans"
          className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
        >
          <span>◈</span>
          Gói dịch vụ
        </NavLink>

        <NavLink
          to="/admin/billing"
          className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
        >
          <span>₫</span>
          Hóa đơn & Doanh thu
        </NavLink>
      </nav>

      <div className="sidebar-bottom">
        <div className="storage-mini">
          <div className="storage-mini-icon">⚙</div>
          <div>
            <strong>Cổng quản trị</strong>
            <span>Phiên quản trị viên</span>
          </div>
          <span className="online-dot"></span>
        </div>

        <div className="profile">
          <div className="avatar">{initial}</div>
          <div>
            <strong>{user?.username || "Quản trị viên"}</strong>
            <span>Quản trị viên</span>
          </div>
          <button className="logout-button" onClick={logout} title="Đăng xuất">
            ⏻
          </button>
        </div>
      </div>
    </aside>
  );
}

// Bố cục chính của toàn bộ khu vực quản trị (thanh bên, thanh tiêu đề, thông báo và định tuyến các trang con)
export default function AdminLayout() {
  const location = useLocation();
  // Biến đếm kích hoạt tải lại dữ liệu ở các trang con khi bấm nút "Làm mới"
  const [refreshTick, setRefreshTick] = useState(0);
  // Thông báo thành công/lỗi hiển thị tạm ở đầu trang
  const [notice, setNotice] = useState(null);

  const currentPage = ADMIN_PAGE_INFO[location.pathname] || ADMIN_PAGE_INFO["/admin"];

  // Gắn thông báo theo đường dẫn hiện tại để tự ẩn khi chuyển sang trang khác
  const notify = useCallback(
    (msg) => {
      setNotice(msg ? { ...msg, path: location.pathname } : null);
    },
    [location.pathname]
  );

  const visibleMessage = notice && notice.path === location.pathname ? notice : null;

  return (
    <div className="app-layout">
      <AdminSidebar />

      <main className="main-content">
        <header className="topbar">
          <div>
            <div className="breadcrumb">{currentPage.breadcrumb}</div>
            <h1>{currentPage.title}</h1>
            <p>{currentPage.description}</p>
          </div>

          <button
            className="refresh-button"
            onClick={() => setRefreshTick((tick) => tick + 1)}
          >
            ↻ <span>Làm mới</span>
          </button>
        </header>

        {visibleMessage && (
          <div className={`message ${visibleMessage.type}`}>
            <span>{visibleMessage.type === "success" ? "✓" : "!"}</span>
            {visibleMessage.text}
            <button onClick={() => setNotice(null)}>×</button>
          </div>
        )}

        <Routes>
          <Route
            index
            element={<AdminDashboard refreshTick={refreshTick} onNotify={notify} />}
          />
          <Route
            path="users"
            element={<AdminUsers refreshTick={refreshTick} onNotify={notify} />}
          />
          <Route
            path="plans"
            element={<AdminPlans refreshTick={refreshTick} onNotify={notify} />}
          />
          <Route
            path="billing"
            element={<AdminBilling refreshTick={refreshTick} onNotify={notify} />}
          />
          <Route path="*" element={<Navigate to="/admin" replace />} />
        </Routes>

        <footer className="footer">
          CloudVault Admin · Cloud Data Storage System
          <span>Khu vực quản trị hệ thống</span>
        </footer>
      </main>
    </div>
  );
}
