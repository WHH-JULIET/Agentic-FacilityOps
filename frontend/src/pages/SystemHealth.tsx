import {
  Activity,
  CheckCircle2,
  Database,
  ExternalLink,
  Gauge,
  HeartPulse,
  Server,
  XCircle,
} from "lucide-react";
import { api, API_BASE_URL } from "../services/api";
import { useRemote } from "../hooks/useRemote";
import { formatDateTime, formatNumber, type RawRecord } from "../utils/energy";
import { ErrorState, LoadingState } from "../components/ui/States";
import { PageIntro, RefreshButton } from "../components/ui/Controls";

const statusValue = (health: RawRecord | null, keys: string[]) => {
  for (const key of keys) if (health?.[key] !== undefined) return health[key];
  return null;
};
const healthy = (value: unknown): boolean => {
  if (value && typeof value === "object") {
    const object = value as RawRecord;
    return healthy(object.status ?? object.connected ?? object.healthy);
  }
  return (
    ["ok", "healthy", "connected", "up", "true"].includes(String(value).toLowerCase()) ||
    value === true
  );
};

export default function SystemHealth() {
  const request = useRemote(() => Promise.all([api.health(), api.summary()]), []);
  if (request.loading && !request.data)
    return <LoadingState label="Checking backend and database health" />;
  const health = (request.data?.[0] || null) as RawRecord | null;
  const summary = (request.data?.[1] || null) as RawRecord | null;
  const backendStatus = statusValue(health, ["status", "backend", "api_status"]);
  const databaseStatus = statusValue(health, [
    "database",
    "database_status",
    "mongodb",
    "db_status",
  ]);
  const latest = (summary?.latest_reading || {}) as RawRecord;

  return (
    <div className="page-stack">
      <PageIntro
        title="Connection and data readiness"
        description="Status is reported by the FastAPI health endpoint and dashboard summary—not inferred from the page loading."
        action={<RefreshButton onClick={request.refresh} loading={request.loading} />}
      />
      {request.error ? (
        <ErrorState message={request.error} retry={request.refresh} />
      ) : (
        <>
          <section className="health-hero">
            <div
              className={`health-symbol ${healthy(backendStatus) ? "health-ok" : "health-unknown"}`}
            >
              {healthy(backendStatus) ? <CheckCircle2 size={28} /> : <HeartPulse size={28} />}
            </div>
            <div>
              <p className="kicker !text-slate-400">FacilityOps infrastructure</p>
              <h2>
                {healthy(backendStatus) ? "API is responding normally" : "Health response received"}
              </h2>
              <p>Last checked just now against the configured backend.</p>
            </div>
          </section>
          <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
            {[
              {
                label: "FastAPI backend",
                value: backendStatus ?? "Response received",
                ok: healthy(backendStatus) || !!health,
                icon: Server,
              },
              {
                label: "MongoDB database",
                value: databaseStatus ?? "Not reported",
                ok: healthy(databaseStatus),
                icon: Database,
              },
              {
                label: "Energy records",
                value: formatNumber(Number(summary?.total_readings)),
                ok: Number(summary?.total_readings) > 0,
                icon: Activity,
              },
              {
                label: "Latest reading",
                value: formatDateTime(latest.Timestamp, true),
                ok: !!latest.Timestamp,
                icon: Gauge,
              },
            ].map(({ label, value, ok, icon: Icon }) => (
              <article className="health-card" key={label}>
                <div className="flex items-center justify-between">
                  <Icon size={19} />
                  <span className={`health-pill ${ok ? "health-pill-ok" : "health-pill-muted"}`}>
                    {ok ? <CheckCircle2 size={12} /> : <XCircle size={12} />}
                    {ok ? "Available" : "Unconfirmed"}
                  </span>
                </div>
                <p>{label}</p>
                <strong>{String(value)}</strong>
              </article>
            ))}
          </section>
          <article className="panel">
            <div className="panel-heading">
              <div>
                <p className="kicker">Configuration</p>
                <h3>API connection</h3>
              </div>
              <ExternalLink size={17} className="text-slate-400" />
            </div>
            <div className="detail-row">
              <span>Base URL</span>
              <strong className="font-mono text-xs">{API_BASE_URL}</strong>
            </div>
            <div className="detail-row">
              <span>Health endpoint</span>
              <strong className="font-mono text-xs">/api/health</strong>
            </div>
            <div className="detail-row">
              <span>Data source</span>
              <strong>MongoDB facilityops database (reported by backend)</strong>
            </div>
          </article>
          <article className="panel">
            <div className="panel-heading">
              <div>
                <p className="kicker">Raw response</p>
                <h3>Health-check detail</h3>
              </div>
            </div>
            <pre className="health-json">{JSON.stringify(health, null, 2)}</pre>
          </article>
        </>
      )}
    </div>
  );
}
