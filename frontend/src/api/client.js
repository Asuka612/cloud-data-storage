import { getErrorMessage } from "../utils";

// Bỏ các tham số rỗng để backend dùng giá trị mặc định
function buildQueryString(query = {}) {
  const params = new URLSearchParams();

  for (const [key, value] of Object.entries(query)) {
    if (value === undefined || value === null || value === "") continue;
    params.set(key, String(value));
  }

  const text = params.toString();
  return text ? `?${text}` : "";
}

/**
 * Tạo hàm request gắn với apiFetch (đã có token).
 * Trả về JSON khi thành công, ném Error với thông điệp từ backend khi thất bại.
 */
export function createRequest(apiFetch) {
  return async function request(method, path, { query, body } = {}) {
    const options = { method };

    if (body !== undefined) {
      options.headers = { "Content-Type": "application/json" };
      options.body = JSON.stringify(body);
    }

    const response = await apiFetch(`${path}${buildQueryString(query)}`, options);

    if (!response.ok) {
      throw new Error(await getErrorMessage(response));
    }

    return response.status === 204 ? null : response.json();
  };
}
