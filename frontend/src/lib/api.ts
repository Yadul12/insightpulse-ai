import type {
  AnalyticsResponse,
  CopilotStructuredAnswer,
  GlobalFilters,
  PaginatedReviewsResponse,
} from "../types/api";

const API_BASE = "/api/v1";

function buildQueryString(params: Record<string, any>): string {
  const searchParams = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "" && v !== "All") {
      searchParams.set(k, String(v));
    }
  }
  const qs = searchParams.toString();
  return qs ? `?${qs}` : "";
}

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let errDetail = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      errDetail = data.detail || data.message || errDetail;
    } catch {
      // ignore json parse failure
    }
    throw new Error(errDetail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getHealth: () => fetchJson<any>(`${API_BASE}/health`),

  getFilterMetadata: () => fetchJson<any>(`${API_BASE}/filters/metadata`),

  getAnalytics: (filters: Partial<GlobalFilters>) =>
    fetchJson<AnalyticsResponse>(`${API_BASE}/reviews/analytics${buildQueryString(filters)}`),

  getReviews: (
    params: Partial<GlobalFilters> & {
      page?: number;
      page_size?: number;
      topic_code?: string;
      is_issue_only?: boolean;
      review_ids?: string;
    },
  ) => fetchJson<PaginatedReviewsResponse>(`${API_BASE}/reviews${buildQueryString(params)}`),

  getProducts: (filters?: { brand?: string; category?: string }) =>
    fetchJson<{ items: any[]; total: number }>(
      `${API_BASE}/products${buildQueryString(filters || {})}`,
    ),

  getProductDetail: (productId: string) =>
    fetchJson<any>(`${API_BASE}/products/${encodeURIComponent(productId)}`),

  getTopics: (filters: Partial<GlobalFilters>) =>
    fetchJson<{ topics: any[]; total_reviews_in_scope: number }>(
      `${API_BASE}/topics${buildQueryString(filters)}`,
    ),

  updateTopicDefinition: (topicCode: string, payload: any) =>
    fetchJson<any>(`${API_BASE}/topics/definitions/${encodeURIComponent(topicCode)}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  getInsights: (params?: { severity?: string; insight_type?: string; refresh?: boolean }) =>
    fetchJson<{
      insights: any[];
      product_satisfaction_ranking: any[];
      competitor_comparisons: any[];
    }>(`${API_BASE}/insights${buildQueryString(params || {})}`),

  queryCopilot: (payload: {
    query: string;
    session_id?: string;
    prompt_version_tag?: string;
    provider_mode?: string;
    top_k?: number;
    filters?: Record<string, any>;
  }) =>
    fetchJson<CopilotStructuredAnswer>(`${API_BASE}/copilot/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  getCopilotSessions: () => fetchJson<{ sessions: any[] }>(`${API_BASE}/copilot/sessions`),

  uploadReviews: async (
    file: File,
    columnMapping: Record<string, string>,
    dryRun: boolean,
    aiMode: string = "demo",
  ) => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("column_mapping_json", JSON.stringify(columnMapping));
    formData.append("dry_run", String(dryRun));
    formData.append("ai_mode", aiMode);
    return fetchJson<any>(`${API_BASE}/reviews/import`, {
      method: "POST",
      body: formData,
    });
  },

  getImportHistory: () => fetchJson<{ imports: any[] }>(`${API_BASE}/reviews/imports`),

  getEvaluations: () =>
    fetchJson<{ datasets: any[]; prompt_versions: any[]; runs: any[] }>(`${API_BASE}/evaluations`),

  runEvaluation: (payload: {
    dataset_version: string;
    prompt_version_tag: string;
    provider_mode: string;
  }) =>
    fetchJson<any>(`${API_BASE}/evaluations/run`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  getPdfReportUrl: (filters: Partial<GlobalFilters>) =>
    `${API_BASE}/reports/pdf${buildQueryString({
      brand: filters.brand,
      category: filters.category,
    })}`,

  getCsvExportUrl: (filters: Partial<GlobalFilters>, limit = 2000) =>
    `${API_BASE}/reports/csv${buildQueryString({
      brand: filters.brand,
      product_id: filters.product_id,
      category: filters.category,
      platform: filters.platform,
      sentiment: filters.sentiment,
      limit,
    })}`,
};
