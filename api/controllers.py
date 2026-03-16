"""
AIOps Platform - API Controllers
===================================
Business logic connecting API routes to the AI Agent modules.
"""

import sys
import os
import logging
from typing import Dict, Any, Optional

# Add ai-agent module to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ai-agent'))

from metrics_collector import MetricsCollector
from log_parser import LogParser
from anomaly_detector import AnomalyDetector
from decision_engine import DecisionEngine
from remediation_engine import RemediationEngine

logger = logging.getLogger('aiops.controllers')


class AIOpsController:
    """Controller coordinating all AI Agent modules for API endpoints."""

    def __init__(self):
        self.metrics_collector = MetricsCollector()
        self.log_parser = LogParser()
        self.anomaly_detector = AnomalyDetector()
        self.decision_engine = DecisionEngine()
        self.remediation_engine = RemediationEngine()
        logger.info("AIOpsController initialized with all AI agent modules")

    def get_metrics(self, metric_type: Optional[str] = None) -> Dict[str, Any]:
        """Get infrastructure metrics, optionally filtered by type."""
        all_metrics = self.metrics_collector.collect_all_metrics()
        if metric_type and metric_type in all_metrics:
            return {metric_type: all_metrics[metric_type]}
        return all_metrics

    def detect_anomalies(self) -> Dict[str, Any]:
        """Run anomaly detection on current metrics."""
        # Collect CPU time series for statistical detection
        cpu_ts = self.metrics_collector.get_metric_time_series(
            'sum(rate(container_cpu_usage_seconds_total{namespace="aiops"}[5m])) * 100',
            lookback_minutes=60
        )
        if cpu_ts and len(cpu_ts) >= 3:
            return self.anomaly_detector.detect_metric_anomalies(cpu_ts)
        
        # Fallback to rule-based if insufficient time-series data
        metrics = self.metrics_collector.collect_all_metrics()
        cpu_agg = metrics.get('cpu', {}).get('aggregate', {})
        current = {
            'cpu_percent': cpu_agg.get('max', 0),
            'pod_restart_count': metrics.get('pod_restarts', {}).get('total_restarts', 0)
        }
        return self.anomaly_detector.evaluate_rules(current)

    def get_full_anomaly_report(self) -> Dict[str, Any]:
        """Get comprehensive anomaly report from all detection methods."""
        metrics = self.metrics_collector.collect_all_metrics()
        cpu_agg = metrics.get('cpu', {}).get('aggregate', {})
        mem_agg = metrics.get('memory', {}).get('aggregate', {})
        log_features = self.log_parser.extract_log_features(minutes=30)
        
        current_metrics = {
            'cpu_percent': cpu_agg.get('max', 0),
            'memory_percent': min(mem_agg.get('max_mb', 0) / 512 * 100, 100),
            'pod_restart_count': metrics.get('pod_restarts', {}).get('total_restarts', 0),
            'error_rate_percent': log_features.get('error_rate', 0)
        }

        time_series = {}
        cpu_ts = self.metrics_collector.get_metric_time_series(
            'sum(rate(container_cpu_usage_seconds_total{namespace="aiops"}[5m])) * 100', 60)
        if cpu_ts:
            time_series['cpu'] = cpu_ts

        return self.anomaly_detector.run_full_detection(time_series, current_metrics)

    def execute_remediation(self, action: str, target: str = 'webapp',
                            namespace: str = 'aiops', replicas: int = 5) -> Dict:
        """Execute a specific remediation action."""
        if action == 'restart_pod':
            return self.remediation_engine.restart_pod(target)
        elif action == 'scale_deployment':
            return self.remediation_engine.scale_deployment(target, replicas)
        elif action == 'redeploy_service':
            return self.remediation_engine.redeploy_service(target)
        else:
            return {'error': f'Unknown action: {action}', 'success': False}

    def get_remediation_history(self, limit: int = 20) -> Dict:
        """Get remediation action history."""
        return {'history': self.remediation_engine.get_action_history(limit)}

    def get_remediation_stats(self) -> Dict:
        """Get remediation statistics."""
        return self.remediation_engine.get_remediation_stats()

    def get_system_status(self) -> Dict:
        """Get overall system health status."""
        return self.decision_engine.get_system_status()

    def analyze_logs(self, minutes: int = 60) -> Dict:
        """Analyze infrastructure logs."""
        return self.log_parser.get_log_analysis_summary(minutes=minutes)

    def get_log_features(self, minutes: int = 60) -> Dict:
        """Extract log features for ML analysis."""
        return self.log_parser.extract_log_features(minutes=minutes)

    def run_decision_cycle(self) -> Dict:
        """Run a full AI decision cycle."""
        decision = self.decision_engine.make_decision()
        # Auto-execute if immediate action required
        if decision.get('requires_immediate_action'):
            execution = self.remediation_engine.execute_remediation(decision)
            decision['execution_report'] = execution
        return decision
