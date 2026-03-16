"""
AIOps Platform - API Routes
==============================
Route definitions for /metrics, /anomaly, /remediation, /system-status, /log-analysis.
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from controllers import AIOpsController

router = APIRouter()
controller = AIOpsController()


# === Request/Response Models ===

class RemediationRequest(BaseModel):
    action: str  # restart_pod, scale_deployment, redeploy_service
    target: str = "webapp"
    namespace: str = "aiops"
    replicas: Optional[int] = 5
    status: Optional[str] = None
    timestamp: Optional[str] = None


class RemediationResponse(BaseModel):
    status: str
    action: str
    result: Dict[str, Any]


# === API Routes ===

@router.get("/metrics", tags=["Metrics"])
async def get_metrics(metric_type: Optional[str] = Query(None, description="Filter: cpu, memory, pod_restarts, network, node_health")):
    """
    Retrieve current infrastructure metrics from Prometheus.
    Collects CPU, memory, pod restarts, network I/O, and node health.
    """
    try:
        return controller.get_metrics(metric_type=metric_type)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/anomaly", tags=["Anomaly Detection"])
async def detect_anomalies():
    """
    Run anomaly detection across all infrastructure metrics.
    Uses Z-Score, Moving Average, Isolation Forest, and Rule-Based detection.
    """
    try:
        return controller.detect_anomalies()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/anomaly/report", tags=["Anomaly Detection"])
async def get_anomaly_report():
    """Get a full anomaly detection report with all methods."""
    try:
        return controller.get_full_anomaly_report()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/remediation", tags=["Remediation"])
async def trigger_remediation(request: RemediationRequest):
    """
    Trigger or log an automated remediation action.
    Supports: restart_pod, scale_deployment, redeploy_service.
    """
    try:
        result = controller.execute_remediation(
            action=request.action,
            target=request.target,
            namespace=request.namespace,
            replicas=request.replicas
        )
        return RemediationResponse(status="executed", action=request.action, result=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/remediation/history", tags=["Remediation"])
async def get_remediation_history(limit: int = Query(20, description="Number of recent actions")):
    """Get history of remediation actions."""
    try:
        return controller.get_remediation_history(limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/remediation/stats", tags=["Remediation"])
async def get_remediation_stats():
    """Get remediation statistics (success rate, counts by type)."""
    try:
        return controller.get_remediation_stats()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/system-status", tags=["System Status"])
async def get_system_status():
    """
    Get comprehensive system health status.
    Returns health score, pod status, CPU/memory summaries, and recent decisions.
    """
    try:
        return controller.get_system_status()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/log-analysis", tags=["Log Analysis"])
async def analyze_logs(minutes: int = Query(60, description="Lookback period in minutes")):
    """
    Analyze infrastructure logs from ELK stack.
    Extracts error patterns, severity summary, and affected pods.
    """
    try:
        return controller.analyze_logs(minutes=minutes)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/log-analysis/features", tags=["Log Analysis"])
async def get_log_features(minutes: int = Query(60)):
    """Extract numerical features from logs for ML analysis."""
    try:
        return controller.get_log_features(minutes=minutes)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/decision/run", tags=["Decision Engine"])
async def run_decision_cycle():
    """
    Trigger a full AI decision cycle:
    Collect metrics → Detect anomalies → Root cause analysis → Decide remediation.
    """
    try:
        return controller.run_decision_cycle()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
