"""Fail-closed configuration checks for an explicitly enabled hosted runtime."""
import re
from urllib.parse import parse_qs, urlsplit

from django.core.exceptions import ImproperlyConfigured


def _require(condition, message):
    if not condition:
        raise ImproperlyConfigured(message)


def _https_origin(value):
    try:
        parsed = urlsplit(value)
        return (
            parsed.scheme == "https" and bool(parsed.hostname)
            and parsed.username is None and parsed.password is None
            and not parsed.path and not parsed.query and not parsed.fragment
            and "*" not in value and parsed.port in (None, 443)
            and not any(char.isspace() for char in value)
        )
    except ValueError:
        return False


def _secure_redis(value):
    try:
        parsed = urlsplit(value)
        return (
            parsed.scheme == "rediss" and bool(parsed.hostname)
            and parse_qs(parsed.query).get("ssl_cert_reqs") == ["required"]
        )
    except ValueError:
        return False


def validate_hosted_settings(env):
    _require(env.get("DJANGO_DEBUG", "").lower() == "false", "Hosted mode requires DJANGO_DEBUG=false")
    secret = env.get("DJANGO_SECRET_KEY", "")
    _require(len(secret) >= 50 and not secret.startswith(("django-insecure-", "development-", "replace-")),
             "Hosted mode requires a strong DJANGO_SECRET_KEY")
    hosts = [host.strip() for host in env.get("DJANGO_ALLOWED_HOSTS", "").split(",") if host.strip()]
    _require(bool(hosts) and all(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]*", host) for host in hosts),
             "Hosted mode requires explicit DJANGO_ALLOWED_HOSTS")
    trusted = [origin.strip() for origin in env.get("CSRF_TRUSTED_ORIGINS", "").split(",") if origin.strip()]
    cors = [origin.strip() for origin in env.get("CORS_ALLOWED_ORIGINS", "").split(",") if origin.strip()]
    _require(bool(trusted) and all(_https_origin(origin) for origin in trusted + cors),
             "Hosted mode requires explicit HTTPS origins without wildcards")
    _require(bool(env.get("DATABASE_URL")), "Hosted mode requires DATABASE_URL")
    _require(_secure_redis(env.get("CELERY_BROKER_URL", "")), "Hosted mode requires a certificate-verified TLS Redis broker")
    _require(_secure_redis(env.get("CELERY_RESULT_BACKEND", "")), "Hosted mode requires a certificate-verified TLS Redis result backend")
