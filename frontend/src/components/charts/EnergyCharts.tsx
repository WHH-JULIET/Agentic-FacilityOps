import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { chartTime, formatMw, type EnergyReading } from "../../utils/energy";

const tooltipStyle = {
  border: "1px solid #dce2e8",
  borderRadius: 4,
  boxShadow: "0 12px 30px rgba(15, 23, 42, .12)",
  fontSize: 12,
};

const data = (readings: EnergyReading[]) =>
  readings.map((reading) => ({ ...reading, time: chartTime(reading.timestamp) }));

export function DemandGenerationChart({ readings }: { readings: EnergyReading[] }) {
  return (
    <div className="chart-container">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data(readings)} margin={{ top: 8, right: 8, left: -15, bottom: 0 }}>
          <defs>
            <linearGradient id="demand-fill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#1f4e78" stopOpacity={0.24} />
              <stop offset="100%" stopColor="#1f4e78" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e8edf1" />
          <XAxis
            dataKey="time"
            tick={{ fontSize: 10, fill: "#64748b" }}
            tickLine={false}
            axisLine={false}
            minTickGap={46}
          />
          <YAxis
            tick={{ fontSize: 10, fill: "#64748b" }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v) => `${Math.round(v / 1000)}k`}
          />
          <Tooltip contentStyle={tooltipStyle} formatter={(value) => formatMw(Number(value))} />
          <Legend iconType="plainline" wrapperStyle={{ fontSize: 11, paddingTop: 10 }} />
          <Area
            type="monotone"
            dataKey="demand"
            name="Demand"
            stroke="#1f4e78"
            strokeWidth={2}
            fill="url(#demand-fill)"
            connectNulls
          />
          <Line
            type="monotone"
            dataKey="generation"
            name="Generation"
            stroke="#ff6b35"
            strokeWidth={2}
            dot={false}
            connectNulls
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function RenewableChart({ readings }: { readings: EnergyReading[] }) {
  return (
    <div className="chart-container">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data(readings)} margin={{ top: 8, right: 8, left: -15, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e8edf1" />
          <XAxis
            dataKey="time"
            tick={{ fontSize: 10, fill: "#64748b" }}
            tickLine={false}
            axisLine={false}
            minTickGap={46}
          />
          <YAxis
            tick={{ fontSize: 10, fill: "#64748b" }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v) => `${Math.round(v / 1000)}k`}
          />
          <Tooltip contentStyle={tooltipStyle} formatter={(value) => formatMw(Number(value))} />
          <Legend iconType="plainline" wrapperStyle={{ fontSize: 11, paddingTop: 10 }} />
          <Line
            type="monotone"
            dataKey="wind"
            name="Wind"
            stroke="#0f9f8f"
            strokeWidth={2}
            dot={false}
            connectNulls
          />
          <Line
            type="monotone"
            dataKey="solar"
            name="Solar"
            stroke="#e9a23b"
            strokeWidth={2}
            dot={false}
            connectNulls
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
