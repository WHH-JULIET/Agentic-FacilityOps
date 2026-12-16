import axios, { AxiosError } from "axios";

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8001").replace(
  /\/$/,
  "",
);

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: { Accept: "application/json" },
});

export type QueryParams = {
  skip?: number;
  limit?: number;
  start_date?: string;
  end_date?: string;
};

export type AgentChatRequest = {
  message: string;
  conversation_id?: string;
};

export type AgentEvidence = unknown;

export type AgentChatResponse = {
  conversation_id: string;
  answer: string;
  intent: string;
  evidence: AgentEvidence[];
  data: Record<string, unknown>;
  provider: string;
};

export type AgentHealthResponse = {
  initialized: boolean;
  llm_configured: boolean;
  provider?: string;
  model?: string;
  status?: string;
  [key: string]: unknown;
};

export type Recommendation = {
  id: string;
  category: string;
  priority: string;
  title: string;
  description: string;
  suggested_actions: string[];
  evidence: Record<string, unknown>;
};

export type RecommendationsResponse = {
  generated_at: string;
  dataset_scope: string;
  readings_analyzed: number;
  anomalies_analyzed: number;
  total: number;
  recommendations: Recommendation[];
};

export const api = {
  health: () => apiClient.get("/api/health").then((response) => response.data),
  summary: () => apiClient.get("/api/dashboard/summary").then((response) => response.data),
  readings: (params: QueryParams) =>
    apiClient.get("/api/energy/readings", { params }).then((response) => response.data),
  anomalies: (params: QueryParams) =>
    apiClient.get("/api/energy/anomalies", { params }).then((response) => response.data),
  events: (params: Pick<QueryParams, "skip" | "limit">) =>
    apiClient.get("/api/energy/events", { params }).then((response) => response.data),
  recommendations: () =>
  apiClient
    .get<RecommendationsResponse>("/api/recommendations")
    .then((response) => response.data),
  agentHealth: () =>
    apiClient.get<AgentHealthResponse>("/api/agent/health").then((response) => response.data),
  agentChat: (request: AgentChatRequest) =>
  apiClient
    .post<AgentChatResponse>("/api/agent/chat", request, {
      timeout: 120000,
    })
    .then((response) => response.data),
  }

export function apiErrorMessage(error: unknown) {
  if (error instanceof AxiosError) {
    if (!error.response) {
      return `Cannot reach the FacilityOps API at ${API_BASE_URL}. Check that the FastAPI server is running and CORS is enabled.`;
    }
    const detail = error.response.data?.detail;
    return typeof detail === "string"
      ? detail
      : `API request failed with status ${error.response.status}.`;
  }
  return error instanceof Error ? error.message : "An unexpected error occurred.";
}


// =====================================================
// MAINTENANCE API
// =====================================================

export type MaintenanceAsset = {
  asset_id: string;
  name?: string;
  asset_name?: string;
  location?: string;
  temperature_limit?: number;
  temp_limit?: number;
  vibration_limit?: number;
  runtime_limit?: number;
  pressure_limit?: number | null;
  [key: string]: unknown;
};

export type MaintenanceHealth = {
  asset_id: string;
  asset_name?: string;
  name?: string;
  health_score?: number;
  score?: number;
  status?: string;
  issues?: string[];
  [key: string]: unknown;
};

export type MaintenanceSchedule = {
  asset_id: string;
  asset_name?: string;
  scheduled_date?: string;
  next_maintenance_date?: string;
  status?: string;
  priority?: string;
  recommendation?: string;
  [key: string]: unknown;
};

export type MaintenanceAlert = {
  asset_id: string;
  asset_name?: string;
  status?: string;
  severity?: string;
  message?: string;
  description?: string;
  created_at?: string;
  [key: string]: unknown;
};

export type MaintenanceAgentResponse = {
  question: string;
  answer: string;
  agent: string;
};

export const maintenanceApi = {
  createWorkOrder: (assetId: string) =>
  apiClient
    .post("/api/maintenance/work-orders", null, {
      params: { asset_id: assetId },
    })
    .then((response) => response.data),
    
  assets: () =>
    apiClient.get("/api/maintenance/assets").then((response) => response.data),

  health: () =>
    apiClient.get("/api/maintenance/health").then((response) => response.data),

  schedules: () =>
    apiClient.get("/api/maintenance/schedule").then((response) => response.data),

  alerts: () =>
    apiClient.get("/api/maintenance/alerts").then((response) => response.data),

  workOrders: () =>
    apiClient.get("/api/maintenance/work-orders").then((response) => response.data),

  refreshPlanning: () =>
    apiClient
      .post("/api/maintenance/planning/refresh")
      .then((response) => response.data),

  chat: (question: string) =>
    apiClient
      .post<MaintenanceAgentResponse>("/api/maintenance/agent/chat", { question })
      .then((response) => response.data),
};

