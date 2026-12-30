#!/usr/bin/env bash

set -euo pipefail

echo "=================================="
echo "EDXSO SECURITY SCANNING"
echo "=================================="

echo "[1/3] Dependency vulnerability scan"
pip-audit -r backend/requirements.txt

echo "[2/3] Secret scanning"
if ! command -v gitleaks >/dev/null 2>&1; then
    echo "Gitleaks is not installed."
    echo "Install it before running this scan."
    exit 1
fi

gitleaks detect --source . --redact

echo "[3/3] Docker image vulnerability scan"
if ! command -v trivy >/dev/null 2>&1; then
    echo "Trivy is not installed."
    echo "Install it before running this scan."
    exit 1
fi

docker build -f backend/Dockerfile -t edxso-api:security .
trivy image --severity HIGH,CRITICAL --ignore-unfixed edxso-api:security

echo "Security scanning completed."
