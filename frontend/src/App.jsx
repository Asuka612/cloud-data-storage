import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AuthPage from "./pages/Auth";
import UserLayout from "./layouts/UserLayout";
import AdminLayout from "./layouts/AdminLayout";
import { AuthProvider } from "./auth";
import { useAuth } from "./authContext";
import "./App.css";

// Trang đăng nhập / đăng ký: đã đăng nhập thì chuyển đúng giao diện theo vai trò
function PublicAuth() {
  const { isAuthenticated, isAdmin, ready } = useAuth();

  if (!ready) {
    return <div className="boot-screen">Đang tải...</div>;
  }

  if (isAuthenticated) {
    return <Navigate to={isAdmin ? "/admin" : "/"} replace />;
  }

  return <AuthPage />;
}

// Chỉ cho tài khoản vai trò Admin vào khu vực /admin/*
function AdminPortal() {
  const { isAuthenticated, isAdmin, ready } = useAuth();

  if (!ready) {
    return <div className="boot-screen">Đang kiểm tra phiên đăng nhập...</div>;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (!isAdmin) {
    return <Navigate to="/" replace />;
  }

  return <AdminLayout />;
}

// Chỉ cho tài khoản vai trò User vào khu vực lưu trữ /*
function UserWorkspace() {
  const { isAuthenticated, isAdmin, ready } = useAuth();

  if (!ready) {
    return <div className="boot-screen">Đang kiểm tra phiên đăng nhập...</div>;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (isAdmin) {
    return <Navigate to="/admin" replace />;
  }

  return <UserLayout />;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<PublicAuth />} />
      <Route path="/admin/*" element={<AdminPortal />} />
      <Route path="/*" element={<UserWorkspace />} />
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
