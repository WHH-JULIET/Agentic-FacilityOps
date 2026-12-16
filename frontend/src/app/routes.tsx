
import { createBrowserRouter } from "react-router";
import AppShell from "../components/layout/AppShell";

export const router = createBrowserRouter([
  {
    path: "/",
    Component: AppShell,
    children: [
      {
        index: true,
        lazy: async () => ({
          Component: (await import("../pages/Overview")).default,
        }),
      },
      {
        path: "energy",
        lazy: async () => ({
          Component: (await import("../pages/EnergyMonitoring")).default,
        }),
      },
      {
        path: "maintenance",
        lazy: async () => ({
          Component: (await import("../pages/Maintenance")).default,
        }),
      },
      {
        path: "executive",
        lazy: async () => ({
          Component: (await import("../pages/ExecutiveDashboard")).default,
        }),
      },
      {
        path: "occupancy",
        lazy: async () => ({
          Component: (await import("../pages/occupancy")).default,
        }),
      },
      { path: "forecast", lazy: async () => ({ Component: (await import("../pages/Forecasting")).default }) },
      {
         path: "security",
         lazy: async () => ({
          Component: (await import("../pages/Security")).default,
        }),
      },
      {
        path: "anomalies",
        lazy: async () => ({
          Component: (await import("../pages/Anomalies")).default,
        }),
      },
      {
        path: "events",
        lazy: async () => ({
          Component: (await import("../pages/AnomalyEvents")).default,
        }),
      },
      {
        path: "agent",
        lazy: async () => ({
          Component: (await import("../pages/EnergyAgent")).default,
        }),
      },
      {
        path: "system",
        lazy: async () => ({
          Component: (await import("../pages/SystemHealth")).default,
        }),
      },
      {
        path: "*",
        lazy: async () => ({
          Component: (await import("../pages/Overview")).default,
        }),
      },
    ],
  },
]);
