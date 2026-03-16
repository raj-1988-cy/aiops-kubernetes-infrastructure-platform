"""
AIOps Platform - FastAPI Application Entry Point
==================================================
REST API service for the Intelligent IT Infrastructure Operations Platform.
Provides endpoints for metrics, anomaly detection, remediation, and system status.
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app, Counter, Gauge

from routes import router

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('aiops.api')

# Prometheus metrics for the API itself
REQUEST_COUNT = Counter('aiops_api_requests_total', 'Total API requests', ['method', 'endpoint', 'status'])
ANOMALY_SCORE = Gauge('aiops_anomaly_score', 'Current anomaly score')
REMEDIATION_TOTAL = Counter('aiops_remediation_actions_total', 'Total remediation actions', ['action_type', 'target'])
REMEDIATION_SUCCESS = Counter('aiops_remediation_success_total', 'Successful remediation actions', ['action_type'])
HEALTH_SCORE = Gauge('aiops_health_score', 'System health score')


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle manager."""
    logger.info("AIOps Platform API starting up...")
    logger.info("Initializing AI Agent components...")
    HEALTH_SCORE.set(100.0)
    yield
    logger.info("AIOps Platform API shutting down...")


app = FastAPI(
    title="AIOps Platform API",
    description="Intelligent IT Infrastructure Operations Platform - REST API for monitoring, anomaly detection, and automated remediation using Kubernetes, Automation, and Agentic AI.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Prometheus metrics endpoint
metrics_app = make_asgi_app()
app.mount("/prometheus-metrics", metrics_app)

# Include API routes
app.include_router(router)


@app.get("/", tags=["Root"])
async def root():
    """API root endpoint."""
    return {
        "service": "AIOps Platform API",
        "version": "1.0.0",
        "description": "Intelligent IT Infrastructure Operations Platform",
        "endpoints": {
            "metrics": "/metrics",
            "anomaly": "/anomaly",
            "remediation": "/remediation",
            "system_status": "/system-status",
            "log_analysis": "/log-analysis",
            "docs": "/docs"
        }
    }


if __name__ == '__main__':
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True, log_level="info")
