import axios from "axios";

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

const TOKEN_STORAGE_KEY = "studlife_tokens";

export function getStoredTokens() {
  try {
    const raw = localStorage.getItem(TOKEN_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function setStoredTokens(tokens) {
  if (!tokens) {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    return;
  }
  localStorage.setItem(TOKEN_STORAGE_KEY, JSON.stringify(tokens));
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 25000,
});

apiClient.interceptors.request.use((config) => {
  const tokens = getStoredTokens();
  if (tokens && tokens.access) {
    config.headers.Authorization = `Bearer ${tokens.access}`;
  }
  return config;
});

let refreshPromise = null;

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && original && !original._retry) {
      const tokens = getStoredTokens();
      if (!tokens?.refresh) {
        return Promise.reject(error);
      }
      original._retry = true;
      try {
        if (!refreshPromise) {
          refreshPromise = axios
            .post(`${API_BASE_URL}/auth/refresh/`, { refresh: tokens.refresh })
            .then((res) => {
              const nextTokens = {
                access: res.data.access,
                refresh: res.data.refresh || tokens.refresh,
              };
              setStoredTokens(nextTokens);
              return nextTokens;
            })
            .finally(() => {
              refreshPromise = null;
            });
        }
        const newTokens = await refreshPromise;
        original.headers.Authorization = `Bearer ${newTokens.access}`;
        return apiClient(original);
      } catch (refreshErr) {
        setStoredTokens(null);
        window.dispatchEvent(new Event("studlife:session-expired"));
        return Promise.reject(refreshErr);
      }
    }
    return Promise.reject(error);
  }
);

export function extractErrorMessage(err, fallback = "Something went wrong. Please try again.") {
  const data = err?.response?.data;
  if (!data) return err?.message || fallback;
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail)) return data.detail.join(" ");
  if (data.fields && typeof data.fields === "object") {
    return Object.entries(data.fields)
      .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : v}`)
      .join(" | ");
  }
  return fallback;
}

export default apiClient;
