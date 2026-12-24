import { useCallback, useEffect, useMemo, useState } from "react";
import { AuthContext } from "./authContext";

const TOKEN_KEY = "cloudvault_token";
const USER_KEY = "cloudvault_user";

function readStoredUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || "null");
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState(readStoredUser);
  const [ready, setReady] = useState(false);

  const clearSession = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    setToken(null);
    setUser(null);
  }, []);

  // Kiểm tra token còn hợp lệ khi mở ứng dụng
  useEffect(() => {
    let cancelled = false;

    async function validate() {
      if (!token) {
        setReady(true);
        return;
      }

      try {
        const response = await fetch("/api/users/me", {
          headers: { Authorization: `Bearer ${token}` },
        });

        if (response.status === 401 || response.status === 403) {
          if (!cancelled) clearSession();
          return;
        }

        if (!response.ok) {
          // Lỗi 5xx (vd MySQL tạm tắt): giữ phiên hiện tại để không bị văng ra ngoài
          return;
        }

        const me = await response.json();
        if (!cancelled) {
          setUser(me);
          localStorage.setItem(USER_KEY, JSON.stringify(me));
        }
      } catch {
        // Backend không phản hồi: giữ nguyên phiên đã lưu
      } finally {
        if (!cancelled) setReady(true);
      }
    }

    validate();

    return () => {
      cancelled = true;
    };
  }, [token, clearSession]);

  const login = useCallback(async (email, password) => {
    const response = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });

    const result = await response.json().catch(() => ({}));

    if (!response.ok) {
      const detail = result.detail;
      throw new Error(
        typeof detail === "string"
          ? detail
          : "Đăng nhập thất bại, vui lòng kiểm tra lại thông tin"
      );
    }

    localStorage.setItem(TOKEN_KEY, result.access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(result.user));
    setToken(result.access_token);
    setUser(result.user);

    return result.user;
  }, []);

  const register = useCallback(async (payload) => {
    const response = await fetch("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const result = await response.json().catch(() => ({}));

    if (!response.ok) {
      const detail = result.detail;

      if (Array.isArray(detail) && detail.length) {
        // Lỗi validate của Pydantic
        throw new Error(detail[0].msg || "Dữ liệu không hợp lệ");
      }

      throw new Error(
        typeof detail === "string" ? detail : "Đăng ký thất bại"
      );
    }

    return result;
  }, []);

  const logout = useCallback(async () => {
    if (token) {
      // Không cần chờ kết quả: JWT là stateless
      fetch("/api/auth/logout", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      }).catch(() => {});
    }

    clearSession();
  }, [token, clearSession]);

  const value = useMemo(
    () => ({
      token,
      user,
      ready,
      isAuthenticated: Boolean(token && user),
      isAdmin: user?.role === "admin",
      login,
      register,
      logout,
    }),
    [token, user, ready, login, register, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
