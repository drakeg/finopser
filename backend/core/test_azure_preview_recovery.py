from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .account_models import OrganizationMembership, Subscription
from .models import AuditEvent, CloudAccount, InventorySync, Organization


@override_settings(AZURE_ONBOARDING_IDENTITY=None, AZURE_ONBOARDING_ORGANIZATION_ID=None)
class AzurePreviewRecoveryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="preview-owner")
        self.org = Organization.objects.create(name="Preview workspace")
        self.member = OrganizationMembership.objects.create(
            user=self.user, organization=self.org, role=OrganizationMembership.Role.OWNER,
        )
        self.account = CloudAccount.objects.create(
            organization=self.org, provider="azure", name="Preview",
            provider_account_id="11111111-1111-1111-1111-111111111111",
            role_arn="", status=CloudAccount.Status.VALID,
            metadata={"tenant_id": "22222222-2222-2222-2222-222222222222"},
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.url = f"/api/onboarding/cloud-account/{self.account.pk}/remove-preview/"

    def test_owner_can_recover_free_slot_after_validation_is_disabled(self):
        response = self.client.post(self.url, {"confirm": True}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["next_step"], "cloud_account")
        self.assertEqual(response.data["subscription"]["usage"]["cloud_accounts"], 0)
        self.assertFalse(CloudAccount.objects.filter(pk=self.account.pk).exists())
        self.assertTrue(AuditEvent.objects.filter(
            organization=self.org, action="onboarding.azure_preview.remove",
            object_id=str(self.account.pk),
        ).exists())
        response = self.client.post("/api/onboarding/cloud-account/", {
            "provider": "aws", "name": "AWS", "provider_account_id": "123456789012",
            "role_arn": "arn:aws:iam::123456789012:role/FinopserReadOnly",
        }, format="json")
        self.assertEqual(response.status_code, 201)

    def test_confirmation_required(self):
        for payload in ({}, {"confirm": False}, {"confirm": "true"}):
            self.assertEqual(self.client.post(self.url, payload, format="json").status_code, 400)
        self.assertTrue(CloudAccount.objects.filter(pk=self.account.pk).exists())

    def test_viewer_cannot_remove(self):
        self.member.role = OrganizationMembership.Role.VIEWER
        self.member.save()
        response = self.client.get("/api/account/bootstrap/")
        self.assertFalse(response.data["can_manage_cloud_accounts"])
        self.assertEqual(self.client.post(self.url, {"confirm": True}, format="json").status_code, 403)

    def test_viewer_cannot_register_preview(self):
        self.account.delete()
        self.member.role = OrganizationMembership.Role.VIEWER
        self.member.save()
        response = self.client.post("/api/onboarding/cloud-account/", {
            "provider": "azure", "name": "Azure",
            "provider_account_id": "11111111-1111-1111-1111-111111111111",
            "tenant_id": "22222222-2222-2222-2222-222222222222",
        }, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertFalse(CloudAccount.objects.exists())

    def test_cross_tenant_account_not_found(self):
        other = Organization.objects.create(name="Other workspace")
        self.account.organization = other
        self.account.save()
        self.assertEqual(self.client.post(self.url, {"confirm": True}, format="json").status_code, 404)

    def test_aws_account_is_not_removed(self):
        self.account.provider = "aws"
        self.account.save()
        self.assertEqual(self.client.post(self.url, {"confirm": True}, format="json").status_code, 400)
        self.assertTrue(CloudAccount.objects.filter(pk=self.account.pk).exists())

    def test_even_failed_sync_history_prevents_removal(self):
        InventorySync.objects.create(
            cloud_account=self.account, status=InventorySync.Status.FAILED,
            started_at=timezone.now(),
        )
        self.assertEqual(self.client.post(self.url, {"confirm": True}, format="json").status_code, 409)
        self.assertTrue(CloudAccount.objects.filter(pk=self.account.pk).exists())
        self.assertTrue(InventorySync.objects.filter(cloud_account=self.account).exists())

    def test_admin_can_recover_preview_without_organization_opt_in(self):
        self.member.role = OrganizationMembership.Role.ADMIN
        self.member.save()
        response = self.client.get("/api/account/bootstrap/")
        self.assertTrue(response.data["can_manage_cloud_accounts"])
        self.assertFalse(response.data["azure_validation_available"])
        self.assertEqual(self.client.post(self.url, {"confirm": True}, format="json").status_code, 200)

    def test_adding_aws_when_plan_has_capacity(self):
        Subscription.objects.create(
            organization=self.org, plan=Subscription.Plan.PRO, status=Subscription.Status.ACTIVE,
        )
        response = self.client.post("/api/onboarding/cloud-account/", {
            "provider": "aws", "name": "AWS", "provider_account_id": "123456789012",
            "role_arn": "arn:aws:iam::123456789012:role/FinopserReadOnly",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(CloudAccount.objects.filter(organization=self.org).count(), 2)
