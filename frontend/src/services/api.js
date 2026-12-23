const BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: {
      ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      message = errData.detail || errData.message || message;
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(message);
  }

  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    return res.json();
  }
  return res;
}

export const api = {
  getSystemStatus: () => request("/api/system/status"),
  updateGeminiSettings: (data) =>
    request("/api/settings/gemini", { method: "POST", body: JSON.stringify(data) }),
  testGeminiSettings: () => request("/api/settings/gemini/test", { method: "POST" }),
  getWeights: () => request("/api/settings/weights"),
  updateWeights: (data) =>
    request("/api/settings/weights", { method: "PUT", body: JSON.stringify(data) }),

  listCompanies: () => request("/api/companies"),
  createCompany: (data) =>
    request("/api/companies", { method: "POST", body: JSON.stringify(data) }),
  deleteCompany: (id) => request(`/api/companies/${id}`, { method: "DELETE" }),
  triggerResearch: (id) => request(`/api/companies/${id}/research`, { method: "POST" }),
  updateContext: (id, data) =>
    request(`/api/companies/${id}/context`, { method: "PATCH", body: JSON.stringify(data) }),

  getOverview: (id) => request(`/api/companies/${id}/overview`),
  getProfile: (id) => request(`/api/companies/${id}/profile`),
  updateProfile: (id, data) =>
    request(`/api/companies/${id}/profile`, { method: "PUT", body: JSON.stringify(data) }),
  syncProfileFromInterview: (id) =>
    request(`/api/companies/${id}/profile/sync-interview`, { method: "POST" }),

  getInterview: (id) => request(`/api/companies/${id}/interview`),
  submitInterviewAnswer: (id, data) =>
    request(`/api/companies/${id}/interview/answer`, { method: "POST", body: JSON.stringify(data) }),

  listCompetitors: (id) => request(`/api/companies/${id}/competitors`),
  createCompetitor: (id, data) =>
    request(`/api/companies/${id}/competitors`, { method: "POST", body: JSON.stringify(data) }),
  deleteCompetitor: (competitorId) =>
    request(`/api/competitors/${competitorId}`, { method: "DELETE" }),

  listSources: (id, category = "ALL") =>
    request(`/api/companies/${id}/sources${category && category !== "ALL" ? `?category=${category}` : ""}`),
  createSource: (id, data) =>
    request(`/api/companies/${id}/sources`, { method: "POST", body: JSON.stringify(data) }),
  setSourceApproval: (sourceId, data) =>
    request(`/api/sources/${sourceId}/approval`, { method: "PATCH", body: JSON.stringify(data) }),
  checkSourceHealth: (sourceId) =>
    request(`/api/sources/${sourceId}/health`, { method: "POST" }),
  getSourceHistory: (sourceId) => request(`/api/sources/${sourceId}/history`),
  deleteSource: (sourceId) => request(`/api/sources/${sourceId}`, { method: "DELETE" }),

  uploadInternalDoc: (id, file) => {
    const fd = new FormData();
    fd.append("file", file);
    return request(`/api/companies/${id}/internal-upload`, { method: "POST", body: fd });
  },
  listInternalDocs: (id) => request(`/api/companies/${id}/documents`),

  triggerCrawl: (id, payload = { max_sources: 20 }) =>
    request(`/api/companies/${id}/crawl`, { method: "POST", body: JSON.stringify(payload) }),
  listSignals: (id, { category = "ALL", priority = "ALL", polarity = "ALL", search = "" } = {}) => {
    const params = new URLSearchParams();
    if (category && category !== "ALL") params.set("category", category);
    if (priority && priority !== "ALL") params.set("priority", priority);
    if (polarity && polarity !== "ALL") params.set("polarity", polarity);
    if (search && search.trim()) params.set("search", search.trim());
    const qs = params.toString();
    return request(`/api/companies/${id}/signals${qs ? `?${qs}` : ""}`);
  },

  generateBrief: (id, periodLabel = "") =>
    request(
      `/api/companies/${id}/briefs/generate${periodLabel ? `?period_label=${encodeURIComponent(periodLabel)}` : ""}`,
      { method: "POST" }
    ),
  listBriefs: (id) => request(`/api/companies/${id}/briefs`),
  getBriefPdfUrl: (briefId) => `${BASE_URL}/api/briefs/${briefId}/pdf`,
  updateActionStatus: (actionId, status) =>
    request(`/api/actions/${actionId}`, { method: "PATCH", body: JSON.stringify({ status }) }),

  triggerCompanyAudit: (id) => request(`/api/companies/${id}/audit`, { method: "POST" }),
  listHealthReports: (id) => request(`/api/companies/${id}/health-reports`),
  runWeeklyAutomation: (companyId = null) =>
    request(`/api/automation/weekly-run${companyId ? `?company_id=${companyId}` : ""}`, { method: "POST" }),
  runMonthlyAutomation: (companyId = null) =>
    request(`/api/automation/monthly-audit${companyId ? `?company_id=${companyId}` : ""}`, { method: "POST" }),
  configureScheduler: (data) =>
    request("/api/automation/configure", { method: "POST", body: JSON.stringify(data) }),
  getAuditLogs: (companyId = null) =>
    request(`/api/audit-logs${companyId ? `?company_id=${companyId}` : ""}`),
};
