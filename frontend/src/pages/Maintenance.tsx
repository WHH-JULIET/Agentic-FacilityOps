
import { useEffect, useState } from "react";
import { maintenanceApi } from "../services/api";

export default function Maintenance() {
  const [assets, setAssets] = useState<any[]>([]);
  const [health, setHealth] = useState<any[]>([]);
  const [schedules, setSchedules] = useState<any[]>([]);
  const [workOrders, setWorkOrders] = useState<any[]>([]);
  const [selectedAssetId, setSelectedAssetId] = useState("");
  const [creatingWorkOrder, setCreatingWorkOrder] = useState(false);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [chatLoading, setChatLoading] = useState(false);

  async function loadDashboard() {
    setLoading(true);
    setError("");

    try {
      const [a, h, s, al, wo] = await Promise.all([
      maintenanceApi.assets(),
      maintenanceApi.health(),
      maintenanceApi.schedules(),
      maintenanceApi.alerts(),
      maintenanceApi.workOrders(),
      ]);

      setAssets(Array.isArray(a) ? a : a?.data ?? a?.assets ?? []);
      setHealth(Array.isArray(h) ? h : h?.data ?? h?.health ?? []);
      setSchedules(Array.isArray(s) ? s : s?.data ?? s?.schedules ?? []);
      setAlerts(Array.isArray(al) ? al : al?.data ?? al?.alerts ?? []);
      setWorkOrders(Array.isArray(wo) ? wo : wo?.data ?? wo?.work_orders ?? []);
    } catch (err: any) {
      setError(
        err?.message ||
          "Unable to load maintenance data. Check your backend.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  async function refreshPlanning() {
    try {
      await maintenanceApi.refreshPlanning();
      await loadDashboard();
    } catch (err: any) {
      setError(err?.message || "Unable to refresh maintenance planning.");
    }
  }
  async function createWorkOrder() {
  if (!selectedAssetId) {
    setError("Please select an asset.");
    return;
  }

  setCreatingWorkOrder(true);
  setError("");

  try {
    await maintenanceApi.createWorkOrder(selectedAssetId);
    await loadDashboard();
    setSelectedAssetId("");
  } catch (err: any) {
    setError(
      err?.response?.data?.detail ||
      err?.message ||
      "Unable to create work order."
    );
  } finally {
    setCreatingWorkOrder(false);
  }
}
  async function askAgent() {
    if (!question.trim()) return;

    setChatLoading(true);
    setAnswer("");

    try {
      const result = await maintenanceApi.chat(question);
      setAnswer(result.answer || "No answer received.");
      setQuestion("");
    } catch (err: any) {
      setAnswer(
        err?.message || "Unable to connect to the Maintenance Agent.",
      );
    } finally {
      setChatLoading(false);
    }
  }

  const getScore = (item: any) =>
    item?.health_score ?? item?.score ?? item?.health ?? 0;

  const getStatus = (item: any) =>
    item?.status ?? item?.health_status ?? "Unknown";

  const getAssetName = (item: any) =>
    item?.asset_name ?? item?.name ?? item?.asset_id ?? "Unknown asset";

  const getDate = (item: any) =>
    item?.scheduled_date ??
    item?.next_maintenance_date ??
    item?.maintenance_date ??
    "Not scheduled";

  const critical = health.filter(
    (item) => getStatus(item).toLowerCase() === "critical",
  ).length;

  const warnings = health.filter(
    (item) => getStatus(item).toLowerCase() === "warning",
  ).length;

  const healthy = health.filter(
    (item) =>
      ["healthy", "good"].includes(getStatus(item).toLowerCase()),
  ).length;

  const cardStyle: React.CSSProperties = {
    background: "var(--card-bg, #ffffff)",
    border: "1px solid var(--card-border, #e5e7eb)",
    borderRadius: "14px",
    padding: "20px",
    flex: "1 1 180px",
  };

  const sectionStyle: React.CSSProperties = {
    background: "var(--card-bg, #ffffff)",
    border: "1px solid var(--card-border, #e5e7eb)",
    borderRadius: "14px",
    padding: "20px",
    marginBottom: "20px",
    overflowX: "auto",
  };

  const headingStyle: React.CSSProperties = {
    fontSize: "18px",
    fontWeight: 600,
    marginBottom: "16px",
  };

  const tableStyle: React.CSSProperties = {
    width: "100%",
    borderCollapse: "collapse",
    minWidth: "650px",
  };

  const cellStyle: React.CSSProperties = {
    padding: "12px",
    textAlign: "left",
    borderBottom: "1px solid #e5e7eb",
    fontSize: "13px",
  };

  function statusColor(status: string) {
    const s = status.toLowerCase();

    if (s === "critical") return "#dc2626";
    if (s === "warning") return "#d97706";
    if (s === "healthy" || s === "good") return "#16a34a";

    return "#64748b";
  }

  function Badge({ status }: { status: string }) {
    const color = statusColor(status);

    return (
      <span
        style={{
          color,
          background: `${color}15`,
          padding: "5px 10px",
          borderRadius: "20px",
          fontSize: "12px",
          fontWeight: 600,
        }}
      >
        {status}
      </span>
    );
  }

  if (loading) {
    return (
      <div style={{ padding: "30px" }}>
        Loading Maintenance Dashboard...
      </div>
    );
  }

  return (
    <div style={{ padding: "24px", maxWidth: "1500px", margin: "auto" }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "12px",
          marginBottom: "24px",
        }}
      >
        <div>
          <h1 style={{ fontSize: "26px", fontWeight: 700 }}>
            Predictive Maintenance
          </h1>
          <p style={{ color: "#64748b", marginTop: "6px" }}>
            Asset monitoring, health assessment and maintenance planning
          </p>
        </div>

        <button
          onClick={refreshPlanning}
          style={{
            padding: "10px 16px",
            borderRadius: "9px",
            border: "1px solid #d1d5db",
            cursor: "pointer",
            fontWeight: 600,
          }}
        >
          Refresh Planning
        </button>
      </div>

      {error && (
        <div
          style={{
            background: "#fef2f2",
            color: "#b91c1c",
            padding: "14px",
            borderRadius: "10px",
            marginBottom: "20px",
          }}
        >
          {error}
        </div>
      )}

      {/* Overview metrics */}
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: "16px",
          marginBottom: "24px",
        }}
      >
        {[
          { label: "Total Assets", value: assets.length, color: "#2563eb" },
          { label: "Healthy / Good", value: healthy, color: "#16a34a" },
          { label: "Warnings", value: warnings, color: "#d97706" },
          { label: "Critical Assets", value: critical, color: "#dc2626" },
          { label: "Maintenance Tasks", value: schedules.length, color: "#7c3aed" },
        ].map((metric) => (
          <div key={metric.label} style={cardStyle}>
            <p style={{ color: "#64748b", fontSize: "13px" }}>
              {metric.label}
            </p>
            <h2
              style={{
                fontSize: "30px",
                fontWeight: 700,
                color: metric.color,
                marginTop: "8px",
              }}
            >
              {metric.value}
            </h2>
          </div>
        ))}
      </div>

      {/* Asset monitoring */}
      <section style={sectionStyle}>
        <h2 style={headingStyle}>Asset Monitoring</h2>

        <table style={tableStyle}>
          <thead>
            <tr>
              {["Asset ID", "Asset Name", "Location", "Temperature", "Vibration", "Runtime"].map(
                (name) => (
                  <th key={name} style={cellStyle}>
                    {name}
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {assets.map((asset, index) => {
              const reading =
                asset.latest_reading ??
                asset.latest_sensor_reading ??
                asset.reading ??
                asset;

              return (
                <tr key={asset.asset_id ?? index}>
                  <td style={cellStyle}>{asset.asset_id ?? "N/A"}</td>
                  <td style={cellStyle}>{getAssetName(asset)}</td>
                  <td style={cellStyle}>{asset.location ?? "N/A"}</td>
                  <td style={cellStyle}>
                    {reading.temperature ?? reading.temp ?? "N/A"}
                  </td>
                  <td style={cellStyle}>
                    {reading.vibration ?? "N/A"}
                  </td>
                  <td style={cellStyle}>
                    {reading.runtime_hours ?? "N/A"}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>

        {assets.length === 0 && <p>No assets found.</p>}
      </section>

      {/* Health monitoring */}
      <section style={sectionStyle}>
        <h2 style={headingStyle}>Asset Health Assessment</h2>

        <table style={tableStyle}>
          <thead>
            <tr>
              {["Asset", "Health Score", "Status", "Detected Issues"].map(
                (name) => (
                  <th key={name} style={cellStyle}>
                    {name}
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {health.map((item, index) => {
              const issues = item.issues ?? item.detected_issues ?? [];

              return (
                <tr key={item.asset_id ?? index}>
                  <td style={cellStyle}>{getAssetName(item)}</td>
                  <td style={cellStyle}>{getScore(item)} / 100</td>
                  <td style={cellStyle}>
                    <Badge status={getStatus(item)} />
                  </td>
                  <td style={cellStyle}>
                    {Array.isArray(issues)
                      ? issues.join(", ") || "No detected issues"
                      : String(issues)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>

        {health.length === 0 && <p>No health data found.</p>}
      </section>

      {/* Maintenance schedules */}
      <section style={sectionStyle}>
        <h2 style={headingStyle}>Maintenance Schedule</h2>

        <table style={tableStyle}>
          <thead>
            <tr>
              {["Asset", "Scheduled Date", "Priority", "Status"].map(
                (name) => (
                  <th key={name} style={cellStyle}>
                    {name}
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {schedules.map((item, index) => (
              <tr key={item.asset_id ?? index}>
                <td style={cellStyle}>{getAssetName(item)}</td>
                <td style={cellStyle}>{getDate(item)}</td>
                <td style={cellStyle}>
                  <Badge status={item.priority ?? getStatus(item)} />
                </td>
                <td style={cellStyle}>
                  {item.status ?? "Pending"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {schedules.length === 0 && <p>No maintenance schedules found.</p>}
      </section>

      {/* Alerts */}
      <section style={sectionStyle}>
        <h2 style={headingStyle}>Maintenance Alerts</h2>

        {alerts.length === 0 ? (
          <p>No active maintenance alerts.</p>
        ) : (
          alerts.map((alert, index) => (
            <div
              key={alert.asset_id ?? index}
              style={{
                border: "1px solid #e5e7eb",
                borderRadius: "10px",
                padding: "14px",
                marginBottom: "12px",
                display: "flex",
                justifyContent: "space-between",
                flexWrap: "wrap",
                gap: "10px",
              }}
            >
              <div>
                <strong>{getAssetName(alert)}</strong>
                <p style={{ color: "#64748b", marginTop: "5px" }}>
                  {alert.message ??
                    alert.description ??
                    "Maintenance attention required"}
                </p>
              </div>
              <Badge status={alert.severity ?? alert.status ?? "Warning"} />
            </div>
          ))
        )}
      </section>

      {/* Work Order Recommendations */}
      <section style={sectionStyle}>
        <h2 style={headingStyle}>Work Order Recommendations</h2>

        {workOrders.length === 0 ? (
          <p>No work order recommendations found. Click Refresh Planning.</p>
        ) : (
          <table style={tableStyle}>
            <thead>
              <tr>
                {[
                  "Work Order ID",
                  "Asset",
                  "Priority",
                  "Recommended Tasks",
                  "Estimated Hours",
                  "Recommended Date",
                  "Status",
                ].map((name) => (
                  <th key={name} style={cellStyle}>
                    {name}
                  </th>
                ))}
              </tr>
            </thead>

            <tbody>
              {workOrders.map((item, index) => (
                <tr key={item.work_order_id ?? index}>
                  <td style={cellStyle}>
                    {item.work_order_id ?? "N/A"}
                  </td>

                  <td style={cellStyle}>
                    {getAssetName(item)}
                  </td>

                  <td style={cellStyle}>
                    <Badge status={item.priority ?? "Pending"} />
                  </td>

                  <td style={cellStyle}>
                    {Array.isArray(item.recommended_tasks)
                      ? item.recommended_tasks.join(", ")
                      : item.description ?? "General inspection"}
                  </td>

                  <td style={cellStyle}>
                    {item.estimated_duration_hours ?? "N/A"}
                  </td>

                  <td style={cellStyle}>
                    {item.recommended_date
                      ? new Date(item.recommended_date).toLocaleDateString()
                      : "N/A"}
                  </td>

                  <td style={cellStyle}>
                    {item.work_order_status ?? "Pending"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
      
      {/* Work Order Recommendations */}
      <section style={sectionStyle}>
        <h2 style={headingStyle}>Work Order Recommendations</h2>

        <div
          style={{
            display: "flex",
            gap: "12px",
            alignItems: "center",
            flexWrap: "wrap",
            marginBottom: "20px",
          }}
        >
          <select
            value={selectedAssetId}
            onChange={(e) => setSelectedAssetId(e.target.value)}
            style={{
              flex: "1 1 250px",
              padding: "12px",
              borderRadius: "9px",
              border: "1px solid #d1d5db",
            }}
          >
            <option value="">Select an asset</option>
            {assets.map((asset, index) => (
              <option
                key={asset.asset_id ?? index}
                value={asset.asset_id}
              >
                {asset.asset_id} — {getAssetName(asset)}
              </option>
            ))}
          </select>

          <button
            onClick={createWorkOrder}
            disabled={creatingWorkOrder || !selectedAssetId}
            style={{
              padding: "12px 18px",
              borderRadius: "9px",
              border: "none",
              background: "#2563eb",
              color: "white",
              cursor: creatingWorkOrder ? "wait" : "pointer",
              fontWeight: 600,
            }}
          >
            {creatingWorkOrder
              ? "Creating..."
              : "+ Create Work Order"}
          </button>
        </div>

        <h3 style={{ marginBottom: "14px", fontWeight: 600 }}>
          Recent Work Orders
        </h3>

        {workOrders.length === 0 ? (
          <p>No work orders found. Refresh planning or create one.</p>
        ) : (
          <table style={tableStyle}>
            <thead>
              <tr>
                {[
                  "Work Order ID",
                  "Asset",
                  "Priority",
                  "Recommended Tasks",
                  "Due Date",
                  "Status",
                ].map((name) => (
                  <th key={name} style={cellStyle}>
                    {name}
                  </th>
                ))}
              </tr>
            </thead>

            <tbody>
              {workOrders.map((item, index) => (
                <tr key={item.work_order_id ?? index}>
                  <td style={cellStyle}>
                    {item.work_order_id ?? "N/A"}
                  </td>

                  <td style={cellStyle}>
                    {getAssetName(item)}
                  </td>

                  <td style={cellStyle}>
                    <Badge status={item.priority ?? "Medium"} />
                  </td>

                  <td style={cellStyle}>
                    {Array.isArray(item.recommended_tasks)
                      ? item.recommended_tasks.join(", ")
                      : item.description ?? "Inspection"}
                  </td>

                  <td style={cellStyle}>
                    {item.recommended_date
                      ? new Date(item.recommended_date).toLocaleDateString()
                      : "N/A"}
                  </td>

                  <td style={cellStyle}>
                    {item.work_order_status ?? "Pending"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      {/* AI Agent */}
      <section style={sectionStyle}>
        <h2 style={headingStyle}>Maintenance AI Agent</h2>

        <p style={{ color: "#64748b", marginBottom: "14px" }}>
          Ask questions about asset health, maintenance schedules and alerts.
        </p>

        <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") askAgent();
            }}
            placeholder="Which assets currently need maintenance attention?"
            style={{
              flex: "1 1 300px",
              padding: "12px",
              borderRadius: "9px",
              border: "1px solid #d1d5db",
            }}
          />

          <button
            onClick={askAgent}
            disabled={chatLoading}
            style={{
              padding: "12px 20px",
              borderRadius: "9px",
              border: "none",
              background: "#2563eb",
              color: "white",
              cursor: "pointer",
              fontWeight: 600,
            }}
          >
            {chatLoading ? "Thinking..." : "Ask Agent"}
          </button>
        </div>

        {answer && (
          <div
            style={{
              marginTop: "20px",
              padding: "16px",
              background: "#f8fafc",
              border: "1px solid #e2e8f0",
              borderRadius: "10px",
              whiteSpace: "pre-wrap",
              lineHeight: 1.6,
            }}
          >
            {answer}
          </div>
        )}
      </section>

      <p style={{ fontSize: "12px", color: "#64748b" }}>
        Prototype uses simulated sensor data and rule-based health scores.
        Maintenance dates are estimates, not validated failure predictions.
      </p>
    </div>
  );
}
