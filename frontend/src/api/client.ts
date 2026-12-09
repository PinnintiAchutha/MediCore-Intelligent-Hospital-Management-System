import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";
const AI_BASE = import.meta.env.VITE_AI_API_BASE_URL || "/api/v1/ai";

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    "Content-Type": "application/json",
  },
});

export const aiApi = axios.create({
  baseURL: AI_BASE,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("medicore_access");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original?._retry) {
      original._retry = true;
      const refresh = localStorage.getItem("medicore_refresh");
      if (refresh) {
        try {
          const res = await axios.post(`${API_BASE}/auth/refresh/`, { refresh });
          localStorage.setItem("medicore_access", res.data.access);
          original.headers.Authorization = `Bearer ${res.data.access}`;
          return api(original);
        } catch {
          localStorage.removeItem("medicore_access");
          localStorage.removeItem("medicore_refresh");
          localStorage.removeItem("medicore_user");
        }
      }
    }
    return Promise.reject(error);
  }
);
