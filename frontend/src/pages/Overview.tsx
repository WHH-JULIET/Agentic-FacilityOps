import { useEffect, useState } from "react";
import {
  Activity,
  Bot,
  CalendarClock,
  Gauge,
  RadioTower,
  RefreshCw,
  Siren,
  Sun,
  Wind,
  Zap,
} from "lucide-react";
import { api, apiErrorMessage } from "../services/api";
import {
  formatDateTime,
  formatMw,
  formatNumber,
  normalizeReadings,
  type EnergyReading,
  type RawRecord,
} from "../utils/energy";
import MetricCard from "../components/dashboard/MetricCard";
import { DemandGenerationChart, RenewableChart } from "../components/charts/EnergyCharts";
import { EmptyState, ErrorState, LoadingState } from "../components/ui/States";
import { PageIntro, RefreshButton } from "../components/ui/Controls";

export default function Overview() {
  const [summary, setSummary] = useState<RawRecord | null>(null);
  const [readings, setReadings] = useState<EnergyReading[]>([]);
  const [anomalies, setAnomalies] = useState<EnergyReading[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    api
      .summary()
      .then(async (result) => {
        if (!active) return;
        setSummary(result);
        const total = Number(result?.total_readings || 0);
        const anomalyTotal = Number(result?.total_anomalies || 0);
        const [readingPayload, anomalyPayload] = await Promise.all([
          api.readings({ skip: Math.max(0, total - 168), limit: 168 }),
          api.anomalies({ skip: Math.max(0, anomalyTotal - 6), limit: 6 }),
        ]);
        if (active) {
          setReadings(normalizeReadings(readingPayload));
          setAnomalies(normalizeReadings(anomalyPayload, "anomalies").reverse());
        }
      })
      .catch((reason) => active && setError(apiErrorMessage(reason)))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [nonce]);

  if (loading && !summary) return <LoadingState label="Building the operations overview" />;
  if (error && !summary) return <ErrorState message={error} retry={() => setNonce((n) => n + 1)} />;

  const latest = (summary?.latest_reading || {}) as RawRecord;
  const peak = (summary?.peak_demand || {}) as RawRecord;
  const averages = (summary?.averages || {}) as RawRecord;

  return (
    <div className="page-stack">
      <PageIntro
        title="Grid performance at a glance"
        description="Verified energy telemetry and anomaly intelligence from the connected FacilityOps data pipeline."
        action={<RefreshButton loading={loading} onClick={() => setNonce((n) => n + 1)} />}
      />

      {error && <ErrorState message={error} retry={() => setNonce((n) => n + 1)} />}

      <section className="metrics-grid">
        <MetricCard
          label="Energy readings"
          value={formatNumber(Number(summary?.total_readings))}
          detail="Hourly records in MongoDB"
          icon={Activity}
        />
        <MetricCard
          label="Detected anomalies"
          value={formatNumber(Number(summary?.total_anomalies))}
          detail="Isolation Forest output"
          icon={Siren}
          tone="orange"
        />
        <MetricCard
          label="Grouped events"
          value={formatNumber(Number(summary?.total_anomaly_events))}
          detail="Related anomaly clusters"
          icon={RadioTower}
          tone="blue"
        />
        <MetricCard
          label="Latest demand"
          value={formatMw(Number(latest["Demand (MW)"]), true)}
          detail={formatDateTime(latest.Timestamp, true)}
          icon={Gauge}
          tone="green"
        />
      </section>

      <section className="grid gap-5 xl:grid-cols-[minmax(0,1.7fr)_minmax(300px,.8fr)]">
        <article className="panel">
          <div className="panel-heading">
            <div>
              <p className="kicker">Demand balance</p>
              <h3>Demand vs total generation</h3>
            </div>
            <span className="data-chip">Latest 168 records</span>
          </div>
          {readings.length ? (
            <DemandGenerationChart readings={readings} />
          ) : (
            <EmptyState label="No energy readings available" />
          )}
        </article>
        <article className="panel divide-y divide-slate-200">
          <div className="panel-heading !pb-4">
            <div>
              <p className="kicker">Current mix</p>
              <h3>Latest available reading</h3>
            </div>
            <Zap size={19} className="text-[#ff6b35]" />
          </div>
          {[
            [
              "Total generation",
              formatMw(Number(latest["Total Generation (MW)"])),
              Zap,
              "text-[#1f4e78]",
            ],
            ["Wind generation", formatMw(Number(latest["Wind (MW)"])), Wind, "text-emerald-600"],
            ["Solar generation", formatMw(Number(latest["Solar (MW)"])), Sun, "text-amber-500"],
            ["Average demand", formatMw(Number(averages.demand_mw)), Gauge, "text-slate-600"],
          ].map(([label, value, Icon, tone]) => (
            <div key={String(label)} className="flex items-center gap-3 py-4 first:pt-1">
              <Icon size={18} className={String(tone)} />
              <span className="text-sm text-slate-600">{String(label)}</span>
              <strong className="ml-auto text-sm text-slate-950">{String(value)}</strong>
            </div>
          ))}
        </article>
      </section>

      <section className="grid gap-5 xl:grid-cols-[minmax(0,1.35fr)_minmax(330px,1fr)]">
        <article className="panel">
          <div className="panel-heading">
            <div>
              <p className="kicker">Renewable contribution</p>
              <h3>Wind and solar generation</h3>
            </div>
          </div>
          {readings.length ? <RenewableChart readings={readings} /> : <EmptyState />}
        </article>
        <article className="panel">
          <div className="panel-heading">
            <div>
              <p className="kicker">Model activity</p>
              <h3>Recent anomaly readings</h3>
            </div>
            <Siren size={18} className="text-[#ff6b35]" />
          </div>
          <div className="space-y-1">
            {anomalies.length ? (
              anomalies.slice(0, 5).map((item) => (
                <div className="activity-row" key={item.id}>
                  <span className="activity-mark" />
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-slate-800">
                      {formatMw(item.demand)} demand
                    </p>
                    <p className="text-xs text-slate-500">{formatDateTime(item.timestamp, true)}</p>
                  </div>
                  <span className="severity severity-review">Review</span>
                </div>
              ))
            ) : (
              <EmptyState label="No anomaly readings returned" />
            )}
          </div>
        </article>
      </section>

      <section className="grid gap-5 lg:grid-cols-[1.25fr_1fr]">
        <article className="peak-strip">
          <div className="peak-icon">
            <CalendarClock size={22} />
          </div>
          <div>
            <p className="kicker !text-slate-400">Historical maximum</p>
            <h3 className="mt-1 text-lg font-semibold text-white">
              Peak demand: {formatMw(Number(peak["Demand (MW)"]))}
            </h3>
            <p className="mt-1 text-xs text-slate-400">{formatDateTime(peak.Timestamp)}</p>
          </div>
        </article>
        <article className="agent-preview">
          <div className="flex items-start gap-3">
            <div className="agent-icon">
              <Bot size={20} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-semibold text-slate-950">AI insights</h3>
                <span className="planned-badge">Planned</span>
              </div>
              <p className="mt-2 text-sm leading-6 text-slate-600">
                The Energy Agent endpoint is not connected yet. This panel will surface explanations
                and recommendations without fabricating them in the meantime.
              </p>
            </div>
          </div>
        </article>
      </section>
    </div>
  );
}
