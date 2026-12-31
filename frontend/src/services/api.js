const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/+$/, "");

export function getToken() {
  return localStorage.getItem("fixsense_token");
}

export function setToken(token) {
  if (token) {
    localStorage.setItem("fixsense_token", token);
  } else {
    localStorage.removeItem("fixsense_token");
  }
}

export async function apiRequest(path, options = {}) {
  const token = getToken();
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && !path.includes("/api/auth/login")) {
    setToken(null);
    localStorage.removeItem("fixsense_user");
    window.dispatchEvent(new Event("fixsense:unauthorized"));
  }

  const contentType = res.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await res.json()
    : await res.text();

  if (!res.ok) {
    const detail =
      typeof data === "object" && data !== null
        ? data.detail || data.message || JSON.stringify(data)
        : String(data || "Request failed");
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }

  return data;
}

export const api = {
  // Auth
  login: (email, password) =>
    apiRequest("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: () => apiRequest("/api/auth/me"),

  // Blocks
  listBlocks: () => apiRequest("/api/blocks"),
  createBlock: (payload) =>
    apiRequest("/api/blocks", { method: "POST", body: JSON.stringify(payload) }),

  // Users (manager only)
  listResidents: () => apiRequest("/api/users/residents"),
  createResident: (payload) =>
    apiRequest("/api/users/residents", { method: "POST", body: JSON.stringify(payload) }),
  listStaff: () => apiRequest("/api/users/staff"),
  createStaff: (payload) =>
    apiRequest("/api/users/staff", { method: "POST", body: JSON.stringify(payload) }),
  updateStaff: (id, payload) =>
    apiRequest(`/api/users/staff/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),

  // Complaints
  listComplaints: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") qs.append(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest(`/api/complaints${suffix}`);
  },
  getComplaint: (id) => apiRequest(`/api/complaints/${id}`),
  createComplaint: (payload) =>
    apiRequest("/api/complaints", { method: "POST", body: JSON.stringify(payload) }),
  assignComplaint: (id, payload) =>
    apiRequest(`/api/complaints/${id}/assign`, { method: "POST", body: JSON.stringify(payload) }),
  overrideCategory: (id, payload) =>
    apiRequest(`/api/complaints/${id}/category`, { method: "PATCH", body: JSON.stringify(payload) }),
  updateStatus: (id, payload) =>
    apiRequest(`/api/complaints/${id}/status`, { method: "PATCH", body: JSON.stringify(payload) }),
  reopenComplaint: (id, reason) =>
    apiRequest(`/api/complaints/${id}/reopen`, { method: "POST", body: JSON.stringify({ reason }) }),
  disputeComplaint: (id, reason) =>
    apiRequest(`/api/complaints/${id}/dispute`, { method: "POST", body: JSON.stringify({ reason }) }),
  resolveDispute: (id, note) =>
    apiRequest(`/api/complaints/${id}/resolve-dispute?note=${encodeURIComponent(note || "")}`, {
      method: "POST",
    }),

  // ML
  predict: (title, description) =>
    apiRequest("/api/ml/predict", { method: "POST", body: JSON.stringify({ title, description }) }),
  modelInfo: () => apiRequest("/api/ml/model-info"),
  evaluation: () => apiRequest("/api/ml/evaluation"),

  // Analytics
  managerAnalytics: () => apiRequest("/api/analytics/manager"),
  residentAnalytics: () => apiRequest("/api/analytics/resident"),
  staffAnalytics: () => apiRequest("/api/analytics/staff"),
  recurringAnalytics: (windowDays = 7, threshold = 0.28) =>
    apiRequest(`/api/analytics/recurring?window_days=${windowDays}&similarity_threshold=${threshold}`),

  // Notifications
  listNotifications: () => apiRequest("/api/notifications"),
  unreadCount: () => apiRequest("/api/notifications/unread-count"),
  markRead: (id) => apiRequest(`/api/notifications/${id}/read`, { method: "POST" }),
  markAllRead: () => apiRequest("/api/notifications/read-all", { method: "POST" }),
};
