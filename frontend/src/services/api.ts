import type {
  IngestResponse,
  Analysis,
  ChatResponse,
  ComparisonResponse,
  HistoryItem,
  DocumentListItem,
  User,
  OAuthProvider,
  DecisionBrief,
  PriorityLens,
  LensPriority,
  RightsFramework,
  ReportFormat,
  ReportPreferences,
  ReceiptVerification,
  ShareLink,
  SharedReport,
  Watch,
  WatchEvent,
  WatchNotificationPreference,
} from "@/types";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000/api";
const API_ROOT = API_BASE.replace(/\/api\/?$/, "");
const AUTH_BASE = `${API_ROOT}/auth`;
const TOKEN_KEY = "clauseclear.token";

export function getAuthToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setAuthToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // Storage may be unavailable (private mode); auth will be session-only.
  }
}

class ApiError extends Error {
  status: number;
  code: string;
  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(
  input: string,
  init?: RequestInit,
  base: string = API_BASE
): Promise<T> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 30000);

  try {
    const headers: Record<string, string> = {
      ...((init?.headers as Record<string, string> | undefined) || {}),
    };
    if (!(init?.body instanceof FormData) && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    const token = getAuthToken();
    if (token && !headers["Authorization"]) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const res = await fetch(`${base}${input}`, {
      ...init,
      signal: controller.signal,
      headers,
    });

    if (!res.ok) {
      let detail = `Request failed (${res.status})`;
      let code = "error";
      try {
        const body = await res.json();
        detail = body.error?.message || body.detail || detail;
        code = body.error?.code || code;
      } catch {
        // ignore
      }
      throw new ApiError(res.status, code, detail);
    }

    if (res.status === 204) return undefined as T;
    return res.json();
  } finally {
    clearTimeout(timeoutId);
  }
}

interface TokenResponse {
  access_token: string;
  token_type: string;
}

