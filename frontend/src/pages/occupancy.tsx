
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Building2,
  Users,
  Gauge,
  RefreshCw,
  Clock,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";
import { occupancyApi } from "../services/api";

interface Facility {
  facility_id: string;
  facility_name?: string;
  name?: string;
  location?: string;
}

interface Zone {
  zone_id: string;
  zone_name: string;
  zone_type?: string;
  capacity: number;
  occupancy_count: number;
  utilization_percentage: number;
  is_overcrowded: boolean;
  timestamp?: string;
}

interface Reading {
  timestamp: string;
  occupancy_count: number;
  zone_id: string;
  zone_name?: string;
  utilization_percentage?: number;
}

interface OvercrowdingRecord {
  timestamp: string;
  zone_id: string;
  zone_name?: string;
  occupancy_count: number;
  capacity: number;
  utilization_percentage?: number;
}

interface Summary {
  facility?: Facility;
  total_zones: number;
  total_capacity: number;
  total_occupancy: number;
  overall_utilization_percentage: number;
  overcrowded_zones: number;
  zones: Zone[];
  data_source?: string;
}

interface HistoryResponse {
  readings: Reading[];
}

interface OvercrowdingResponse {
  overcrowding_records: OvercrowdingRecord[];
}

const formatNumber = (value: number) =>
  new Intl.NumberFormat("en-IN").format(value ?? 0);

const formatPercent = (value: number) =>
  `${Number(value ?? 0).toFixed(1)}%`;

const formatTime = (value: string) =>
  new Date(value).toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
  });

