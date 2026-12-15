import { apiRequest, clearSession, getAccessToken, getRefreshToken, getStoredUser } from "./api.js";

export const ROLE_HOME_ROUTES = {
  super_admin: "../admin/index.html",
  hotel_manager: "../manager/index.html",
  receptionist: "../receptionist/index.html",
  customer: "../customer/index.html",
  housekeeping: "../housekeeping/index.html",
  restaurant: "../restaurant/index.html",
  accountant: "../accountant/index.html",
  maintenance: "../maintenance/index.html",
};

export function resolvePortalPath(user) {
  const roles = (user && user.roles) || [];
  for (const r of roles) {
    if (ROLE_HOME_ROUTES[r]) return ROLE_HOME_ROUTES[r];
  }
  return "../customer/index.html";
}

export async function requireAuth(allowedRoles = []) {
  const token = getAccessToken();
  if (!token) {
    window.location.href = "../auth/login.html";
    return null;
  }
  let user = getStoredUser();
  try {
    user = await apiRequest("/auth/me");
    localStorage.setItem("hotelx_user", JSON.stringify(user));
  } catch {
    clearSession();
    window.location.href = "../auth/login.html";
    return null;
  }

  if (allowedRoles.length > 0) {
    const roles = user.roles || [];
    const ok = roles.includes("super_admin") || roles.some((r) => allowedRoles.includes(r));
    if (!ok) {
      window.location.href = resolvePortalPath(user);
      return null;
    }
  }
  return user;
}

export async function logoutAndRedirect() {
  try {
    await apiRequest("/auth/logout", {
      method: "POST",
      body: JSON.stringify({ refresh_token: getRefreshToken() }),
    });
  } catch {
    // Ignore logout transport failures on stale tokens
  }
  clearSession();
  window.location.href = "../auth/login.html";
}
