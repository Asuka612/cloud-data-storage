import { useState } from "react";
import { useAuth } from "../authContext";
import "./Auth.css";

const EMPTY_FORM = {
  username: "",
  email: "",
  password: "",
  confirm_password: "",
};

function validate(mode, form) {
  const errors = {};

  if (mode === "register" && form.username.trim().length < 2) {
    errors.username = "Tên người dùng phải có ít nhất 2 ký tự";
  }

  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
    errors.email = "Email không hợp lệ";
  }

  if (form.password.length < 8) {
    errors.password = "Mật khẩu phải có ít nhất 8 ký tự";
  }

  if (mode === "register" && form.password !== form.confirm_password) {
    errors.confirm_password = "Mật khẩu xác nhận không khớp";
  }

  return errors;
}

export default function AuthPage() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState(EMPTY_FORM);
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const isRegister = mode === "register";

  const update = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
    setErrors((prev) => ({ ...prev, [field]: undefined }));
    setServerError("");
  };

  const switchMode = (next) => {
    setMode(next);
    setForm(EMPTY_FORM);
    setErrors({});
    setServerError("");
  };

  const submit = async (event) => {
    event.preventDefault();
    setServerError("");

    const found = validate(mode, form);
    setErrors(found);

    if (Object.keys(found).length > 0) return;

    setSubmitting(true);

    try {
      if (isRegister) {
        await register({
          username: form.username.trim(),
          email: form.email.trim(),
          password: form.password,
          confirm_password: form.confirm_password,
        });

        // Đăng ký xong thì tự đăng nhập luôn
        await login(form.email.trim(), form.password);
      } else {
        await login(form.email.trim(), form.password);
      }
    } catch (error) {
      setServerError(error.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-layout">
      <div className="auth-hero">
        <div className="auth-brand">
          <div className="brand-icon">C</div>
          <div>
            <h2>CloudVault</h2>
            <span>DATA STORAGE</span>
          </div>
        </div>

        <h1>Lưu trữ dữ liệu an toàn trên Cloud</h1>
        <p>
          Tải lên, quản lý và theo dõi dung lượng lưu trữ của bạn ở một nơi duy
          nhất.
        </p>

        <ul className="auth-points">
          <li><span>☁</span> Lưu trữ tập tin trên Object Storage</li>
          <li><span>◫</span> Theo dõi dung lượng theo từng tài khoản</li>
          <li><span>✓</span> Dữ liệu của bạn chỉ bạn mới truy cập được</li>
        </ul>
      </div>

      <div className="auth-panel">
        <div className="auth-card">
          <div className="auth-tabs">
            <button
              type="button"
              className={mode === "login" ? "active" : ""}
              onClick={() => switchMode("login")}
            >
              Đăng nhập
            </button>
            <button
              type="button"
              className={mode === "register" ? "active" : ""}
              onClick={() => switchMode("register")}
            >
              Đăng ký
            </button>
          </div>

          <h2>{isRegister ? "Tạo tài khoản mới" : "Chào mừng trở lại"}</h2>
          <p className="auth-subtitle">
            {isRegister
              ? "Đăng ký để bắt đầu sử dụng dịch vụ lưu trữ."
              : "Đăng nhập để tiếp tục quản lý tập tin của bạn."}
          </p>

          {serverError && <div className="auth-alert error">{serverError}</div>}

          <form onSubmit={submit} noValidate>
            {isRegister && (
              <label className="auth-field">
                <span>Tên người dùng</span>
                <input
                  type="text"
                  value={form.username}
                  onChange={update("username")}
                  placeholder="Nguyễn Văn A"
                  autoComplete="name"
                />
                {errors.username && <small className="field-error">{errors.username}</small>}
              </label>
            )}

            <label className="auth-field">
              <span>Email</span>
              <input
                type="email"
                value={form.email}
                onChange={update("email")}
                placeholder="you@example.com"
                autoComplete="email"
              />
              {errors.email && <small className="field-error">{errors.email}</small>}
            </label>

            <label className="auth-field">
              <span>Mật khẩu</span>
              <input
                type="password"
                value={form.password}
                onChange={update("password")}
                placeholder="Tối thiểu 8 ký tự"
                autoComplete={isRegister ? "new-password" : "current-password"}
              />
              {errors.password && <small className="field-error">{errors.password}</small>}
            </label>

            {isRegister && (
              <label className="auth-field">
                <span>Xác nhận mật khẩu</span>
                <input
                  type="password"
                  value={form.confirm_password}
                  onChange={update("confirm_password")}
                  placeholder="Nhập lại mật khẩu"
                  autoComplete="new-password"
                />
                {errors.confirm_password && (
                  <small className="field-error">{errors.confirm_password}</small>
                )}
              </label>
            )}

            <button type="submit" className="auth-submit" disabled={submitting}>
              {submitting
                ? "Đang xử lý..."
                : isRegister
                  ? "Đăng ký"
                  : "Đăng nhập"}
            </button>
          </form>

          <p className="auth-switch">
            {isRegister ? "Đã có tài khoản?" : "Chưa có tài khoản?"}{" "}
            <button
              type="button"
              onClick={() => switchMode(isRegister ? "login" : "register")}
            >
              {isRegister ? "Đăng nhập" : "Đăng ký ngay"}
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
