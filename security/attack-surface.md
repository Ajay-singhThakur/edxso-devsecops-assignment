# EDXSO Application Attack Surface Assessment

## 1. Assessment Scope

Application: EDXSO AI Video Platform
Environment: Local development using Docker Compose
Backend: Python FastAPI
Database: PostgreSQL
Queue: Redis with RQ workers
Reverse proxy: Nginx
Monitoring: Prometheus and Grafana

Testing is restricted to this locally controlled demonstration environment.
No EDXSO production systems or third-party systems are tested.

## 2. Attack Surface

| Component | Exposure | Security Concern | Existing Control |
|---|---|---|---|
| Nginx | Host port 8081 | Excessive requests, oversized requests | Request limits, connection limits, body-size limit |
| FastAPI | Internal port 8000 | Unauthorized API access | Bearer-token authentication |
| Registration/login | API endpoints | Account abuse, password attacks | Password hashing; rate-limit protection must be verified |
| Job generation | POST /api/generate | Unauthorized job creation, duplicate charging | Authentication, credit reservation, idempotency key |
| Job status | GET /api/jobs/{id} | Cross-user data access | User ownership check |
| PostgreSQL | Internal Docker network | Unauthorized database access | Database credentials |
| Redis | Internal Docker network | Unauthorized queue access | Internal Docker network |
| Worker | Internal Docker network | Job execution abuse, worker failure | Separate worker process |
| Prometheus | Host port 9090 | Exposure of internal metrics | Nginx metrics restriction does not automatically protect this separate port |
| Grafana | Host port 3001 | Dashboard access | Grafana login credentials |
| Frontend | No compiled frontend currently included | Browser-side secrets/configuration exposure | Not applicable; no frontend bundle available |

## 3. Authentication and Authorization

Tests to perform:
- Unauthenticated requests to protected endpoints.
- Access to one user's job using another user's token.
- Invalid or expired token handling.
- Duplicate job submissions using the same idempotency key.
- Credit balance after successful and failed jobs.

## 4. Secrets and Configuration

Checks:
- Confirm .env is excluded from Git.
- Confirm no credentials are committed.
- Confirm .env.example contains placeholders only.
- Confirm secrets are supplied through environment variables.

## 5. Infrastructure and Network

Checks:
- Identify host-published ports.
- Confirm PostgreSQL and Redis are not unnecessarily exposed to the host.
- Review Nginx request and connection limits.
- Review Prometheus and Grafana exposure.
- Review Docker Compose service dependencies and health checks.

## 6. Limitations

This is a local demonstration application. Video generation is simulated by a background worker.
There is no production frontend bundle or real customer data in scope.
Findings must be validated with evidence before being marked confirmed.
