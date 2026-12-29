import { createContext, useCallback, useContext } from "react";
import { apiUrl } from "./api";

export const AuthContext = createContext(null);

export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth phải dùng bên trong AuthProvider");
  }

  return context;
}

// Hàm fetch có gắn token, dùng chung cho mọi trang
export function useApiFetch() {
  const { token, logout } = useAuth();

  return useCallback(
    async (url, options = {}) => {
      const headers = new Headers(options.headers || {});

      if (token) {
        headers.set("Authorization", `Bearer ${token}`);
      }

      const response = await fetch(apiUrl(url), { ...options, headers });

      if (response.status === 401) {
        logout();
        throw new Error("Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại");
      }

      return response;
    },
    [token, logout]
  );
}
