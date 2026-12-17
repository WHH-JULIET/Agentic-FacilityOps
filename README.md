# Agentic FacilityOps – Smart Facility Operations Platform

## About the Project

Agentic FacilityOps is a smart facility management platform developed to make facility operations easier, more efficient, and more intelligent.

Managing a facility involves many things, such as monitoring energy usage, maintaining equipment, managing occupancy, ensuring security, and controlling operational costs. Handling all these activities separately can be difficult.

Our project brings these operations together in one platform. It uses data analytics, machine learning, and AI agents to help monitor facility activities, identify problems, and provide useful insights for better decision-making.

The platform is built using React, FastAPI, MongoDB, LangGraph, and Google Gemini.

## What Does the Project Do?

The project is divided into four milestones, with each milestone focusing on a different part of facility management.

### Milestone 1 – Energy Intelligence and Monitoring

This module focuses on understanding energy consumption and generation patterns.

- Displays historical energy demand and generation data.
- Monitors wind and solar energy generation.
- Uses the Isolation Forest algorithm to detect unusual energy patterns.
- Groups related anomalies into events.
- Provides an interactive dashboard with energy statistics and charts.
- Includes an AI agent that can answer questions and explain energy-related patterns.

### Milestone 2 – Predictive Maintenance

This module helps monitor equipment health and plan maintenance activities.

- Tracks the condition of different facility assets.
- Uses sensor readings to understand equipment performance.
- Classifies assets as Healthy, Good, Warning, or Critical.
- Generates maintenance alerts based on asset conditions.
- Helps schedule maintenance activities.
- Maintains maintenance records and work orders.

### Milestone 3 – Occupancy Analytics and Security Monitoring

This module focuses on understanding how spaces are being used and monitoring security-related activities.

- Monitors occupancy across different facilities and zones.
- Forecasts future occupancy using different forecasting approaches.
- Identifies overcrowded areas.
- Maintains security rules and monitors security events.
- Generates alerts for unusual or potentially unsafe situations.
- Displays occupancy and security information through dashboards.

### Milestone 4 – Cost Optimization and Facility Intelligence

The final module focuses on helping facility managers understand and control operational expenses.

- Tracks facility-related expenses.
- Compares actual costs with allocated budgets.
- Identifies areas where costs can potentially be reduced.
- Generates cost optimization recommendations.
- Tracks the status of recommendations.
- Provides an executive dashboard with important statistics and charts.
- Generates PDF and CSV reports.
- Uses an AI-powered facility intelligence agent to provide insights.

## Technologies Used

| Technology | Purpose |
|---|---|
| React | Building the frontend |
| TypeScript | Writing structured frontend code |
| Vite | Frontend development and build tool |
| Python | Backend development |
| FastAPI | Creating REST APIs |
| MongoDB Atlas | Storing application data |
| LangGraph | Building AI agent workflows |
| Google Gemini | AI-powered responses and analysis |
| Scikit-learn | Machine learning and anomaly detection |
| Pandas & NumPy | Data processing and analysis |
| Git & GitHub | Version control and project management |
| Vercel | Application deployment |

## How the System Works

The application follows a simple three-layer architecture.

1. **Frontend:** The React application provides dashboards, charts, and interfaces through which users interact with the platform.
2. **Backend:** FastAPI handles API requests, processes data, and connects the frontend with the database and AI agents.
3. **Database and AI:** MongoDB stores facility information, while LangGraph and Gemini support intelligent analysis and responses.

### Architecture

```text
             USER
               |
               v
        REACT FRONTEND
         (TypeScript)
               |
               v
         FASTAPI BACKEND
               |
       +-------+--------+
       |       |        |
       v       v        v
     ENERGY MAINTENANCE OCCUPANCY
       |       |        |
       +-------+--------+
               |
               v
        SECURITY MONITORING
               |
               v
        COST OPTIMIZATION
               |
        +------+------+
        |             |
        v             v
     MONGODB       LANGGRAPH
      ATLAS        AI AGENTS
                       |
                       v
                 GOOGLE GEMINI
```

## Project Structure

The project is organized into two main folders:

```text
Agentic-FacilityOps/
│
├── backend/
│   ├── agents/
│   ├── routes/
│   ├── services/
│   ├── data/
│   ├── main.py
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts
│
├── README.md
└── .gitignore
```

*Note: The structure shown above is a simplified overview. The actual project contains additional files and modules.*

## Database

We use MongoDB Atlas to store the data required by the different modules.

Some of the main collections are:

