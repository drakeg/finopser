import re
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .account_models import OnboardingProfile, OrganizationMembership, Subscription
from .audit import record_audit
from .billing import billing_provider_configured
from .costs import sync_costs
from .entitlements import (
    entitlement_payload,
    organization_subscription,
    user_organization,
)
from .inventory import sync_inventory
from .models import (
    CloudAccount,
    CostSync,
    InventorySync,
    Organization,
    OrganizationNode,
    Project,
)
from .providers import ProviderConnection, ProviderValidationError, get_provider
from .providers.azure_auth import AzureIdentityConfig
from .providers.azure_subscription import lookup_subscription


PLAN_CATALOG = [
    {
        "code": "free",
        "name": "Free",
        "description": "Core cloud inventory and cost visibility for a single AWS account.",
        "paid": False,
        "highlights": ["1 AWS account", "Inventory", "Cost dashboard"],
    },
    {
        "code": "pro",
        "name": "Pro",
        "description": "Financial governance and security insights for growing environments.",
        "paid": True,
        "highlights": [
            "Up to 5 AWS accounts",
            "Budgets & forecasts",
            "Compliance & policies",
            "Recommendations",
            "Remediation simulation",
        ],
    },
    {
        "code": "business",
        "name": "Business",
        "description": "Team governance and approval-gated live remediation at larger scale.",
        "paid": True,
        "highlights": [
            "Up to 50 AWS accounts",
            "Everything in Pro",
            "Multi-user access",
            "Live allowlisted remediation",
        ],
    },
]


def _profile(user):
    profile, _ = OnboardingProfile.objects.get_or_create(user=user)
    return profile


def _organization_for_user(user):
    profile = _profile(user)
    return profile.organization or user_organization(user)


def _next_step(profile):
    organization = profile.organization or user_organization(profile.user)
    if organization is None:
        return OnboardingProfile.Step.ORGANIZATION
    accounts = CloudAccount.objects.filter(organization=organization)
    if not accounts.exists():
        return OnboardingProfile.Step.CLOUD_ACCOUNT
    valid_accounts = accounts.filter(provider=CloudAccount.Provider.AWS, status=CloudAccount.Status.VALID)
    if not valid_accounts.exists():
        return OnboardingProfile.Step.VALIDATE
    synced = valid_accounts.filter(
        inventory_syncs__status__in=[InventorySync.Status.SUCCESS, InventorySync.Status.PARTIAL],
        cost_syncs__status__in=[CostSync.Status.SUCCESS, CostSync.Status.PARTIAL],
    ).distinct()
    if not synced.exists():
        return OnboardingProfile.Step.SYNC
    return OnboardingProfile.Step.COMPLETE


def _refresh_profile(profile):
    step = _next_step(profile)
    profile.current_step = step
    if step == OnboardingProfile.Step.COMPLETE and profile.completed_at is None:
        profile.completed_at = timezone.now()
    profile.save(update_fields=["current_step", "completed_at", "updated_at"])
    return step