export const api = {
  health: () => request<{ status: string }>("/health"),

  // Auth
  register: (email: string, password: string, username?: string) =>
    request<User>(
      "/register",
      {
        method: "POST",
        body: JSON.stringify({ email, password, username: username || null }),
      },
      AUTH_BASE
    ),

  login: async (email: string, password: string) => {
    const data = await request<TokenResponse>(
      "/login",
      {
        method: "POST",
        body: JSON.stringify({ email, password }),
      },
      AUTH_BASE
    );
    setAuthToken(data.access_token);
    return data;
  },

  me: () => request<User>("/me", {}, AUTH_BASE),

  providers: () => request<OAuthProvider[]>("/providers", {}, AUTH_BASE),

  oauthUrl: (provider: string) => `${AUTH_BASE}/oauth/${provider}`,

  logout: async () => {
    setAuthToken(null);
    try {
      await request<{ message: string }>("/logout", { method: "POST" }, AUTH_BASE);
    } catch {
      // Stateless logout: clearing the local token is sufficient.
    }
  },

  // Ingestion & analysis
  ingestUrl: (url: string) =>
    request<IngestResponse>("/ingest/url", {
      method: "POST",
      body: JSON.stringify({ url }),
    }),

  ingestFile: (file: File, ocrLanguage: string = "eng") => {
    const form = new FormData();
    form.append("file", file);
    form.append("ocr_language", ocrLanguage);
    return request<IngestResponse>("/ingest/file", {
      method: "POST",
      body: form,
    });
  },

  ingestText: (text: string) => {
    const form = new FormData();
    form.append("text", text);
    return request<IngestResponse>("/ingest/text", {
      method: "POST",
      body: form,
    });
  },

  analyze: (documentId: number, explanationLevel: "simple" | "standard" | "detailed" = "standard") =>
    request<Analysis>("/analyze", {
      method: "POST",
      body: JSON.stringify({ document_id: documentId, explanation_level: explanationLevel }),
    }),

  getAnalysis: (analysisId: number) =>
    request<Analysis>(`/analysis/${analysisId}`),

  getDocumentAnalysis: (documentId: number) =>
    request<Analysis>(`/documents/${documentId}/analysis`),

  getClause: (clauseId: number) =>
    request<any>(`/clauses/${clauseId}`),

  getBrief: (analysisId: number) =>
    request<DecisionBrief>(`/analysis/${analysisId}/brief`),

  getReportPreferences: () => request<ReportPreferences>("/preferences/report"),

  updateReportPreferences: (preferences: {
    default_format: ReportFormat;
    rights_framework: RightsFramework | null;
    lens_priorities: LensPriority[];
  }) =>
    request<ReportPreferences>("/preferences/report", {
      method: "PUT",
      body: JSON.stringify(preferences),
    }),

  downloadReport: async (analysisId: number, format: "pdf" | "txt" | "json" = "pdf") => {
    const token = getAuthToken();
    const res = await fetch(`${API_BASE}/report/${analysisId}/${format}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    if (!res.ok) {
      throw new Error(`Report export failed (${res.status})`);
    }
    return res;
  },

  rightsLetter: (analysisId: number, framework: RightsFramework, details?: { name?: string; email?: string; company?: string }) => {
    const qs = new URLSearchParams({ framework });
    if (details?.name) qs.set("name", details.name);
    if (details?.email) qs.set("email", details.email);
    if (details?.company) qs.set("company", details.company);
    return request<{ framework: string; subject: string; body: string; filename: string; disclaimer: string }>(
      `/analysis/${analysisId}/rights-letter?${qs.toString()}`
    );
  },

  downloadRightsLetter: async (
    analysisId: number,
    framework: RightsFramework,
    details?: { name?: string; email?: string; company?: string }
  ) => {
    const token = getAuthToken();
    const qs = new URLSearchParams({ framework, download: "true" });
    if (details?.name) qs.set("name", details.name);
    if (details?.email) qs.set("email", details.email);
    if (details?.company) qs.set("company", details.company);
    const res = await fetch(`${API_BASE}/analysis/${analysisId}/rights-letter?${qs.toString()}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    if (!res.ok) throw new Error(`Letter export failed (${res.status})`);
    return res;
  },

  negotiationLetter: (analysisId: number, details?: { name?: string; email?: string; company?: string }) => {
    const qs = new URLSearchParams();
    if (details?.name) qs.set("name", details.name);
    if (details?.email) qs.set("email", details.email);
    if (details?.company) qs.set("company", details.company);
    return request<{ framework: string; subject: string; body: string; filename: string; disclaimer: string }>(
      `/analysis/${analysisId}/negotiation-letter?${qs.toString()}`
    );
  },

  downloadNegotiationLetter: async (
    analysisId: number,
    details?: { name?: string; email?: string; company?: string }
  ) => {
    const token = getAuthToken();
    const qs = new URLSearchParams({ download: "true" });
    if (details?.name) qs.set("name", details.name);
    if (details?.email) qs.set("email", details.email);
    if (details?.company) qs.set("company", details.company);
    const res = await fetch(`${API_BASE}/analysis/${analysisId}/negotiation-letter?${qs.toString()}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    if (!res.ok) throw new Error(`Letter export failed (${res.status})`);
    return res;
  },

  downloadDeadlines: async (analysisId: number) => {
    const token = getAuthToken();
    const res = await fetch(`${API_BASE}/analysis/${analysisId}/deadlines.ics`, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    if (!res.ok) throw new Error(`Calendar export failed (${res.status})`);
    return res;
  },

  getLens: (analysisId: number, priorities: string[]) =>
    request<PriorityLens>(
      `/analysis/${analysisId}/lens?priorities=${encodeURIComponent(priorities.join(","))}`
    ),

  downloadReceipt: async (analysisId: number) => {
    const token = getAuthToken();
    const res = await fetch(`${API_BASE}/analysis/${analysisId}/receipt?download=true`, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    if (!res.ok) throw new Error(`Receipt download failed (${res.status})`);
    return res;
  },

  verifyReceipt: (receipt: unknown) =>
    request<ReceiptVerification>("/receipts/verify", {
      method: "POST",
      body: JSON.stringify({ receipt }),
    }),

  // Share links
  createShare: (analysisId: number, expiresInDays = 30) =>
    request<ShareLink>(`/analysis/${analysisId}/share`, {
      method: "POST",
      body: JSON.stringify({ expires_in_days: expiresInDays }),
    }),

  listShares: (analysisId: number) =>
    request<ShareLink[]>(`/analysis/${analysisId}/shares`),

  revokeShare: (token: string) =>
    request<{ ok: boolean }>(`/shares/${token}`, { method: "DELETE" }),

  getSharedReport: (token: string) =>
    request<SharedReport>(`/shared/${token}`),

  shareBadgeUrl: (token: string) => `${API_BASE}/shared/${token}/badge.svg`,

  // Watchlist
  createWatch: (url: string, label?: string, checkIntervalDays = 7) =>
    request<Watch>("/watches", {
      method: "POST",
      body: JSON.stringify({ url, label, check_interval_days: checkIntervalDays }),
    }),

  listWatches: () => request<Watch[]>("/watches"),

  getWatch: (watchId: number) => request<Watch>(`/watches/${watchId}`),

  updateWatch: (watchId: number, changes: { label?: string; check_interval_days?: number; is_active?: boolean }) =>
    request<Watch>(`/watches/${watchId}`, {
      method: "PATCH",
      body: JSON.stringify(changes),
    }),

  deleteWatch: (watchId: number) =>
    request<{ ok: boolean }>(`/watches/${watchId}`, { method: "DELETE" }),

  checkWatch: (watchId: number) =>
    request<{ watch: Watch; event: WatchEvent | null; changed: boolean; comparison: any }>(
      `/watches/${watchId}/check`,
      { method: "POST" }
    ),

  checkAllWatches: (dueOnly = true) =>
    request<Array<{ watch: Watch; event: WatchEvent | null; changed: boolean; comparison: any }>>(
      `/watches/check-all?due_only=${dueOnly}`,
      { method: "POST" }
    ),

  watchEvents: (watchId: number) => request<WatchEvent[]>(`/watches/${watchId}/events`),

  markWatchEventsSeen: (watchId: number) =>
    request<{ ok: boolean; marked: number }>(`/watches/${watchId}/events/seen`, { method: "POST" }),

  unreadWatchCount: () => request<{ count: number }>("/watches/unread-count"),

  watchNotifications: () =>
    request<WatchNotificationPreference>("/watches/notifications"),

  setWatchNotifications: (enabled: boolean) =>
    request<WatchNotificationPreference>("/watches/notifications", {
      method: "PATCH",
      body: JSON.stringify({ enabled }),
    }),

  chat: (analysisId: number, question: string) =>
    request<ChatResponse>("/chat", {
      method: "POST",
      body: JSON.stringify({ analysis_id: analysisId, question }),
    }),

  compare: (analysisIdA: number, analysisIdB: number) =>
    request<ComparisonResponse>("/compare", {
      method: "POST",
      body: JSON.stringify({ analysis_id_a: analysisIdA, analysis_id_b: analysisIdB }),
    }),

  history: () => request<HistoryItem[]>("/history"),

  deleteAnalysis: (analysisId: number) =>
    request<{ ok: boolean }>(`/history/${analysisId}`, {
      method: "DELETE",
    }),

  listDocuments: (params?: {
    page?: number;
    page_size?: number;
    status?: string;
    source_type?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.page_size) qs.set("page_size", String(params.page_size));
    if (params?.status) qs.set("status", params.status);
    if (params?.source_type) qs.set("source_type", params.source_type);
    return request<{
      items: DocumentListItem[];
      total: number;
      page: number;
      page_size: number;
      pages: number;
    }>(`/documents?${qs.toString()}`);
  },

  deleteDocument: (documentId: number) =>
    request<{ ok: boolean }>(`/documents/${documentId}`, {
      method: "DELETE",
    }),

  exportDocument: (documentId: number, format: "txt" | "json" | "pdf" = "json") => {
    const token = getAuthToken();
    return fetch(`${API_BASE}/documents/${documentId}/export?format=${format}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
  },
};

export { ApiError };
