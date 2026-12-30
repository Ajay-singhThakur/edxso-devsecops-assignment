# EDXSO Incident Response Runbook

## 1. Purpose

This runbook explains how to detect, investigate, contain, recover from,
and document security or availability incidents in the local EDXSO demo.

## 2. Incident Severity

| Severity | Description | Example |
|---|---|---|
| SEV-1 | Critical service outage or confirmed major compromise | Database compromise |
| SEV-2 | Major service degradation or suspected unauthorized access | Worker unavailable, suspicious authentication activity |
| SEV-3 | Limited impact | Individual job failure |
| SEV-4 | Low-risk issue | Non-critical dashboard or configuration issue |

## 3. Detection Sources

- Prometheus API availability alerts.
- Prometheus API error-rate alerts.
- Prometheus response-time alerts.
- Authentication failure alerts.
- Nginx rate-limit responses.
- Docker Compose service health.
- Application JSON logs.
- PostgreSQL job and credit records.

## 4. Initial Response

1. Record the detection time and alert name.
2. Identify affected services.
3. Record request IDs and job IDs where available.
4. Check Docker Compose service health.
5. Inspect API, worker, Nginx, database, and Redis logs.
6. Determine whether the incident is availability-related or security-related.
7. Preserve logs and relevant evidence.
8. Notify the responsible project owner.

## 5. Investigation Commands

Check services:

    docker compose ps

Inspect API logs:

    docker compose logs --tail=100 api

Inspect worker logs:

    docker compose logs --tail=100 worker

Inspect Nginx logs:

    docker compose logs --tail=100 nginx

Inspect database jobs:

    docker compose exec db psql -U edxso -d edxso_db -c \
    "SELECT id, status, created_at, updated_at FROM video_jobs ORDER BY created_at DESC LIMIT 20;"

Inspect queue length:

    docker compose exec redis redis-cli LLEN rq:queue:video-generation

Check Prometheus targets:

    curl -s http://localhost:9090/api/v1/targets

## 6. Containment

For suspected credential exposure:
- Rotate the affected credential.
- Invalidate affected JWTs by rotating the JWT signing secret.
- Review repository history and access logs.
- Remove exposed credentials from active configuration.
- Never copy secrets into incident reports.

For excessive authentication traffic:
- Preserve relevant Nginx logs.
- Review rate-limit responses.
- Restrict unnecessary network exposure.
- Do not block legitimate users without investigation.

For worker failure:
- Check worker logs and Redis connectivity.
- Identify queued, processing, and abandoned jobs.
- Avoid manually charging or refunding credits.
- Use the application's recovery and idempotency safeguards.

## 7. Recovery

1. Correct the root cause.
2. Validate configuration before deployment.
3. Restart only affected services where possible.
4. Verify health endpoints.
5. Verify job processing.
6. Verify credit accounting.
7. Verify monitoring and alert evaluation.
8. Record recovery time and evidence.

## 8. Customer and Credit Impact

For every affected job:
- Identify the job owner.
- Check the final job status.
- Check reserved and available credits.
- Check credit transaction records.
- Confirm whether a charge or refund occurred.
- Correct accounting only through a controlled, audited process.

This demonstration uses fictional test accounts and test data.

## 9. Communication

Incident updates should include:
- What happened.
- When it was detected.
- Which components were affected.
- What actions are underway.
- Whether service has recovered.
- What remains unknown.

Avoid blame and unsupported claims.

## 10. Closure

An incident can be closed after:
- The root cause is documented.
- Recovery is verified.
- Affected jobs and credits are reconciled.
- Evidence is preserved.
- Corrective actions have owners and priorities.
- A postmortem is completed.
