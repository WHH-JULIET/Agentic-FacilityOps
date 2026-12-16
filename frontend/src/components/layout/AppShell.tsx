
import { useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router";
import {
  Activity,
  Bot,
  Building2,
  ChevronLeft,
  CircleGauge,
  HeartPulse,
  Menu,
  RadioTower,
  Siren,
  X,
  Wrench,
  Users,
  ShieldCheck,
  ChartLine,
  BriefcaseBusiness,
} from "lucide-react";

const navigation = [
  { to: "/", label: "Overview", icon: CircleGauge, end: true },
  { to: "/energy", label: "Energy monitoring", icon: Activity },
  { to: "/occupancy", label: "Occupancy Intelligence", icon: Users },
  { to: "/forecast", label: "Occupancy Forecasting", icon: ChartLine },
  { to: "/security", label: "Security Intelligence", icon: ShieldCheck },
  { to: "/anomalies", label: "Anomaly detection", icon: Siren },
  { to: "/events", label: "Event history", icon: RadioTower },
  { to: "/agent", label: "Energy Agent", icon: Bot },
  { to: "/maintenance", label: "Predictive Maintenance", icon: Wrench },
  { to: "/executive", label: "Executive dashboard", icon: BriefcaseBusiness },
  { to: "/system", label: "System health", icon: HeartPulse },
];

const titles: Record<string, { title: string; eyebrow: string }> = {
  "/": { title: "Operations overview", eyebrow: "Grid intelligence" },
  "/energy": { title: "Energy monitoring", eyebrow: "Live data explorer" },
  "/occupancy": {
    title: "Occupancy Intelligence",
    eyebrow: "Facility analytics",
  },
  "/forecast": {
    title: "Occupancy Forecasting",
    eyebrow: "Predictive facility analytics",
  },
    "/security": {
    title: "Security Intelligence",
    eyebrow: "Facility security",
  },
  "/anomalies": { title: "Anomaly detection", eyebrow: "Model output" },
  "/events": { title: "Anomaly event history", eyebrow: "Investigation queue" },
  "/agent": { title: "Energy Agent", eyebrow: "Planned intelligence layer" },
  "/maintenance": {
    title: "Predictive Maintenance",
    eyebrow: "Asset intelligence",
  },
  "/executive": {
    title: "Executive dashboard",
    eyebrow: "Cost and facility intelligence",
  },
  "/system": { title: "System & data health", eyebrow: "Infrastructure" },
};

export default function AppShell() {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const heading = titles[location.pathname] || titles["/"];

  return (
    <div className="app-shell">
      {open && (
        <button
          className="fixed inset-0 z-30 bg-slate-950/40 lg:hidden"
          onClick={() => setOpen(false)}
          aria-label="Close navigation"
        />
      )}

      <aside className={`sidebar ${open ? "sidebar-open" : ""}`}>
        <div className="flex h-20 items-center justify-between border-b border-white/10 px-5">
          <NavLink
            to="/"
            className="flex items-center gap-3"
            onClick={() => setOpen(false)}
          >
            <span className="grid size-9 place-items-center bg-[#ff6b35] text-white">
              <Building2 size={19} strokeWidth={2.2} />
            </span>
            <span>
              <span className="block text-[15px] font-bold tracking-tight text-white">
                FacilityOps
              </span>
              <span className="block text-[9px] font-semibold uppercase tracking-[.2em] text-slate-400">
                Agentic intelligence
              </span>
            </span>
          </NavLink>

          <button
            className="icon-button-dark lg:hidden"
            onClick={() => setOpen(false)}
          >
            <X size={18} />
          </button>
        </div>

        <div className="px-3 py-6">
          <p className="px-3 pb-3 text-[10px] font-semibold uppercase tracking-[.2em] text-slate-500">
            Operations
          </p>

          <nav className="space-y-1">
            {navigation.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                onClick={() => setOpen(false)}
                className={({ isActive }) =>
                  `nav-link ${isActive ? "nav-link-active" : ""}`
                }
              >
                <Icon size={18} strokeWidth={1.8} />
                <span>{label}</span>
                <ChevronLeft
                  size={14}
                  className="ml-auto rotate-180 opacity-0 transition-opacity"
                />
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="mt-auto border-t border-white/10 p-5">
          <div className="flex items-center gap-3">
            <span className="relative flex size-8 items-center justify-center rounded-full bg-emerald-400/10">
              <span className="size-2 rounded-full bg-emerald-400" />
            </span>
            <div>
              <p className="text-xs font-semibold text-slate-200">
                India grid dataset
              </p>
              <p className="mt-0.5 text-[10px] text-slate-500">
                Jan 2024 — Jun 2025
              </p>
            </div>
          </div>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div className="flex items-center gap-3">
            <button
              className="icon-button lg:hidden"
              onClick={() => setOpen(true)}
            >
              <Menu size={19} />
            </button>
            <div>
              <p className="eyebrow">{heading.eyebrow}</p>
              <h1 className="text-xl font-semibold tracking-[-.025em] text-slate-950 sm:text-2xl">
                {heading.title}
              </h1>
            </div>
          </div>

          <div className="hidden items-center gap-2 sm:flex">
            <span className="size-2 rounded-full bg-slate-400" />
            <span className="text-xs font-medium text-slate-600">
              FastAPI source configured
            </span>
          </div>
        </header>

        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
