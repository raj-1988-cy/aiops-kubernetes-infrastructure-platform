"""
AIOps Platform - Anomaly Detection Module
==========================================
Implements multiple anomaly detection algorithms for infrastructure metrics:
  1. Z-Score Detection - Statistical deviation from mean
  2. Moving Average Detection - Spike detection via smoothed averages
  3. Isolation Forest - Unsupervised ML-based anomaly detection
  4. Rule-Based Engine - Threshold-based fallback automation logic

Part of: Intelligent IT Infrastructure Operations Platform
"""

import logging
from datetime import datetime
from typing import Dict, List, Any

import numpy as np
from sklearn.ensemble import IsolationForest

logger = logging.getLogger('aiops.anomaly_detector')


class ZScoreDetector:
    """
    Detects deviations from mean metric values using z-scores.
    Flags values exceeding the threshold standard deviations from the mean.
    Helps AIOps detect sudden CPU/memory spikes early.
    """
    def __init__(self, threshold: float = 2.5):
        self.threshold = threshold
        self.name = "Z-Score Detector"

    def detect(self, values: List[float]) -> Dict[str, Any]:
        if len(values) < 3:
            return {'anomalies': [], 'is_anomalous': False, 'method': self.name}
        data = np.array(values)
        mean, std = np.mean(data), np.std(data)
        if std == 0:
            return {'anomalies': [], 'is_anomalous': False, 'method': self.name, 'mean': float(mean), 'std': 0.0}
        z_scores = np.abs((data - mean) / std)
        anomaly_indices = np.where(z_scores > self.threshold)[0]
        anomalies = [{'index': int(i), 'value': float(data[i]), 'z_score': float(z_scores[i]),
                       'deviation_direction': 'above' if data[i] > mean else 'below'} for i in anomaly_indices]
        return {'anomalies': anomalies, 'is_anomalous': len(anomalies) > 0, 'method': self.name,
                'mean': float(mean), 'std': float(std), 'threshold': self.threshold,
                'total_points': len(values), 'anomaly_count': len(anomalies),
                'anomaly_percentage': round(len(anomalies) / len(values) * 100, 2)}


class MovingAverageDetector:
    """
    Identifies abnormal metric spikes by comparing values against a smoothed moving average.
    Effective for detecting gradual degradation and sudden traffic surges.
    """
    def __init__(self, window_size: int = 10, deviation_factor: float = 2.0):
        self.window_size = window_size
        self.deviation_factor = deviation_factor
        self.name = "Moving Average Detector"

    def detect(self, values: List[float]) -> Dict[str, Any]:
        if len(values) < self.window_size + 1:
            return {'anomalies': [], 'is_anomalous': False, 'method': self.name}
        data = np.array(values)
        moving_avg = np.convolve(data, np.ones(self.window_size) / self.window_size, mode='valid')
        moving_std = np.array([np.std(data[max(0, i - self.window_size):i]) for i in range(self.window_size, len(data))])
        anomalies = []
        for i in range(len(moving_avg)):
            idx = i + self.window_size - 1
            if idx < len(data):
                dev = abs(data[idx] - moving_avg[i])
                thresh = self.deviation_factor * max(moving_std[i] if i < len(moving_std) else 1.0, 0.001)
                if dev > thresh:
                    anomalies.append({'index': int(idx), 'value': float(data[idx]), 'moving_average': float(moving_avg[i]),
                                      'deviation': float(dev), 'spike_direction': 'up' if data[idx] > moving_avg[i] else 'down'})
        return {'anomalies': anomalies, 'is_anomalous': len(anomalies) > 0, 'method': self.name,
                'window_size': self.window_size, 'total_points': len(values), 'anomaly_count': len(anomalies)}


class IsolationForestDetector:
    """
    Unsupervised ML model isolating anomalies via random partitioning.
    Detects complex multi-dimensional anomalies in infrastructure metrics.
    """
    def __init__(self, contamination: float = 0.1, n_estimators: int = 100):
        self.model = IsolationForest(contamination=contamination, n_estimators=n_estimators, random_state=42)
        self.is_fitted = False
        self.name = "Isolation Forest Detector"
        self.contamination = contamination

    def fit(self, feature_matrix: np.ndarray):
        if len(feature_matrix) < 10:
            logger.warning("Insufficient data for Isolation Forest training")
            return
        self.model.fit(feature_matrix)
        self.is_fitted = True

    def detect(self, feature_matrix: np.ndarray) -> Dict[str, Any]:
        if not self.is_fitted:
            if len(feature_matrix) >= 10:
                self.fit(feature_matrix)
            else:
                return {'anomalies': [], 'is_anomalous': False, 'method': self.name}
        predictions = self.model.predict(feature_matrix)
        scores = self.model.decision_function(feature_matrix)
        anomalies = [{'index': i, 'anomaly_score': float(scores[i]), 'features': feature_matrix[i].tolist()}
                      for i in range(len(predictions)) if predictions[i] == -1]
        return {'anomalies': anomalies, 'is_anomalous': len(anomalies) > 0, 'method': self.name,
                'total_points': len(feature_matrix), 'anomaly_count': len(anomalies)}

    def detect_single(self, features: List[float]) -> Dict[str, Any]:
        if not self.is_fitted:
            return {'is_anomalous': False, 'method': self.name, 'error': 'Model not fitted'}
        arr = np.array([features])
        return {'is_anomalous': self.model.predict(arr)[0] == -1,
                'anomaly_score': float(self.model.decision_function(arr)[0]), 'method': self.name}


