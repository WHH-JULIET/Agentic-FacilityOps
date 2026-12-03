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
- LangGraph Energy Agent chat workspace
- Backend and database health

The Energy Agent screen communicates with the backend agent endpoints. It never generates
synthetic client-side answers: responses, evidence, structured data, intent, provider, and
conversation IDs are rendered directly from the FastAPI response.

## API integration

All requests are centralized in `src/services/api.ts` and use the existing endpoints:

- `/api/health`
- `/api/dashboard/summary`
- `/api/energy/readings`
- `/api/energy/anomalies`
- `/api/energy/events`
- `GET /api/agent/health`
- `POST /api/agent/chat`

### Energy Agent contract

The backend must accept:

```json
{
  "message": "What was the peak electricity demand?",
  "conversation_id": "optional-existing-conversation-id"
}
```

The frontend expects:

```json
{
  "conversation_id": "conversation-id",
  "answer": "Natural-language answer grounded in retrieved data.",
  "intent": "peak_demand",
  "evidence": [],
  "data": {},
  "provider": "rule-based"
}
```

The first request omits `conversation_id`; subsequent requests send the ID returned by the
backend so LangGraph checkpointing can restore the correct thread. Clearing the conversation
removes the ID from frontend memory and starts a new backend conversation on the next message.

The health endpoint should report at minimum:

```json
{
  "initialized": true,
  "llm_configured": false,
  "provider": "rule-based"
}
```

If the agent backend is unavailable, the page displays the API error and does not substitute a
fake answer.

## Frontend tests

Run the Axios contract tests with:

```bash
pnpm test
```

The tests cover agent health, structured chat responses, and conversation ID propagation for
multi-turn questions.

## Backend requirement

This repository contains the frontend only. The LangGraph workflow, MongoDB retrieval,
checkpointing, rule-based fallback, LLM configuration, FastAPI routes, and their Python tests must
be implemented in the existing backend repository. The backend source was not available in this
workspace and was therefore not recreated or modified.
