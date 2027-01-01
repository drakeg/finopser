# Finopser prioritized backlog

This is the actionable summary. Full epics and longer-term scope: [docs/agile/product-backlog.md](docs/agile/product-backlog.md). Confirm current issue and PR status before implementation.

| Priority | Work | Acceptance criteria |
|---|---|---|
| P0 | Repair failing CI/builds/security regressions | Reproduce from logs, fix, rerun affected checks, no regressions |
| P0 | Sprint 32: safely connect Azure authenticated subscription lookup to tenant-scoped onboarding | Enforce organization authorization, tenant/subscription match, safe audit, no stored tokens, explicit fail-closed tests |
| P0 | Keep AWS onboarding and Docker Compose healthy | Existing AWS tests and Compose smoke checks remain green; configurable ports and documented LAN access |
| P1 | Vercel hosted preview | TLS PostgreSQL, explicit Django entrypoint, HTTPS/CSRF hardening and same-origin routing generator implemented; external job runtime and live smoke tests still required |
| P1 | White-label branding | Database-backed deployment and tenant branding with authorized admin UI, login/navigation/setup and attribution implemented; verify browser behavior and extend branding to reports/notifications |
| P1 | Finish Azure validation UX and operator guidance | Actionable non-secret setup instructions, accurate connection states, and safe preview recovery (implemented in Slice 8; browser acceptance pending) |
| P1 | SMB pilot workflow for actionable cloud waste | Demo from onboarding to an evidence-backed savings recommendation; measure time saved and value |
| P1 | Customer discovery and pricing hypothesis | Record prospect interviews and willingness-to-pay evidence; do not invent validation |
| P2 | PostgreSQL 19 upgrade (deferred PR #221) | Verify amd64/arm64 image availability, backup/restore and major-version migration before changing persistent deployments | 
| P2 | Azure inventory and cost ingestion | Only after authorized validation, security review, permissions and tests |
| P2 | CI badge/documentation consistency check | Detect missing README badge markers and required project docs without needing external network access |

No paid deployment or live cloud mutation is authorized by this backlog.
