
import { useEffect, useState } from "react";
import {
  Activity,
  Bot,
  CalendarClock,
  Gauge,
  RadioTower,
  Siren,
  Sun,
  Wind,
  Zap,
  Lightbulb,
} from "lucide-react";
import { api, apiErrorMessage, type Recommendation } from "../services/api";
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
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [recommendationError, setRecommendationError] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    setRecommendationError("");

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

        if (!active) return;

        setReadings(normalizeReadings(readingPayload));
        setAnomalies(normalizeReadings(anomalyPayload, "anomalies").reverse());

        // Load recommendations separately so a recommendation error
        // does not prevent the other dashboard sections from loading.
        try {
          const recommendationData = await api.recommendations();

          if (active) {
            setRecommendations(recommendationData.recommendations || []);
          }
        } catch (reason) {
          if (active) {
            setRecommendationError(apiErrorMessage(reason));
          }
        }
      })
      .catch((reason) => active && setError(apiErrorMessage(reason)))
      .finally(() => active && setLoading(false));

    return () => {
      active = false;
    };
  }, [nonce]);

  if (loading && !summary) {
    return <LoadingState label="Building the operations overview" />;
  }

  if (error && !summary) {
    return <ErrorState message={error} retry={() => setNonce((n) => n + 1)} />;
  }

  const latest = (summary?.latest_reading || {}) as RawRecord;
  const peak = (summary?.peak_demand || {}) as RawRecord;
  const averages = (summary?.averages || {}) as RawRecord;

  return (
    <div className="page-stack">
      <PageIntro
        title="Grid performance at a glance"
        description="Verified energy telemetry and anomaly intelligence from the connected FacilityOps data pipeline."
        action={
          <RefreshButton
            loading={loading}
            onClick={() => setNonce((n) => n + 1)}
          />
        }
      />

      {error && (
        <ErrorState
          message={error}
          retry={() => setNonce((n) => n + 1)}
        />
      )}

      {/* Dashboard metrics */}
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

      {/* Demand and current generation */}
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
            [
              "Wind generation",
              formatMw(Number(latest["Wind (MW)"])),
              Wind,
              "text-emerald-600",
            ],
            [
              "Solar generation",
              formatMw(Number(latest["Solar (MW)"])),
              Sun,
              "text-amber-500",
            ],
            [
              "Average demand",
              formatMw(Number(averages.demand_mw)),
              Gauge,
              "text-slate-600",
            ],
          ].map(([label, value, Icon, tone]) => (
            <div
              key={String(label)}
              className="flex items-center gap-3 py-4 first:pt-1"
            >
              <Icon size={18} className={String(tone)} />
              <span className="text-sm text-slate-600">
                {String(label)}
              </span>
              <strong className="ml-auto text-sm text-slate-950">
                {String(value)}
              </strong>
            </div>
          ))}
        </article>
      </section>

      {/* Renewable generation and anomalies */}
      <section className="grid gap-5 xl:grid-cols-[minmax(0,1.35fr)_minmax(330px,1fr)]">
        <article className="panel">
          <div className="panel-heading">
            <div>
              <p className="kicker">Renewable contribution</p>
              <h3>Wind and solar generation</h3>
            </div>
          </div>

          {readings.length ? (
            <RenewableChart readings={readings} />
          ) : (
            <EmptyState />
          )}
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
                    <p className="text-xs text-slate-500">
                      {formatDateTime(item.timestamp, true)}
                    </p>
                  </div>
                  <span className="severity severity-review">
                    Review
                  </span>
                </div>
              ))
            ) : (
              <EmptyState label="No anomaly readings returned" />
            )}
          </div>
        </article>
      </section>

      {/* Energy efficiency recommendations */}
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="kicker">AI-powered energy intelligence</p>
            <h3>Energy Efficiency Recommendations</h3>
            <p className="mt-1 text-sm text-slate-500">
              Recommendations generated from historical energy readings and detected anomalies.
            </p>
          </div>
          <Lightbulb size={22} className="text-amber-500" />
        </div>

        {recommendationError ? (
          <p className="text-sm text-red-600">
            Unable to load recommendations: {recommendationError}
          </p>
        ) : recommendations.length > 0 ? (
          <div className="grid gap-4 md:grid-cols-2">
            {recommendations.map((item) => (
              <article
                key={item.id}
                className="rounded-xl border border-slate-200 bg-white p-5"
              >
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    {item.category.replace(/_/g, " ")}
                  </span>

                  <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-700">
                    {item.priority} priority
                  </span>
                </div>

                <h4 className="text-base font-semibold text-slate-900">
                  {item.title}
                </h4>

                <p className="mt-2 text-sm leading-6 text-slate-600">
                  {item.description}
                </p>

                {item.suggested_actions?.length > 0 && (
                  <div className="mt-4">
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                      Suggested actions
                    </p>

                    <ul className="mt-2 list-disc space-y-2 pl-5 text-sm text-slate-700">
                      {item.suggested_actions.map((action, index) => (
                        <li key={index}>{action}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </article>
            ))}
          </div>
        ) : (
          <EmptyState label="No recommendations available" />
        )}
      </section>

      {/* Historical peak and Energy Agent */}
      <section className="grid gap-5 lg:grid-cols-[1.25fr_1fr]">
        <article className="peak-strip">
          <div className="peak-icon">
            <CalendarClock size={22} />
          </div>

          <div>
            <p className="kicker !text-slate-400">
              Historical maximum
            </p>
            <h3 className="mt-1 text-lg font-semibold text-white">
              Peak demand: {formatMw(Number(peak["Demand (MW)"]))}
            </h3>
            <p className="mt-1 text-xs text-slate-400">
              {formatDateTime(peak.Timestamp)}
            </p>
          </div>
        </article>

        <article className="agent-preview">
          <div className="flex items-start gap-3">
            <div className="agent-icon">
              <Bot size={20} />
            </div>

            <div>
              <h3 className="font-semibold text-slate-950">
                AI Energy Agent
              </h3>

              <p className="mt-2 text-sm leading-6 text-slate-600">
                Ask the Energy Agent questions about energy demand,
                anomalies and historical grid performance.
              </p>

              <a
                href="/agent"
                className="mt-3 inline-block text-sm font-semibold text-blue-700 hover:underline"
              >
                Open Energy Agent →
              </a>
            </div>
          </div>
        </article>
      </section>
    </div>
  );
}
