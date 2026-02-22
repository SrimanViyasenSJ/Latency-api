import json
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os

app = FastAPI()

# Enable CORS for POST from any origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["POST"],
    allow_headers=["*"],
)

class RequestBody(BaseModel):
    regions: list[str]
    threshold_ms: int

@app.post("/analytics")
async def get_metrics(body: RequestBody):
    # Load telemetry data
    data_path = os.path.join(os.path.dirname(__file__), "../data/q-vercel-latency.json")
    try:
        with open(data_path, 'r') as f:
            telemetry = json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="Telemetry data not found")

    results = {}
    for region in body.regions:
        region_data = [r for r in telemetry if r.get('region') == region]
        if not region_data:
            results[region] = {"avg_latency": 0, "p95_latency": 0, "avg_uptime": 0, "breaches": 0}
            continue
        
        latencies = np.array([r['latency_ms'] for r in region_data])
        uptimes = np.array([r['uptime'] for r in region_data])
        
        results[region] = {
            "avg_latency": float(np.mean(latencies)),
            "p95_latency": float(np.percentile(latencies, 95)),
            "avg_uptime": float(np.mean(uptimes)),
            "breaches": int(np.sum(latencies > body.threshold_ms))
        }
    
    return results
