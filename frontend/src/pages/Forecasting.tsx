
import { useEffect, useState } from "react";
import {
  apiErrorMessage,
  occupancyApi,
  occupancyForecastApi,
  type OccupancyFacility,
  type OccupancyZone,
  type OccupancyForecastResponse,
} from "../services/api";

export default function Forecasting() {
  const [facilities, setFacilities] = useState<OccupancyFacility[]>([]);
  const [zones, setZones] = useState<OccupancyZone[]>([]);
  const [facilityId, setFacilityId] = useState("");
  const [zoneId, setZoneId] = useState("");
  const [hours, setHours] = useState(24);
  const [forecast, setForecast] = useState<OccupancyForecastResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadFacilities() {
      try {
        setLoading(true);
        const result = await occupancyApi.facilities();
        setFacilities(result.facilities ?? []);

        if (result.facilities?.length) {
          setFacilityId(result.facilities[0].facility_id);
        } else {
          setError("No occupancy facilities found.");
        }
      } catch (err) {
        setError(apiErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }

    loadFacilities();
  }, []);

  useEffect(() => {
    if (!facilityId) return;

    async function loadZones() {
      try {
        setError("");
        setForecast(null);
        const result = await occupancyApi.summary(facilityId);
        const availableZones = (result as any).zones ?? [];
        setZones(availableZones);

        if (availableZones.length) {
          setZoneId((current) =>
            availableZones.some((zone: OccupancyZone) => zone.zone_id === current)
              ? current
              : availableZones[0].zone_id
          );
        } else {
          setZoneId("");
          setError("No zones found for this facility.");
        }
      } catch (err) {
        setError(apiErrorMessage(err));
      }
    }

    loadZones();
  }, [facilityId]);

  useEffect(() => {
    if (!facilityId || !zoneId) return;

    async function loadForecast() {
      try {
        setLoading(true);
        setError("");
        const result = await occupancyForecastApi.forecast(
          facilityId,
          zoneId,
          hours
        );
        setForecast(result);
      } catch (err) {
        setForecast(null);
        setError(apiErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }

    loadForecast();
  }, [facilityId, zoneId, hours]);

  const riskCount =
    forecast?.forecast.filter((point) => point.overcrowding_risk).length ?? 0;

  const peakOccupancy = forecast?.forecast.length
    ? Math.max(
        ...forecast.forecast.map((point) => point.predicted_occupancy)
      )
    : 0;

  const peakUtilization = forecast?.forecast.length
    ? Math.max(
        ...forecast.forecast.map((point) => point.utilization_percentage)
      )
    : 0;

  const formatTime = (value: string) =>
    new Date(value).toLocaleString();

  const cardStyle: React.CSSProperties = {
    background: "var(--card, #ffffff)",
    border: "1px solid var(--border, #e5e7eb)",
    borderRadius: 12,
    padding: 18,
    minWidth: 0,
  };

  const selectStyle: React.CSSProperties = {
    width: "100%",
    padding: "10px 12px",
    borderRadius: 8,
    border: "1px solid var(--border, #d1d5db)",
    background: "var(--background, #ffffff)",
    color: "inherit",
  };

  return (
    <div style={{ padding: 24, maxWidth: 1200, margin: "0 auto" }}>
      <div style={{ marginBottom: 24 }}>
        <h1 style={{ fontSize: 26, fontWeight: 700, marginBottom: 6 }}>
          Occupancy Forecasting
        </h1>
        <p style={{ color: "var(--muted-foreground, #6b7280)" }}>
          View predicted occupancy and identify potential overcrowding.
        </p>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
          gap: 16,
          marginBottom: 24,
        }}
      >
        <label>
          <span style={{ display: "block", marginBottom: 8, fontWeight: 600 }}>
            Facility
          </span>
          <select
            style={selectStyle}
            value={facilityId}
            onChange={(event) => setFacilityId(event.target.value)}
          >
            {facilities.map((facility) => (
              <option key={facility.facility_id} value={facility.facility_id}>
                {facility.facility_name || facility.name || facility.facility_id}
              </option>
            ))}
          </select>
        </label>

        <label>
          <span style={{ display: "block", marginBottom: 8, fontWeight: 600 }}>
            Zone
          </span>
          <select
            style={selectStyle}
            value={zoneId}
            onChange={(event) => setZoneId(event.target.value)}
          >
            {zones.map((zone) => (
              <option key={zone.zone_id} value={zone.zone_id}>
                {zone.zone_name || zone.zone_id}
              </option>
            ))}
          </select>
        </label>

        <label>
          <span style={{ display: "block", marginBottom: 8, fontWeight: 600 }}>
            Forecast period
          </span>
          <select
            style={selectStyle}
            value={hours}
            onChange={(event) => setHours(Number(event.target.value))}
          >
            <option value={24}>Next 24 hours</option>
            <option value={48}>Next 48 hours</option>
            <option value={72}>Next 72 hours</option>
          </select>
        </label>
      </div>

      {error && (
        <div
          style={{
            padding: 14,
            borderRadius: 8,
            background: "#fef2f2",
            color: "#b91c1c",
            marginBottom: 20,
          }}
        >
          {error}
        </div>
      )}

      {loading && (
        <p style={{ padding: 20, textAlign: "center" }}>
          Loading occupancy forecast...
        </p>
      )}

      {!loading && forecast && (
        <>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
              gap: 16,
              marginBottom: 24,
            }}
          >
            <div style={cardStyle}>
              <p style={{ color: "#6b7280", margin: 0 }}>Forecast model</p>
              <h3 style={{ marginBottom: 0 }}>{forecast.model}</h3>
            </div>

            <div style={cardStyle}>
              <p style={{ color: "#6b7280", margin: 0 }}>Peak predicted occupancy</p>
              <h2 style={{ marginBottom: 0 }}>{peakOccupancy.toFixed(0)}</h2>
            </div>

            <div style={cardStyle}>
              <p style={{ color: "#6b7280", margin: 0 }}>Peak utilization</p>
              <h2 style={{ marginBottom: 0 }}>{peakUtilization.toFixed(1)}%</h2>
            </div>

            <div style={cardStyle}>
              <p style={{ color: "#6b7280", margin: 0 }}>Overcrowding risk periods</p>
              <h2 style={{ marginBottom: 0, color: riskCount ? "#dc2626" : "#16a34a" }}>
                {riskCount}
              </h2>
            </div>
          </div>

          <div style={{ ...cardStyle, marginBottom: 20 }}>
            <h3 style={{ marginTop: 0 }}>Forecast details</h3>
            <p style={{ color: "#6b7280", fontSize: 13 }}>
              {forecast.facility_id} · {forecast.zone_name} · Next{" "}
              {forecast.forecast_hours} hours
            </p>

            <div style={{ overflowX: "auto" }}>
              <table
                style={{
                  width: "100%",
                  borderCollapse: "collapse",
                  textAlign: "left",
                }}
              >
                <thead>
                  <tr>
                    {["Forecast time", "Predicted occupancy", "Capacity", "Utilization", "Risk"].map(
                      (heading) => (
                        <th
                          key={heading}
                          style={{
                            padding: 12,
                            borderBottom: "1px solid #e5e7eb",
                            whiteSpace: "nowrap",
                          }}
                        >
                          {heading}
                        </th>
                      )
                    )}
                  </tr>
                </thead>
                <tbody>
                  {forecast.forecast.map((point, index) => (
                    <tr key={`${point.timestamp}-${index}`}>
                      <td style={{ padding: 12, borderBottom: "1px solid #eee" }}>
                        {formatTime(point.timestamp)}
                      </td>
                      <td style={{ padding: 12, borderBottom: "1px solid #eee" }}>
                        {point.predicted_occupancy.toFixed(0)}
                      </td>
                      <td style={{ padding: 12, borderBottom: "1px solid #eee" }}>
                        {point.capacity}
                      </td>
                      <td style={{ padding: 12, borderBottom: "1px solid #eee" }}>
                        {point.utilization_percentage.toFixed(1)}%
                      </td>
                      <td style={{ padding: 12, borderBottom: "1px solid #eee" }}>
                        <span
                          style={{
                            color: point.overcrowding_risk ? "#dc2626" : "#16a34a",
                            fontWeight: 600,
                          }}
                        >
                          {point.overcrowding_risk ? "High risk" : "Normal"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <p style={{ color: "#6b7280", fontSize: 12 }}>
            Data source: {forecast.data_source}. {forecast.note}
          </p>
        </>
      )}
    </div>
  );
}
