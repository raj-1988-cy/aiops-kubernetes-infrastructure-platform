# Intelligent IT Infrastructure Operations Platform

## Design and Implementation of an Intelligent IT Infrastructure Operations Platform using Kubernetes, Automation, and Agentic AI

An enterprise-grade AIOps platform that monitors Kubernetes infrastructure, detects anomalies using AI/ML, and performs automated self-healing remediation — reducing manual intervention in IT operations.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    USER TRAFFIC / WORKLOADS                      │
└──────────────────────────┬──────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   KUBERNETES CLUSTER (aiops namespace)           │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐   │
│  │  WebApp  │  │  WebApp  │  │  WebApp  │  │  AIOps API   │   │
│  │ (nginx)  │  │ (nginx)  │  │ (nginx)  │  │  (FastAPI)   │   │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └──────┬───────┘   │
│       │              │              │               │            │
│       └──────────────┴──────────────┘               │            │
│                      │                              │            │
└──────────────────────┼──────────────────────────────┼────────────┘
                       │                              │
           ┌───────────┴───────────┐                  │
           ▼                       ▼                  ▼
┌──────────────────┐  ┌──────────────────┐  ┌────────────────────┐
│   PROMETHEUS     │  │    ELK STACK     │  │    AI AGENT        │
│                  │  │                  │  │                    │
│  • CPU metrics   │  │  • Elasticsearch │  │  • MetricsCollect  │
│  • Memory usage  │  │  • Logstash      │  │  • LogParser       │
│  • Pod restarts  │  │  • Filebeat      │  │  • AnomalyDetect   │
│  • Network I/O   │  │                  │  │  • DecisionEngine  │
│  • Node health   │  │  Container logs  │  │  • Remediation     │
└────────┬─────────┘  └────────┬─────────┘  └────────┬───────────┘
         │                     │                     │
         └─────────────────────┴─────────────────────┘
                               │
                               ▼
              ┌────────────────────────────────┐
              │   AGENTIC AI DECISION ENGINE   │
              │                                │
              │  1. Collect metrics & logs      │
              │  2. Run anomaly detection       │
              │     • Z-Score Detection         │
              │     • Moving Average            │
              │     • Isolation Forest (ML)     │
              │     • Rule-Based Engine         │
              │  3. Root cause analysis         │
              │  4. Decide remediation          │
              └──────────────┬─────────────────┘
                             │
                             ▼
              ┌────────────────────────────────┐
              │   ANSIBLE AUTOMATION ENGINE    │
              │                                │
              │  • restart_pod.yml             │
              │  • scale_deployment.yml        │
              │  • redeploy_service.yml        │
              └──────────────┬─────────────────┘
                             │
                             ▼
              ┌────────────────────────────────┐
              │  INFRASTRUCTURE REMEDIATION    │
              │                                │
              │  kubectl delete pod            │
              │  kubectl scale deployment      │
              │  kubectl rollout restart       │
              └────────────────────────────────┘
```

## Data Flow Diagram

```
Kubernetes Pods ──metrics──► Prometheus ──PromQL──► MetricsCollector
       │                                                    │
       │                                                    ▼
       └──container logs──► Filebeat ──► Logstash ──► Elasticsearch
                                                           │
                                                           ▼
                                                       LogParser
                                                           │
                    ┌──────────────────────────────────────┘
                    ▼
            AnomalyDetector
            ├── Z-Score Detection
            ├── Moving Average
            ├── Isolation Forest (ML)
            └── Rule-Based Engine
                    │
                    ▼
            DecisionEngine (Root Cause Analysis)
                    │
                    ▼
            RemediationEngine ──► Ansible Playbooks ──► kubectl
```

## Event Sequence Diagram

```
Time ──────────────────────────────────────────────────────────►

[T0] Pod CPU spikes to 90%
      │
[T1]  └──► Prometheus scrapes metric
            │
[T2]        └──► MetricsCollector fetches via PromQL
                  │
[T3]              └──► AnomalyDetector: Z-Score = 3.2 (threshold: 2.5)
                        Rule Engine: CPU > 85% ⚠️
                        │
[T4]                    └──► DecisionEngine: Root cause = CPU exhaustion
                              Action = scale_deployment
                              │
[T5]                          └──► RemediationEngine → Ansible
                                    │
[T6]                                └──► kubectl scale deployment webapp --replicas=5
                                          │
