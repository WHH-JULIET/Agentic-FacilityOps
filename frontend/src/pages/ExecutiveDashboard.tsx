import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BriefcaseBusiness, RefreshCcw, ShieldCheck } from "lucide-react";
import {
  costApi,
  facilityIntelligenceApi,
  occupancyApi,
  reportsApi,
  type CostRecommendation,
  apiErrorMessage,
} from "../services/api";
import MetricCard from "../components/dashboard/MetricCard";
import { ErrorState, LoadingState } from "../components/ui/States";
import { PageIntro, RefreshButton } from "../components/ui/Controls";

export default function ExecutiveDashboard() {
  const [facilityId, setFacilityId] = useState("FAC-001");
  const [facilities, setFacilities] = useState<{ facility_id: string; facility_name?: string }[]>([]);
  const [summary, setSummary] = useState<any>(null);
  const [breakdown, setBreakdown] = useState<any>(null);
  const [recommendations, setRecommendations] = useState<CostRecommendation[]>([]);
  const [occupancy, setOccupancy] = useState<any>(null);
  const [intelligence, setIntelligence] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState("");
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    Promise.all([
      costApi.facilities(),
      costApi.summary(facilityId),
      costApi.breakdown(facilityId),
      costApi.recommendations(facilityId),
      occupancyApi.summary(facilityId),
      facilityIntelligenceApi.summary(facilityId),
    ])
      .then(([facilityPayload, summaryPayload, breakdownPayload, recommendationPayload, occupancyPayload, intelligencePayload]) => {
        if (!active) return;
        setFacilities(facilityPayload.facilities || []);
        setSummary(summaryPayload);
        setBreakdown(breakdownPayload);
        setRecommendations(recommendationPayload.recommendations || []);
        setOccupancy(occupancyPayload);
        setIntelligence(intelligencePayload);
      })
      .catch((reason) => active && setError(apiErrorMessage(reason)))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, [facilityId, nonce]);

  async function runAnalysis() {
    setAnalyzing(true);
    setError("");
    try {
      await costApi.analyze(facilityId);
      await facilityIntelligenceApi.analyze(facilityId);
      setNonce((value) => value + 1);
    } catch (reason) {
      setError(apiErrorMessage(reason));
    } finally {
      setAnalyzing(false);
    }
  }

  async function generateReport(format: "pdf" | "csv") {
    try {
      const report = await reportsApi.generate("Executive Summary Report", facilityId);
      window.open(reportsApi.downloadUrl(report.report_id, format), "_blank", "noopener,noreferrer");
    } catch (reason) {
      setError(apiErrorMessage(reason));
    }
  }

  if (loading && !summary) return <LoadingState label="Loading executive intelligence" />;
  if (error && !summary) return <ErrorState message={error} retry={() => setNonce((value) => value + 1)} />;

  const categoryData = breakdown?.category || [];
  const monthlyData = breakdown?.monthly || [];
  const health = intelligence?.overall_facility_health ?? 0;
  const budgetUtilization = Number(summary?.budget_utilization_percentage || 0);

  return (
    <div className="page-stack">
      <PageIntro
        title="Executive operations overview"
        description="MongoDB-backed cost, occupancy, security, maintenance, and facility health intelligence. Cost values are simulated until verified billing data is imported."
        action={
          <div className="flex flex-wrap gap-2">
            <button className="button-secondary" onClick={() => generateReport("csv")}>Export CSV</button>
            <button className="button-secondary" onClick={() => generateReport("pdf")}>Export PDF</button>
            <RefreshButton loading={loading} onClick={() => setNonce((value) => value + 1)} />
          </div>
        }
      />

      {error && <ErrorState message={error} retry={() => setNonce((value) => value + 1)} />}

      <section className="panel flex flex-col gap-3 sm:flex-row sm:items-end">
        <label className="text-xs font-semibold text-slate-600">
          Facility
          <select className="mt-2 block min-w-56 border border-slate-300 bg-white px-3 py-2 text-sm" value={facilityId} onChange={(event) => setFacilityId(event.target.value)}>
            {facilities.map((facility) => (
              <option key={facility.facility_id} value={facility.facility_id}>
                {facility.facility_id} - {facility.facility_name || "Facility"}
              </option>
            ))}
          </select>
        </label>
        <button className="button-primary" disabled={analyzing} onClick={runAnalysis}>
          {analyzing ? "Analyzing..." : "Run facility intelligence"}
        </button>
        <span className="ml-auto text-[11px] text-slate-500">
          Latest analysis: {intelligence?.timestamp ? new Date(intelligence.timestamp).toLocaleString() : "Not available"}
        </span>
      </section>

      <section className="metrics-grid">
        <MetricCard label="Total operational cost" value={`₹${Number(summary?.total_operational_cost || 0).toLocaleString("en-IN")}`} detail={summary?.disclaimer || "Simulated cost data"} icon={BriefcaseBusiness} tone="orange" />
        <MetricCard label="Potential monthly savings" value={`₹${Number(summary?.potential_monthly_savings || 0).toLocaleString("en-IN")}`} detail="Estimated scenario, not verified" icon={RefreshCcw} tone="green" />
        <MetricCard label="Facility health score" value={`${health}/100`} detail={intelligence?.status || "No latest analysis"} icon={ShieldCheck} tone="blue" />
        <MetricCard label="Budget utilization" value={`${budgetUtilization.toFixed(1)}%`} detail={`Budget ₹${Number(summary?.budget_total || 0).toLocaleString("en-IN")}`} icon={BriefcaseBusiness} />
      </section>

      <section className="metrics-grid">
        <MetricCard label="Energy cost" value={`₹${Number(summary?.category_totals?.Energy || 0).toLocaleString("en-IN")}`} detail="Simulated facility cost" icon={BriefcaseBusiness} tone="orange" />
        <MetricCard label="Maintenance cost" value={`₹${Number(summary?.category_totals?.Maintenance || 0).toLocaleString("en-IN")}`} detail="Simulated facility cost" icon={BriefcaseBusiness} />
        <MetricCard label="Security cost" value={`₹${Number(summary?.category_totals?.Security || 0).toLocaleString("en-IN")}`} detail="Simulated operating cost" icon={ShieldCheck} tone="blue" />
        <MetricCard label="Occupancy utilization" value={`${Number(occupancy?.overall_utilization_percentage || 0).toFixed(1)}%`} detail="Latest simulated occupancy" icon={BriefcaseBusiness} tone="green" />
      </section>

      <section className="grid gap-5 xl:grid-cols-2">
        <article className="panel">
          <div className="panel-heading"><div><p className="kicker">Expenditure</p><h3>Monthly operational cost</h3></div></div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthlyData}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip formatter={(value: number) => `₹${value.toLocaleString("en-IN")}`} />
                <Legend />
                <Bar dataKey="amount" name="Actual spend" fill="#1f4e78" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>
        <article className="panel">
          <div className="panel-heading"><div><p className="kicker">Distribution</p><h3>Cost by category</h3></div></div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={categoryData} dataKey="amount" nameKey="category" innerRadius={55} outerRadius={95} fill="#1f4e78" />
                <Tooltip formatter={(value: number) => `₹${value.toLocaleString("en-IN")}`} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </article>
      </section>

      <section className="panel">
        <div className="panel-heading"><div><p className="kicker">Agent results</p><h3>Cost optimization recommendations</h3></div><span className="data-chip">{recommendations.length} recommendations</span></div>
        {recommendations.length ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr><th className="py-3 pr-4">Recommendation</th><th className="py-3 pr-4">Evidence</th><th className="py-3 pr-4">Monthly savings</th><th className="py-3 pr-4">Priority</th><th className="py-3">Status</th></tr>
              </thead>
              <tbody>
                {recommendations.map((item) => (
                  <tr key={item.recommendation_id} className="border-b border-slate-100 align-top">
                    <td className="py-4 pr-4"><strong className="block text-slate-900">{item.recommended_action}</strong><span className="mt-1 block text-xs text-slate-500">{item.problem_identified}</span></td>
                    <td className="py-4 pr-4 text-xs text-slate-600">{Object.entries(item.supporting_evidence || {}).map(([key, value]) => <div key={key}>{key}: {String(value)}</div>)}</td>
                    <td className="py-4 pr-4 font-semibold">₹{Number(item.estimated_monthly_savings).toLocaleString("en-IN")}</td>
                    <td className="py-4 pr-4">{item.priority}</td>
                    <td className="py-4"><select className="border border-slate-300 px-2 py-1 text-xs" value={item.status} onChange={async (event) => { await costApi.updateRecommendation(item.recommendation_id, event.target.value); setNonce((value) => value + 1); }}><option>Open</option><option>In Progress</option><option>Implemented</option><option>Rejected</option></select></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <p className="text-sm text-slate-500">No recommendations are currently available. Run the facility intelligence analysis.</p>}
      </section>

      <section className="grid gap-5 xl:grid-cols-2">
        <article className="panel"><p className="kicker">Facility intelligence</p><h3 className="mt-1 text-sm font-bold">Combined agent summary</h3><div className="mt-4 space-y-2 text-sm text-slate-600">{Object.entries(intelligence?.summary || {}).map(([key, value]) => <p key={key}><strong className="capitalize">{key.replaceAll("_", " ")}:</strong> {String(value)}</p>)}</div></article>
        <article className="panel"><p className="kicker">Execution status</p><h3 className="mt-1 text-sm font-bold">Agent availability</h3><div className="mt-4 grid grid-cols-2 gap-2">{Object.entries(intelligence?.agent_status || {}).map(([key, value]) => <div key={key} className="border border-slate-200 px-3 py-2 text-sm"><span className="text-slate-500">{key}</span><strong className="ml-2">{String(value)}</strong></div>)}</div></article>
      </section>
    </div>
  );
}
