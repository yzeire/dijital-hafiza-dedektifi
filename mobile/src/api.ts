import { Capacitor } from "@capacitor/core";
import type { MemoryItem, OcrInfo, SearchHit, StatsResponse, TagCount, UserProfile } from "./types";

const TOKEN_KEY = "dhd_auth_token";
const API_BASE_KEY = "dhd_api_base_url";

export function getApiBase(): string {
  const saved = localStorage.getItem(API_BASE_KEY);
  if (saved !== null && saved.trim() !== "") {
    return saved.trim().replace(/\/+$/, "");
  }
  if (Capacitor.isNativePlatform()) {
    return "http://10.0.2.2:8000";
  }
  return "";
}

export function setApiBase(url: string): void {
  const clean = url.trim().replace(/\/+$/, "");
  if (!clean) {
    localStorage.removeItem(API_BASE_KEY);
  } else {
    localStorage.setItem(API_BASE_KEY, clean);
  }
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export function buildMediaUrl(path: string | null): string | null {
  if (!path) return null;
  const base = getApiBase();
  const tok = getToken();
  const sep = path.includes("?") ? "&" : "?";
  return `${base}${path}${tok ? `${sep}token=${encodeURIComponent(tok)}` : ""}`;
}

async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers || {});
  const tok = getToken();
  if (tok) {
    headers.set("Authorization", `Bearer ${tok}`);
  }
  if (!(init.body instanceof FormData) && !headers.has("Content-Type") && init.body) {
    headers.set("Content-Type", "application/json");
  }

  let resp: Response;
  try {
    resp = await fetch(`${getApiBase()}${path}`, { ...init, headers });
  } catch {
    throw new Error(
      "Sunucuya ulaşılamadı. Profilim veya Giriş ekranından sunucu adresini kontrol edin."
    );
  }

  if (resp.status === 401) {
    setToken(null);
    const body = await resp.json().catch(() => ({}));
    throw new Error(body.detail || "Oturum süresi doldu, lütfen tekrar giriş yapın.");
  }

  if (!resp.ok) {
    const body = await resp.json().catch(() => ({}));
    throw new Error(body.detail || `İstek başarısız (${resp.status})`);
  }
  return (await resp.json()) as T;
}

export const api = {
  health: () => apiRequest<{ status: string; mode: string; model_status: string }>("/api/health"),

  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    password_confirm: string;
    device_label: string;
  }) =>
    apiRequest<{ token: string; user: UserProfile; expires_at: string }>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string; device_label: string }) =>
    apiRequest<{ token: string; user: UserProfile; expires_at: string }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  logout: () => apiRequest<{ message: string }>("/api/auth/logout", { method: "POST" }),

  forgotPassword: (email: string) =>
    apiRequest<{ supported: boolean; message: string }>("/api/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
    }),

  me: () => apiRequest<{ user: UserProfile }>("/api/auth/me"),

  updateProfile: (full_name: string) =>
    apiRequest<{ user: UserProfile }>("/api/auth/profile", {
      method: "PUT",
      body: JSON.stringify({ full_name }),
    }),

  changePassword: (payload: {
    current_password: string;
    new_password: string;
    new_password_confirm: string;
  }) =>
    apiRequest<{ message: string }>("/api/auth/password", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  deleteAccount: (password: string) =>
    apiRequest<{ message: string }>("/api/auth/account", {
      method: "DELETE",
      body: JSON.stringify({ password }),
    }),

  updatePreferences: (payload: { theme_mode: string; bg_type: string; bg_value: string }) =>
    apiRequest<{ user: UserProfile }>("/api/preferences", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  uploadBackground: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return apiRequest<{ user: UserProfile; custom_bg_url: string }>(
      "/api/preferences/background-image",
      { method: "POST", body: fd }
    );
  },

  stats: () => apiRequest<StatsResponse>("/api/stats"),
  tags: () => apiRequest<{ tags: TagCount[] }>("/api/tags"),

  listItems: (params?: { item_type?: string; tag?: string; limit?: number; offset?: number }) => {
    const qs = new URLSearchParams();
    if (params?.item_type) qs.set("item_type", params.item_type);
    if (params?.tag) qs.set("tag", params.tag);
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.offset) qs.set("offset", String(params.offset));
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest<{ total: number; items: MemoryItem[] }>(`/api/items${suffix}`);
  },

  createNote: (payload: {
    title: string;
    content_text: string;
    user_note: string;
    tags: string[];
  }) =>
    apiRequest<{ item: MemoryItem }>("/api/items/note", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  createLink: (payload: {
    title: string;
    source_url: string;
    content_text: string;
    user_note: string;
    tags: string[];
  }) =>
    apiRequest<{ item: MemoryItem }>("/api/items/link", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  linkPreview: (url: string) =>
    apiRequest<{
      ok: boolean;
      title: string;
      description: string;
      final_url: string;
      error: string | null;
    }>("/api/link/preview", {
      method: "POST",
      body: JSON.stringify({ url }),
    }),

  ocrPreview: (file: File, engine = "easyocr") => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("engine", engine);
    return apiRequest<{ ocr: OcrInfo }>("/api/ocr/preview", {
      method: "POST",
      body: fd,
    });
  },

  createScreenshot: (payload: {
    file: File;
    title: string;
    user_note: string;
    tags: string;
    ocr_text_override?: string;
  }) => {
    const fd = new FormData();
    fd.append("file", payload.file);
    fd.append("title", payload.title);
    fd.append("user_note", payload.user_note);
    fd.append("tags", payload.tags);
    if (payload.ocr_text_override !== undefined) {
      fd.append("ocr_text_override", payload.ocr_text_override);
    }
    return apiRequest<{ item: MemoryItem }>("/api/items/screenshot", {
      method: "POST",
      body: fd,
    });
  },

  createDrawing: (payload: {
    title: string;
    image_data_url: string;
    user_note: string;
    tags: string[];
  }) =>
    apiRequest<{ item: MemoryItem }>("/api/items/drawing", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateItem: (
    id: number,
    payload: {
      title: string;
      content_text: string;
      user_note: string;
      record_date: string;
      tags: string[];
      ocr_text?: string | null;
    }
  ) =>
    apiRequest<{ item: MemoryItem }>(`/api/items/${id}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  deleteItem: (id: number) =>
    apiRequest<{ deleted: boolean; id: number }>(`/api/items/${id}`, { method: "DELETE" }),

  deleteAllItems: () =>
    apiRequest<{ deleted_count: number }>("/api/items", { method: "DELETE" }),

  search: (payload: {
    query: string;
    types?: string[];
    tags?: string[];
    date_from?: string | null;
    date_to?: string | null;
    mode?: string;
    k?: number;
  }) =>
    apiRequest<{ mode: string; total: number; hits: SearchHit[] }>("/api/search", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  downloadExport: async (kind: "json" | "zip") => {
    const tok = getToken();
    const resp = await fetch(`${getApiBase()}/api/export/${kind}`, {
      headers: tok ? { Authorization: `Bearer ${tok}` } : {},
    });
    if (!resp.ok) throw new Error("Dışa aktarma başarısız oldu.");
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `dijital-hafiza-${new Date().toISOString().slice(0, 10)}.${kind}`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  },
};
