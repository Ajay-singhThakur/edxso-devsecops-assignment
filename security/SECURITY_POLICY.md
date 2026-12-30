
# EDXSO Security Scanning Policy

## Automated checks

| Scan | Purpose | Failure policy |
|---|---|---|
| pip-audit | Python dependency vulnerabilities | Block on detected vulnerabilities |
| Gitleaks | Accidental secret exposure | Block on detected secrets |
| Trivy | Container vulnerabilities | Block on HIGH and CRITICAL findings |
| Python compilation | Syntax errors | Block on failure |

## Security alert criteria

1. Critical or high-severity dependency vulnerability:
   Block the CI build and investigate immediately.

2. Secret detected in repository:
   Block the CI build, revoke or rotate the exposed credential,
   and remove the secret from the repository history where needed.

3. Critical or high-severity container vulnerability:
   Block the CI build and identify a patched base image or package.

## Warning policy

Medium and low severity findings are recorded and reviewed.
They must not be silently ignored.

## Incident handling

- Identify the affected asset.
- Preserve logs and scan evidence.
- Determine exposure and potential impact.
- Rotate compromised credentials.
- Patch vulnerable dependencies or images.
- Re-run security scans.
- Document remediation and retest evidence.
