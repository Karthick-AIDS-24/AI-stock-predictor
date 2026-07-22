import axios from "axios";
import Cookies from "js-cookie";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export const api = axios.create({ baseURL: API_URL });

api.interceptors.request.use((config) => {
  const token = Cookies.get("mm_token");
  if (token) {
    config.headers = config.headers || {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export type StockQuote = {
  symbol: string;
  company_name?: string;
  sector?: string;
  current_price: number;
  change: number;
  pct_change: number;
  volume: number;
  relative_volume?: number;
  ai_direction?: string;
  ai_confidence?: number;
  recommendation?: string;
  ai_reason?: string;
  risk_level?: string;
};

export const marketApi = {
  overview: () => api.get("/market/overview").then((r) => r.data),
  stocks: () => api.get<StockQuote[]>("/stocks").then((r) => r.data),
  screener: (params: Record<string, any>) => api.get<StockQuote[]>("/stocks/screener", { params }).then((r) => r.data),
  gainers: () => api.get<StockQuote[]>("/stocks/gainers").then((r) => r.data),
  losers: () => api.get<StockQuote[]>("/stocks/losers").then((r) => r.data),
  stockDetail: (symbol: string) => api.get(`/stocks/${symbol}`).then((r) => r.data),
  tomorrowPredictions: () => api.get("/predictions/tomorrow").then((r) => r.data),
  accuracyDashboard: () => api.get("/predictions/accuracy/dashboard").then((r) => r.data),
  dailyReport: () => api.get("/reports/daily").then((r) => r.data),
  watchlist: () => api.get("/watchlist").then((r) => r.data),
  addWatchlist: (symbol: string) => api.post("/watchlist", { symbol }),
  removeWatchlist: (symbol: string) => api.delete(`/watchlist/${symbol}`),
};

export const authApi = {
  login: (email: string, password: string) => api.post("/auth/login", { email, password }).then((r) => r.data),
  register: (email: string, password: string, full_name?: string) =>
    api.post("/auth/register", { email, password, full_name }).then((r) => r.data),
  forgotPassword: (email: string) => api.post("/auth/forgot-password", { email }).then((r) => r.data),
  resetPassword: (token: string, new_password: string) =>
    api.post("/auth/reset-password", { token, new_password }).then((r) => r.data),
};