export default function Occupancy() {
  const [facilities, setFacilities] = useState<Facility[]>([]);
  const [facilityId, setFacilityId] = useState("");
  const [summary, setSummary] = useState<Summary | null>(null);
  const [history, setHistory] = useState<Reading[]>([]);
  const [overcrowding, setOvercrowding] = useState<OvercrowdingRecord[]>([]);
  const [selectedZone, setSelectedZone] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadFacilities = useCallback(async () => {
    const data = await occupancyApi.facilities();
    const items: Facility[] = data.facilities ?? [];
    setFacilities(items);

    if (items.length > 0) {
      setFacilityId((current) =>
        current && items.some((item) => item.facility_id === current)
          ? current
          : items[0].facility_id
      );
    }
  }, []);

  const loadDashboard = useCallback(async (id: string) => {
    if (!id) return;

    setLoading(true);
    setError("");

    try {
      const [summaryResponse, historyResponse, overcrowdingResponse] =
        await Promise.all([
          occupancyApi.summary(id),
          occupancyApi.history(id, 24),
          occupancyApi.overcrowding(id, 20),
        ]);

      const summaryData = summaryResponse as Summary;
      const historyData = historyResponse as HistoryResponse;
      const overcrowdingData =
        overcrowdingResponse as OvercrowdingResponse;
      setSummary(summaryData);
      setHistory(historyData.readings ?? []);
      setOvercrowding(overcrowdingData.overcrowding_records ?? []);

      setSelectedZone((current) => {
        if (
          current &&
          summaryData.zones?.some((zone) => zone.zone_id === current)
        ) {
          return current;
        }
        return "";
      });
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          err?.message ||
          "Unable to load occupancy dashboard data."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadFacilities().catch((err: any) => {
      setError(
        err?.response?.data?.detail ||
          err?.message ||
          "Unable to load facilities."
      );
      setLoading(false);
    });
  }, [loadFacilities]);

  useEffect(() => {
    if (facilityId) {
      loadDashboard(facilityId);
    }
  }, [facilityId, loadDashboard]);

  const selectedFacility = facilities.find(
    (facility) => facility.facility_id === facilityId
  );

  const chartData = useMemo(() => {
    const filtered = selectedZone
      ? history.filter((reading) => reading.zone_id === selectedZone)
      : history;

    const grouped = new Map<string, number[]>();

    filtered.forEach((reading) => {
      const time = new Date(reading.timestamp);
      const label = time.toLocaleString("en-IN", {
        day: "2-digit",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
      });

      if (!grouped.has(label)) grouped.set(label, []);
      grouped.get(label)!.push(Number(reading.occupancy_count ?? 0));
    });

    return Array.from(grouped.entries())
      .map(([time, values]) => ({
        time,
        occupancy: Math.round(
          values.reduce((sum, value) => sum + value, 0) / values.length
        ),
      }))
      .slice(-48);
  }, [history, selectedZone]);

  const zones = summary?.zones ?? [];

  const kpis = [
    {
      label: "Current Occupancy",
      value: formatNumber(summary?.total_occupancy ?? 0),
      icon: Users,
      description: "People across all zones",
    },
    {
      label: "Total Capacity",
      value: formatNumber(summary?.total_capacity ?? 0),
      icon: Building2,
      description: "Available facility capacity",
    },
    {
      label: "Overall Utilization",
      value: formatPercent(summary?.overall_utilization_percentage ?? 0),
      icon: Gauge,
      description: "Current capacity utilization",
    },
    {
      label: "Overcrowded Zones",
      value: formatNumber(summary?.overcrowded_zones ?? 0),
      icon: AlertTriangle,
      description: "Zones above their capacity",
    },
  ];

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
        <div>
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <Activity size={16} />
            Facility Intelligence
          </div>
          <h1 className="mt-1 text-2xl font-semibold text-slate-900">
            Occupancy Intelligence
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Monitor facility utilization, zone activity, and overcrowding.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={facilityId}
            onChange={(event) => setFacilityId(event.target.value)}
            className="min-w-56 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 outline-none focus:border-blue-500"
          >
            {facilities.map((facility) => (
              <option
                key={facility.facility_id}
                value={facility.facility_id}
              >
                {facility.facility_name ||
                  facility.name ||
                  facility.facility_id}
              </option>
            ))}
          </select>

          <button
            onClick={() => facilityId && loadDashboard(facilityId)}
            disabled={loading || !facilityId}
            className="flex items-center gap-2 rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw size={15} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>
        </div>
      </div>

      {selectedFacility && (
        <div className="rounded-xl border border-slate-200 bg-white px-4 py-3">
          <p className="text-sm font-medium text-slate-800">
            {selectedFacility.facility_name ||
              selectedFacility.name ||
              selectedFacility.facility_id}
          </p>
          <p className="text-xs text-slate-500">
            {selectedFacility.location || selectedFacility.facility_id}
            {summary?.data_source
              ? ` · Data source: ${summary.data_source}`
              : ""}
          </p>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500">
          Loading occupancy intelligence...
        </div>
      ) : summary ? (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {kpis.map((item) => {
              const Icon = item.icon;

              return (
                <div
                  key={item.label}
                  className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
                >
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">{item.label}</p>
                    <div className="rounded-lg bg-slate-100 p-2 text-slate-600">
                      <Icon size={18} />
                    </div>
                  </div>
                  <p className="mt-3 text-2xl font-semibold text-slate-900">
                    {item.value}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    {item.description}
                  </p>
                </div>
              );
            })}
          </div>

          <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
            <section className="rounded-xl border border-slate-200 bg-white p-5 xl:col-span-2">
              <div className="mb-5 flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                <div>
                  <h2 className="font-semibold text-slate-900">
                    Occupancy Trend
                  </h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Historical readings from the last 24 hours
                  </p>
                </div>

                <select
                  value={selectedZone}
                  onChange={(event) => setSelectedZone(event.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="">All zones (average)</option>
                  {zones.map((zone) => (
                    <option key={zone.zone_id} value={zone.zone_id}>
                      {zone.zone_name}
                    </option>
                  ))}
                </select>
              </div>

              {chartData.length > 0 ? (
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={chartData}>
                      <defs>
                        <linearGradient
                          id="occupancyGradient"
                          x1="0"
                          y1="0"
                          x2="0"
                          y2="1"
                        >
                          <stop
                            offset="5%"
                            stopColor="#2563eb"
                            stopOpacity={0.25}
                          />
                          <stop
                            offset="95%"
                            stopColor="#2563eb"
                            stopOpacity={0}
                          />
                        </linearGradient>
                      </defs>
                      <CartesianGrid
                        strokeDasharray="3 3"
                        vertical={false}
                      />
                      <XAxis
                        dataKey="time"
                        tick={{ fontSize: 11 }}
                        minTickGap={25}
                      />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Area
                        type="monotone"
                        dataKey="occupancy"
                        name="Occupancy"
                        stroke="#2563eb"
                        strokeWidth={2}
                        fill="url(#occupancyGradient)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="flex h-72 items-center justify-center text-sm text-slate-500">
                  No occupancy history available for this selection.
                </div>
              )}
            </section>

            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <h2 className="font-semibold text-slate-900">
                Occupancy Overview
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Current facility zone status
              </p>

              <div className="mt-5 space-y-4">
                {zones.map((zone) => (
                  <div key={zone.zone_id}>
                    <div className="mb-1 flex items-center justify-between gap-2">
                      <span className="truncate text-sm font-medium text-slate-700">
                        {zone.zone_name}
                      </span>
                      <span className="text-xs text-slate-500">
                        {formatPercent(zone.utilization_percentage)}
                      </span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={`h-full rounded-full ${
                          zone.is_overcrowded
                            ? "bg-red-500"
                            : zone.utilization_percentage >= 80
                              ? "bg-amber-500"
                              : "bg-blue-500"
                        }`}
                        style={{
                          width: `${Math.min(
                            Math.max(zone.utilization_percentage, 0),
                            125
                          ) / 1.25}%`,
                        }}
                      />
                    </div>
                    <div className="mt-1 flex justify-between text-xs text-slate-400">
                      <span>
                        {formatNumber(zone.occupancy_count)} /{" "}
                        {formatNumber(zone.capacity)} people
                      </span>
                      {zone.is_overcrowded && (
                        <span className="font-medium text-red-600">
                          Overcrowded
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          </div>

          <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
            <div className="border-b border-slate-200 p-5">
              <h2 className="font-semibold text-slate-900">
                Zone Occupancy Details
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Live snapshot from the latest available readings
              </p>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-3">Zone</th>
                    <th className="px-5 py-3">Type</th>
                    <th className="px-5 py-3">Occupancy</th>
                    <th className="px-5 py-3">Capacity</th>
                    <th className="px-5 py-3">Utilization</th>
                    <th className="px-5 py-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {zones.map((zone) => (
                    <tr key={zone.zone_id} className="hover:bg-slate-50">
                      <td className="px-5 py-3">
                        <div className="font-medium text-slate-800">
                          {zone.zone_name}
                        </div>
                        <div className="text-xs text-slate-400">
                          {zone.zone_id}
                        </div>
                      </td>
                      <td className="px-5 py-3 text-slate-600">
                        {zone.zone_type || "—"}
                      </td>
                      <td className="px-5 py-3 text-slate-700">
                        {formatNumber(zone.occupancy_count)}
                      </td>
                      <td className="px-5 py-3 text-slate-700">
                        {formatNumber(zone.capacity)}
                      </td>
                      <td className="px-5 py-3 text-slate-700">
                        {formatPercent(zone.utilization_percentage)}
                      </td>
                      <td className="px-5 py-3">
                        {zone.is_overcrowded ? (
                          <span className="rounded-full bg-red-50 px-2.5 py-1 text-xs font-medium text-red-700">
                            Overcrowded
                          </span>
                        ) : (
                          <span className="rounded-full bg-green-50 px-2.5 py-1 text-xs font-medium text-green-700">
                            Normal
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
            <div className="flex items-center gap-2 border-b border-slate-200 p-5">
              <AlertTriangle size={18} className="text-amber-600" />
              <div>
                <h2 className="font-semibold text-slate-900">
                  Overcrowding Records
                </h2>
                <p className="mt-1 text-xs text-slate-500">
                  Latest recorded capacity threshold breaches
                </p>
              </div>
            </div>

            {overcrowding.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="px-5 py-3">Zone</th>
                      <th className="px-5 py-3">Occupancy</th>
                      <th className="px-5 py-3">Capacity</th>
                      <th className="px-5 py-3">Utilization</th>
                      <th className="px-5 py-3">Recorded At</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {overcrowding.map((record, index) => (
                      <tr key={`${record.zone_id}-${record.timestamp}-${index}`}>
                        <td className="px-5 py-3">
                          <div className="font-medium text-slate-800">
                            {record.zone_name || record.zone_id}
                          </div>
                          <div className="text-xs text-slate-400">
                            {record.zone_id}
                          </div>
                        </td>
                        <td className="px-5 py-3 text-slate-700">
                          {formatNumber(record.occupancy_count)}
                        </td>
                        <td className="px-5 py-3 text-slate-700">
                          {formatNumber(record.capacity)}
                        </td>
                        <td className="px-5 py-3 font-medium text-red-600">
                          {formatPercent(record.utilization_percentage ?? 0)}
                        </td>
                        <td className="px-5 py-3 text-slate-500">
                          <span className="inline-flex items-center gap-1">
                            <Clock size={13} />
                            {new Date(record.timestamp).toLocaleString("en-IN")}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-8 text-center text-sm text-slate-500">
                No overcrowding records found for this facility.
              </div>
            )}
          </section>
        </>
      ) : (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          Select a facility to view occupancy intelligence.
        </div>
      )}
    </div>
  );
}
