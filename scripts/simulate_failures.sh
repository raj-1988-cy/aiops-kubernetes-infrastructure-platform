#!/bin/bash
# ==============================================================================
# AIOps Platform - Failure Simulation Script
# Simulates infrastructure failures to test the AI Agent's detection and
# automated remediation capabilities
# ==============================================================================

set -euo pipefail

NAMESPACE="${NAMESPACE:-aiops}"
DEPLOYMENT="${DEPLOYMENT:-webapp}"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info()  { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn()  { echo -e "${YELLOW}[SIM]${NC}  $1"; }
log_test()  { echo -e "${RED}[TEST]${NC} $1"; }

echo "=============================================="
echo " AIOps Platform - Failure Simulation"
echo " Testing AI Agent Detection & Remediation"
echo "=============================================="
echo ""

# Test 1: CPU Spike Simulation
simulate_cpu_spike() {
    log_test "Test 1: CPU Spike Simulation"
    log_warn "Injecting CPU stress into pod..."
    
    POD=$(kubectl get pods -n $NAMESPACE -l app=$DEPLOYMENT -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")
    if [ -z "$POD" ]; then
        log_warn "No pod found, creating a stress test pod..."
        kubectl run cpu-stress --namespace=$NAMESPACE --image=progrium/stress \
            --restart=Never -- --cpu 4 --timeout 60s 2>/dev/null || true
    else
        kubectl exec -n $NAMESPACE $POD -- sh -c \
            'dd if=/dev/zero of=/dev/null bs=1M &
             dd if=/dev/zero of=/dev/null bs=1M &
             dd if=/dev/zero of=/dev/null bs=1M &
             sleep 60 && kill %1 %2 %3' 2>/dev/null &
    fi

    log_info "CPU spike injected. AI Agent should detect and trigger scale_deployment."
    echo "  Expected: CPU > 85% → Anomaly detected → Auto-scale deployment"
    echo ""
    sleep 5
}

# Test 2: Memory Leak Simulation
simulate_memory_leak() {
    log_test "Test 2: Memory Leak Simulation"
    log_warn "Injecting memory pressure..."
    
    kubectl run memory-stress --namespace=$NAMESPACE --image=progrium/stress \
        --restart=Never -- --vm 2 --vm-bytes 256M --timeout 60s 2>/dev/null || true

    log_info "Memory leak simulated. AI Agent should detect abnormal memory usage."
    echo "  Expected: Memory spike → Anomaly detected → Redeploy container"
    echo ""
    sleep 5
}

# Test 3: Pod Crash Simulation
simulate_pod_crash() {
    log_test "Test 3: Pod Crash Simulation"
    log_warn "Forcing pod crash..."
    
    POD=$(kubectl get pods -n $NAMESPACE -l app=$DEPLOYMENT -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")
    if [ -n "$POD" ]; then
        kubectl delete pod $POD -n $NAMESPACE --grace-period=0 --force 2>/dev/null || true
        log_info "Pod $POD force-deleted. Kubernetes will recreate it."
    else
        log_warn "No target pod found. Creating and crashing a test pod..."
        kubectl run crash-test --namespace=$NAMESPACE --image=busybox \
            --restart=Always -- sh -c 'exit 1' 2>/dev/null || true
    fi

    echo "  Expected: Pod restart count increases → AI detects CrashLoopBackOff → Restart deployment"
    echo ""
    sleep 5
}

# Test 4: Node Failure Simulation
simulate_node_failure() {
    log_test "Test 4: Node Failure Simulation (Drain)"
    log_warn "Simulating node failure by cordoning a node..."
    
    NODE=$(kubectl get nodes -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")
    if [ -n "$NODE" ]; then
        log_warn "Cordoning node: $NODE (pods will be evicted)"
        kubectl cordon $NODE 2>/dev/null || true
        
        log_info "Node cordoned. AI Agent should detect scheduling issues."
        echo "  Expected: FailedScheduling events → AI detects → Scale to other nodes"
        echo ""
        echo "  To uncordon: kubectl uncordon $NODE"
    else
        log_warn "No nodes found (may be running in a single-node setup)"
    fi
    sleep 5
}

# Test 5: High Traffic Load Simulation
simulate_high_traffic() {
    log_test "Test 5: High Traffic Load Simulation"
    log_warn "Generating high traffic to the web application..."
    
    SERVICE_URL=$(kubectl get svc webapp-service -n $NAMESPACE -o jsonpath='{.spec.clusterIP}' 2>/dev/null || echo "localhost")
    
    log_info "Sending 1000 requests to simulate traffic surge..."
    for i in $(seq 1 1000); do
        curl -s -o /dev/null "http://$SERVICE_URL:80/" 2>/dev/null &
        if [ $((i % 100)) -eq 0 ]; then
            echo "  Sent $i requests..."
        fi
    done
    wait 2>/dev/null || true

    log_info "Traffic simulation complete. AI Agent should detect load increase."
    echo "  Expected: HPA triggers → Pods scale up → Load balanced"
    echo ""
}

# Cleanup function
cleanup() {
    echo ""
    log_info "Cleaning up simulation resources..."
    kubectl delete pod cpu-stress -n $NAMESPACE --ignore-not-found=true 2>/dev/null || true
    kubectl delete pod memory-stress -n $NAMESPACE --ignore-not-found=true 2>/dev/null || true
    kubectl delete pod crash-test -n $NAMESPACE --ignore-not-found=true 2>/dev/null || true
    
    # Uncordon any cordoned nodes
    for NODE in $(kubectl get nodes -o jsonpath='{.items[*].metadata.name}' 2>/dev/null); do
        kubectl uncordon $NODE 2>/dev/null || true
    done
    
    log_info "Cleanup complete."
}

# Main Menu
main() {
    case "${1:-all}" in
        cpu)      simulate_cpu_spike ;;
        memory)   simulate_memory_leak ;;
        crash)    simulate_pod_crash ;;
        node)     simulate_node_failure ;;
        traffic)  simulate_high_traffic ;;
        cleanup)  cleanup ;;
        all)
            simulate_cpu_spike
            simulate_memory_leak
            simulate_pod_crash
            simulate_node_failure
            simulate_high_traffic
            echo ""
            log_info "All failure simulations executed."
            echo "Run '$0 cleanup' to remove test resources."
            ;;
        *)
            echo "Usage: $0 {cpu|memory|crash|node|traffic|cleanup|all}"
            exit 1
            ;;
    esac
}

main "$@"
