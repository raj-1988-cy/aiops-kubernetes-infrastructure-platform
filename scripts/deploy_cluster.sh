#!/bin/bash
# ==============================================================================
# AIOps Platform - Kubernetes Cluster Deployment Script
# Deploys all platform components to a Kubernetes cluster
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
K8S_DIR="$PROJECT_ROOT/infrastructure/kubernetes"

echo "=============================================="
echo " AIOps Platform - Cluster Deployment"
echo " Intelligent IT Infrastructure Operations"
echo "=============================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl is not installed. Please install kubectl first."
        exit 1
    fi

    if ! command -v docker &> /dev/null; then
        log_error "docker is not installed. Please install Docker first."
        exit 1
    fi

    if ! kubectl cluster-info &> /dev/null; then
        log_warn "Cannot connect to Kubernetes cluster. Ensure cluster is running."
        echo "For local development, start minikube: minikube start"
        exit 1
    fi

    log_info "Prerequisites check passed."
}

# Build Docker image
build_image() {
    log_info "Building AIOps API Docker image..."
    docker build -t aiops-platform/api:latest -f "$PROJECT_ROOT/docker/Dockerfile" "$PROJECT_ROOT"
    log_info "Docker image built successfully."
}

# Deploy Kubernetes resources
deploy_k8s() {
    log_info "Deploying Kubernetes resources..."

    # 1. Create namespace
    log_info "Creating namespace..."
    kubectl apply -f "$K8S_DIR/namespace.yaml"

    # 2. Create ConfigMaps for configurations
    log_info "Creating ConfigMaps..."
    kubectl create configmap prometheus-config \
        --from-file="$PROJECT_ROOT/monitoring/prometheus/prometheus.yml" \
        -n aiops --dry-run=client -o yaml | kubectl apply -f -

    kubectl create configmap logstash-config \
        --from-file="$PROJECT_ROOT/logging/logstash/logstash.conf" \
        -n aiops --dry-run=client -o yaml | kubectl apply -f -

    kubectl create configmap filebeat-config \
        --from-file="$PROJECT_ROOT/logging/filebeat/filebeat.yml" \
        -n aiops --dry-run=client -o yaml | kubectl apply -f -

    kubectl create configmap grafana-dashboards \
        --from-file="$PROJECT_ROOT/monitoring/grafana/dashboard.json" \
        -n aiops --dry-run=client -o yaml | kubectl apply -f -

    # 3. Create Grafana secret
    kubectl create secret generic grafana-secret \
        --from-literal=admin-password=aiops-admin-2024 \
        -n aiops --dry-run=client -o yaml | kubectl apply -f -

    # 4. Deploy services
    log_info "Deploying services..."
    kubectl apply -f "$K8S_DIR/deployment.yaml"
    kubectl apply -f "$K8S_DIR/service.yaml"

    # 5. Deploy HPA
    log_info "Deploying Horizontal Pod Autoscalers..."
    kubectl apply -f "$K8S_DIR/hpa.yaml"

    log_info "All Kubernetes resources deployed."
}

# Wait for pods to be ready
wait_for_pods() {
    log_info "Waiting for pods to be ready..."
    kubectl wait --for=condition=ready pod --all -n aiops --timeout=300s || {
        log_warn "Some pods did not become ready in time."
        kubectl get pods -n aiops
    }
}

# Display status
show_status() {
    echo ""
    echo "=============================================="
    echo " Deployment Status"
    echo "=============================================="
    kubectl get all -n aiops
    echo ""
    log_info "Access points:"
    echo "  API:        http://localhost:30080"
    echo "  Prometheus: http://localhost:30090"
    echo "  Grafana:    http://localhost:30030 (admin / aiops-admin-2024)"
    echo ""
}

# Main execution
main() {
    check_prerequisites
    build_image
    deploy_k8s
    wait_for_pods
    show_status
    log_info "AIOps Platform deployment complete!"
}

main "$@"
