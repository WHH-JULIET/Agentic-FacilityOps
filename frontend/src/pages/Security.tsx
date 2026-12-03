import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Bell,
  CheckCircle2,
  Clock,
  RefreshCw,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Building2,
  ListChecks,
  Zap,
} from "lucide-react";
import { securityApi, occupancyApi } from "../services/api";

interface Facility {
  facility_id: string;
  facility_name?: string;
  name?: string;
  location?: string;
}

interface SecurityAlert {
  alert_id: string;
  event_id?: string;
  facility_id: string;
  facility_name?: string;
  zone_id?: string;
  event_type?: string;
  rule_id?: string;
  rule_name?: string;
  description?: string;
  title?: string;
  severity: string;
  status: string;
  recommended_action?: string;
  created_at?: string;
  event_timestamp?: string;
}

interface SecurityRule {
  rule_id: string;
  name: string;
  event_type?: string;
  severity?: string;
  enabled: boolean;
  description?: string;
  recommended_action?: string;
}

interface SecurityEvent {
  event_id: string;
  facility_id: string;
  zone_id?: string;
  event_type?: string;
  description?: string;
  severity?: string;
  access_result?: string;
  timestamp?: string;
}

interface SecuritySummary {
  total_alerts?: number;
  total?: number;
  new_alerts?: number;
  new?: number;
  acknowledged_alerts?: number;
  acknowledged?: number;
  critical?: number;
  high?: number;
  medium?: number;
  low?: number;
  severity_breakdown?: Record<string, number>;
  severity_counts?: Record<string, number>;
}

const numberFormat = (value: number) =>
  new Intl.NumberFormat("en-IN").format(value ?? 0);

const formatDate = (value?: string) =>
  value ? new Date(value).toLocaleString("en-IN") : "—";

const severityClass = (severity?: string) => {
  switch ((severity || "").toLowerCase()) {
    case "critical":
      return "bg-red-100 text-red-700";
    case "high":
      return "bg-orange-100 text-orange-700";
    case "medium":
      return "bg-amber-100 text-amber-700";
    case "low":
      return "bg-blue-100 text-blue-700";
    default:
      return "bg-slate-100 text-slate-700";
  }
};

const statusClass = (status?: string) =>
  (status || "").toLowerCase() === "acknowledged"
    ? "bg-green-100 text-green-700"
    : "bg-amber-100 text-amber-700";

