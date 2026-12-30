# EDXSO DevSecOps Assignment — Submission Checklist

## Application
- [x] FastAPI application
- [x] Asynchronous job submission
- [x] Background worker and Redis queue
- [x] Job status API
- [x] User authentication
- [x] Idempotency protection
- [x] Credit reservation and refund logic
- [x] Cross-user job authorization test

## Infrastructure
- [x] Docker Compose deployment
- [x] PostgreSQL database
- [x] Redis queue
- [x] Nginx reverse proxy
- [ ] Deployment and rollback independently verified

## Monitoring
- [x] Prometheus configuration
- [x] Grafana provisioning
- [ ] Dashboard and metrics independently verified
- [ ] Three alerts validated
- [ ] Worker health and queue metrics verified

## Performance
- [x] 50-user Locust test
- [x] Second run recorded zero HTTP request failures
- [x] Initial Nginx rate-limit bottleneck identified
- [ ] Background job completion and queue-drain behavior verified
- [ ] Before/after analysis reviewed

## Security
- [x] Python dependency scan: no known vulnerabilities reported
- [x] Gitleaks scan: no leaks found in scanned history
- [ ] Trivy image scan reviewed
- [x] Authentication rate limiting tested
- [ ] Monitoring network exposure hardening verified
- [ ] Findings register and remediation evidence reviewed
- [ ] Incident response runbook reviewed

## Final repository checks
- [ ] .env is not tracked
- [ ] No secrets or tokens in committed files or Git history
- [ ] README setup instructions verified
- [ ] GitHub Actions workflow passed
- [ ] Public repository reviewed
- [ ] Evidence and diagrams included