class RuleBasedEngine:
    """
    Threshold-based fallback automation logic for deterministic detection.
    Implements proven operational thresholds that trigger immediate remediation.
    """
    def __init__(self):
        self.name = "Rule-Based Engine"
        self.rules = [
            {'name': 'high_cpu', 'metric': 'cpu_percent', 'condition': 'gt', 'threshold': 85.0,
             'severity': 'critical', 'remediation': 'scale_deployment', 'description': 'CPU > 85% - scale required'},
            {'name': 'critical_cpu', 'metric': 'cpu_percent', 'condition': 'gt', 'threshold': 95.0,
             'severity': 'critical', 'remediation': 'scale_deployment', 'description': 'CPU > 95% - immediate scaling'},
            {'name': 'high_memory', 'metric': 'memory_percent', 'condition': 'gt', 'threshold': 85.0,
             'severity': 'high', 'remediation': 'redeploy_service', 'description': 'Memory abnormal - redeploy'},
            {'name': 'pod_restarts', 'metric': 'pod_restart_count', 'condition': 'gt', 'threshold': 3,
             'severity': 'critical', 'remediation': 'restart_pod', 'description': 'Restarts > 3 - restart deployment'},
            {'name': 'high_error_rate', 'metric': 'error_rate_percent', 'condition': 'gt', 'threshold': 15.0,
             'severity': 'high', 'remediation': 'restart_pod', 'description': 'Error rate > 15%'},
            {'name': 'node_mem_pressure', 'metric': 'node_memory_pressure', 'condition': 'eq', 'threshold': True,
             'severity': 'critical', 'remediation': 'scale_deployment', 'description': 'Node memory pressure'},
            {'name': 'node_disk_pressure', 'metric': 'node_disk_pressure', 'condition': 'eq', 'threshold': True,
             'severity': 'critical', 'remediation': 'redeploy_service', 'description': 'Node disk pressure'},
        ]

    def evaluate(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        violations = []
        for rule in self.rules:
            val = metrics.get(rule['metric'])
            if val is None:
                continue
            triggered = (rule['condition'] == 'gt' and val > rule['threshold']) or \
                        (rule['condition'] == 'lt' and val < rule['threshold']) or \
                        (rule['condition'] == 'eq' and val == rule['threshold'])
            if triggered:
                violations.append({**rule, 'current_value': val})
        sev = {s: sum(1 for v in violations if v['severity'] == s) for s in ['critical', 'high', 'medium', 'low']}
        return {'timestamp': datetime.utcnow().isoformat(), 'method': self.name, 'is_anomalous': len(violations) > 0,
                'violations': violations, 'violation_count': len(violations), 'severity_breakdown': sev}


class AnomalyDetector:
    """Unified detector combining all detection methods."""
    def __init__(self):
        self.zscore = ZScoreDetector(threshold=2.5)
        self.moving_avg = MovingAverageDetector(window_size=10, deviation_factor=2.0)
        self.isolation_forest = IsolationForestDetector(contamination=0.1)
        self.rule_engine = RuleBasedEngine()

    def detect_metric_anomalies(self, values: List[float]) -> Dict[str, Any]:
        zr = self.zscore.detect(values)
        mr = self.moving_avg.detect(values)
        return {'timestamp': datetime.utcnow().isoformat(), 'zscore': zr, 'moving_average': mr,
                'is_anomalous': zr['is_anomalous'] or mr['is_anomalous'],
                'anomaly_confidence': sum([zr['is_anomalous'], mr['is_anomalous']]) / 2.0}

    def detect_multivariate_anomalies(self, feature_matrix: np.ndarray) -> Dict[str, Any]:
        return self.isolation_forest.detect(feature_matrix)

    def evaluate_rules(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        return self.rule_engine.evaluate(metrics)

    def run_full_detection(self, time_series: Dict[str, List[float]], current_metrics: Dict[str, Any]) -> Dict[str, Any]:
        report = {'timestamp': datetime.utcnow().isoformat(), 'detection_methods': {},
                  'anomalies_detected': False, 'overall_severity': 'normal', 'recommended_actions': []}
        for name, vals in time_series.items():
            if len(vals) >= 3:
                res = self.detect_metric_anomalies(vals)
                report['detection_methods'][f'{name}_statistical'] = res
                if res['is_anomalous']:
                    report['anomalies_detected'] = True
        rule_res = self.evaluate_rules(current_metrics)
        report['detection_methods']['rule_based'] = rule_res
        if rule_res['is_anomalous']:
            report['anomalies_detected'] = True
        sev = rule_res.get('severity_breakdown', {})
        if sev.get('critical', 0) > 0: report['overall_severity'] = 'critical'
        elif sev.get('high', 0) > 0: report['overall_severity'] = 'high'
        elif report['anomalies_detected']: report['overall_severity'] = 'medium'
        for v in rule_res.get('violations', []):
            report['recommended_actions'].append({'action': v['remediation'], 'reason': v['description'], 'severity': v['severity']})
        return report


if __name__ == '__main__':
    np.random.seed(42)
    data = np.random.normal(50, 5, 100).tolist()
    data[30], data[60], data[85] = 95.0, 98.0, 5.0
    det = AnomalyDetector()
    print(f"Z-Score: {det.zscore.detect(data)['anomaly_count']} anomalies")
    print(f"Moving Avg: {det.moving_avg.detect(data)['anomaly_count']} anomalies")
    rules = det.rule_engine.evaluate({'cpu_percent': 90, 'pod_restart_count': 5, 'memory_percent': 70})
    print(f"Rules: {rules['violation_count']} violations")
