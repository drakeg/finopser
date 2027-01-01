from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from rest_framework.test import APIClient


class WebConsoleAuthenticationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="console-user", password="test-password")
        self.client = APIClient(enforce_csrf_checks=True)

    def test_session_endpoint_is_public_and_sets_csrf_cookie(self):
        response = self.client.get("/api/auth/session/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"authenticated": False, "username": None})
        self.assertIn("csrftoken", response.cookies)

    def test_login_establishes_session_for_protected_api(self):
        self.client.get("/api/auth/session/")
        self.client.credentials(HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value)
        response = self.client.post(
            "/api/auth/login/",
            {"username": "console-user", "password": "test-password"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["authenticated"])
        dashboard = self.client.get("/api/dashboard/")
        self.assertEqual(dashboard.status_code, 200)

    def test_invalid_login_is_rejected(self):
        self.client.get("/api/auth/session/")
        self.client.credentials(HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value)
        response = self.client.post(
            "/api/auth/login/",
            {"username": "console-user", "password": "wrong"},
            format="json",
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Invalid username or password.")

    def test_registration_creates_user_and_session(self):
        self.client.get("/api/auth/session/")
        self.client.credentials(HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value)
        response = self.client.post(
            "/api/auth/register/",
            {
                "username": "new-user",
                "email": "new@example.com",
                "password": "long-test-password",
                "password_confirm": "long-test-password",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json()["authenticated"])
        self.assertTrue(User.objects.filter(username="new-user", email="new@example.com").exists())
        dashboard = self.client.get("/api/dashboard/")
        self.assertEqual(dashboard.status_code, 200)

    def test_registration_rejects_duplicate_username_and_mismatched_password(self):
        self.client.get("/api/auth/session/")
        self.client.credentials(HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value)
        duplicate = self.client.post(
            "/api/auth/register/",
            {
                "username": "console-user",
                "email": "other@example.com",
                "password": "long-test-password",
                "password_confirm": "long-test-password",
            },
            format="json",
        )
        mismatch = self.client.post(
            "/api/auth/register/",
            {
                "username": "another-user",
                "email": "another@example.com",
                "password": "long-test-password",
                "password_confirm": "different-password",
            },
            format="json",
        )

        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(mismatch.status_code, 400)

    def test_logout_requires_csrf_and_ends_session(self):
        self.client.get("/api/auth/session/")
        self.client.credentials(HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value)
        self.client.post(
            "/api/auth/login/",
            {"username": "console-user", "password": "test-password"},
            format="json",
        )
        csrf_token = self.client.cookies["csrftoken"].value
        self.client.credentials(HTTP_X_CSRFTOKEN=csrf_token)

        response = self.client.post(
            "/api/auth/logout/",
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["authenticated"])
        protected = self.client.get("/api/dashboard/")
        self.assertIn(protected.status_code, {401, 403})

    def test_anonymous_authentication_posts_require_csrf(self):
        for path in ("/api/auth/login/", "/api/auth/register/"):
            response = self.client.post(path, {}, format="json")
            self.assertEqual(response.status_code, 403)
        self.assertEqual(User.objects.count(), 1)

    def test_session_and_health_are_not_cacheable(self):
        for path in ("/api/auth/session/", "/api/health/"):
            self.assertEqual(self.client.get(path)["Cache-Control"], "private, no-store")

    @override_settings(
        ALLOWED_HOSTS=["api.example.test"],
        CSRF_TRUSTED_ORIGINS=["https://app.example.test"],
        SESSION_COOKIE_SECURE=True,
        CSRF_COOKIE_SECURE=True,
    )
    def test_hosted_login_rejects_foreign_origin_and_accepts_trusted_origin(self):
        host = {"HTTP_HOST": "api.example.test", "secure": True}
        response = self.client.get("/api/auth/session/", **host)
        self.assertTrue(response.cookies["csrftoken"]["secure"])
        self.client.credentials(HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value)
        payload = {"username": "console-user", "password": "test-password"}
        rejected = self.client.post("/api/auth/login/", payload, format="json",
                                    HTTP_ORIGIN="https://foreign.example.test", **host)
        self.assertEqual(rejected.status_code, 403)
        accepted = self.client.post("/api/auth/login/", payload, format="json",
                                    HTTP_ORIGIN="https://app.example.test", **host)
        self.assertEqual(accepted.status_code, 200)
        self.assertTrue(accepted.cookies["sessionid"]["secure"])
        self.assertTrue(accepted.cookies["sessionid"]["httponly"])