// =====================================================
// OCCUPANCY INTELLIGENCE API
// =====================================================

export type OccupancyFacility = {
  facility_id: string;
  facility_name?: string;
  name?: string;
  location?: string;
  facility_type?: string;
  [key: string]: unknown;
};

export type OccupancyZone = {
  zone_id: string;
  zone_name: string;
  zone_type: string;
  capacity: number;
  occupancy_count: number;
  utilization_percentage: number;
  is_overcrowded: boolean;
  timestamp: string;
};

export type OccupancySummary = {
  facility: OccupancyFacility;
  total_zones: number;
  total_capacity: number;
  total_occupancy: number;
  overall_utilization_percentage: number;
  overcrowded_zones: number;
  zones: OccupancyZone[];
  data_source: string;
};

export type OccupancyReading = {
  facility_id: string;
  zone_id: string;
  zone_name?: string;
  timestamp: string;
  occupancy_count: number;
  capacity: number;
  utilization_percentage: number;
  is_overcrowded: boolean;
};

export type OccupancyHistoryResponse = {
  facility_id: string;
  zone_id: string | null;
  hours: number;
  count: number;
  readings: OccupancyReading[];
};

export type OccupancyPeak = {
  _id: string;
  zone_name: string;
  peak_occupancy: number;
  peak_utilization: number;
};

export type OccupancyOvercrowdingResponse = {
  facility_id: string;
  count: number;
  overcrowding_records: OccupancyReading[];
};

export const occupancyApi = {
  facilities: () =>
    apiClient
      .get<{ count: number; facilities: OccupancyFacility[] }>(
        "/api/occupancy/facilities"
      )
      .then((response) => response.data),

  summary: (facilityId: string) =>
    apiClient
      .get<OccupancySummary>(
        `/api/occupancy/summary/${facilityId}`
      )
      .then((response) => response.data),

  zone: (facilityId: string, zoneId: string) =>
    apiClient
      .get(`/api/occupancy/zone/${facilityId}/${zoneId}`)
      .then((response) => response.data),

  history: (
    facilityId: string,
    hours = 24,
    zoneId?: string
  ) =>
    apiClient
      .get<OccupancyHistoryResponse>(
        `/api/occupancy/history/${facilityId}`,
        {
          params: { hours, zone_id: zoneId }
        }
      )
      .then((response) => response.data),

  peak: (facilityId: string) =>
    apiClient
      .get<{ facility_id: string; peak_occupancy: OccupancyPeak[] }>(
        `/api/occupancy/peak/${facilityId}`
      )
      .then((response) => response.data),

  overcrowding: (facilityId: string, limit = 100) =>
    apiClient
      .get<OccupancyOvercrowdingResponse>(
        `/api/occupancy/overcrowding/${facilityId}`,
        {
          params: { limit }
        }
      )
      .then((response) => response.data),
};


 
// =====================================================
// SECURITY INTELLIGENCE API
// =====================================================

export type SecurityAlert = {
  alert_id: string;
  event_id: string;
  facility_id: string;
  facility_name?: string;
  zone_id?: string;
  event_type: string;
  severity: "Critical" | "High" | "Medium" | "Low";
  event_description?: string;
  rule_id?: string;
  rule_name?: string;
  recommended_action?: string;
  event_timestamp?: string;
  source?: string;
  evidence?: Record<string, unknown>;
  status: "New" | "Acknowledged";
  data_source: string;
  created_at?: string;
};

export type SecuritySummary = {
  facility_id: string | null;
  total_alerts: number;
  new_alerts: number;
  acknowledged_alerts: number;
  critical_alerts: number;
  high_alerts: number;
  medium_alerts: number;
  low_alerts: number;
  data_source: string;
};

export type SecurityRule = {
  rule_id: string;
  name: string;
  event_type: string;
  severity: string;
  enabled: boolean;
  description?: string;
  recommended_action?: string;
};

export type SecurityEvent = {
  event_id: string;
  facility_id: string;
  facility_name?: string;
  zone_id?: string;
  event_type: string;
  description?: string;
  severity: string;
  access_result?: string;
  timestamp?: string;
  source?: string;
  data_source: string;
};

