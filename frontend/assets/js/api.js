const DEFAULT_API_BASE = window.location.protocol.startsWith("http")
  ? "/api/v1"
  : "http://127.0.0.1:8000/api/v1";

export const API_BASE = window.HOTELX_API_BASE || DEFAULT_API_BASE;

const ACCESS_KEY = "hotelx_access_token";
const REFRESH_KEY = "hotelx_refresh_token";
const USER_KEY = "hotelx_user";

export function getAccessToken() {
  return localStorage.getItem(ACCESS_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY);
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveSession(tokenPayload) {
  localStorage.setItem(ACCESS_KEY, tokenPayload.access_token);
  localStorage.setItem(REFRESH_KEY, tokenPayload.refresh_token);
  localStorage.setItem(USER_KEY, JSON.stringify(tokenPayload.user));
}

export function clearSession() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
  localStorage.removeItem(USER_KEY);
}

async function tryRefreshSession() {
  const refresh = getRefreshToken();
  if (!refresh) return false;
  try {
    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refresh }),
    });
    if (!res.ok) return false;
    const data = await res.json();
    saveSession(data);
    return true;
  } catch {
    return false;
  }
}

export async function apiRequest(path, options = {}, retryOnAuth = true) {
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const token = getAccessToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const fetchOptions = { ...options, headers };
  if (fetchOptions.body && typeof fetchOptions.body !== "string" && !(fetchOptions.body instanceof FormData)) {
    fetchOptions.body = JSON.stringify(fetchOptions.body);
  }
  const response = await fetch(`${API_BASE}${path}`, fetchOptions);

  if (response.status === 401 && retryOnAuth && getRefreshToken()) {
    const refreshed = await tryRefreshSession();
    if (refreshed) {
      return apiRequest(path, options, false);
    }
    clearSession();
  }

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const msg =
      (data && data.error && data.error.message) ||
      (data && data.detail) ||
      `Request failed (${response.status})`;
    const err = new Error(msg);
    err.status = response.status;
    err.payload = data;
    throw err;
  }
  return data;
}
