import { AlertTriangle, Database, RefreshCw } from "lucide-react";

export function LoadingState({ label = "Loading operational data" }: { label?: string }) {
  return (
    <div className="state-panel">
      <RefreshCw className="animate-spin text-[#ff6b35]" size={21} />
      <p>{label}…</p>
    </div>
  );
}

export function ErrorState({ message, retry }: { message: string; retry?: () => void }) {
  return (
    <div className="state-panel state-error">
      <AlertTriangle size={22} />
      <div className="min-w-0 flex-1">
        <p className="font-semibold">Data unavailable</p>
        <p className="mt-1 text-sm opacity-75">{message}</p>
      </div>
      {retry && (
        <button className="button-secondary shrink-0" onClick={retry}>
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ label = "No records found" }: { label?: string }) {
  return (
    <div className="state-panel">
      <Database size={22} className="text-slate-400" />
      <p>{label}</p>
    </div>
  );
}
