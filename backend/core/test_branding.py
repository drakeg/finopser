from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework.test import APIClient

from .account_models import OrganizationMembership
from .models import AuditEvent, DeploymentBranding, Organization, OrganizationBranding


class BrandingTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="owner")
        self.admin = User.objects.create_user(username="admin")
        self.viewer = User.objects.create_user(username="viewer")
        self.other = User.objects.create_user(username="other")
        self.platform = User.objects.create_superuser(username="platform", password="test-only-password")
        self.org = Organization.objects.create(name="Workspace A")
        self.org_b = Organization.objects.create(name="Workspace B")
        for user, org, role in (
            (self.owner, self.org, "owner"), (self.admin, self.org, "admin"),
            (self.viewer, self.org, "viewer"), (self.other, self.org_b, "owner"),
        ):
            OrganizationMembership.objects.create(user=user, organization=org, role=role)
        self.client = APIClient()
        self.values = {"display_name": "Cloud desk", "tagline": "Operations", "accent_color": "#123456"}

    def test_anonymous_defaults_do_not_create_database_rows(self):
        response = self.client.get("/api/branding/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["effective"]["display_name"], "Finopser")
        self.assertIsNone(response.data["organization"])
        self.assertFalse(response.data["can_manage_deployment"])
        self.assertFalse(DeploymentBranding.objects.exists())

    def test_platform_can_update_deployment_and_anonymous_can_read(self):
        self.client.force_authenticate(self.platform)
        self.assertEqual(self.client.put("/api/branding/deployment/", self.values, format="json").status_code, 200)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/branding/").data["effective"], self.values)
        self.assertTrue(AuditEvent.objects.filter(action="branding.deployment.update").exists())

    def test_tenant_cannot_modify_deployment(self):
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.put("/api/branding/deployment/", self.values, format="json").status_code, 403)
        self.assertFalse(DeploymentBranding.objects.exists())

    def test_owner_override_is_private_and_other_tenant_is_unchanged(self):
        self.client.force_authenticate(self.owner)
        response = self.client.put("/api/branding/organization/", self.values, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["effective"], self.values)
        self.assertTrue(AuditEvent.objects.filter(action="branding.organization.update", organization=self.org).exists())
        self.client.force_authenticate(self.other)
        response = self.client.get(f"/api/branding/?organization={self.org.pk}")
        self.assertEqual(response.data["effective"]["display_name"], "Finopser")
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/branding/").data["effective"]["display_name"], "Finopser")

    def test_delegated_admin_can_update_and_viewer_can_only_read(self):
        self.client.force_authenticate(self.admin)
        self.assertTrue(self.client.get("/api/branding/").data["can_manage_organization"])
        self.assertEqual(self.client.put("/api/branding/organization/", self.values, format="json").status_code, 200)
        self.client.force_authenticate(self.viewer)
        data = self.client.get("/api/branding/").data
        self.assertFalse(data["can_manage_organization"])
        self.assertEqual(data["effective"], self.values)
        self.assertEqual(self.client.put("/api/branding/organization/", self.values, format="json").status_code, 403)

    def test_reset_and_individual_field_inheritance(self):
        DeploymentBranding.objects.create(display_name="Deployment", tagline="Public tagline", accent_color="#112233")
        self.client.force_authenticate(self.owner)
        overrides = {"display_name": "Tenant", "tagline": "", "accent_color": ""}
        result = self.client.put("/api/branding/organization/", overrides, format="json")
        self.assertEqual(result.data["effective"], {**overrides, "tagline": "Public tagline", "accent_color": "#112233"})
        reset = self.client.put("/api/branding/organization/", dict.fromkeys(self.values, ""), format="json")
        self.assertEqual(reset.data["effective"]["display_name"], "Deployment")
        self.assertEqual(OrganizationBranding.objects.filter(organization=self.org).count(), 1)

    def test_rejects_invalid_and_cross_tenant_selector_inputs(self):
        self.client.force_authenticate(self.owner)
        for data in (
            {**self.values, "accent_color": "url(foo)"},
            {**self.values, "display_name": "x" * 81},
            {**self.values, "tagline": "bad\nline"},
            {**self.values, "organization_id": self.org_b.pk},
            {**self.values, "display_name": 123},
        ):
            with self.subTest(data=data):
                self.assertEqual(self.client.put("/api/branding/organization/", data, format="json").status_code, 400)
        self.assertFalse(OrganizationBranding.objects.exists())

    def test_anonymous_write_denied(self):
        for scope in ("deployment", "organization"):
            self.assertIn(self.client.put(f"/api/branding/{scope}/", self.values, format="json").status_code, (401, 403))

    def test_database_enforces_singleton(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            DeploymentBranding.objects.create(pk=2)
