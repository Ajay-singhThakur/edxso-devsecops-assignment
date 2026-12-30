# Load Testing Report

## 1. Test Objective

Evaluate the EDXSO AI Video Platform API under concurrent simulated user
traffic using Locust. The test was configured for 50 concurrent users.

## 2. Test Results

Source: load-tests/results/run1_stats.csv

| Metric | Result |
|---|---:|
| Total Locust entries including setup | 515 |
| Failed entries including setup | 369 |
| API requests | 349 |
| Failed API requests | 203 |
| API failure rate | 58.17% |
| API throughput | Approximately 12.64 requests/second |
| Aggregated API average response time | Approximately 136 ms |
| Aggregated API 95th percentile | Approximately 910 ms |
| Maximum API response time | Approximately 1,657 ms |
| Redis queue length at inspection | 0 |

The API failure rate is calculated as 203 / 349 * 100.
Setup entries are excluded from the API failure rate.

## 3. Endpoint Results

| Endpoint | Requests | Failures |
|---|---:|---:|
| POST /api/auth/login | 39 | 9 |
| POST /api/auth/register | 205 | 166 |
| POST /api/generate | 30 | 10 |
| GET /api/jobs/{job_id} | 75 | 18 |

## 4. Observed Failure

Locust recorded HTTP 503 Service Temporarily Unavailable responses
from Nginx during the test.

The test did not meet a successful-load-test criterion. The exact
cause of the 503 responses requires confirmation from Nginx logs
and configuration inspection.

## 5. Initial Bottleneck Hypothesis

The Nginx configuration includes a per-IP connection limit.
Because simulated Locust users originate from the same test machine,
the connection limit may affect multiple simulated users together.

This is a hypothesis until confirmed by Nginx logs.

Authentication rate limiting may also affect rapid registration
and login requests. These controls should not be removed merely
to improve a load-test score.

## 6. Queue Observation

Redis reported zero waiting jobs when inspected. This is a
single observation and does not establish that the queue remained
empty throughout the test.

## 7. Improvements to Investigate

1. Inspect Nginx logs to identify the source of HTTP 503 responses.
2. Review per-IP connection limits for the intended deployment.
3. Separate security rate-limit tests from general throughput tests.
4. Monitor API, worker, database, and Redis resource usage.
5. Repeat the 50-user test after a documented configuration change.
6. Compare before-and-after measurements using the same test duration
   and user ramp-up.

## 8. Limitations

This report records the available Locust CSV measurements.
The test's failure rate is high, so these results must not be
presented as evidence that the platform successfully supports
50 concurrent users.

## Second Load Test — 50 Simulated Users

The second run used a dedicated pre-authenticated test account.
Each simulated user submitted a job with a unique idempotency key.

Measured results:
- HTTP requests: 2,225
- HTTP failures: 0
- HTTP failure rate: 0%
- Aggregate throughput: 46.26 requests/second
- Average response time: 14.17 ms
- Median response time: 8 ms
- P95 response time: 35 ms
- Maximum response time: 320 ms
- Generate requests: 50, with zero failures
- Job-status requests: 2,175, with zero failures

### Confirmed First-Run Bottleneck

Nginx logs from the first run showed request rejections by the
`api_limit` zone. The logged client address was the shared Docker
bridge address. Nginx returned HTTP 503 responses during the test.

The first run's API endpoint statistics recorded 349 requests and
203 failures (58.17%). This includes the authentication and job API
requests, not the separate Locust setup-event count.

### Improvement and Limitations

For the isolated second performance run, the general API rate limit
was temporarily increased to allow the test traffic. Dedicated
authentication limits remained enabled. The original general API
protection was restored after testing.

The second run achieved zero HTTP failures. However, the Redis queue
contained 49 waiting jobs at the queue-length observation. This is
evidence of queue backlog, not proof that all submitted jobs failed.
Worker throughput and final job completion require separate
verification.

The two runs are not perfectly identical: the first created and
authenticated individual accounts, while the second used one
pre-authenticated test account. Therefore, compare the results with
that test-design difference in mind.
