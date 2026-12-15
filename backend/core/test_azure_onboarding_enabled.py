from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIRequestFactory, force_authenticate

from .account_api import validate_cloud_account
from .account_models import OrganizationMembership
from .models import CloudAccount, Organization
from .providers import ProviderValidationError

TENANT = "22222222-2222-2222-2222-222222222222"
SUBSCRIPTION = "11111111-1111-1111-1111-111111111111"


class AzureValidationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="azure-owner")
        self.org = Organization.objects.create(name="Azure authorized")
        self.member = OrganizationMembership.objects.create(
            user=self.user, organization=self.org, role=OrganizationMembership.Role.OWNER,
        )
        self.account = CloudAccount.objects.create(
            organization=self.org, provider="azure", name="Azure",
            provider_account_id=SUBSCRIPTION, role_arn="", metadata={"tenant_id": TENANT},
        )
        self.config = override_settings(
            AZURE_ONBOARDING_ORGANIZATION_ID=str(self.org.pk),
            AZURE_ONBOARDING_IDENTITY={"mode": "managed_identity", "tenant_id": TENANT},
        )
        self.config.enable()
        self.addCleanup(self.config.disable)

    def validate(self):
        request = APIRequestFactory().post("/validate/", {"tenant_id": "ignored"}, format="json")
        force_authenticate(request, user=self.user)
        return validate_cloud_account(request, self.account.pk)

    @patch("core.account_api.lookup_subscription")
    def test_success_preserves_metadata_and_blocks_sync(self, lookup):
        lookup.return_value = {"subscription_id": SUBSCRIPTION, "tenant_id": TENANT}
        response = self.validate()
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["sync_available"])
        self.account.refresh_from_db()
        self.assertEqual(self.account.status, CloudAccount.Status.VALID)
        self.assertEqual(self.account.metadata, {"tenant_id": TENANT})
        self.assertEqual(lookup.call_args.args[0], SUBSCRIPTION)

    @patch("core.account_api.lookup_subscription")
    def test_viewer_denied_before_lookup(self, lookup):
        self.member.role = OrganizationMembership.Role.VIEWER
        self.member.save()
        self.assertEqual(self.validate().status_code, 403)
        lookup.assert_not_called()

    @patch("core.account_api.lookup_subscription")
    def test_other_organization_denied(self, lookup):
        with override_settings(AZURE_ONBOARDING_ORGANIZATION_ID="999999"):
            self.assertEqual(self.validate().status_code, 404)
        lookup.assert_not_called()

    @patch("core.account_api.lookup_subscription")
    def test_tenant_mismatch_denied_before_lookup(self, lookup):
        self.account.metadata = {"tenant_id": SUBSCRIPTION}
        self.account.save()
        self.assertEqual(self.validate().status_code, 400)
        lookup.assert_not_called()

    @patch("core.account_api.lookup_subscription")
    def test_provider_error_sanitized(self, lookup):
        lookup.side_effect = ProviderValidationError("sensitive diagnostic")
        response = self.validate()
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("sensitive diagnostic", str(response.data))
        self.account.refresh_from_db()
        self.assertEqual(self.account.status, CloudAccount.Status.INVALID)
        self.assertNotIn("sensitive diagnostic", self.account.last_error)

    def test_valid_azure_does_not_advance_bootstrap_to_sync(self):
        from .account_api import bootstrap

        self.account.status = CloudAccount.Status.VALID
        self.account.save()
        request = APIRequestFactory().get("/api/account/bootstrap/")
        force_authenticate(request, user=self.user)
        response = bootstrap(request)
        self.assertEqual(response.data["onboarding"]["current_step"], "validate")
        self.assertTrue(response.data["azure_validation_available"])

    def test_bootstrap_hides_validation_capability_from_viewer(self):
        from .account_api import bootstrap

        self.member.role = OrganizationMembership.Role.VIEWER
        self.member.save()
        request = APIRequestFactory().get("/api/account/bootstrap/")
        force_authenticate(request, user=self.user)
        response = bootstrap(request)
        self.assertFalse(response.data["azure_validation_available"])
