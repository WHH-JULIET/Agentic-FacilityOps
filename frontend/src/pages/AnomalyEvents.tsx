import { useMemo, useState } from "react";
import { ArrowRight, Clock3, RadioTower, X } from "lucide-react";
import { api } from "../services/api";
import { useRemote } from "../hooks/useRemote";
import { EmptyState, ErrorState, LoadingState } from "../components/ui/States";
import { PageIntro, Pagination, RefreshButton } from "../components/ui/Controls";
import {
  eventDuration,
  extractList,
  extractTotal,
  formatDateTime,
  formatMw,
  getEventValue,
  type RawRecord,
} from "../utils/energy";

const PAGE_SIZE = 100;

const fields = (event: RawRecord) => {
  const start = getEventValue(event, ["start_time", "start_timestamp", "Start Time", "start"]);
  const end = getEventValue(event, ["end_time", "end_timestamp", "End Time", "end"]);
  return {
    id: String(getEventValue(event, ["_id", "id", "event_id"]) || `${start}-${end}`),
    start,
    end,
    count: getEventValue(event, [
      "anomaly_count",
      "num_anomalies",
      "number_of_anomalies",
      "reading_count",
      "count",
    ]),
    demand: Number(
      getEventValue(event, ["average_demand", "avg_demand", "average_demand_mw", "avg_demand_mw"]),
    ),
    generation: Number(
      getEventValue(event, [
        "average_generation",
        "avg_generation",
        "average_generation_mw",
        "avg_generation_mw",
        "average_total_generation_mw",
        "avg_total_generation_mw",
      ]),
    ),
    duration: eventDuration(start, end, getEventValue(event, ["duration", "duration_hours"])),
  };
};

export default function AnomalyEvents() {
  const [page, setPage] = useState(0);
  const [selected, setSelected] = useState<RawRecord | null>(null);
  const request = useRemote(
    () => Promise.all([api.events({ skip: page * PAGE_SIZE, limit: PAGE_SIZE }), api.summary()]),
    [page],
  );
  const events = useMemo(
    () => extractList(request.data?.[0], ["events", "anomaly_events"]),
    [request.data],
  );
  const responseTotal = extractTotal(request.data?.[0]);
  const total = responseTotal ?? Number(request.data?.[1]?.total_anomaly_events);

  return (
    <div className="page-stack">
      <PageIntro
        title="Investigate grouped anomaly events"
        description="Related anomalous readings grouped by the existing event pipeline. Date filtering is omitted because the events endpoint supports pagination only."
        action={<RefreshButton onClick={request.refresh} loading={request.loading} />}
      />
      <div className="info-callout">
        <RadioTower size={18} />
        <p>
          <strong>
            {Number.isFinite(total) ? new Intl.NumberFormat("en-IN").format(total) : "—"} grouped
            events.
          </strong>{" "}
          Select a row to inspect all fields returned by the backend.
        </p>
      </div>
      {request.error && <ErrorState message={request.error} retry={request.refresh} />}
      {request.loading && !request.data ? (
        <LoadingState />
      ) : (
        <article className="panel !p-0 overflow-hidden">
          <div className="panel-heading p-5 sm:p-6">
            <div>
              <p className="kicker">Event archive</p>
              <h3>Grouped anomaly events</h3>
            </div>
            <span className="data-chip">
              <Clock3 size={12} /> {PAGE_SIZE} per page
            </span>
          </div>
          {events.length ? (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Start time</th>
                    <th>End time</th>
                    <th>Duration</th>
                    <th>Readings</th>
                    <th>Average demand</th>
                    <th>Average generation</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {events.map((event) => {
                    const item = fields(event);
                    return (
                      <tr key={item.id}>
                        <td>{formatDateTime(item.start)}</td>
                        <td>{formatDateTime(item.end)}</td>
                        <td>{item.duration}</td>
                        <td>{item.count == null ? "Unavailable" : String(item.count)}</td>
                        <td>{formatMw(Number.isFinite(item.demand) ? item.demand : null)}</td>
                        <td>
                          {formatMw(Number.isFinite(item.generation) ? item.generation : null)}
                        </td>
                        <td>
                          <button className="row-action" onClick={() => setSelected(event)}>
                            Details <ArrowRight size={13} />
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState label="No anomaly events returned" />
          )}
          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            count={events.length}
            total={total}
            onPage={setPage}
          />
        </article>
      )}
      {selected && (
        <div className="modal-backdrop" role="presentation" onMouseDown={() => setSelected(null)}>
          <section
            className="detail-drawer"
            role="dialog"
            aria-modal="true"
            onMouseDown={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between border-b border-slate-200 p-6">
              <div>
                <p className="kicker">Backend record</p>
                <h3 className="mt-1 text-xl font-semibold">Event details</h3>
              </div>
              <button className="icon-button" onClick={() => setSelected(null)}>
                <X size={18} />
              </button>
            </div>
            <div className="space-y-3 overflow-y-auto p-6">
              {Object.entries(selected).map(([key, value]) => (
                <div className="detail-row" key={key}>
                  <span>{key.replace(/_/g, " ")}</span>
                  <strong>
                    {typeof value === "object"
                      ? JSON.stringify(value)
                      : String(value ?? "Unavailable")}
                  </strong>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
