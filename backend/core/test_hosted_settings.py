from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from finopser.hosted_settings import validate_hosted_settings


class HostedSettingsTests(SimpleTestCase):
    def setUp(self):
        self.env = {
            "DJANGO_DEBUG": "false",
            "DJANGO_SECRET_KEY": "test-" + "a" * 60,
            "DJANGO_ALLOWED_HOSTS": "api.example.test",
            "CSRF_TRUSTED_ORIGINS": "https://app.example.test",
            "DATABASE_URL": "postgresql://user:password@db.example.test/db?sslmode=verify-full",
            "CELERY_BROKER_URL": "rediss://redis.example.test/0?ssl_cert_reqs=required",
            "CELERY_RESULT_BACKEND": "rediss://redis.example.test/1?ssl_cert_reqs=required",
        }

    def test_complete_hosted_configuration(self):
        validate_hosted_settings(self.env)

    def test_insecure_or_missing_settings_rejected(self):
        for field, value in (
            ("DJANGO_DEBUG", "true"),
            ("DJANGO_SECRET_KEY", "development-only-change-me"),
            ("DJANGO_ALLOWED_HOSTS", "*"),
            ("DJANGO_ALLOWED_HOSTS", ".example.test"),
            ("CSRF_TRUSTED_ORIGINS", "http://app.example.test"),
            ("CSRF_TRUSTED_ORIGINS", "https://*.example.test"),
            ("CORS_ALLOWED_ORIGINS", "https://user:secret@app.example.test"),
            ("DATABASE_URL", ""),
            ("CELERY_BROKER_URL", "redis://redis.example.test/0"),
            ("CELERY_RESULT_BACKEND", "rediss://redis.example.test/1?ssl_cert_reqs=none"),
        ):
            with self.subTest(field=field, value=value):
                with self.assertRaises(ImproperlyConfigured):
                    validate_hosted_settings({**self.env, field: value})
