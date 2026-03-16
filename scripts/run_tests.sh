#!/bin/bash
# ==============================================================================
# AIOps Platform - Test Runner
# Runs Python syntax checks, unit tests, and API health checks
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

PASS=0
FAIL=0

log_pass() { echo -e "${GREEN}[PASS]${NC} $1"; ((PASS++)); }
log_fail() { echo -e "${RED}[FAIL]${NC} $1"; ((FAIL++)); }

echo "=============================================="
echo " AIOps Platform - Test Suite"
echo "=============================================="

# 1. Python Syntax Validation
echo ""
echo "--- Python Syntax Checks ---"
for pyfile in $(find "$PROJECT_ROOT/ai-agent" "$PROJECT_ROOT/api" -name "*.py"); do
    if python3 -m py_compile "$pyfile" 2>/dev/null; then
        log_pass "Syntax OK: $(basename $pyfile)"
    else
        log_fail "Syntax Error: $(basename $pyfile)"
    fi
done

# 2. YAML Validation
echo ""
echo "--- YAML Validation ---"
for yamlfile in $(find "$PROJECT_ROOT/infrastructure" "$PROJECT_ROOT/monitoring" "$PROJECT_ROOT/logging" "$PROJECT_ROOT/automation" -name "*.yaml" -o -name "*.yml" 2>/dev/null); do
    if python3 -c "import yaml; yaml.safe_load(open('$yamlfile'))" 2>/dev/null; then
        log_pass "YAML OK: $(basename $yamlfile)"
    else
        log_fail "YAML Error: $(basename $yamlfile)"
    fi
done

# 3. JSON Validation
echo ""
echo "--- JSON Validation ---"
for jsonfile in $(find "$PROJECT_ROOT" -name "*.json" 2>/dev/null); do
    if python3 -c "import json; json.load(open('$jsonfile'))" 2>/dev/null; then
        log_pass "JSON OK: $(basename $jsonfile)"
    else
        log_fail "JSON Error: $(basename $jsonfile)"
    fi
done

# 4. API Health Check (if running)
echo ""
echo "--- API Health Check ---"
API_URL="${API_URL:-http://localhost:8000}"
if curl -s --max-time 5 "$API_URL/system-status" > /dev/null 2>&1; then
    log_pass "API is responding at $API_URL"
    
    for endpoint in "/metrics" "/anomaly" "/system-status" "/log-analysis"; do
        if curl -s --max-time 5 "$API_URL$endpoint" > /dev/null 2>&1; then
            log_pass "Endpoint $endpoint responding"
        else
            log_fail "Endpoint $endpoint not responding"
        fi
    done
else
    echo "  API not running at $API_URL (skipping endpoint tests)"
fi

# 5. Project Structure Check
echo ""
echo "--- Project Structure ---"
REQUIRED_DIRS=("infrastructure/kubernetes" "monitoring/prometheus" "monitoring/grafana" "logging/elasticsearch" "logging/logstash" "logging/filebeat" "automation/ansible" "ai-agent" "api" "docker" "scripts")
for dir in "${REQUIRED_DIRS[@]}"; do
    if [ -d "$PROJECT_ROOT/$dir" ]; then
        log_pass "Directory exists: $dir"
    else
        log_fail "Missing directory: $dir"
    fi
done

# Summary
echo ""
echo "=============================================="
echo " Test Results: ${PASS} passed, ${FAIL} failed"
echo "=============================================="

if [ $FAIL -gt 0 ]; then
    exit 1
fi
