# Security and privacy

PulseIQ handles health-related information. This document states what the codebase does today, what a deployment must
add, and what must be decided with compliance and legal advisers. It is not legal advice.

## Data classification

| Data | Classification | Where it lives | Notes |
|---|---|---|---|
| Model artifacts, metrics | Internal | `artifacts/` | No patient data. |
| Benchmark dataset (WDBC) | Public research data | `data/wdbc.csv` | Public; no identifiers. |
| Assessment records | Sensitive (health-related) | SQLite / PostgreSQL | Feature values plus `patient_code`. Treat as PHI in any clinical deployment. |
| `patient_code` | Pseudonymous identifier | Assessment records | Must be an internal reference, never a name, address, date of birth or national ID. The API enforces the character set. |

## Controls implemented

- **Input validation.** Strict feature contract (no missing, unknown, negative or non-finite values). `patient_code`
  is restricted to 64 characters of `[A-Za-z0-9_-]`, which blocks free-text entry of names.
- **Authentication.** Optional shared API key (`X-API-Key`) with constant-time comparison, enforced on all routes except
  the health probe.
- **Transport and browser hardening.** nginx sets `Content-Security-Policy`, `X-Frame-Options: DENY`,
  `X-Content-Type-Options: nosniff` and `Referrer-Policy: no-referrer`. Deploy behind TLS.
- **Least privilege in containers.** The API image runs as a non-root user with a fixed UID. Data lives in a named volume.
- **Audit trail.** Every assessment stores the inputs, probability, threshold, band, model version and time. Records are
  append-only through the API (there is no update or delete endpoint).
- **Batch processing.** CSV uploads are limited to 500 rows and 2 MB. The uploaded file is processed in memory and not
  retained; successfully predicted rows are stored in the audit log with their measurements and result.
- **Error hygiene.** Unhandled errors return a generic message. Stack traces stay in server logs.
- **Request traceability.** `X-Request-ID` is accepted and echoed, so logs can be correlated across services.
- **Dependency hygiene.** Dependency ranges are pinned in `requirements.txt`. Add automated vulnerability scanning in CI
  (for example `pip-audit` and `npm audit`) before production.

## Gaps to close before any real patient data is used

| Gap | Recommended control |
|---|---|
| No user identity or roles | OIDC/SSO with roles that match the use-case design: clinician (assess, view own history) and administrator (analytics, audit). |
| Records are not encrypted at the application layer | Use encrypted volumes or a managed PostgreSQL with encryption at rest and TLS in transit. Consider field-level encryption for `features_json`. |
| No retention policy | Define retention per jurisdiction and add a scheduled purge job with an audit entry. |
| No access logging of reads | Log who viewed which assessment. The audit log currently records writes only. |
| `GET /samples/random` exposes a dataset record | Remove or restrict to non-production builds (flag it in deployment config). |
| API key is a single shared secret | Replace with per-client credentials and rotation, or with OAuth2 client credentials. |
| No rate limiting | Add a gateway rate limit per client, and per-IP limits on `/predict`. |
| Dashboard keeps the API key in the build | A key compiled into a browser bundle is public. Put the dashboard behind SSO and let the proxy inject credentials. |

## Regulatory considerations (to be assessed with counsel)

- **Health data law** such as HIPAA (US), GDPR (EU/UK), and local equivalents, depending on where data is processed.
- **Medical device regulation** for software used in diagnosis or clinical decisions (for example FDA, EU MDR/IVDR).
- **Clinical governance:** a named clinical owner, a validation plan, and a process for handling model updates.
- **Data processing agreements** with any cloud provider that hosts patient data.

## Threat model (summary)

| Threat | Mitigation in code | Residual risk |
|---|---|---|
| Entry of identifiers in free-text fields | `patient_code` character restriction | Users can still encode identifiers in the code; policy and training required. |
| Unauthorised API use | Optional API key | Single shared key; no user identity yet. |
| Injection via JSON fields | Pydantic typing; SQL uses parameterised queries | Low. |
| Browser XSS | React escapes output; strict CSP at the edge | Low. |
| Tampering with stored history | No update/delete endpoints | Database-level access is not yet restricted. |
| Model poisoning or drift | Quality gates in CI; drift monitoring planned | Requires production monitoring. |
| Over-reliance on predictions | Clinical disclaimer in UI and docs; explanations show drivers | Human factors are a clinical-governance question. |

## Reporting a vulnerability

Report security issues privately to the project owner rather than in a public issue. Include steps to reproduce and the
affected version. Replace this section with your security contact details before release.
