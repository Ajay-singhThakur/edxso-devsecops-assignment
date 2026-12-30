# Blameless Postmortem: Video Job Processing Delay

**Incident type:** Simulated availability incident  
**Environment:** Local Docker Compose demonstration  
**Date:** 2026-12-30  
**Status:** Demonstration scenario, not a production incident

## 1. Summary

A video-generation job remained in the processing state longer than
the integration test's configured waiting period.

The test initially reported a timeout after 30 seconds. Subsequent
database inspection showed that the job eventually reached the succeeded
state.

The integration test timeout was increased to accommodate the application's
configured background processing duration.

## 2. Impact

Demonstration impact:
- The integration test failed prematurely.
- The job continued processing in the background.
- Database inspection later showed successful completion.
- No production customers or production services were involved.

Actual customer impact: None; this was a local demonstration.

Credit impact: The passing integration test subsequently verified
successful charging, failed-job refunds, and idempotency behavior.

## 3. Timeline

| Event | Evidence |
|---|---|
| Initial integration test started | Earlier pytest output |
| Test timed out after approximately 30 seconds | Initial pytest failure |
| Database inspected | PostgreSQL query output |
| Earlier job observed as succeeded | Database query output |
| Test timeout increased to 180 seconds | Test configuration |
| Complete integration test passed | security-authorization-test.txt |

## 4. Root Cause

The integration test's waiting period was shorter than the possible
background job processing duration.

The test treated a still-processing job as a failure before the worker
had enough time to complete its work.

## 5. Detection Gap

The original test did not distinguish between:
- A genuinely stuck job.
- A slowly processing job.
- A worker failure.
- A job that had completed after the test timeout.

Improved diagnostics should include job status, worker logs, queue depth,
and elapsed processing time.

## 6. Corrective Actions

| Action | Priority | Owner | Status |
|---|---|---|---|
| Increase integration test timeout | High | Developer | Implemented; test passed |
| Preserve integration test output | High | Developer | Implemented |
| Monitor worker health | High | Developer | Needs verification |
| Track queue depth | Medium | Developer | Needs implementation/verification |
| Add abandoned-job recovery checks | High | Developer | Needs verification |
| Add job processing duration metrics | Medium | Developer | Planned |
| Alert on sustained job failures | High | Developer | Planned |

## 7. Security and Credit Reconciliation

The integration test verified:
- Duplicate submissions with the same idempotency key return the same job.
- Duplicate submission does not cause duplicate charging.
- Failed jobs return reserved credits.
- Users cannot access another user's job.

Evidence: docs/evidence/security-authorization-test.txt

## 8. Lessons Learned

- Background processing time must be considered when writing integration tests.
- A test timeout does not automatically prove a worker failure.
- Job state and worker logs should be inspected together.
- Credit accounting requires idempotent operations.
- Monitoring should distinguish queue delays from API response delays.

## 9. Verification and Limitations

The integration test passed in 132.74 seconds.

This postmortem describes a local simulated incident.
It does not represent a real customer outage or a production incident.

Further work is required to validate worker recovery, sustained load behavior,
and all security alerts.
