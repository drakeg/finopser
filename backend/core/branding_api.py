"""Presentation settings only: no tenant identifiers or external asset fetching."""
import re
import unicodedata

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .account_models import OrganizationMembership
from .audit import record_audit
from .models import DeploymentBranding, Organization, OrganizationBranding

DEFAULTS = {
    "display_name": "Finopser",
    "tagline": "Cloud governance & FinOps",
    "accent_color": "#315fba",
}
FIELDS = tuple(DEFAULTS)


def _values(profile):
    return {key: getattr(profile, key, "") for key in FIELDS}


def _merge(base, overrides):
    return {key: overrides[key] or base[key] for key in FIELDS}


def _membership(user):
    if not isinstance(user, get_user_model()) or not user.is_authenticated:
        return None
    return OrganizationMembership.objects.filter(user=user).order_by("id").first()


def _manager(membership):
    return membership is not None and membership.role in (
        OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN,
    )


def _platform_admin(user):
    return isinstance(user, get_user_model()) and user.is_authenticated and user.is_superuser


def _payload(user):
    deployment = _values(DeploymentBranding.objects.filter(pk=1).first())
    membership = _membership(user)
    organization = _values(
        OrganizationBranding.objects.filter(organization_id=membership.organization_id).first()
        if membership else None
    )
    return {
        "effective": _merge(_merge(DEFAULTS, deployment), organization),
        "deployment": deployment,
        "organization": organization if membership else None,
        "can_manage_deployment": _platform_admin(user),
        "can_manage_organization": _manager(membership),
    }


def _validated(data):
    if not isinstance(data, dict) or set(data) != set(FIELDS):
        raise ValidationError({"detail": "Provide display_name, tagline and accent_color only."})
    result = {}
    for key, limit in (("display_name", 80), ("tagline", 160), ("accent_color", 7)):
        value = data[key]
        if not isinstance(value, str):
            raise ValidationError({"detail": f"{key} must be text."})
        value = value.strip()
        if len(value) > limit or any(unicodedata.category(c).startswith("C") for c in value):
            raise ValidationError({"detail": f"{key} contains invalid characters or exceeds its limit."})
        if key == "accent_color" and value and not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValidationError({"detail": "Accent color must be a six-digit hex color."})
        result[key] = value
    return result


@api_view(["GET"])
@permission_classes([AllowAny])
def branding(request):
    return Response(_payload(request.user))


@api_view(["PUT"])
@permission_classes([IsAuthenticated])
def deployment_branding(request):
    if not _platform_admin(request.user):
        raise PermissionDenied("Deployment administrator access required.")
    values = _validated(request.data)
    with transaction.atomic():
        profile, _ = DeploymentBranding.objects.update_or_create(pk=1, defaults=values)
        record_audit(request.user, "branding.deployment.update", profile, {"fields": list(FIELDS)})
    return Response(_payload(request.user))


@api_view(["PUT"])
@permission_classes([IsAuthenticated])
def organization_branding(request):
    membership = _membership(request.user)
    if not _manager(membership):
        raise PermissionDenied("Organization administrator access required.")
    values = _validated(request.data)
    with transaction.atomic():
        organization = Organization.objects.select_for_update().get(pk=membership.organization_id)
        profile, _ = OrganizationBranding.objects.update_or_create(organization=organization, defaults=values)
        record_audit(request.user, "branding.organization.update", organization, {"branding_id": profile.pk})
    return Response(_payload(request.user))
