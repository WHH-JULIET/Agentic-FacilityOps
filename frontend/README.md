# Agentic FacilityOps frontend

Professional React frontend for the existing FacilityOps FastAPI and MongoDB energy intelligence system.

## Setup

1. Install dependencies:

   ```bash
   pnpm install
   ```

2. Copy the environment example and confirm the FastAPI URL:

   ```bash
   cp .env.example .env
   ```

   The default is `VITE_API_BASE_URL=http://127.0.0.1:8000`.

3. Ensure the existing backend is running and permits requests from the Vite frontend origin.

4. Run the frontend outside Figma Make:

   ```bash
   pnpm dev
   ```

   Inside Figma Make, the development server is already managed automatically.

## Available sections

- Overview dashboard
- Energy monitoring with date filters and pagination
- Anomaly detection records
- Grouped anomaly event history and details
- Energy Agent integration-ready workspace
- Backend and database health

The Energy Agent screen is intentionally offline until a dedicated backend endpoint exists. It does not generate synthetic insights or recommendations.

## API integration

All requests are centralized in `src/services/api.ts` and use the existing endpoints:

- `/api/health`
- `/api/dashboard/summary`
- `/api/energy/readings`
- `/api/energy/anomalies`
- `/api/energy/events`

No backend or database changes are required.