export default function Security() {
  const [facilities, setFacilities] = useState<Facility[]>([]);
  const [facilityId, setFacilityId] = useState("");
  const [summary, setSummary] = useState<SecuritySummary | null>(null);
  const [alerts, setAlerts] = useState<SecurityAlert[]>([]);
  const [rules, setRules] = useState<SecurityRule[]>([]);
  const [events, setEvents] = useState<SecurityEvent[]>([]);
  const [statusFilter, setStatusFilter] = useState("All");
  const [severityFilter, setSeverityFilter] = useState("All");
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [actionId, setActionId] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const loadFacilities = useCallback(async () => {
    const response = await occupancyApi.facilities();
    const items: Facility[] = response.facilities ?? [];
    setFacilities(items);

    if (items.length > 0) {
      setFacilityId((current) =>
        current && items.some((item) => item.facility_id === current)
          ? current
          : items[0].facility_id
      );
    }
  }, []);

  const loadDashboard = useCallback(async (id: string) => {
    setLoading(true);
    setError("");
    setMessage("");

    try {
      const [summaryResponse, alertsResponse, rulesResponse, eventsResponse] =
        await Promise.all([
          securityApi.summary(id || undefined),
          securityApi.alerts({ facility_id: id || undefined, limit: 100 }),
          securityApi.rules(),
          securityApi.events({ facility_id: id || undefined, limit: 50 }),
        ]);

      const summaryData = summaryResponse as SecuritySummary;
      const alertData = alertsResponse as any;
      const ruleData = rulesResponse as any;
      const eventData = eventsResponse as any;

      setSummary(summaryData);
      setAlerts(
        Array.isArray(alertData)
          ? alertData
          : alertData.alerts ?? alertData.results ?? []
      );
      setRules(
        Array.isArray(ruleData)
          ? ruleData
          : ruleData.rules ?? ruleData.results ?? []
      );
      setEvents(
        Array.isArray(eventData)
          ? eventData
          : eventData.events ?? eventData.results ?? []
      );
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          err?.message ||
          "Unable to load security intelligence."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadFacilities().catch((err: any) => {
      setError(
        err?.response?.data?.detail ||
          err?.message ||
          "Unable to load facilities."
      );
      setLoading(false);
    });
  }, [loadFacilities]);

  useEffect(() => {
    if (facilityId) loadDashboard(facilityId);
  }, [facilityId, loadDashboard]);

  const handleGenerateAlerts = async () => {
    setGenerating(true);
    setError("");
    setMessage("");

    try {
      const result = await securityApi.generateAlerts();
      setMessage(
        result?.message ||
          `Alert generation completed. ${numberFormat(
            result?.alerts_created ?? result?.created ?? 0
          )} new alerts created.`
      );
      await loadDashboard(facilityId);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          err?.message ||
          "Unable to generate security alerts."
      );
    } finally {
      setGenerating(false);
    }
  };

  const handleAcknowledge = async (alertId: string) => {
    setActionId(alertId);
    setError("");
    setMessage("");

    try {
      await securityApi.acknowledgeAlert(alertId);
      setMessage(`Alert ${alertId} acknowledged successfully.`);
      await loadDashboard(facilityId);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          err?.message ||
          "Unable to acknowledge this alert."
      );
    } finally {
      setActionId("");
    }
  };

  const selectedFacility = facilities.find(
    (facility) => facility.facility_id === facilityId
  );

  const filteredAlerts = useMemo(
    () =>
      alerts.filter((alert) => {
        const statusMatches =
          statusFilter === "All" || alert.status === statusFilter;
        const severityMatches =
          severityFilter === "All" ||
          (alert.severity || "").toLowerCase() ===
            severityFilter.toLowerCase();
        return statusMatches && severityMatches;
      }),
    [alerts, statusFilter, severityFilter]
  );

  const severityCounts = useMemo(() => {
    const source =
      summary?.severity_breakdown || summary?.severity_counts || {};

    return {
      Critical:
        Number(source.Critical ?? source.critical ?? summary?.critical) ||
        alerts.filter((a) => a.severity?.toLowerCase() === "critical").length,
      High:
        Number(source.High ?? source.high ?? summary?.high) ||
        alerts.filter((a) => a.severity?.toLowerCase() === "high").length,
      Medium:
        Number(source.Medium ?? source.medium ?? summary?.medium) ||
        alerts.filter((a) => a.severity?.toLowerCase() === "medium").length,
      Low:
        Number(source.Low ?? source.low ?? summary?.low) ||
        alerts.filter((a) => a.severity?.toLowerCase() === "low").length,
    };
  }, [summary, alerts]);

  const totalAlerts =
    Number(summary?.total_alerts ?? summary?.total) || alerts.length;
  const newAlerts =
    Number(summary?.new_alerts ?? summary?.new) ||
    alerts.filter((a) => a.status?.toLowerCase() === "new").length;
  const acknowledgedAlerts =
    Number(summary?.acknowledged_alerts ?? summary?.acknowledged) ||
    alerts.filter((a) => a.status?.toLowerCase() === "acknowledged").length;

  const kpis = [
    {
      label: "Total Security Alerts",
      value: totalAlerts,
      description: "Alerts generated by security rules",
      icon: Bell,
    },
    {
      label: "New Alerts",
      value: newAlerts,
      description: "Awaiting security team action",
      icon: ShieldAlert,
    },
    {
      label: "Acknowledged",
      value: acknowledgedAlerts,
      description: "Alerts reviewed by the team",
      icon: ShieldCheck,
    },
    {
      label: "Active Security Rules",
      value: rules.filter((rule) => rule.enabled).length,
      description: `${rules.length} rules configured`,
      icon: ListChecks,
    },
  ];

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
        <div>
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <Shield size={16} />
            Facility Intelligence
          </div>
          <h1 className="mt-1 text-2xl font-semibold text-slate-900">
            Security Intelligence
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Monitor security events, investigate alerts, and manage responses.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={facilityId}
            onChange={(event) => setFacilityId(event.target.value)}
            className="min-w-56 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 outline-none focus:border-blue-500"
          >
            {facilities.map((facility) => (
              <option key={facility.facility_id} value={facility.facility_id}>
                {facility.facility_name || facility.name || facility.facility_id}
              </option>
            ))}
          </select>

          <button
            onClick={() => facilityId && loadDashboard(facilityId)}
            disabled={loading || !facilityId}
            className="flex items-center gap-2 rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw size={15} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>

          <button
            onClick={handleGenerateAlerts}
            disabled={generating || loading}
            className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <Zap size={15} className={generating ? "animate-pulse" : ""} />
            {generating ? "Generating..." : "Generate Alerts"}
          </button>
        </div>
      </div>

      {selectedFacility && (
        <div className="rounded-xl border border-slate-200 bg-white px-4 py-3">
          <div className="flex items-center gap-2 text-slate-800">
            <Building2 size={16} />
            <p className="text-sm font-medium">
              {selectedFacility.facility_name ||
                selectedFacility.name ||
                selectedFacility.facility_id}
            </p>
          </div>
          <p className="mt-1 text-xs text-slate-500">
            {selectedFacility.location || selectedFacility.facility_id}
            {" · Security monitoring"}
          </p>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {message && (
        <div className="rounded-lg border border-green-200 bg-green-50 p-4 text-sm text-green-700">
          {message}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500">
          Loading security intelligence...
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {kpis.map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.label}
                  className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
                >
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">{item.label}</p>
                    <div className="rounded-lg bg-slate-100 p-2 text-slate-600">
                      <Icon size={18} />
                    </div>
                  </div>
                  <p className="mt-3 text-2xl font-semibold text-slate-900">
                    {numberFormat(item.value)}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    {item.description}
                  </p>
                </div>
              );
            })}
          </div>

          <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
            <section className="rounded-xl border border-slate-200 bg-white p-5 xl:col-span-2">
              <div className="mb-5">
                <h2 className="font-semibold text-slate-900">
                  Alert Severity Overview
                </h2>
                <p className="mt-1 text-xs text-slate-500">
                  Distribution of security alerts by severity
                </p>
              </div>

              <div className="space-y-5">
                {(
                  [
                    ["Critical", "bg-red-500"],
                    ["High", "bg-orange-500"],
                    ["Medium", "bg-amber-500"],
                    ["Low", "bg-blue-500"],
                  ] as [keyof typeof severityCounts, string][]
                ).map(([severity, color]) => {
                  const count = severityCounts[severity];
                  const percentage =
                    totalAlerts > 0 ? (count / totalAlerts) * 100 : 0;

                  return (
                    <div key={severity}>
                      <div className="mb-2 flex items-center justify-between">
                        <span className="text-sm font-medium text-slate-700">
                          {severity}
                        </span>
                        <span className="text-sm text-slate-500">
                          {numberFormat(count)} ({percentage.toFixed(1)}%)
                        </span>
                      </div>
                      <div className="h-3 overflow-hidden rounded-full bg-slate-100">
                        <div
                          className={`h-full rounded-full ${color}`}
                          style={{ width: `${Math.min(percentage, 100)}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </section>

            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <h2 className="font-semibold text-slate-900">
                Security Status
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Current alert response status
              </p>

              <div className="mt-5 space-y-4">
                <div className="flex items-center justify-between rounded-lg bg-amber-50 p-4">
                  <div className="flex items-center gap-3">
                    <AlertTriangle className="text-amber-600" size={20} />
                    <span className="text-sm font-medium text-slate-700">
                      New
                    </span>
                  </div>
                  <span className="text-xl font-semibold text-slate-900">
                    {numberFormat(newAlerts)}
                  </span>
                </div>
                <div className="flex items-center justify-between rounded-lg bg-green-50 p-4">
                  <div className="flex items-center gap-3">
                    <CheckCircle2 className="text-green-600" size={20} />
                    <span className="text-sm font-medium text-slate-700">
                      Acknowledged
                    </span>
                  </div>
                  <span className="text-xl font-semibold text-slate-900">
                    {numberFormat(acknowledgedAlerts)}
                  </span>
                </div>
                <div className="rounded-lg border border-slate-200 p-4">
                  <p className="text-xs text-slate-500">
                    Acknowledgement rate
                  </p>
                  <p className="mt-1 text-2xl font-semibold text-slate-900">
                    {totalAlerts > 0
                      ? `${((acknowledgedAlerts / totalAlerts) * 100).toFixed(1)}%`
                      : "0.0%"}
                  </p>
                </div>
              </div>
            </section>
          </div>

          <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
            <div className="flex flex-col justify-between gap-3 border-b border-slate-200 p-5 md:flex-row md:items-center">
              <div>
                <h2 className="font-semibold text-slate-900">
                  Security Alerts
                </h2>
                <p className="mt-1 text-xs text-slate-500">
                  Review and acknowledge detected security incidents
                </p>
              </div>

              <div className="flex flex-wrap gap-2">
                <select
                  value={statusFilter}
                  onChange={(event) => setStatusFilter(event.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="All">All statuses</option>
                  <option value="New">New</option>
                  <option value="Acknowledged">Acknowledged</option>
                </select>

                <select
                  value={severityFilter}
                  onChange={(event) => setSeverityFilter(event.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="All">All severities</option>
                  <option value="Critical">Critical</option>
                  <option value="High">High</option>
                  <option value="Medium">Medium</option>
                  <option value="Low">Low</option>
                </select>
              </div>
            </div>

            {filteredAlerts.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="px-5 py-3">Alert</th>
                      <th className="px-5 py-3">Facility / Zone</th>
                      <th className="px-5 py-3">Severity</th>
                      <th className="px-5 py-3">Status</th>
                      <th className="px-5 py-3">Detected At</th>
                      <th className="px-5 py-3">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {filteredAlerts.map((alert) => (
                      <tr key={alert.alert_id} className="hover:bg-slate-50">
                        <td className="max-w-xs px-5 py-3">
                          <p className="font-medium text-slate-800">
                            {alert.title ||
                              alert.rule_name ||
                              alert.event_type ||
                              "Security Alert"}
                          </p>
                          <p className="mt-1 text-xs text-slate-500">
                            {alert.description || alert.alert_id}
                          </p>
                          <p className="mt-1 text-xs text-slate-400">
                            {alert.alert_id}
                          </p>
                        </td>
                        <td className="px-5 py-3 text-slate-600">
                          <p>{alert.facility_name || alert.facility_id}</p>
                          <p className="text-xs text-slate-400">
                            {alert.zone_id || "Zone not specified"}
                          </p>
                        </td>
                        <td className="px-5 py-3">
                          <span
                            className={`rounded-full px-2.5 py-1 text-xs font-medium ${severityClass(alert.severity)}`}
                          >
                            {alert.severity}
                          </span>
                        </td>
                        <td className="px-5 py-3">
                          <span
                            className={`rounded-full px-2.5 py-1 text-xs font-medium ${statusClass(alert.status)}`}
                          >
                            {alert.status}
                          </span>
                        </td>
                        <td className="whitespace-nowrap px-5 py-3 text-xs text-slate-500">
                          <span className="inline-flex items-center gap-1">
                            <Clock size={13} />
                            {formatDate(
                              alert.event_timestamp || alert.created_at
                            )}
                          </span>
                        </td>
                        <td className="px-5 py-3">
                          {alert.status?.toLowerCase() === "new" ? (
                            <button
                              onClick={() => handleAcknowledge(alert.alert_id)}
                              disabled={actionId === alert.alert_id}
                              className="whitespace-nowrap rounded-lg bg-blue-600 px-3 py-2 text-xs font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                            >
                              {actionId === alert.alert_id
                                ? "Saving..."
                                : "Acknowledge"}
                            </button>
                          ) : (
                            <span className="inline-flex items-center gap-1 text-xs text-green-700">
                              <CheckCircle2 size={14} />
                              Reviewed
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-10 text-center text-sm text-slate-500">
                No alerts match the selected filters.
              </div>
            )}
          </section>

          <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
            <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
              <div className="flex items-center gap-2 border-b border-slate-200 p-5">
                <ListChecks size={18} className="text-blue-600" />
                <div>
                  <h2 className="font-semibold text-slate-900">
                    Security Rules
                  </h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Configured event detection rules
                  </p>
                </div>
              </div>

              {rules.length > 0 ? (
                <div className="divide-y divide-slate-100">
                  {rules.map((rule) => (
                    <div
                      key={rule.rule_id}
                      className="flex items-start justify-between gap-3 p-4"
                    >
                      <div>
                        <p className="text-sm font-medium text-slate-800">
                          {rule.name}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {rule.description || rule.event_type || rule.rule_id}
                        </p>
                        {rule.recommended_action && (
                          <p className="mt-1 text-xs text-slate-400">
                            Action: {rule.recommended_action}
                          </p>
                        )}
                      </div>
                      <div className="flex shrink-0 flex-col items-end gap-2">
                        {rule.severity && (
                          <span
                            className={`rounded-full px-2 py-1 text-xs font-medium ${severityClass(rule.severity)}`}
                          >
                            {rule.severity}
                          </span>
                        )}
                        <span
                          className={`text-xs font-medium ${rule.enabled ? "text-green-700" : "text-slate-400"}`}
                        >
                          {rule.enabled ? "Enabled" : "Disabled"}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="p-8 text-center text-sm text-slate-500">
                  No security rules found.
                </div>
              )}
            </section>

            <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
              <div className="flex items-center gap-2 border-b border-slate-200 p-5">
                <Activity size={18} className="text-indigo-600" />
                <div>
                  <h2 className="font-semibold text-slate-900">
                    Recent Security Events
                  </h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Latest recorded access and security activity
                  </p>
                </div>
              </div>

              {events.length > 0 ? (
                <div className="divide-y divide-slate-100">
                  {events.slice(0, 10).map((event) => (
                    <div
                      key={event.event_id}
                      className="flex items-start justify-between gap-3 p-4"
                    >
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-slate-800">
                          {(event.event_type || "Security event").replace(
                            /_/g,
                            " "
                          )}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {event.description || event.event_id}
                        </p>
                        <p className="mt-1 text-xs text-slate-400">
                          {event.facility_id}
                          {event.zone_id ? ` · ${event.zone_id}` : ""}
                        </p>
                      </div>
                      <div className="shrink-0 text-right">
                        {event.severity && (
                          <span
                            className={`rounded-full px-2 py-1 text-xs font-medium ${severityClass(event.severity)}`}
                          >
                            {event.severity}
                          </span>
                        )}
                        <p className="mt-2 text-xs text-slate-400">
                          {formatDate(event.timestamp)}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="p-8 text-center text-sm text-slate-500">
                  No security events found.
                </div>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}