# Security Findings Register

Status definitions:
- Open: issue confirmed and not fixed.
- Remediated: fix implemented and retested.
- Needs validation: potential issue not yet confirmed.

| ID | Finding | Severity | Asset | Evidence | Business Impact | Fix | Owner | Status | Retest |
|---|---|---|---|---|---|---|---|---|---|
| SEC-01 | Prometheus host port exposed on all interfaces | Medium | Prometheus | `monitoring-network-hardening.txt`: before/after binding evidence; health check HTTP 200 | Internal metrics could be exposed to unauthorized network users | Restricted host binding to 127.0.0.1 | Developer | Remediated | Verified localhost binding and Prometheus health HTTP 200 |
| SEC-02 | Authentication endpoints lacked dedicated abuse protection | High | Login/register API | `auth-rate-limit-test.txt`: Nginx validation and controlled login responses 401, 401, 401, 429, 429 | Account abuse and resource exhaustion | Applied login limit 5 requests/minute and registration limit 3 requests/minute | Developer | Remediated | Nginx configuration valid; login rate-limit test returned HTTP 429; application health HTTP 200 |
| SEC-03 | Cross-user job access may expose another user's job data | High | Job status API | `docs/evidence/final-integration-test-latest.txt`: successful two-user integration workflow | Unauthorized access to another user's job information | Enforced owner-scoped job lookup | Developer | Remediated | Integration test passed: cross-user job access rejected |
| SEC-04 | Secrets may have been exposed during development | High | Environment configuration | Inspect Git tracking and repository history | Unauthorized access to application resources | Rotate credentials and remove secrets from repository history if committed | Developer | Needs validation | Pending |

Only change a finding to Open or Remediated after collecting evidence.
