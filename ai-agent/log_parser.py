"""
AIOps Platform - Log Parser Module
====================================
Parses and analyzes logs from the ELK (Elasticsearch) stack to extract
error patterns, anomalies, and operational insights for the AI agent.

Part of: Intelligent IT Infrastructure Operations Platform
"""

import os
import re
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from collections import Counter

import requests

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('aiops.log_parser')

# Configuration
ELASTICSEARCH_URL = os.getenv('ELASTICSEARCH_URL', 'http://elasticsearch-service:9200')
LOG_INDEX_PATTERN = os.getenv('LOG_INDEX_PATTERN', 'aiops-logs-*')
ERROR_INDEX_PATTERN = os.getenv('ERROR_INDEX_PATTERN', 'aiops-errors-*')

# Known Kubernetes error patterns
K8S_ERROR_PATTERNS = {
    'OOMKilled': {
        'severity': 'critical',
        'category': 'resource',
        'description': 'Container killed due to out-of-memory condition',
        'remediation': 'increase_memory_limit'
    },
    'CrashLoopBackOff': {
        'severity': 'critical',
        'category': 'stability',
        'description': 'Container repeatedly crashing and restarting',
        'remediation': 'restart_pod'
    },
    'ImagePullBackOff': {
        'severity': 'high',
        'category': 'deployment',
        'description': 'Failed to pull container image',
        'remediation': 'redeploy_service'
    },
    'FailedScheduling': {
        'severity': 'high',
        'category': 'resource',
        'description': 'Insufficient resources to schedule pod',
        'remediation': 'scale_deployment'
    },
    'Unhealthy': {
        'severity': 'medium',
        'category': 'health',
        'description': 'Health check probe failed',
        'remediation': 'restart_pod'
    },
    'ConnectionRefused': {
        'severity': 'high',
        'category': 'network',
        'description': 'Service connection refused',
        'remediation': 'restart_pod'
    },
    'Timeout': {
        'severity': 'medium',
        'category': 'performance',
        'description': 'Request or operation timed out',
        'remediation': 'scale_deployment'
    },
    'EvictionThresholdMet': {
        'severity': 'critical',
        'category': 'resource',
        'description': 'Node eviction threshold reached',
        'remediation': 'scale_deployment'
    }
}


