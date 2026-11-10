export type RawRecord = Record<string, unknown>;

export type EnergyReading = {
  id: string;
  timestamp: string;
  demand: number | null;
  generation: number | null;
  wind: number | null;
  solar: number | null;
  score: number | null;
  raw: RawRecord;
};

const first = (record: RawRecord, keys: string[]) => {
  for (const key of keys) {
    if (record[key] !== undefined && record[key] !== null) return record[key];
  }
  return null;
};

const number = (value: unknown) => {
  if (value === null || value === undefined || value === "") return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
};

const text = (value: unknown) => (value == null ? "" : String(value));

export function normalizeReading(record: RawRecord, index = 0): EnergyReading {
  const timestamp = text(first(record, ["Timestamp", "timestamp", "datetime", "date_time"]));
  return {
    id: text(first(record, ["_id", "id"])) || `${timestamp}-${index}`,
    timestamp,
    demand: number(first(record, ["Demand (MW)", "demand_mw", "demand"])),
    generation: number(
      first(record, [
        "Total Generation (MW)",
        "total_generation_mw",
        "total_generation",
        "generation_mw",
      ]),
    ),
    wind: number(first(record, ["Wind (MW)", "Wind Generation (MW)", "wind_mw", "wind"])),
    solar: number(first(record, ["Solar (MW)", "Solar Generation (MW)", "solar_mw", "solar"])),
    score: number(first(record, ["anomaly_score", "Anomaly Score", "score", "decision_score"])),
    raw: record,
  };
}

export function extractList(payload: unknown, candidates: string[]) {
  if (Array.isArray(payload)) return payload as RawRecord[];
  if (!payload || typeof payload !== "object") return [];
  const object = payload as RawRecord;
  for (const key of [...candidates, "items", "data", "results"]) {
    if (Array.isArray(object[key])) return object[key] as RawRecord[];
  }
  return [];
}

export function extractTotal(payload: unknown) {
  if (!payload || typeof payload !== "object") return null;
  return number(first(payload as RawRecord, ["total", "count", "total_count"]));
}

export function normalizeReadings(payload: unknown, type = "readings") {
  return extractList(payload, [type, `energy_${type}`]).map(normalizeReading);
}

export const formatMw = (value: number | null | undefined, compact = false) => {
  if (value == null || !Number.isFinite(value)) return "Unavailable";
  return `${new Intl.NumberFormat("en-IN", {
    notation: compact ? "compact" : "standard",
    maximumFractionDigits: compact ? 1 : 0,
  }).format(value)} MW`;
};

export const formatNumber = (value: number | null | undefined) =>
  value == null || !Number.isFinite(value)
    ? "Unavailable"
    : new Intl.NumberFormat("en-IN").format(value);

export const formatDateTime = (value: unknown, short = false) => {
  if (!value) return "Unavailable";
  const date = new Date(String(value));
  if (Number.isNaN(date.getTime())) return String(value);
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: short ? "short" : "long",
    year: short ? undefined : "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(date);
};

export const chartTime = (value: string) => {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
  }).format(date);
};

export function toApiDate(value: string) {
  return value ? `${value}:00` : undefined;
}

export function getEventValue(record: RawRecord, keys: string[]) {
  return first(record, keys);
}

export function eventDuration(start: unknown, end: unknown, supplied?: unknown) {
  if (supplied != null) return String(supplied);
  const startDate = new Date(String(start));
  const endDate = new Date(String(end));
  if (Number.isNaN(startDate.getTime()) || Number.isNaN(endDate.getTime())) return "Unavailable";
  const hours = Math.max(0, (endDate.getTime() - startDate.getTime()) / 3600000);
  return hours < 24 ? `${hours.toFixed(1)} hours` : `${(hours / 24).toFixed(1)} days`;
}
