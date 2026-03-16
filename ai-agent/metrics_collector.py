"""
AIOps Platform - Metrics Collector Module
==========================================
Collects infrastructure metrics from Prometheus for the AI anomaly detection engine.
Gathers CPU usage, memory usage, pod restart counts, network I/O, and node health
metrics from the Kubernetes cluster via Prometheus PromQL queries.

Part of: Intelligent IT Infrastructure Operations Platform
"""

import os
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

import requests
import numpy as np

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('aiops.metrics_collector')

# Configuration
PROMETHEUS_URL = os.getenv('PROMETHEUS_URL', 'http://prometheus-service:9090')
NAMESPACE = os.getenv('K8S_NAMESPACE', 'aiops')
COLLECTION_INTERVAL = int(os.getenv('METRICS_COLLECTION_INTERVAL', '30'))


class MetricsCollector:
    """
    Collects and aggregates infrastructure metrics from Prometheus.
    
    This module serves as the data ingestion layer for the AIOps AI agent,
    providing structured metric data for anomaly detection and decision-making.
    """

    def __init__(self, prometheus_url: str = PROMETHEUS_URL, namespace: str = NAMESPACE):
        self.prometheus_url = prometheus_url.rstrip('/')
        self.namespace = namespace
        self.metrics_history: List[Dict] = []
        self.max_history_size = 1000
        logger.info(f"MetricsCollector initialized - Prometheus: {self.prometheus_url}, Namespace: {self.namespace}")

    def _query_prometheus(self, query: str) -> Optional[Dict]:
        """Execute a PromQL query against Prometheus."""
        try:
            response = requests.get(
                f"{self.prometheus_url}/api/v1/query",
                params={'query': query},
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            if data.get('status') == 'success':
                return data.get('data', {})
            else:
                logger.error(f"Prometheus query failed: {data.get('error', 'Unknown error')}")
                return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to query Prometheus: {e}")
            return None

    def _query_prometheus_range(self, query: str, start: float, end: float, step: str = '60s') -> Optional[Dict]:
        """Execute a PromQL range query for time-series data."""
        try:
            response = requests.get(
                f"{self.prometheus_url}/api/v1/query_range",
                params={
                    'query': query,
                    'start': start,
                    'end': end,
                    'step': step
                },
                timeout=15
            )
            response.raise_for_status()
            data = response.json()
            if data.get('status') == 'success':
                return data.get('data', {})
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to execute range query: {e}")
            return None

    def collect_cpu_metrics(self) -> Dict[str, Any]:
        """
        Collect CPU utilization metrics for all pods in the namespace.
        
        Returns:
            Dictionary containing per-pod CPU usage percentages and aggregate stats.
        """
        query = f'sum(rate(container_cpu_usage_seconds_total{{namespace="{self.namespace}"}}[5m])) by (pod) * 100'
        result = self._query_prometheus(query)

        cpu_metrics = {
            'timestamp': datetime.utcnow().isoformat(),
            'metric_type': 'cpu_usage',
            'pods': {},
            'aggregate': {}
        }

        if result and result.get('result'):
            values = []
            for item in result['result']:
                pod_name = item['metric'].get('pod', 'unknown')
                cpu_value = float(item['value'][1])
                cpu_metrics['pods'][pod_name] = round(cpu_value, 2)
                values.append(cpu_value)

            if values:
                cpu_metrics['aggregate'] = {
                    'mean': round(np.mean(values), 2),
                    'max': round(np.max(values), 2),
                    'min': round(np.min(values), 2),
                    'std': round(np.std(values), 2)
                }

        logger.info(f"CPU metrics collected: {len(cpu_metrics['pods'])} pods")
        return cpu_metrics

    def collect_memory_metrics(self) -> Dict[str, Any]:
        """
        Collect memory utilization metrics for all pods in the namespace.
        
        Returns:
            Dictionary containing per-pod memory usage in bytes and aggregate stats.
        """
        query = f'container_memory_usage_bytes{{namespace="{self.namespace}"}}'
        result = self._query_prometheus(query)

        memory_metrics = {
            'timestamp': datetime.utcnow().isoformat(),
            'metric_type': 'memory_usage',
            'pods': {},
            'aggregate': {}
        }

        if result and result.get('result'):
            values = []
            for item in result['result']:
                pod_name = item['metric'].get('pod', 'unknown')
                mem_value = float(item['value'][1])
                memory_metrics['pods'][pod_name] = {
                    'bytes': mem_value,
                    'mb': round(mem_value / (1024 * 1024), 2)
                }
                values.append(mem_value)

            if values:
                memory_metrics['aggregate'] = {
                    'mean_mb': round(np.mean(values) / (1024 * 1024), 2),
                    'max_mb': round(np.max(values) / (1024 * 1024), 2),
                    'total_mb': round(np.sum(values) / (1024 * 1024), 2)
                }

        logger.info(f"Memory metrics collected: {len(memory_metrics['pods'])} pods")
        return memory_metrics

    def collect_pod_restart_counts(self) -> Dict[str, Any]:
        """
        Collect pod restart counts to detect crash-looping containers.
        
        Returns:
            Dictionary containing per-pod restart counts.
        """
        query = f'kube_pod_container_status_restarts_total{{namespace="{self.namespace}"}}'
        result = self._query_prometheus(query)

        restart_metrics = {
            'timestamp': datetime.utcnow().isoformat(),
            'metric_type': 'pod_restarts',
            'pods': {},
            'total_restarts': 0
        }

        if result and result.get('result'):
            for item in result['result']:
                pod_name = item['metric'].get('pod', 'unknown')
                container = item['metric'].get('container', 'unknown')
                restarts = int(float(item['value'][1]))
                restart_metrics['pods'][f"{pod_name}/{container}"] = restarts
                restart_metrics['total_restarts'] += restarts

        logger.info(f"Pod restart metrics collected: total restarts = {restart_metrics['total_restarts']}")
        return restart_metrics

    def collect_pod_status(self) -> Dict[str, Any]:
        """
        Collect pod phase status (Running, Pending, Failed, etc.).
        
        Returns:
            Dictionary containing pod status summary.
        """
        status_metrics = {
            'timestamp': datetime.utcnow().isoformat(),
            'metric_type': 'pod_status',
            'phases': {}
        }

        for phase in ['Running', 'Pending', 'Failed', 'Succeeded', 'Unknown']:
            query = f'sum(kube_pod_status_phase{{namespace="{self.namespace}", phase="{phase}"}})'
            result = self._query_prometheus(query)
            if result and result.get('result'):
                count = int(float(result['result'][0]['value'][1]))
                status_metrics['phases'][phase] = count

        logger.info(f"Pod status collected: {status_metrics['phases']}")
        return status_metrics

    def collect_network_metrics(self) -> Dict[str, Any]:
        """
        Collect network I/O metrics for pods.
        
        Returns:
            Dictionary containing per-pod network receive/transmit rates.
        """
        rx_query = f'sum(rate(container_network_receive_bytes_total{{namespace="{self.namespace}"}}[5m])) by (pod)'
        tx_query = f'sum(rate(container_network_transmit_bytes_total{{namespace="{self.namespace}"}}[5m])) by (pod)'

        rx_result = self._query_prometheus(rx_query)
        tx_result = self._query_prometheus(tx_query)

        network_metrics = {
            'timestamp': datetime.utcnow().isoformat(),
            'metric_type': 'network_io',
            'pods': {}
        }

        if rx_result and rx_result.get('result'):
            for item in rx_result['result']:
                pod_name = item['metric'].get('pod', 'unknown')
                network_metrics['pods'].setdefault(pod_name, {})['rx_bytes_per_sec'] = round(float(item['value'][1]), 2)

        if tx_result and tx_result.get('result'):
            for item in tx_result['result']:
                pod_name = item['metric'].get('pod', 'unknown')
                network_metrics['pods'].setdefault(pod_name, {})['tx_bytes_per_sec'] = round(float(item['value'][1]), 2)

        logger.info(f"Network metrics collected: {len(network_metrics['pods'])} pods")
        return network_metrics

    def collect_node_health(self) -> Dict[str, Any]:
        """
        Collect node health metrics including readiness and resource pressure.
        
        Returns:
            Dictionary containing node health status.
        """
        node_metrics = {
            'timestamp': datetime.utcnow().isoformat(),
            'metric_type': 'node_health',
            'nodes': {}
        }

        # Node readiness
        query = 'kube_node_status_condition{condition="Ready", status="true"}'
        result = self._query_prometheus(query)
        if result and result.get('result'):
            for item in result['result']:
                node_name = item['metric'].get('node', 'unknown')
                node_metrics['nodes'].setdefault(node_name, {})['ready'] = True

        # Memory pressure
        query = 'kube_node_status_condition{condition="MemoryPressure", status="true"}'
        result = self._query_prometheus(query)
        if result and result.get('result'):
            for item in result['result']:
                node_name = item['metric'].get('node', 'unknown')
                is_pressure = float(item['value'][1]) == 1
                node_metrics['nodes'].setdefault(node_name, {})['memory_pressure'] = is_pressure

        # Disk pressure
        query = 'kube_node_status_condition{condition="DiskPressure", status="true"}'
        result = self._query_prometheus(query)
        if result and result.get('result'):
            for item in result['result']:
                node_name = item['metric'].get('node', 'unknown')
                is_pressure = float(item['value'][1]) == 1
                node_metrics['nodes'].setdefault(node_name, {})['disk_pressure'] = is_pressure

        logger.info(f"Node health collected: {len(node_metrics['nodes'])} nodes")
        return node_metrics

    def collect_all_metrics(self) -> Dict[str, Any]:
        """
        Collect all infrastructure metrics in a single call.
        
        Returns:
            Comprehensive dictionary of all metric categories.
        """
        logger.info("Starting full metrics collection cycle...")
        
        all_metrics = {
            'collection_timestamp': datetime.utcnow().isoformat(),
            'namespace': self.namespace,
            'cpu': self.collect_cpu_metrics(),
            'memory': self.collect_memory_metrics(),
            'pod_restarts': self.collect_pod_restart_counts(),
            'pod_status': self.collect_pod_status(),
            'network': self.collect_network_metrics(),
            'node_health': self.collect_node_health()
        }

        # Store in history for trend analysis
        self.metrics_history.append(all_metrics)
        if len(self.metrics_history) > self.max_history_size:
            self.metrics_history = self.metrics_history[-self.max_history_size:]

        logger.info("Full metrics collection cycle complete")
        return all_metrics

    def get_metrics_history(self, metric_type: str = 'cpu', lookback_minutes: int = 60) -> List[Dict]:
        """
        Retrieve historical metrics for trend analysis.
        
        Args:
            metric_type: Type of metric to retrieve (cpu, memory, etc.)
            lookback_minutes: Number of minutes to look back
            
        Returns:
            List of historical metric data points.
        """
        cutoff = datetime.utcnow() - timedelta(minutes=lookback_minutes)
        history = []
        for entry in self.metrics_history:
            entry_time = datetime.fromisoformat(entry['collection_timestamp'])
            if entry_time >= cutoff and metric_type in entry:
                history.append(entry[metric_type])
        return history

    def get_metric_time_series(self, query: str, lookback_minutes: int = 60, step: str = '60s') -> List[float]:
        """
        Retrieve a time series of metric values from Prometheus for anomaly detection.
        
        Args:
            query: PromQL query
            lookback_minutes: Minutes to look back
            step: Time step between data points
            
        Returns:
            List of float values representing the time series.
        """
        end = time.time()
        start = end - (lookback_minutes * 60)
        result = self._query_prometheus_range(query, start, end, step)

        if result and result.get('result'):
            values = []
            for item in result['result']:
                for ts, val in item.get('values', []):
                    values.append(float(val))
            return values
        return []


# Module entry point for standalone testing
if __name__ == '__main__':
    collector = MetricsCollector()
    metrics = collector.collect_all_metrics()
    
    print("\n=== AIOps Metrics Collection Report ===")
    print(f"Timestamp: {metrics['collection_timestamp']}")
    print(f"Namespace: {metrics['namespace']}")
    print(f"CPU Pods Monitored: {len(metrics['cpu']['pods'])}")
    print(f"Memory Pods Monitored: {len(metrics['memory']['pods'])}")
    print(f"Total Pod Restarts: {metrics['pod_restarts']['total_restarts']}")
    print(f"Pod Status: {metrics['pod_status']['phases']}")
    print(f"Network Pods: {len(metrics['network']['pods'])}")
    print(f"Nodes Monitored: {len(metrics['node_health']['nodes'])}")
