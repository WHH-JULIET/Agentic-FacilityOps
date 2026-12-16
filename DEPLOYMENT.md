# FacilityOps Production Deployment

## Prerequisites

- Docker Engine or Docker Desktop
- MongoDB 7-capable Docker volume (included in Compose)
- Optional Gemini API key
- A public host or reverse proxy for HTTPS

## Local Docker Deployment

1. Copy `backend/.env.example` to `backend/.env`.
2. Set `GOOGLE_API_KEY` only if Gemini-backed agents are required.
3. Set the frontend API origin in `docker-compose.yml` or override `VITE_API_BASE_URL`.
4. Start all services:

```powershell
docker compose up --build -d
```

5. Open `http://localhost:5173`.
6. Verify:

```powershell
curl http://localhost:8000/api/health
curl http://localhost:8000/api/cost/summary?facility_id=FAC-001
```

## Production Configuration

- Set `MONGODB_URI` to an authenticated MongoDB/TLS connection string.
- Set `MONGODB_DATABASE` explicitly.
- Set `CORS_ALLOWED_ORIGINS` to the exact HTTPS frontend origins, separated by commas.
- Set `GOOGLE_API_KEY` only through the hosting platform's secret manager.
- Terminate TLS at a reverse proxy or load balancer.
- Replace the Docker default MongoDB configuration with managed MongoDB or a secured persistent MongoDB deployment.
- Back up the `mongo_data` volume or managed database.

## Cloud Deployment

No cloud deployment is claimed. The Docker configuration is deployment-ready for Azure Container Apps, AWS ECS, Google Cloud Run, or a VM.

For a VM:

```powershell
docker compose up --build -d
docker compose ps
docker compose logs backend --tail=100
```

Configure DNS and TLS to forward frontend traffic to port 5173 and API traffic to port 8000, or place both behind HTTPS using the reverse proxy of choice.

## Data and Secrets

- Existing grid telemetry is not a facility electricity bill.
- Initial facility cost, budgets, occupancy, maintenance, and security values may be simulated.
- Never commit `backend/.env`, API keys, database credentials, or tokens.
- Import verified facility billing data before presenting cost savings as realized.
