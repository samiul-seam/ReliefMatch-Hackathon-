const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || (import.meta.env.PROD ? "/api" : "http://127.0.0.1:8000/api");
const ACCESS_KEY = "reliefmatch.access";
const REFRESH_KEY = "reliefmatch.refresh";

export function saveTokens(tokens) {
  if (tokens.access) sessionStorage.setItem(ACCESS_KEY, tokens.access);
  if (tokens.refresh) sessionStorage.setItem(REFRESH_KEY, tokens.refresh);
}

export function clearTokens() {
  sessionStorage.removeItem(ACCESS_KEY);
  sessionStorage.removeItem(REFRESH_KEY);
}

async function readResponse(response) {
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = data.detail || Object.values(data).flat().join(" ") || `API request failed (${response.status})`;
    throw new Error(message);
  }
  return data;
}

export async function apiRequest(path, { method = "GET", body, auth = true, signal, retry = true } = {}) {
  const headers = { Accept: "application/json" };
  const multipart = typeof FormData !== "undefined" && body instanceof FormData;
  if (body !== undefined && !multipart) headers["Content-Type"] = "application/json";
  const access = auth ? sessionStorage.getItem(ACCESS_KEY) : null;
  if (access) headers.Authorization = `Bearer ${access}`;

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : multipart ? body : JSON.stringify(body),
    signal,
  });

  if (response.status === 401 && auth && retry) {
    const refresh = sessionStorage.getItem(REFRESH_KEY);
    if (refresh) {
      const renewed = await fetch(`${API_BASE_URL}/auth/token/refresh/`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ refresh }),
      });
      if (renewed.ok) {
        saveTokens(await renewed.json());
        return apiRequest(path, { method, body, auth, signal, retry: false });
      }
    }
    clearTokens();
  }

  return readResponse(response);
}

export const apiGet = (path, options = {}) => apiRequest(path, options);
export const apiPost = (path, body, options = {}) => apiRequest(path, { ...options, method: "POST", body });
export const apiPatch = (path, body, options = {}) => apiRequest(path, { ...options, method: "PATCH", body });
export const apiDelete = (path, options = {}) => apiRequest(path, { ...options, method: "DELETE" });
export { API_BASE_URL };
