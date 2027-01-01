# Vercel hosted deployment (foundation)

Finopser retains Docker Compose as its complete supported runtime. Vercel hosting is an incremental target, not yet a verified full deployment.

## Architecture

- React/Vite frontend: static Vercel project rooted at frontend/.
- Django API: separate Python project rooted at backend/, with explicit app.py WSGI entrypoint.
- PostgreSQL: existing customer database or managed PostgreSQL (e.g. Neon), via TLS DATABASE_URL.
- Redis, Celery worker and scheduler: external persistent runtime; Vercel functions do not replace these services.

After verifying the backend, generate a deployment-specific frontend routing file from the repository root: `python cli/prepare_vercel.py https://your-api.example.com`. It writes `frontend/vercel.json` (ignored by Git); it refuses non-HTTPS origins and existing files. Deploy the frontend from that configured local directory, not a Git checkout missing the generated file. For Git-based deployment, configure equivalent reviewed external rewrites in the frontend project or use a deployment-specific tracked configuration. The API rewrite precedes the SPA fallback. Test authentication, cookies, CSRF, health, and readiness before exposing it. Do not expose a partially configured dashboard as a working product.

## Database setup

Set DATABASE_URL in the hosting provider's secret configuration. TLS is required; prefer sslmode=verify-full where supported. Existing POSTGRES_* settings remain supported for Docker. Run migrations once from a trusted administrative environment before deploying, never on every request. Use a separate disposable preview database and do not point previews at production data.

Set `FINOPSER_HOSTED=true`, `DJANGO_SECRET_KEY` (at least 50 characters, not a development placeholder), `DJANGO_DEBUG=false`, explicit `DJANGO_ALLOWED_HOSTS` (backend hostname), and `CSRF_TRUSTED_ORIGINS` (exact HTTPS frontend origin). Leave `CORS_ALLOWED_ORIGINS` empty for same-origin routing. Set `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND` to externally managed `rediss://` URLs with `ssl_cert_reqs=required`; a persistent worker and scheduler must use matching settings. Hosted mode rejects incomplete/insecure settings, enables secure cookies and HTTPS redirects. Set `FINOPSER_TRUST_PROXY_HTTPS=true` only behind a trusted proxy that overwrites incoming X-Forwarded-Proto; verify that HTTPS requests do not redirect in a loop. API responses are private/no-store. No secrets should be committed. Do not provision paid resources without approval.

## Acceptance gate

A verified hosted deployment must pass build, health/readiness, authenticated API, frontend routing, tenant isolation and background-job checks. No Vercel URL is claimed until a deployment actually succeeds. Commercial hosting must comply with the selected plan's terms.

## Smoke test checklist

1. GET `/api/health/` and `/api/ready/` through the frontend HTTPS origin; expect JSON and ready dependencies, not SPA HTML. Verify a deep link also loads the frontend.
2. GET `/api/auth/session/`; verify Secure CSRF cookie, then register/sign in using the CSRF token and verify Secure/HttpOnly session cookie. A POST without CSRF must fail with 403.
3. Verify authenticated bootstrap and tenant boundaries, sign out, and verify protected endpoints reject the old session.
4. Verify persistent worker/scheduler against the isolated preview database and Redis before enabling operational workflows. No live cloud sync is required for basic authentication smoke tests.
