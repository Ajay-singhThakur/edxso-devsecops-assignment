# Security Findings Register

Status definitions:
- Open: issue confirmed and not fixed.
- Remediated: fix implemented and retested.
- Needs validation: potential issue not yet confirmed.

| ID | Finding | Severity | Asset | Evidence | Business Impact | Fix | Owner | Status | Retest |
|---|---|---|---|---|---|---|---|---|---|
| SEC-01 | Prometheus may be directly reachable through its published host port | Medium | Prometheus | Verify host access on port 9090 | Internal metrics may be exposed | Restrict host binding or remove public port exposure | Developer | Needs validation | Pending |
| SEC-02 | Authentication endpoints may lack dedicated abuse protection | High | Login/register API | Inspect Nginx limits and test controlled requests | Account abuse and resource exhaustion | Apply and verify stricter authentication rate limits | Developer | Needs validation | Pending |
| SEC-03 | Cross-user job access may expose another user's job data | High | Job status API | Run two-user authorization test | Unauthorized access to job information | Enforce owner-scoped job lookup | Developer | Needs validation | Pending |
| SEC-04 | Secrets may have been exposed during development | High | Environment configuration | Inspect Git tracking and repository history | Unauthorized access to application resources | Rotate credentials and remove secrets from repository history if committed | Developer | Needs validation | Pending |

Only change a finding to Open or Remediated after collecting evidence.
