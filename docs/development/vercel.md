# Vercel hosted deployment (foundation)

Finopser retains Docker Compose as its complete supported runtime. Vercel hosting is an incremental target, not yet a verified full deployment.

## Architecture

- React/Vite frontend: static Vercel project rooted at frontend/.
- Django API: separate Python project rooted at backend/, with explicit app.py WSGI entrypoint.
- PostgreSQL: existing customer database or managed PostgreSQL (e.g. Neon), via TLS DATABASE_URL.
- Redis, Celery worker and scheduler: external persistent runtime; Vercel functions do not replace these services.

Before exposing the frontend, configure a same-origin API proxy to the verified backend deployment and test authentication, cookies, CSRF, health, and readiness. Do not expose a partially configured dashboard as a working product.

## Database setup

Set DATABASE_URL in the hosting provider's secret configuration. TLS is required; prefer sslmode=verify-full where supported. Existing POSTGRES_* settings remain supported for Docker. Run migrations once from a trusted administrative environment before deploying, never on every request. Use a separate disposable preview database and do not point previews at production data.

Set DJANGO_SECRET_KEY to a strong secret, DJANGO_DEBUG=false, explicit DJANGO_ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS. Configure the external Redis broker and result backend before enabling jobs. Do not provision paid resources without approval.

## Acceptance gate

A verified hosted deployment must pass build, health/readiness, authenticated API, frontend routing, tenant isolation and background-job checks. No Vercel URL is claimed until a deployment actually succeeds. Commercial hosting must comply with the selected plan's terms.