class LogParser:
    """
    Parses and analyzes infrastructure logs from Elasticsearch.
    
    This module extracts error patterns, identifies recurring issues,
    and provides structured log analysis for the AI decision engine.
    """

    def __init__(self, elasticsearch_url: str = ELASTICSEARCH_URL):
        self.elasticsearch_url = elasticsearch_url.rstrip('/')
        self.error_patterns = K8S_ERROR_PATTERNS
        logger.info(f"LogParser initialized - Elasticsearch: {self.elasticsearch_url}")

    def _query_elasticsearch(self, index: str, query_body: Dict) -> Optional[Dict]:
        """Execute a query against Elasticsearch."""
        try:
            response = requests.post(
                f"{self.elasticsearch_url}/{index}/_search",
                json=query_body,
                headers={'Content-Type': 'application/json'},
                timeout=15
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to query Elasticsearch: {e}")
            return None

    def fetch_recent_logs(self, minutes: int = 30, size: int = 500,
                          log_level: str = None) -> List[Dict]:
        """
        Fetch recent log entries from Elasticsearch.
        
        Args:
            minutes: Number of minutes to look back
            size: Maximum number of log entries to return
            log_level: Optional filter by log level (error, warning, info)
            
        Returns:
            List of log entry dictionaries.
        """
        query = {
            'size': size,
            'sort': [{'@timestamp': {'order': 'desc'}}],
            'query': {
                'bool': {
                    'must': [
                        {
                            'range': {
                                '@timestamp': {
                                    'gte': f'now-{minutes}m',
                                    'lte': 'now'
                                }
                            }
                        }
                    ]
                }
            }
        }

        if log_level:
            query['query']['bool']['must'].append({
                'match': {'log_level': log_level}
            })

        result = self._query_elasticsearch(LOG_INDEX_PATTERN, query)

        logs = []
        if result and 'hits' in result:
            for hit in result['hits'].get('hits', []):
                source = hit.get('_source', {})
                logs.append({
                    'timestamp': source.get('@timestamp', ''),
                    'message': source.get('message', ''),
                    'log_level': source.get('log_level', 'unknown'),
                    'pod_name': source.get('k8s_pod_name', source.get('kubernetes', {}).get('pod', {}).get('name', 'unknown')),
                    'container': source.get('k8s_container_name', 'unknown'),
                    'namespace': source.get('k8s_namespace', 'unknown'),
                    'node': source.get('k8s_node_name', 'unknown'),
                    'error_type': source.get('error_type', None),
                    'tags': source.get('tags', [])
                })

        logger.info(f"Fetched {len(logs)} log entries from last {minutes} minutes")
        return logs

    def fetch_error_logs(self, minutes: int = 60) -> List[Dict]:
        """
        Fetch error-level logs from the dedicated error index.
        
        Args:
            minutes: Number of minutes to look back
            
        Returns:
            List of error log entries.
        """
        return self.fetch_recent_logs(minutes=minutes, size=200, log_level='error')

    def analyze_error_patterns(self, logs: List[Dict] = None, minutes: int = 60) -> Dict[str, Any]:
        """
        Analyze logs for known Kubernetes error patterns.
        
        Args:
            logs: Optional pre-fetched log list; if None, fetches from Elasticsearch
            minutes: Lookback period in minutes
            
        Returns:
            Dictionary with detected error patterns and their frequencies.
        """
        if logs is None:
            logs = self.fetch_error_logs(minutes=minutes)

        analysis = {
            'timestamp': datetime.utcnow().isoformat(),
            'analysis_window_minutes': minutes,
            'total_logs_analyzed': len(logs),
            'detected_patterns': [],
            'error_frequency': {},
            'affected_pods': {},
            'severity_summary': {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}
        }

        pattern_counts = Counter()
        pod_errors = {}

        for log_entry in logs:
            message = log_entry.get('message', '')
            pod_name = log_entry.get('pod_name', 'unknown')

            # Check against known error patterns
            for pattern_name, pattern_info in self.error_patterns.items():
                if re.search(pattern_name, message, re.IGNORECASE):
                    pattern_counts[pattern_name] += 1

                    # Track per-pod errors
                    pod_errors.setdefault(pod_name, []).append({
                        'pattern': pattern_name,
                        'severity': pattern_info['severity'],
                        'timestamp': log_entry.get('timestamp', '')
                    })

                    analysis['severity_summary'][pattern_info['severity']] += 1

        # Build detected patterns list
        for pattern_name, count in pattern_counts.most_common():
            pattern_info = self.error_patterns[pattern_name]
            analysis['detected_patterns'].append({
                'pattern': pattern_name,
                'count': count,
                'severity': pattern_info['severity'],
                'category': pattern_info['category'],
                'description': pattern_info['description'],
                'recommended_remediation': pattern_info['remediation']
            })

        analysis['error_frequency'] = dict(pattern_counts)
        analysis['affected_pods'] = {
            pod: len(errors) for pod, errors in pod_errors.items()
        }

        logger.info(f"Log analysis complete: {len(analysis['detected_patterns'])} patterns detected across {len(analysis['affected_pods'])} pods")
        return analysis

    def extract_log_features(self, logs: List[Dict] = None, minutes: int = 60) -> Dict[str, Any]:
        """
        Extract operational features from logs for the AI anomaly detector.
        
        Returns numerical features suitable for ML model input.
        
        Args:
            logs: Optional pre-fetched log list
            minutes: Lookback period
            
        Returns:
            Dictionary of extracted feature values.
        """
        if logs is None:
            logs = self.fetch_recent_logs(minutes=minutes, size=1000)

        features = {
            'total_log_count': len(logs),
            'error_count': 0,
            'warning_count': 0,
            'error_rate': 0.0,
            'unique_error_types': 0,
            'pods_with_errors': 0,
            'crash_loop_count': 0,
            'oom_kill_count': 0,
            'connection_errors': 0,
            'timeout_errors': 0,
            'avg_errors_per_pod': 0.0,
            'error_spike_detected': False
        }

        error_pods = set()
        error_types = set()

        for log_entry in logs:
            level = log_entry.get('log_level', '').lower()
            message = log_entry.get('message', '')
            pod = log_entry.get('pod_name', '')

            if level == 'error' or level == 'fatal' or level == 'critical':
                features['error_count'] += 1
                error_pods.add(pod)
            elif level == 'warning':
                features['warning_count'] += 1

            # Count specific error types
            if 'CrashLoopBackOff' in message:
                features['crash_loop_count'] += 1
                error_types.add('CrashLoopBackOff')
            if 'OOMKilled' in message:
                features['oom_kill_count'] += 1
                error_types.add('OOMKilled')
            if 'ConnectionRefused' in message or 'connection refused' in message.lower():
                features['connection_errors'] += 1
                error_types.add('ConnectionRefused')
            if 'Timeout' in message or 'timeout' in message.lower():
                features['timeout_errors'] += 1
                error_types.add('Timeout')

        features['unique_error_types'] = len(error_types)
        features['pods_with_errors'] = len(error_pods)
        features['error_rate'] = (features['error_count'] / max(features['total_log_count'], 1)) * 100
        features['avg_errors_per_pod'] = features['error_count'] / max(features['pods_with_errors'], 1)

        # Detect error spike (>20% error rate is considered a spike)
        features['error_spike_detected'] = features['error_rate'] > 20.0

        logger.info(f"Log features extracted: error_rate={features['error_rate']:.1f}%, errors={features['error_count']}")
        return features

    def get_pod_error_timeline(self, pod_name: str, minutes: int = 120) -> List[Dict]:
        """
        Get a timeline of errors for a specific pod.
        
        Args:
            pod_name: Name of the pod to analyze
            minutes: Lookback period
            
        Returns:
            Chronological list of error events for the pod.
        """
        query = {
            'size': 100,
            'sort': [{'@timestamp': {'order': 'asc'}}],
            'query': {
                'bool': {
                    'must': [
                        {'range': {'@timestamp': {'gte': f'now-{minutes}m'}}},
                        {'match': {'k8s_pod_name': pod_name}},
                        {'terms': {'log_level': ['error', 'fatal', 'critical']}}
                    ]
                }
            }
        }

        result = self._query_elasticsearch(LOG_INDEX_PATTERN, query)
        timeline = []

        if result and 'hits' in result:
            for hit in result['hits'].get('hits', []):
                source = hit.get('_source', {})
                timeline.append({
                    'timestamp': source.get('@timestamp', ''),
                    'message': source.get('message', ''),
                    'error_type': source.get('error_type', 'unknown')
                })

        logger.info(f"Pod error timeline for '{pod_name}': {len(timeline)} events")
        return timeline

    def get_log_analysis_summary(self, minutes: int = 60) -> Dict[str, Any]:
        """
        Generate a comprehensive log analysis summary.
        
        Args:
            minutes: Lookback period
            
        Returns:
            Complete log analysis summary for the API and dashboard.
        """
        logs = self.fetch_recent_logs(minutes=minutes, size=1000)
        error_analysis = self.analyze_error_patterns(logs=logs, minutes=minutes)
        features = self.extract_log_features(logs=logs, minutes=minutes)

        summary = {
            'timestamp': datetime.utcnow().isoformat(),
            'window_minutes': minutes,
            'log_counts': {
                'total': features['total_log_count'],
                'errors': features['error_count'],
                'warnings': features['warning_count'],
                'error_rate_percent': round(features['error_rate'], 2)
            },
            'error_patterns': error_analysis['detected_patterns'],
            'severity_summary': error_analysis['severity_summary'],
            'affected_pods': error_analysis['affected_pods'],
            'features': features,
            'health_status': 'critical' if features['error_rate'] > 30 else 'warning' if features['error_rate'] > 10 else 'healthy'
        }

        return summary


# Module entry point for standalone testing
if __name__ == '__main__':
    parser = LogParser()
    summary = parser.get_log_analysis_summary(minutes=60)

    print("\n=== AIOps Log Analysis Report ===")
    print(f"Timestamp: {summary['timestamp']}")
    print(f"Window: Last {summary['window_minutes']} minutes")
    print(f"Total Logs: {summary['log_counts']['total']}")
    print(f"Errors: {summary['log_counts']['errors']}")
    print(f"Error Rate: {summary['log_counts']['error_rate_percent']}%")
    print(f"Health Status: {summary['health_status']}")
    print(f"Detected Patterns: {len(summary['error_patterns'])}")
    for pattern in summary['error_patterns']:
        print(f"  - {pattern['pattern']} ({pattern['count']}x) - {pattern['severity']}")
