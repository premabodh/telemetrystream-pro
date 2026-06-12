from fastapi import FastAPI
from app.routers import metrics

app = FastAPI(
    title="TelemetryStream-Pro API",
    description="IoT Device Performance & Metrics Ledger",
    version="0.1.0"
)

app.include_router(metrics.router, prefix="/api/metrics", tags=["metrics"])

@app.get("/")
async def root():
    return {"message": "Welcome to TelemetryStream-Pro API"}