| Module | Collections |
|---|---|
| Energy | `energy_readings`, `energy_anomalies`, `anomaly_events` |
| Maintenance | `maintenance_assets`, `asset_sensor_readings`, `maintenance_schedules`, `maintenance_alerts`, `maintenance_work_orders` |
| Occupancy | `occupancy_facilities`, `occupancy_zones`, `occupancy_readings` |
| Security | `security_rules`, `security_events`, `security_alerts` |
| Cost Optimization | `facility_cost_records`, `facility_budgets`, `cost_recommendations`, `cost_optimization_runs` |

The AI agent's conversation checkpoints are stored separately to support memory between interactions.

## Energy Dataset

For the Energy Intelligence module, we use historical India-level electricity grid data.

The dataset contains hourly information about electricity demand, wind generation, solar generation, and total generation.

| Detail | Value |
|---|---|
| Total energy readings | 12,984 |
| Data period | January 2024 – June 2025 |
| Detected anomalies | 390 |
| Grouped anomaly events | 123 |
| Detection algorithm | Isolation Forest |

The maintenance, occupancy, security, and cost modules use simulated facility data for development and testing.

## Getting Started

Follow these steps to run the project on your local system.

### Requirements

- Python 3.10 or later
- Node.js
- pnpm
- MongoDB Atlas account
- Google Gemini API key

### 1. Clone the Repository

```bash
git clone https://github.com/WHH-JULIET/Agentic-FacilityOps.git
cd Agentic-FacilityOps
```

### 2. Set Up the Backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install the required Python packages:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file inside the `backend` folder.

Add your configuration:

```env
MONGODB_URI=your_mongodb_connection_string
MONGODB_DATABASE=facilityops
GOOGLE_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_supported_gemini_model
CORS_ALLOWED_ORIGINS=http://localhost:5173
```

Replace the placeholder values with your actual credentials.

**Important:** Do not upload your `.env` file or API keys to GitHub.

### 4. Run the Backend

From the backend folder, run:

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

The backend will be available at:

`http://127.0.0.1:8001`

You can also explore the API documentation at:

`http://127.0.0.1:8001/docs`

### 5. Set Up the Frontend

Open another terminal and navigate to the frontend folder:

```bash
cd frontend
pnpm install
```

Create the appropriate frontend environment configuration:

```env
VITE_API_BASE_URL=http://127.0.0.1:8001
```

Start the frontend:

```bash
pnpm dev
```

Open the local URL displayed in the terminal, usually:

`http://localhost:5173`

## Important API Endpoints

The backend provides APIs for retrieving data and interacting with the different modules.

### Energy APIs

| Endpoint | Purpose |
|---|---|
| `/api/health` | Checks whether the backend is running |
| `/api/dashboard/summary` | Gets energy dashboard statistics |
| `/api/energy/readings` | Retrieves energy readings |
| `/api/energy/anomalies` | Retrieves detected anomalies |
| `/api/energy/events` | Retrieves grouped anomaly events |

### AI Agent APIs

| Endpoint | Purpose |
|---|---|
| `/api/agent/health` | Checks the AI agent status |
| `/api/agent/chat` | Sends questions to the Energy AI Agent |

Additional APIs are available for maintenance, occupancy, security, cost optimization, facility intelligence, and report generation.

## AI Agent

One of the important parts of this project is the use of AI agents.

We use LangGraph to organize the steps followed by the Energy AI Agent.

The workflow includes:

1. **Classify Intent:** Understands what the user is asking.
2. **Retrieve Data:** Fetches the relevant energy information.
3. **Analyze Energy:** Examines the retrieved data.
4. **Generate Response:** Uses Google Gemini to prepare a meaningful response.

MongoDB checkpointing is also used to maintain conversation memory.

## Deployment

The frontend and backend are deployed separately using Vercel.

- **Frontend:** https://facilityops-frontend.vercel.app
- **Backend:** https://facilityops-backend.vercel.app

The deployment requires the appropriate environment variables, MongoDB Atlas connection, and CORS configuration.

## Future Improvements

There are several ways this project can be improved in the future:

- Connecting real-time IoT sensors.
- Monitoring live energy consumption.
- Improving predictive maintenance accuracy.
- Developing more advanced occupancy forecasting models.
- Adding more intelligent security monitoring.
- Improving cost-saving recommendations.
- Adding user authentication and role-based access.
- Supporting multiple facilities from a single dashboard.

## Conclusion

Agentic FacilityOps brings different aspects of facility management into one platform. Instead of monitoring energy, maintenance, occupancy, security, and costs separately, the project provides a centralized way to manage and understand these operations.

By combining machine learning, data analytics, and AI agents, our goal is to make facility management more organized, efficient, and intelligent.

---

**Project Name:** Agentic FacilityOps – Smart Facility Operations Platform  
**GitHub Repository:** [Agentic FacilityOps](https://github.com/WHH-JULIET/Agentic-FacilityOps)  
**Built With:** React, FastAPI, MongoDB, LangGraph, and Google Gemini
