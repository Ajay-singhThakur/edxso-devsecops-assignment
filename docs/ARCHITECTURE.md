# EDXSO Architecture

## Components

- Nginx: Reverse proxy and request rate limiting.
- FastAPI: Authentication, video job API, and credit management.
- PostgreSQL: Users, video jobs, and credit transactions.
- Redis: Background job queue.
- RQ Worker: Asynchronous video-job processing.
- Prometheus: Metrics collection and alert evaluation.
- Grafana: Monitoring dashboards.

## Request Flow

1. Client sends an authenticated request to Nginx.
2. Nginx applies request and connection limits.
3. FastAPI validates the request and user identity.
4. FastAPI reserves a credit and creates a job record.
5. FastAPI submits the job to Redis/RQ.
6. Worker processes the job asynchronously.
7. Worker records success or failure.
8. Credit transaction logic charges or refunds the reserved credit.
9. Client checks job status using the job ID.

## Monitoring Flow

1. FastAPI exposes application metrics.
2. Prometheus scrapes the API metrics endpoint.
3. Prometheus evaluates alert rules.
4. Grafana displays application metrics and dashboards.

## Security Boundaries

- Nginx is the public application entry point in this demonstration.
- PostgreSQL and Redis communicate over the internal Docker network.
- API endpoints require authentication where appropriate.
- Job access is restricted to the owning user.
- Prometheus and Grafana host access should be restricted to localhost.
- Credentials are supplied through environment variables.

## Limitations

The worker simulates video generation; it does not produce real AI videos.
This architecture is a local demonstration and is not a production deployment.
