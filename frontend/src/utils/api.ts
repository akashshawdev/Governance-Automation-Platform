import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: `${API_URL}/api/v1`,
  headers: { "Content-Type": "application/json" },
});

// Attach JWT token from localStorage on every request
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("access_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle 401 → redirect to login
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("access_token");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

// ── API methods ──────────────────────────────────────────────────────────────

export const authApi = {
  login: (email: string, password: string) =>
    api.post("/auth/token", new URLSearchParams({ username: email, password }), {
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
    }),
};

export const assetsApi = {
  list: (params?: Record<string, any>) => api.get("/assets", { params }),
  get: (id: string) => api.get(`/assets/${id}`),
  create: (data: any) => api.post("/assets", data),
  update: (id: string, data: any) => api.patch(`/assets/${id}`, data),
  validateMetadata: (id: string) => api.post(`/assets/${id}/validate-metadata`),
};

export const complianceApi = {
  scan: (assetId: string, data?: any) => api.post(`/compliance/scan/${assetId}`, data),
  results: (assetId: string) => api.get(`/compliance/results/${assetId}`),
  piiReport: () => api.get("/compliance/pii-report"),
};

export const policiesApi = {
  list: (activeOnly = true) => api.get("/policies", { params: { active_only: activeOnly } }),
  get: (id: string) => api.get(`/policies/${id}`),
  toggle: (id: string) => api.patch(`/policies/${id}/toggle`),
};

export const jobsApi = {
  list: () => api.get("/jobs"),
  trigger: (jobType: string) => api.post(`/jobs/trigger/${jobType}`),
};

export const reportsApi = {
  summary: () => api.get("/reports/summary"),
  assetsAtRisk: () => api.get("/reports/assets-at-risk"),
};

export default api;
