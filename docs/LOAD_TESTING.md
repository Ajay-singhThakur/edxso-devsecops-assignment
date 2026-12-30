
# EDXSO Load Testing Report

## Objective
Evaluate API behavior under 50 concurrent simulated users.

## Environment
- FastAPI
- PostgreSQL
- Redis
- RQ worker
- Nginx
- Docker Compose
- Locust

## Workload
- Concurrent users: 50
- User spawn rate: 5 per second
- Maximum test duration: 3 minutes
- Each user registers and authenticates.
- Each user submits one simulated video job.
- Each user polls their job status.

## Results

Fill these fields using the actual Locust report:

| Metric | Measured result |
|---|---|
| Total requests | Pending |
| Requests per second | Pending |
| Average latency | Pending |
| P95 latency | Pending |
| Failed requests | Pending |
| Highest observed queue length | Pending |
| Jobs succeeded | Pending |
| Jobs failed | Pending |

## Bottleneck analysis
To be completed after reviewing the measured results.

## Limitations
Video generation is simulated. Results represent this local
test environment, not production AI video-generation capacity.
