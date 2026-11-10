import { ChevronLeft, ChevronRight, RefreshCw } from "lucide-react";

export function PageIntro({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="page-intro">
      <div>
        <h2>{title}</h2>
        <p>{description}</p>
      </div>
      {action}
    </div>
  );
}

export function RefreshButton({ onClick, loading }: { onClick: () => void; loading?: boolean }) {
  return (
    <button className="button-secondary" onClick={onClick} disabled={loading}>
      <RefreshCw size={15} className={loading ? "animate-spin" : ""} />
      Refresh
    </button>
  );
}

export function DateFilters({
  start,
  end,
  onStart,
  onEnd,
  onApply,
  onClear,
  error,
}: {
  start: string;
  end: string;
  onStart: (value: string) => void;
  onEnd: (value: string) => void;
  onApply: () => void;
  onClear: () => void;
  error?: string;
}) {
  return (
    <div className="filter-bar">
      <label>
        <span>Start date</span>
        <input type="datetime-local" value={start} onChange={(e) => onStart(e.target.value)} />
      </label>
      <label>
        <span>End date</span>
        <input type="datetime-local" value={end} onChange={(e) => onEnd(e.target.value)} />
      </label>
      <button className="button-primary" onClick={onApply}>
        Apply range
      </button>
      <button className="button-ghost" onClick={onClear}>
        Clear
      </button>
      {error && <p className="basis-full text-xs font-medium text-red-600">{error}</p>}
    </div>
  );
}

export function Pagination({
  page,
  pageSize,
  count,
  total,
  onPage,
}: {
  page: number;
  pageSize: number;
  count: number;
  total?: number | null;
  onPage: (page: number) => void;
}) {
  const from = count ? page * pageSize + 1 : 0;
  const to = page * pageSize + count;
  const hasNext = total != null ? to < total : count === pageSize;
  return (
    <div className="pagination">
      <p>
        Showing{" "}
        <strong>
          {from}–{to}
        </strong>
        {total != null && (
          <>
            {" "}
            of <strong>{new Intl.NumberFormat("en-IN").format(total)}</strong>
          </>
        )}
      </p>
      <div className="flex gap-2">
        <button className="icon-button" disabled={page === 0} onClick={() => onPage(page - 1)}>
          <ChevronLeft size={17} />
        </button>
        <button className="icon-button" disabled={!hasNext} onClick={() => onPage(page + 1)}>
          <ChevronRight size={17} />
        </button>
      </div>
    </div>
  );
}
