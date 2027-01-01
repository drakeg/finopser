# Sprint 32 — Multi-cloud Provider Foundation

## Sprint goal
Begin the deferred multi-cloud roadmap by making provider boundaries explicit and extensible before introducing any non-AWS SDK, credential flow, discovery call, or cloud mutation.

## Slice 1 — Provider contract and registry

- Replace the hard-coded AWS registry conditional with an explicit provider factory registry.
- Preserve existing AWS behavior and normalize provider lookup names.
- Add Azure to the CloudAccount provider vocabulary so tenant data can represent the future provider without claiming implementation support.
- Keep Azure lookup fail-closed until an Azure provider implementation is deliberately registered.
- Cover registry lookup, normalization, unsupported Azure, duplicate registration, and invalid registration with local unit tests.

## Safety / cost gate
No Azure/GCP/OCI SDK calls, credentials, resource discovery, cost retrieval, mutations, hosted infrastructure, paid services, or recurring spend are introduced in this slice.

## Tracking
- #162 — Sprint 32: Multi-cloud provider foundation
- #163 — Slice 1: Generalize provider contract and registry

## Slice 2 — Provider-neutral connection contract

The shared provider protocol now accepts a `ProviderConnection` containing a provider account identifier and opaque provider-specific authentication values. Existing AWS account records remain unchanged; validation, inventory, and cost call sites adapt the stored role ARN/external ID into the neutral contract at the provider boundary. AWS behavior is regression-tested through injected mocks and no live provider network calls are added.

## Slice 3 — Injected Azure provider boundary

An Azure provider now implements the normalized validation, inventory, and cost contracts through an injected adapter protocol. It normalizes subscription identity, Azure resource records, and cost records into the existing provider-neutral result types and sanitizes adapter failures before exposing them to callers. The default provider registry intentionally does not register Azure yet, so no Azure network behavior can occur without a future explicit runtime adapter/configuration slice.

## Slice 3b — Azure validation adapter boundary

Azure is now registered through the shared provider registry with a deliberately disabled default adapter. The provider can be exercised with injected local adapters for subscription validation, normalized inventory, and normalized cost records, while an ordinary registry lookup cannot initiate Azure network traffic or require credentials. Validation preserves safe fail-closed configuration errors and rejects subscription identity mismatches.

The existing onboarding API remains AWS-specific until a later slice introduces a provider-aware, non-secret connection model; Azure is not exposed through the AWS role-ARN workflow.

No Azure SDK, live credentials, external network calls, cloud mutation, hosted infrastructure, paid services, or recurring spend are introduced by this slice.

## Slice 4 — Fail-closed onboarding guard

Azure accounts remain unavailable through the AWS-only onboarding path until a dedicated, secure connection flow is implemented. Unsupported account validation returns a controlled 400 instead of triggering an unconfigured provider adapter; serializer messaging reflects the current rollout state. No live cloud calls or credential storage are introduced.

## Slice 5 — Azure registration and sync safety

Azure subscription and tenant UUIDs can now be registered without credentials; registrations remain unvalidated. The existing API deliberately rejects Azure validation. Initial inventory/cost sync also explicitly rejects Azure regardless of a persisted account status, so a manually modified or stale `valid` status cannot invoke a provider adapter. No Azure SDK, credential storage, network calls, or paid resources are introduced. Future authenticated Azure support must explicitly replace both guards and add integration coverage.

## Current progress and next implementation gate (November 2026)

Completed and merged implementation slices include credential-free Azure subscription registration, provider and sync fail-closed guards, Azure subscription/tenant identity matching, validated secretless identity configuration, runtime-only ARM token acquisition, and isolated authenticated subscription lookup (through PR #216). The historical earlier slice descriptions above record the constraints at the time of those changes; they are not a claim that the Azure SDK remains absent today.

**Next P0 slice:** integrate authenticated subscription lookup into the tenant-scoped onboarding validation endpoint. Enforce membership and account ownership before token acquisition, derive tenant/subscription IDs from the stored account rather than untrusted request input, return sanitized failures, and audit success/failure without recording tokens. Cover cross-organization access, missing runtime identity, mismatch and provider failures in tests. Keep inventory and cost sync blocked until a separate reviewed rollout.

**Acceptance gate:** green backend/frontend/CLI/Docker CI, no persisted tokens or client secrets, AWS regression coverage, and documented operator setup. Live cloud validation must not be enabled without explicit configuration and authorization.


## Slice 6 — Opt-in subscription validation

The onboarding endpoint can validate a registered Azure subscription using a deployment runtime identity, only for the explicitly authorized organization and its owner/admin members. Configure AZURE_ONBOARDING_ORGANIZATION_ID, AZURE_ONBOARDING_MODE (managed_identity or workload_identity), AZURE_ONBOARDING_TENANT_ID, and optionally AZURE_ONBOARDING_CLIENT_ID (required for workload identity). These are non-secret deployment trust controls, not customer-supplied credentials. Configure the identity with least-privilege subscription read access. Leave the mode unset to disable validation. No live Azure verification has been performed; inventory/cost synchronization stays blocked. CI and operator validation remain acceptance gates.


## Slice 7 — Provider-aware onboarding

Guided setup now exposes Azure registration only to authorized deployment organization owners/admins. Azure-only validation does not advance to initial synchronization or imply operational readiness. AWS remains the supported complete onboarding path. Azure preview uses a normal account entitlement slot; operators should use a separate test organization/deployment. No live cloud verification or synchronization is enabled. CI and browser acceptance remain required.

## Slice 8 — Azure preview recovery

The guided setup offers an owner/admin the option to add AWS when the plan has capacity, or explicitly remove an Azure preview registration to reclaim its slot. Azure registration now also requires owner/admin membership. Removal is tenant-scoped, works even after operator opt-in is disabled, rejects AWS and accounts with dependent records, and retains an audit event. Azure validation and removal serialize on the account row. No live provider calls or paid services are added. Acceptance requires green CI and browser confirmation; Azure operational sync remains blocked.

## Parallel deployment readiness slice

Hosted-mode startup validation, secure cookies, explicit proxy trust, no-store API responses, anonymous login/register CSRF enforcement, and a tested Vercel frontend routing generator advance the hosted preview backlog. Docker defaults are preserved. Live hosting still requires an isolated database, TLS Redis, persistent workers, verified routing and a permitted hosting plan.

## Parallel SMB readiness — white-label appearance

Introduce persisted deployment and organization presentation settings, explicit administrator authorization, anonymous deployment-only visibility, inheritance/reset, and management from guided setup and Administration. No organization IDs are accepted from client settings requests. CSV exports and external notification templates are unchanged; branded reports/notifications and interactive browser acceptance remain pending.