[T7]                                      └──► New pods scheduled, CPU normalized ✅
```

---

## Project Structure

```
aiops-platform/
├── infrastructure/
│   └── kubernetes/
│       ├── namespace.yaml          # aiops namespace
│       ├── deployment.yaml         # All K8s deployments
│       ├── service.yaml            # Service definitions
│       └── hpa.yaml                # Horizontal Pod Autoscalers
├── monitoring/
│   ├── prometheus/
│   │   └── prometheus.yml          # Prometheus scrape config
│   └── grafana/
│       └── dashboard.json          # Grafana dashboard
├── logging/
│   ├── elasticsearch/
│   │   └── elasticsearch.yml       # ES single-node config
│   ├── logstash/
│   │   └── logstash.conf           # Log processing pipeline
│   └── filebeat/
│       └── filebeat.yml            # Log collection config
├── automation/
│   └── ansible/
│       ├── restart_pod.yml         # Pod restart playbook
│       ├── scale_deployment.yml    # Scaling playbook
│       └── redeploy_service.yml    # Rolling restart playbook
├── ai-agent/
│   ├── metrics_collector.py        # Prometheus metrics collection
│   ├── log_parser.py               # ELK log analysis
│   ├── anomaly_detector.py         # ML anomaly detection
│   ├── decision_engine.py          # Agentic AI controller
│   ├── remediation_engine.py       # Automated remediation
│   └── requirements.txt            # Python dependencies
├── api/
│   ├── main.py                     # FastAPI entrypoint
│   ├── routes.py                   # API route definitions
│   └── controllers.py              # Business logic
├── docker/
│   ├── Dockerfile                  # Multi-stage build
│   └── docker-compose.yml          # Local dev stack
├── scripts/
│   ├── deploy_cluster.sh           # K8s deployment script
│   ├── run_tests.sh                # Test runner
│   └── simulate_failures.sh        # Failure simulation
└── README.md
```

---

## Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Container Orchestration | Kubernetes | Pod management, auto-scaling, self-healing |
| Containerization | Docker | Service containerization |
| Metrics Collection | Prometheus | Infrastructure metrics (CPU, memory, network) |
| Dashboards | Grafana | Real-time monitoring visualization |
| Centralized Logging | ELK Stack | Log aggregation (Elasticsearch + Logstash + Filebeat) |
| AI/ML Engine | Python + scikit-learn | Anomaly detection (Z-Score, Moving Avg, Isolation Forest) |
| Decision Engine | Python (Agentic AI) | Root cause analysis & remediation decisions |
| Automation | Ansible | Infrastructure remediation playbooks |
| REST API | FastAPI | API endpoints for metrics, anomaly, remediation |
| LLM Layer | Optional | Intelligent reasoning support (extensible) |

---

## AI Algorithms

### 1. Z-Score Detection
Measures how many standard deviations a data point is from the historical mean. Values with |z-score| > 2.5 are flagged as anomalous. Excellent for detecting sudden CPU or memory spikes.

### 2. Moving Average Detection
Compares current metric values against a smoothed moving average (window=10). Values deviating by more than 2x the moving standard deviation are flagged. Effective for detecting gradual degradation and traffic surges.

### 3. Isolation Forest (ML)
Unsupervised machine learning model that isolates anomalies by random partitioning. Anomalous points require fewer partitions to isolate. Detects complex multi-dimensional anomalies (e.g., unusual CPU + memory + restart combinations).

### 4. Rule-Based Engine
Deterministic threshold-based rules as a reliable fallback:
- CPU > 85% → `scale_deployment`
- Pod restarts > 3 → `restart_pod`
- Memory abnormal → `redeploy_service`
- Error rate > 15% → `restart_pod`

---

## REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/metrics` | Collect infrastructure metrics from Prometheus |
| GET | `/anomaly` | Run anomaly detection on current metrics |
| GET | `/anomaly/report` | Full multi-method anomaly report |
| POST | `/remediation` | Trigger remediation action |
| GET | `/remediation/history` | View remediation action history |
| GET | `/remediation/stats` | Remediation success statistics |
| GET | `/system-status` | System health score and status |
| GET | `/log-analysis` | Analyze ELK stack logs |
| POST | `/decision/run` | Trigger full AI decision cycle |
| GET | `/docs` | Interactive Swagger API documentation |

---

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Kubernetes cluster (minikube, kind, or cloud)
- Python 3.11+
- kubectl

### Local Development (Docker Compose)

```bash
# Start the full stack
cd docker
docker-compose up -d

# Access services
# API:        http://localhost:8000
# Swagger:    http://localhost:8000/docs
# Prometheus: http://localhost:9090
# Grafana:    http://localhost:3000 (admin / aiops-admin-2024)
```

### Kubernetes Deployment

```bash
# Deploy to cluster
chmod +x scripts/*.sh
./scripts/deploy_cluster.sh

# Access services via NodePort
# API:        http://<node-ip>:30080
# Prometheus: http://<node-ip>:30090
# Grafana:    http://<node-ip>:30030
```

### Running Tests

```bash
# Run the test suite
./scripts/run_tests.sh
```

### Simulating Failures

```bash
# Run all failure simulations
./scripts/simulate_failures.sh all

# Run specific simulation
./scripts/simulate_failures.sh cpu       # CPU spike
./scripts/simulate_failures.sh memory    # Memory leak
./scripts/simulate_failures.sh crash     # Pod crash
./scripts/simulate_failures.sh node      # Node failure
./scripts/simulate_failures.sh traffic   # High traffic

# Cleanup test resources
./scripts/simulate_failures.sh cleanup
```

---

## Test Scenarios

| Test Case | Simulation | Expected AI Response |
|-----------|-----------|---------------------|
| CPU Spike | Stress CPU to >85% | Anomaly detected → Scale deployment |
| Memory Leak | Allocate excessive memory | Abnormal memory → Redeploy container |
| Pod Crash | Force-delete pod | Restart count >3 → Restart deployment |
| Node Failure | Cordon node | FailedScheduling → Reschedule pods |
| High Traffic | 1000 concurrent requests | HPA triggers → Auto-scale pods |

---

## Grafana Dashboard

The included dashboard (`monitoring/grafana/dashboard.json`) displays:

- **CPU Usage** — Time-series with 70%/85% thresholds
- **Memory Usage** — Per-pod memory consumption
- **Pod Health** — Running/Pending/Failed pod counts
- **Pod Restart Count** — Bar gauge with restart thresholds
- **Error Log Rate** — Rate of error-level log entries
- **AI Remediation Actions** — Table of triggered remediations
- **Anomaly Detection Score** — Real-time gauge (0-1)
- **Remediation Success Rate** — Percentage gauge
- **Network I/O** — Per-pod receive/transmit rates

---

## License

This project is part of an academic research initiative on Intelligent IT Infrastructure Operations using Kubernetes, Automation, and Agentic AI.