@api_view(["GET"])
def plan_catalog(request):
    return Response(
        {
            "plans": PLAN_CATALOG,
            "billing_provider_configured": billing_provider_configured(),
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def bootstrap(request):
    profile = _profile(request.user)
    step = _refresh_profile(profile)
    organization = profile.organization or user_organization(request.user)
    payload = {
        "onboarding": {
            "required": step != OnboardingProfile.Step.COMPLETE,
            "current_step": step,
            "completed_at": profile.completed_at,
        },
        "organization": None,
        "subscription": None,
        "cloud_accounts": [],
        "azure_validation_available": False,
        "can_manage_cloud_accounts": False,
    }
    if organization is not None:
        payload["organization"] = {"id": organization.id, "name": organization.name}
        payload["subscription"] = entitlement_payload(organization)
        payload["azure_validation_available"] = _azure_validation_available(request.user, organization.id)
        payload["can_manage_cloud_accounts"] = _can_manage_cloud_accounts(request.user, organization.id)
        payload["cloud_accounts"] = list(
            CloudAccount.objects.filter(organization=organization)
            .order_by("name")
            .values("id", "name", "provider", "provider_account_id", "status", "last_error")
        )
    return Response(payload)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_organization(request):
    profile = _profile(request.user)
    if profile.organization_id or user_organization(request.user):
        return Response(
            {"detail": "This account is already attached to an organization."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    name = str(request.data.get("name", "")).strip()
    if not name:
        return Response(
            {"detail": "Organization name is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if Organization.objects.filter(name__iexact=name).exists():
        return Response(
            {"detail": "That organization name is already in use."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    with transaction.atomic():
        organization = Organization.objects.create(name=name)
        root = OrganizationNode.objects.create(
            organization=organization,
            name="Root",
            node_type=OrganizationNode.NodeType.OTHER,
        )
        Project.objects.create(
            organization=organization,
            node=root,
            name="Default",
            owner=request.user.get_username(),
        )
        OrganizationMembership.objects.create(
            user=request.user,
            organization=organization,
            role=OrganizationMembership.Role.OWNER,
        )
        Subscription.objects.create(organization=organization)
        profile.organization = organization
        profile.current_step = OnboardingProfile.Step.CLOUD_ACCOUNT
        profile.save(update_fields=["organization", "current_step", "updated_at"])
    record_audit(request.user, "onboarding.organization.create", organization)
    return Response(
        {
            "organization": {"id": organization.id, "name": organization.name},
            "subscription": entitlement_payload(organization),
            "next_step": profile.current_step,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def connect_cloud_account(request):
    organization = _organization_for_user(request.user)
    if organization is None:
        return Response(
            {"detail": "Create your organization first."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    subscription = organization_subscription(organization)
    limits = entitlement_payload(organization)
    if CloudAccount.objects.filter(organization=organization).count() >= limits["max_cloud_accounts"]:
        return Response(
            {
                "detail": (
                    f"Your {subscription.get_plan_display()} plan allows "
                    f"{limits['max_cloud_accounts']} cloud account(s). Upgrade to add more."
                ),
                "upgrade_required": True,
            },
            status=status.HTTP_402_PAYMENT_REQUIRED,
        )
    if request.data.get("provider") == CloudAccount.Provider.AZURE:
        # Registration only: no credentials, SDK calls, or implicit validation.
        if not _can_manage_cloud_accounts(request.user, organization.pk):
            return Response({"detail": "Organization administrator access required."}, status=403)
        allowed = {"provider", "name", "provider_account_id", "tenant_id"}
        if set(request.data.keys()) - allowed:
            return Response(
                {"detail": "Azure registration accepts identifiers only, not credentials or AWS fields."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        name = str(request.data.get("name", "")).strip()
        try:
            subscription_id = str(uuid.UUID(str(request.data.get("provider_account_id", ""))))
            tenant_id = str(uuid.UUID(str(request.data.get("tenant_id", ""))))
        except (ValueError, AttributeError, TypeError):
            return Response(
                {"detail": "Valid Azure subscription and tenant UUIDs are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not name or len(name) > 200:
            return Response({"detail": "Account name must be between 1 and 200 characters."}, status=status.HTTP_400_BAD_REQUEST)
        if CloudAccount.objects.filter(provider=CloudAccount.Provider.AZURE, provider_account_id=subscription_id).exists():
            return Response({"detail": "That Azure subscription is already registered."}, status=status.HTTP_400_BAD_REQUEST)
        project = Project.objects.filter(organization=organization).order_by("id").first()
        account = CloudAccount.objects.create(
            provider=CloudAccount.Provider.AZURE,
            organization=organization,
            project=project,
            name=name,
            provider_account_id=subscription_id,
            role_arn="",
            metadata={"tenant_id": tenant_id},
            status=CloudAccount.Status.UNVALIDATED,
        )
        profile = _profile(request.user)
        profile.current_step = OnboardingProfile.Step.VALIDATE
        profile.save(update_fields=["current_step", "updated_at"])
        record_audit(request.user, "onboarding.cloud_account.create", account)
        return Response(
            {"id": account.id, "name": account.name, "provider": account.provider,
             "provider_account_id": account.provider_account_id, "status": account.status,
             "next_step": profile.current_step},
            status=status.HTTP_201_CREATED,
        )
    if request.data.get("provider", CloudAccount.Provider.AWS) != CloudAccount.Provider.AWS:
        return Response({"detail": "Azure onboarding is not configured; only AWS connections are supported."}, status=status.HTTP_400_BAD_REQUEST)
    forbidden = {"access_key", "secret_key", "session_token", "aws_access_key_id", "aws_secret_access_key", "aws_session_token", "client_secret"}
    if forbidden.intersection(request.data.keys()):
        return Response({"detail": "Long-lived cloud credentials are not accepted."}, status=status.HTTP_400_BAD_REQUEST)
    name = str(request.data.get("name", "")).strip()
    account_id = str(request.data.get("provider_account_id", "")).strip()
    role_arn = str(request.data.get("role_arn", "")).strip()
    external_id = str(request.data.get("external_id", "")).strip()
    if not name or not account_id or not role_arn:
        return Response(
            {"detail": "Account name, AWS account ID, and role ARN are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if not account_id.isdigit() or len(account_id) != 12:
        return Response(
            {"detail": "AWS account ID must be exactly 12 digits."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if not re.fullmatch(r"arn:(aws|aws-us-gov|aws-cn):iam::\d{12}:role/.+", role_arn):
        return Response({"detail": "Enter a valid AWS IAM role ARN."}, status=status.HTTP_400_BAD_REQUEST)
    if role_arn.split(":")[4] != account_id:
        return Response({"detail": "Role ARN must belong to the specified AWS account."}, status=status.HTTP_400_BAD_REQUEST)
    if CloudAccount.objects.filter(provider="aws", provider_account_id=account_id).exists():
        return Response(
            {"detail": "That AWS account is already connected."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    project = Project.objects.filter(organization=organization).order_by("id").first()
    account = CloudAccount.objects.create(
        provider=CloudAccount.Provider.AWS,
        organization=organization,
        project=project,
        name=name,
        provider_account_id=account_id,
        role_arn=role_arn,
        external_id=external_id,
    )
    profile = _profile(request.user)
    profile.current_step = OnboardingProfile.Step.VALIDATE
    profile.save(update_fields=["current_step", "updated_at"])
    record_audit(request.user, "onboarding.cloud_account.create", account)
    return Response(
        {
            "id": account.id,
            "name": account.name,
            "provider_account_id": account.provider_account_id,
            "status": account.status,
            "next_step": profile.current_step,
        },
        status=status.HTTP_201_CREATED,
    )


def _can_manage_cloud_accounts(user, organization_id):
    return OrganizationMembership.objects.filter(
        user_id=user.pk, organization_id=organization_id,
        role__in=[OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN],
    ).exists()


def _azure_validation_available(user, organization_id):
    config = getattr(settings, "AZURE_ONBOARDING_IDENTITY", None)
    allowed_org = getattr(settings, "AZURE_ONBOARDING_ORGANIZATION_ID", None)
    if not config or not allowed_org or str(organization_id) != str(allowed_org):
        return False
    if not _can_manage_cloud_accounts(user, organization_id):
        return False
    try:
        AzureIdentityConfig.from_mapping(config)
    except (ValueError, TypeError, AttributeError):
        return False
    return True


def _validate_azure_account(request, account):
    # Deployment operator must explicitly authorize a single organization.
    config = getattr(settings, "AZURE_ONBOARDING_IDENTITY", None)
    allowed_org = getattr(settings, "AZURE_ONBOARDING_ORGANIZATION_ID", None)
    if not config or not allowed_org:
        return Response({"detail": "Azure onboarding is not configured; validation is unavailable."}, status=400)
    if not account.organization_id or str(account.organization_id) != str(allowed_org):
        return Response({"detail": "Cloud account not found."}, status=404)
    if not OrganizationMembership.objects.filter(
        user_id=request.user.pk, organization_id=account.organization_id,
        role__in=[OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN],
    ).exists():
        return Response({"detail": "Organization administrator access required."}, status=403)
    try:
        identity = AzureIdentityConfig.from_mapping(config)
        tenant = str(uuid.UUID(str(account.metadata.get("tenant_id", ""))))
        subscription = str(uuid.UUID(account.provider_account_id))
        if tenant != identity.tenant_id:
            raise ValueError("Tenant mismatch")
        proof = lookup_subscription(subscription, identity)
        if proof.get("subscription_id") != subscription or proof.get("tenant_id") != tenant:
            raise ValueError("Identity mismatch")
    except (ProviderValidationError, ValueError, TypeError, AttributeError):
        account.status = CloudAccount.Status.INVALID
        account.last_validated_at = timezone.now()
        account.last_error = "Azure subscription validation failed."
        account.save(update_fields=["status", "last_validated_at", "last_error", "updated_at"])
        record_audit(request.user, "onboarding.cloud_account.validate_failure", account)
        return Response({"status": account.status, "error": account.last_error}, status=400)
    account.status = CloudAccount.Status.VALID
    account.last_validated_at = timezone.now()
    account.last_error = ""
    account.save(update_fields=["status", "last_validated_at", "last_error", "updated_at"])
    record_audit(request.user, "onboarding.cloud_account.validate_success", account)
    # Azure validation is distinct from operational onboarding: sync is still blocked.
    return Response({"id": account.id, "status": account.status,
                     "next_step": OnboardingProfile.Step.VALIDATE, "sync_available": False})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def validate_cloud_account(request, pk: int):
    organization = _organization_for_user(request.user)
    try:
        account = CloudAccount.objects.get(pk=pk, organization=organization)
    except CloudAccount.DoesNotExist:
        return Response({"detail": "Cloud account not found."}, status=status.HTTP_404_NOT_FOUND)
    if account.provider == CloudAccount.Provider.AZURE:
        # Serialize validation and preview removal so a deleted row cannot be updated.
        with transaction.atomic():
            account = CloudAccount.objects.select_for_update().filter(
                pk=pk, organization=organization, provider=CloudAccount.Provider.AZURE,
            ).first()
            if account is None:
                return Response({"detail": "Cloud account not found."}, status=404)
            return _validate_azure_account(request, account)
    if account.provider != CloudAccount.Provider.AWS:
        return Response({"detail": "Unsupported provider."}, status=status.HTTP_400_BAD_REQUEST)
    provider = get_provider(account.provider)
    try:
        result = provider.validate_connection(ProviderConnection(provider_account_id=account.provider_account_id, auth={"role_arn": account.role_arn, "external_id": account.external_id}))
    except ProviderValidationError as exc:
        account.status = CloudAccount.Status.INVALID
        account.last_validated_at = timezone.now()
        account.last_error = str(exc)[:255]
        account.save(update_fields=["status", "last_validated_at", "last_error", "updated_at"])
        record_audit(request.user, "onboarding.cloud_account.validate_failure", account)
        return Response(
            {"status": account.status, "error": account.last_error},
            status=status.HTTP_400_BAD_REQUEST,
        )
    account.status = CloudAccount.Status.VALID
    account.last_validated_at = timezone.now()
    account.last_error = ""
    account.metadata = {"identity_arn": result.arn, **result.metadata}
    account.save(
        update_fields=["status", "last_validated_at", "last_error", "metadata", "updated_at"]
    )
    profile = _profile(request.user)
    profile.current_step = OnboardingProfile.Step.SYNC
    profile.save(update_fields=["current_step", "updated_at"])
    record_audit(request.user, "onboarding.cloud_account.validate_success", account)
    return Response({"id": account.id, "status": account.status, "next_step": profile.current_step})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def remove_azure_preview(request, pk: int):
    organization = _organization_for_user(request.user)
    if organization is None:
        return Response({"detail": "Cloud account not found."}, status=404)
    if not _can_manage_cloud_accounts(request.user, organization.pk):
        return Response({"detail": "Organization administrator access required."}, status=403)
    if request.data.get("confirm") is not True:
        return Response({"detail": "Explicit removal confirmation is required."}, status=400)
    with transaction.atomic():
        account = CloudAccount.objects.select_for_update().filter(
            pk=pk, organization=organization,
        ).first()
        if account is None:
            return Response({"detail": "Cloud account not found."}, status=404)
        if account.provider != CloudAccount.Provider.AZURE:
            return Response({"detail": "Only Azure preview accounts can be removed here."}, status=400)
        # Refuse any dependent records, including governance settings and sync history.
        # Check reverse foreign keys (including hidden relations) rather than relying
        # on a fixed list that could miss future evidence models.
        for relation in account._meta.get_fields(include_hidden=True):
            if relation.auto_created and not relation.concrete and (
                relation.one_to_many or relation.one_to_one
            ):
                if relation.related_model._base_manager.filter(
                    **{relation.field.name: account}
                ).exists():
                    return Response(
                        {"detail": "This account has related records and cannot be removed through preview recovery."},
                        status=409,
                    )
        record_audit(request.user, "onboarding.azure_preview.remove", account)
        account.delete()
        profile = _profile(request.user)
        step = _refresh_profile(profile)
        return Response({"next_step": step, "subscription": entitlement_payload(organization)})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def initial_sync(request, pk: int):
    organization = _organization_for_user(request.user)
    try:
        account = CloudAccount.objects.get(pk=pk, organization=organization)
    except CloudAccount.DoesNotExist:
        return Response({"detail": "Cloud account not found."}, status=status.HTTP_404_NOT_FOUND)
    # Azure is registration-only until a real authenticated adapter is enabled.
    # Never dispatch sync based solely on a persisted status flag.
    if account.provider != CloudAccount.Provider.AWS:
        return Response(
            {"detail": "Azure inventory and cost synchronization are not configured."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if account.status != CloudAccount.Status.VALID:
        return Response(
            {"detail": "Validate the cloud account before the initial sync."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    inventory_sync = sync_inventory(account)
    today = timezone.localdate()
    month_start = today.replace(day=1)
    cost_sync = sync_costs(account, start_date=month_start, end_date=today + timedelta(days=1))
    inventory_ok = inventory_sync.status in {
        InventorySync.Status.SUCCESS,
        InventorySync.Status.PARTIAL,
    }
    costs_ok = cost_sync.status in {CostSync.Status.SUCCESS, CostSync.Status.PARTIAL}
    profile = _profile(request.user)
    if inventory_ok and costs_ok:
        _refresh_profile(profile)
    record_audit(
        request.user,
        "onboarding.initial_sync",
        account,
        {
            "inventory_status": inventory_sync.status,
            "cost_status": cost_sync.status,
            "inventory_sync_id": inventory_sync.id,
            "cost_sync_id": cost_sync.id,
        },
    )
    response_status = status.HTTP_200_OK if inventory_ok and costs_ok else status.HTTP_207_MULTI_STATUS
    return Response(
        {
            "inventory": {
                "status": inventory_sync.status,
                "discovered_count": inventory_sync.discovered_count,
                "errors": inventory_sync.errors,
            },
            "costs": {
                "status": cost_sync.status,
                "record_count": cost_sync.record_count,
                "errors": cost_sync.errors,
            },
            "next_step": profile.current_step,
        },
        status=response_status,
    )
