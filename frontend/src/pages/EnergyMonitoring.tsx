import { useMemo, useState } from "react";
import { Activity, Database, Sun, Wind, Zap } from "lucide-react";
import { api } from "../services/api";
import { useRemote } from "../hooks/useRemote";
import {
  extractTotal,
  formatDateTime,
  formatMw,
  normalizeReadings,
  toApiDate,
} from "../utils/energy";
import { DemandGenerationChart, RenewableChart } from "../components/charts/EnergyCharts";
import { DateFilters, PageIntro, Pagination, RefreshButton } from "../components/ui/Controls";
import { EmptyState, ErrorState, LoadingState } from "../components/ui/States";

const PAGE_SIZE = 100;

export default function EnergyMonitoring() {
  const [page, setPage] = useState(0);
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [applied, setApplied] = useState({ start: "", end: "" });
  const [filterError, setFilterError] = useState("");

  const request = useRemote(
    () =>
      Promise.all([
        api.readings({
          skip: page * PAGE_SIZE,
          limit: PAGE_SIZE,
          start_date: toApiDate(applied.start),
          end_date: toApiDate(applied.end),
        }),
        api.summary(),
      ]),
    [page, applied.start, applied.end],
  );
  const rows = useMemo(() => normalizeReadings(request.data?.[0]), [request.data]);
  const responseTotal = extractTotal(request.data?.[0]);
  const total =
    applied.start || applied.end
      ? responseTotal
      : (responseTotal ?? Number(request.data?.[1]?.total_readings));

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
        title="Explore energy telemetry"
        description="Inspect historical demand, generation and renewable supply using validated backend date filters."
        action={<RefreshButton onClick={request.refresh} loading={request.loading} />}
      />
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
        <>
          <section className="grid gap-5 xl:grid-cols-2">
            <article className="panel">
              <div className="panel-heading">
                <div>
                  <p className="kicker">Load profile</p>
                  <h3>Demand and generation</h3>
                </div>
                <Activity size={18} className="text-[#1f4e78]" />
              </div>
              {rows.length ? <DemandGenerationChart readings={rows} /> : <EmptyState />}
            </article>
            <article className="panel">
              <div className="panel-heading">
                <div>
                  <p className="kicker">Generation mix</p>
                  <h3>Wind and solar output</h3>
                </div>
                <Wind size={18} className="text-emerald-600" />
              </div>
              {rows.length ? <RenewableChart readings={rows} /> : <EmptyState />}
            </article>
          </section>
          <article className="panel !p-0 overflow-hidden">
            <div className="panel-heading p-5 sm:p-6">
              <div>
                <p className="kicker">Source records</p>
                <h3>Energy readings</h3>
              </div>
              <span className="data-chip">
                <Database size={12} /> API data
              </span>
            </div>
            {rows.length ? (
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Timestamp</th>
                      <th>
                        <Activity size={13} />
                        Demand
                      </th>
                      <th>
                        <Zap size={13} />
                        Generation
                      </th>
                      <th>
                        <Wind size={13} />
                        Wind
                      </th>
                      <th>
                        <Sun size={13} />
                        Solar
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((row) => (
                      <tr key={row.id}>
                        <td>{formatDateTime(row.timestamp)}</td>
                        <td>{formatMw(row.demand)}</td>
                        <td>{formatMw(row.generation)}</td>
                        <td>{formatMw(row.wind)}</td>
                        <td>{formatMw(row.solar)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <EmptyState label="No readings match the selected range" />
            )}
            <Pagination
              page={page}
              pageSize={PAGE_SIZE}
              count={rows.length}
              total={total}
              onPage={setPage}
            />
          </article>
        </>
      )}
    </div>
  );
}
