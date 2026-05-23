# AiOps

AIOps self-healing simulation platform with a Graph Transformer-inspired predictive engine, fault injection controls, and closed-loop remediation visualization.

## Project Overview

This repository contains a Python backend and a browser-based frontend for a simulated microservice cluster. The system:

- simulates telemetry for five services: `auth-service`, `payment-service`, `user-service`, `notification-service`, and `database`
- injects infrastructure faults such as CPU overload, memory leaks, DB latency spikes, and pod crashes
- evaluates telemetry with a simplified `GraphTransformerEngine` for risk prediction and explainability
- triggers automated remediation policies through a `DecisionOrchestrator`
- renders a live dashboard UI with topology, risk gauges, logs, and AI diagnostics

## Repository Structure

- `backend/`
  - `main.py` - FastAPI application with telemetry endpoints, fault injection endpoints, and static file serving for the frontend
  - `simulator.py` - cluster telemetry simulator, fault injection logic, and synthetic log generation
  - `model.py` - Graph Transformer-inspired risk evaluation and attention-style prediction engine
  - `orchestrator.py` - closed-loop policy evaluator and simulated healing actions

- `frontend/`
  - `index.html` - dashboard UI markup
  - `app.js` - dashboard logic, polling, API calls, chart updates, and fault control interactions
  - `style.css` - dashboard styling and visual layout

## Requirements

- Python 3.9+
- `fastapi`
- `uvicorn`
- `pydantic`
- `numpy`

If you want, I can also add a `requirements.txt` to the repo.

## Setup

1. Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies:

```bash
pip install fastapi uvicorn pydantic numpy
```

3. Run the app from the repository root:

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

4. Open the dashboard in your browser:

```text
http://127.0.0.1:8000/
```

## Usage

- Use the **Fault Injection Command Center** buttons to simulate different cluster anomalies.
- The dashboard polls `GET /api/telemetry` every second for live metrics, risk predictions, and logs.
- The backend automatically evaluates telemetry and dispatches healing actions when risk thresholds are exceeded.
- Use `Reconcile & Reset Baselines` to clear active faults and restore normal cluster state.

## API Endpoints

- `GET /api/telemetry`
  - returns current service metrics, active fault, model predictions, system logs, and healing logs
- `POST /api/fault/inject`
  - request body: `{ "fault": "cpu_overload_auth" }`
  - injects a predefined fault into the simulated cluster
- `POST /api/fault/reset`
  - resets cluster metrics and clears active healing state

## Notes

- The frontend is served statically from the `frontend/` directory by FastAPI.
- The simulation uses synthetic metrics and heuristic attention logic for illustrative AI/ML AIOps behavior.
- The orchestrator logs simulated `kubectl` remediation commands to visualize self-healing actions.
