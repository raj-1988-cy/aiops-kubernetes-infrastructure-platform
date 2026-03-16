"""
AIOps Platform - Decision Engine (Agentic AI Controller)
=========================================================
Correlates anomalies with root cause analysis and decides remediation strategy.
Acts as the Agentic AI Decision Controller in the platform architecture.

Part of: Intelligent IT Infrastructure Operations Platform
"""

import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

from metrics_collector import MetricsCollector
from log_parser import LogParser
from anomaly_detector import AnomalyDetector

logger = logging.getLogger('aiops.decision_engine')


class DecisionEngine:
    """
    Agentic AI Decision Controller.
    
    Integrates metrics, logs, and anomaly detection to perform root cause analysis
    and decide optimal remediation strategies for infrastructure issues.
    """

    # Priority map for remediation actions
    ACTION_PRIORITY = {
        'scale_deployment': 3,
        'restart_pod': 2,
        'redeploy_service': 4,
        'no_action': 0
    }

    def __init__(self):
        self.metrics_collector = MetricsCollector()
        self.log_parser = LogParser()
        self.anomaly_detector = AnomalyDetector()
        self.decision_history: List[Dict] = []
        logger.info("DecisionEngine initialized - Agentic AI Controller active")

    def analyze_system_state(self) -> Dict[str, Any]:
        """Collect and correlate all system data for analysis."""
        state = {
            'timestamp': datetime.utcnow().isoformat(),
            'metrics': self.metrics_collector.collect_all_metrics(),
            'log_analysis': self.log_parser.get_log_analysis_summary(minutes=30),
            'anomaly_report': None,
            'health_score': 100.0
        }

        # Build current metrics snapshot for rule evaluation
        cpu_agg = state['metrics'].get('cpu', {}).get('aggregate', {})
        mem_agg = state['metrics'].get('memory', {}).get('aggregate', {})
        restarts = state['metrics'].get('pod_restarts', {}).get('total_restarts', 0)
        error_rate = state['log_analysis'].get('log_counts', {}).get('error_rate_percent', 0)
        pod_status = state['metrics'].get('pod_status', {}).get('phases', {})

        current_metrics = {
            'cpu_percent': cpu_agg.get('max', 0),
            'memory_percent': min(mem_agg.get('max_mb', 0) / 512 * 100, 100),
            'pod_restart_count': restarts,
            'error_rate_percent': error_rate,
            'pods_not_ready': pod_status.get('Pending', 0) + pod_status.get('Failed', 0)
        }

        # Check node health for pressure
        for node, health in state['metrics'].get('node_health', {}).get('nodes', {}).items():
            current_metrics['node_memory_pressure'] = health.get('memory_pressure', False)
            current_metrics['node_disk_pressure'] = health.get('disk_pressure', False)

        # Collect time series for statistical detection
        time_series = {}
        cpu_ts = self.metrics_collector.get_metric_time_series(
            f'sum(rate(container_cpu_usage_seconds_total{{namespace="aiops"}}[5m])) * 100',
            lookback_minutes=60
        )
        if cpu_ts:
            time_series['cpu'] = cpu_ts

        mem_ts = self.metrics_collector.get_metric_time_series(
            f'container_memory_usage_bytes{{namespace="aiops"}}',
            lookback_minutes=60
        )
        if mem_ts:
            time_series['memory'] = mem_ts

        # Run full anomaly detection
        state['anomaly_report'] = self.anomaly_detector.run_full_detection(time_series, current_metrics)

        # Calculate health score
        state['health_score'] = self._calculate_health_score(current_metrics, state['anomaly_report'])
        return state

    def _calculate_health_score(self, metrics: Dict, anomaly_report: Dict) -> float:
        """Calculate overall system health score (0-100)."""
        score = 100.0
        cpu = metrics.get('cpu_percent', 0)
        if cpu > 95: score -= 40
        elif cpu > 85: score -= 25
        elif cpu > 70: score -= 10

        mem = metrics.get('memory_percent', 0)
        if mem > 90: score -= 30
        elif mem > 80: score -= 15

        restarts = metrics.get('pod_restart_count', 0)
        score -= min(restarts * 5, 25)

        err = metrics.get('error_rate_percent', 0)
        if err > 20: score -= 20
        elif err > 10: score -= 10

        if metrics.get('node_memory_pressure'): score -= 15
        if metrics.get('node_disk_pressure'): score -= 15

        return max(0.0, round(score, 1))

    def make_decision(self) -> Dict[str, Any]:
        """
        Core decision loop: analyze state → detect anomalies → determine remediation.
        """
        logger.info("=== Decision Engine: Starting analysis cycle ===")
        state = self.analyze_system_state()
        anomaly_report = state['anomaly_report']

        decision = {
            'timestamp': datetime.utcnow().isoformat(),
            'health_score': state['health_score'],
            'anomalies_detected': anomaly_report.get('anomalies_detected', False),
            'severity': anomaly_report.get('overall_severity', 'normal'),
            'root_causes': [],
            'recommended_actions': [],
            'requires_immediate_action': False
        }

        if not anomaly_report.get('anomalies_detected'):
            decision['status'] = 'healthy'
            logger.info("System healthy - no anomalies detected")
            self.decision_history.append(decision)
            return decision

        # Root cause analysis
        decision['root_causes'] = self._perform_root_cause_analysis(state)

        # Determine remediation actions
        raw_actions = anomaly_report.get('recommended_actions', [])
        log_patterns = state['log_analysis'].get('error_patterns', [])
        for p in log_patterns:
            raw_actions.append({
                'action': p.get('recommended_remediation', 'restart_pod'),
                'reason': p.get('description', 'Log pattern detected'),
                'severity': p.get('severity', 'medium')
            })

        # Deduplicate and prioritize actions
        decision['recommended_actions'] = self._prioritize_actions(raw_actions)
        decision['requires_immediate_action'] = decision['severity'] in ('critical', 'high')
        decision['status'] = 'action_required' if decision['requires_immediate_action'] else 'monitoring'

        self.decision_history.append(decision)
        logger.info(f"Decision: severity={decision['severity']}, actions={len(decision['recommended_actions'])}, health={decision['health_score']}")
        return decision

    def _perform_root_cause_analysis(self, state: Dict) -> List[Dict]:
        """Determine probable root causes from correlated data."""
        causes = []
        metrics = state['metrics']
        logs = state['log_analysis']
        cpu_max = metrics.get('cpu', {}).get('aggregate', {}).get('max', 0)
        if cpu_max > 85:
            causes.append({'cause': 'High CPU utilization', 'evidence': f'CPU at {cpu_max}%',
                           'category': 'resource_exhaustion', 'confidence': 0.9})
        mem_max = metrics.get('memory', {}).get('aggregate', {}).get('max_mb', 0)
        if mem_max > 400:
            causes.append({'cause': 'High memory consumption', 'evidence': f'Memory at {mem_max}MB',
                           'category': 'resource_exhaustion', 'confidence': 0.85})
        restarts = metrics.get('pod_restarts', {}).get('total_restarts', 0)
        if restarts > 3:
            causes.append({'cause': 'Pod instability (crash loop)', 'evidence': f'{restarts} restarts',
                           'category': 'application_failure', 'confidence': 0.95})
        err_rate = logs.get('log_counts', {}).get('error_rate_percent', 0)
        if err_rate > 10:
            causes.append({'cause': 'High application error rate', 'evidence': f'Error rate {err_rate}%',
                           'category': 'application_failure', 'confidence': 0.8})
        for p in logs.get('error_patterns', []):
            if p.get('severity') == 'critical':
                causes.append({'cause': f"Critical pattern: {p['pattern']}", 'evidence': f"{p['count']} occurrences",
                               'category': p.get('category', 'unknown'), 'confidence': 0.9})
        return sorted(causes, key=lambda x: x['confidence'], reverse=True)

    def _prioritize_actions(self, actions: List[Dict]) -> List[Dict]:
        """Deduplicate and prioritize remediation actions."""
        seen = {}
        for a in actions:
            key = a['action']
            if key not in seen or self.ACTION_PRIORITY.get(a.get('severity', ''), 0) > self.ACTION_PRIORITY.get(seen[key].get('severity', ''), 0):
                seen[key] = a
        return sorted(seen.values(), key=lambda x: self.ACTION_PRIORITY.get(x['action'], 0), reverse=True)

    def get_system_status(self) -> Dict[str, Any]:
        """Get a summary of current system status."""
        state = self.analyze_system_state()
        return {
            'timestamp': state['timestamp'],
            'health_score': state['health_score'],
            'status': 'healthy' if state['health_score'] >= 80 else 'degraded' if state['health_score'] >= 50 else 'critical',
            'pod_status': state['metrics'].get('pod_status', {}).get('phases', {}),
            'cpu_summary': state['metrics'].get('cpu', {}).get('aggregate', {}),
            'memory_summary': state['metrics'].get('memory', {}).get('aggregate', {}),
            'error_rate': state['log_analysis'].get('log_counts', {}).get('error_rate_percent', 0),
            'recent_decisions': self.decision_history[-5:]
        }


if __name__ == '__main__':
    engine = DecisionEngine()
    decision = engine.make_decision()
    print(f"\n=== Decision Report ===")
    print(f"Health Score: {decision['health_score']}")
    print(f"Severity: {decision['severity']}")
    print(f"Root Causes: {len(decision['root_causes'])}")
    for rc in decision['root_causes']:
        print(f"  - {rc['cause']} (confidence: {rc['confidence']})")
    print(f"Actions: {len(decision['recommended_actions'])}")
    for a in decision['recommended_actions']:
        print(f"  - {a['action']}: {a['reason']}")
