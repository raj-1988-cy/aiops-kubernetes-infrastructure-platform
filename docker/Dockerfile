# AIOps Platform - Multi-stage Dockerfile
# Builds the FastAPI + AI Agent service container

# Stage 1: Build dependencies
FROM python:3.11-slim AS builder

WORKDIR /app

# Install system dependencies for scikit-learn and ansible
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

COPY ai-agent/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Runtime image
FROM python:3.11-slim

WORKDIR /app

# Install kubectl and runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    openssh-client \
    && curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl" \
    && install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl \
    && rm kubectl \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages
COPY --from=builder /install /usr/local

# Copy application code
COPY api/ /app/api/
COPY ai-agent/ /app/ai-agent/
COPY automation/ansible/ /app/automation/ansible/

# Set Python path
ENV PYTHONPATH="/app/api:/app/ai-agent"
ENV PROMETHEUS_URL="http://prometheus-service:9090"
ENV ELASTICSEARCH_URL="http://elasticsearch-service:9200"
ENV ANSIBLE_PLAYBOOK_DIR="/app/automation/ansible"
ENV K8S_NAMESPACE="aiops"

# Expose FastAPI port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/system-status || exit 1

# Run the API server
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
