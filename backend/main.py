import asyncio
import os
import threading
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any

from backend.simulator import ClusterSimulator
from backend.model import GraphTransformerEngine
from backend.orchestrator import DecisionOrchestrator

app = FastAPI(title="Graph Transformer-Based Self-Healing AIOps Platform API")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global engine components
simulator = ClusterSimulator()
model_engine = GraphTransformerEngine()
orchestrator = DecisionOrchestrator(simulator)

# Background task for policy evaluations
async def policy_evaluation_loop():
    while True:
        try:
            # Evaluate predictions
            metrics = simulator.metrics
            fault = simulator.active_fault
            prediction_data = model_engine.evaluate_telemetry(metrics, fault)
            
            # Feed predictions into Decision Engine
            orchestrator.evaluate_policies(prediction_data)
        except Exception as e:
            print(f"Policy evaluation loop error: {e}")
        await asyncio.sleep(1.0)

@app.on_event("startup")
async def startup_event():
    # Start periodic policy evaluation in background
    asyncio.create_task(policy_evaluation_loop())

class FaultRequest(BaseModel):
    fault: str

@app.get("/api/telemetry")
async def get_telemetry():
    metrics = simulator.metrics
    fault = simulator.active_fault
    
    # Evaluate Graph Transformer Predictions
    prediction_data = model_engine.evaluate_telemetry(metrics, fault)
    
    # Get active logs
    logs = simulator.get_logs()
    
    # Get auto-healing logs
    healing_logs = orchestrator.get_action_logs()
    
    return {
        "metrics": metrics,
        "active_fault": fault,
        "prediction": prediction_data,
        "system_logs": logs,
        "healing_logs": healing_logs
    }

@app.post("/api/fault/inject")
async def inject_fault(req: FaultRequest):
    success = simulator.inject_fault(req.fault)
    if not success:
        raise HTTPException(status_code=400, detail="Invalid fault type injected.")
    return {"status": "success", "message": f"Fault '{req.fault}' injected."}

@app.post("/api/fault/reset")
async def reset_fault():
    simulator.reset_metrics()
    orchestrator.action_logs.clear()
    orchestrator.cooldowns.clear()
    return {"status": "success", "message": "Cluster metrics and engine baselines reset."}

# Mount static frontend files
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="static")
else:
    print(f"Warning: Static frontend directory '{frontend_dir}' not found.")
