import { useMemo, useState } from "react";
import { Activity, ShieldAlert, Siren, Zap } from "lucide-react";
import { api } from "../services/api";
import { useRemote } from "../hooks/useRemote";
import {
  extractTotal,
  formatDateTime,
  formatMw,
  normalizeReadings,
  toApiDate,
} from "../utils/energy";
import { DateFilters, PageIntro, Pagination, RefreshButton } from "../components/ui/Controls";
import { EmptyState, ErrorState, LoadingState } from "../components/ui/States";
import MetricCard from "../components/dashboard/MetricCard";

const PAGE_SIZE = 20;

export default function Anomalies() {
  const [page, setPage] = useState(0);
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [applied, setApplied] = useState({ start: "", end: "" });
  const [filterError, setFilterError] = useState("");
  const request = useRemote(
    () =>
      Promise.all([
        api.anomalies({
          skip: page * PAGE_SIZE,
          limit: PAGE_SIZE,
          start_date: toApiDate(applied.start),
          end_date: toApiDate(applied.end),
        }),
        api.summary(),
      ]),
    [page, applied.start, applied.end],
  );
  const rows = useMemo(() => normalizeReadings(request.data?.[0], "anomalies"), [request.data]);
  const responseTotal = extractTotal(request.data?.[0]);
  const total =
    applied.start || applied.end
      ? responseTotal
      : (responseTotal ?? Number(request.data?.[1]?.total_anomalies));
  const scored = rows.filter((row) => row.score != null).length;

  const apply = () => {
    if (start && end && new Date(start) > new Date(end)) {
      setFilterError("Start date must be earlier than the end date.");
      return;
    }
    setFilterError("");
    setPage(0);
    setApplied({ start, end });
  };

  return (
    <div className="page-stack">
      <PageIntro
        title="Review model-detected anomalies"
        description="Every record shown here is returned by the existing anomaly detection API; severity is not inferred without backend support."
        action={<RefreshButton onClick={request.refresh} loading={request.loading} />}
      />
      <section className="grid gap-4 sm:grid-cols-3">
        <MetricCard
          label="Total anomalies"
          value={total == null ? "Unavailable" : new Intl.NumberFormat("en-IN").format(total)}
          detail="For the active dataset"
          icon={Siren}
          tone="orange"
        />
        <MetricCard
          label="Visible records"
          value={String(rows.length)}
          detail={`Page ${page + 1}`}
          icon={Activity}
        />
        <MetricCard
          label="Scores available"
          value={String(scored)}
          detail="In the current response"
          icon={ShieldAlert}
          tone="blue"
        />
      </section>
      <DateFilters
        start={start}
        end={end}
        onStart={setStart}
        onEnd={setEnd}
        onApply={apply}
        onClear={() => {
          setStart("");
          setEnd("");
          setApplied({ start: "", end: "" });
          setPage(0);
          setFilterError("");
        }}
        error={filterError}
      />
      {request.error && <ErrorState message={request.error} retry={request.refresh} />}
      {request.loading && !request.data ? (
        <LoadingState />
      ) : (
        <article className="panel !p-0 overflow-hidden">
          <div className="panel-heading p-5 sm:p-6">
            <div>
              <p className="kicker">Detection output</p>
              <h3>Anomaly readings</h3>
            </div>
            <span className="data-chip">
              <Siren size={12} /> Model flagged
            </span>
          </div>
          {rows.length ? (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Timestamp</th>
                    <th>Demand</th>
                    <th>Generation</th>
                    <th>Anomaly score</th>
                    <th>Severity</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.id}>
                      <td>{formatDateTime(row.timestamp)}</td>
                      <td>{formatMw(row.demand)}</td>
                      <td>{formatMw(row.generation)}</td>
                      <td>{row.score == null ? "Not provided" : row.score.toFixed(4)}</td>
                      <td>
                        <span className="severity severity-neutral">Not classified</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState label="No anomalies match the selected range" />
          )}
          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            count={rows.length}
            total={total}
            onPage={setPage}
          />
        </article>
      )}
      <div className="info-callout">
        <ShieldAlert size={18} />
        <p>
          <strong>Severity is intentionally unassigned.</strong> The current API contract does not
          define severity, so the interface avoids presenting a UI interpretation as model output.
        </p>
      </div>
    </div>
  );
}