export const securityApi = {
  summary: (facilityId?: string) =>
    apiClient
      .get<SecuritySummary>("/api/security/summary", {
        params: facilityId ? { facility_id: facilityId } : {},
      })
      .then((response) => response.data),

  alerts: (params?: {
    facility_id?: string;
    status?: string;
    severity?: string;
    limit?: number;
  }) =>
    apiClient
      .get<{ total_returned: number; alerts: SecurityAlert[] }>(
        "/api/security/alerts",
        { params }
      )
      .then((response) => response.data),

  alertById: (alertId: string) =>
    apiClient
      .get<SecurityAlert>(`/api/security/alerts/${alertId}`)
      .then((response) => response.data),

  acknowledgeAlert: (alertId: string) =>
    apiClient
      .patch(`/api/security/alerts/${alertId}/status`, {
        status: "Acknowledged",
      })
      .then((response) => response.data),

  generateAlerts: () =>
    apiClient
      .post("/api/security/generate-alerts")
      .then((response) => response.data),

  rules: (enabledOnly = false) =>
    apiClient
      .get<{ total_rules: number; rules: SecurityRule[] }>(
        "/api/security/rules",
        { params: { enabled_only: enabledOnly } }
      )
      .then((response) => response.data),

  events: (params?: {
    facility_id?: string;
    event_type?: string;
    severity?: string;
    limit?: number;
  }) =>
    apiClient
      .get<{ total_returned: number; events: SecurityEvent[] }>(
        "/api/security/events",
        { params }
      )
      .then((response) => response.data),
};


export type OccupancyForecastPoint = {
  timestamp: string;
  predicted_occupancy: number;
  capacity: number;
  utilization_percentage: number;
  overcrowding_risk: boolean;
};

export type OccupancyForecastResponse = {
  facility_id: string;
  zone_id: string;
  zone_name: string;
  forecast_hours: number;
  model: string;
  forecast: OccupancyForecastPoint[];
  data_source: string;
  note: string;
};

export const occupancyForecastApi = {
  forecast: (facilityId: string, zoneId: string, hours = 24) =>
    apiClient
      .get<OccupancyForecastResponse>(
        `/api/occupancy-forecast/${facilityId}/${zoneId}`,
        { params: { hours } }
      )
      .then((response) => response.data),
};

// =====================================================
// COST AND EXECUTIVE INTELLIGENCE API
// =====================================================

export type CostRecommendation = {
  recommendation_id: string;
  facility_id: string;
  cost_category: string;
  problem_identified: string;
  supporting_evidence: Record<string, unknown>;
  recommended_action: string;
  estimated_monthly_savings: number;
  estimated_annual_savings: number;
  implementation_cost?: number;
  estimated_roi_percentage?: number;
  priority: string;
  status: string;
  timestamp: string;
  data_source: string;
  assumption?: string;
};

export const costApi = {
  facilities: () => apiClient.get("/api/cost/facilities").then((response) => response.data),
  summary: (facilityId?: string, startPeriod?: string, endPeriod?: string) =>
    apiClient.get("/api/cost/summary", { params: { facility_id: facilityId, start_period: startPeriod, end_period: endPeriod } }).then((response) => response.data),
  breakdown: (facilityId?: string, startPeriod?: string, endPeriod?: string) =>
    apiClient.get("/api/cost/breakdown", { params: { facility_id: facilityId, start_period: startPeriod, end_period: endPeriod } }).then((response) => response.data),
  analyze: (facilityId?: string) =>
    apiClient.post("/api/cost/analyze", null, { params: { facility_id: facilityId } }).then((response) => response.data),
  recommendations: (facilityId?: string, status?: string) =>
    apiClient.get<{ count: number; recommendations: CostRecommendation[] }>("/api/cost/recommendations", { params: { facility_id: facilityId, status } }).then((response) => response.data),
  budget: (facilityId?: string) =>
    apiClient.get("/api/cost/budget", { params: { facility_id: facilityId } }).then((response) => response.data),
  updateRecommendation: (recommendationId: string, status: string) =>
    apiClient.patch(`/api/cost/recommendations/${recommendationId}`, { status }).then((response) => response.data),
};

export const facilityIntelligenceApi = {
  analyze: (facilityId: string) =>
    apiClient.post("/api/facility-intelligence/analyze", null, { params: { facility_id: facilityId } }).then((response) => response.data),
  summary: (facilityId?: string) =>
    apiClient.get("/api/facility-intelligence/summary", { params: { facility_id: facilityId } }).then((response) => response.data),
  health: (facilityId?: string) =>
    apiClient.get("/api/facility-intelligence/health", { params: { facility_id: facilityId } }).then((response) => response.data),
  history: (facilityId?: string) =>
    apiClient.get("/api/facility-intelligence/history", { params: { facility_id: facilityId } }).then((response) => response.data),
};

export const reportsApi = {
  list: (facilityId?: string) =>
    apiClient.get("/api/reports", { params: { facility_id: facilityId } }).then((response) => response.data),
  generate: (reportType: string, facilityId: string, startPeriod?: string, endPeriod?: string) =>
    apiClient.post("/api/reports/generate", { report_type: reportType, facility_id: facilityId, start_period: startPeriod, end_period: endPeriod }).then((response) => response.data),
  downloadUrl: (reportId: string, format: "pdf" | "csv") =>
    `${API_BASE_URL}/api/reports/${reportId}/download?format=${format}`,
};
