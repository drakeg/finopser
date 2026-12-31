from django.conf import settings
from django.contrib import auth
from django.contrib.auth import get_user_model
from django.db import connection
from django.views.decorators.csrf import ensure_csrf_cookie
from redis import Redis
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .account_models import OnboardingProfile
from .rbac import MANAGED_ROLES


@api_view(["GET"])
def root(request):
    return Response(
        {
            "name": "finopser",
            "status": "ok",
            "version": "0.2.0-dev",
            "links": {
                "health": "/api/health/",
                "ready": "/api/ready/",
                "session": "/api/auth/session/",
                "login": "/api/auth/login/",
                "register": "/api/auth/register/",
                "logout": "/api/auth/logout/",
                "me": "/api/auth/me/",
                "account_bootstrap": "/api/account/bootstrap/",
                "plans": "/api/plans/",
                "organizations": "/api/organizations/",
                "organization_nodes": "/api/organization-nodes/",
                "projects": "/api/projects/",
                "audit_events": "/api/audit-events/",
            },
        }
    )


@api_view(["GET"])
def health(request):
    return Response({"status": "ok"})


@api_view(["GET"])
def ready(request):
    checks = {"database": "unavailable", "redis": "unavailable"}
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        checks["database"] = "ok"
    except Exception:
        pass
    try:
        Redis.from_url(settings.CELERY_BROKER_URL, socket_connect_timeout=2, socket_timeout=2).ping()
        checks["redis"] = "ok"
    except Exception:
        pass
    is_ready = all(value == "ok" for value in checks.values())
    return Response(
        {"status": "ok" if is_ready else "degraded", "checks": checks},
        status=200 if is_ready else 503,
    )


@ensure_csrf_cookie
@api_view(["GET"])
@permission_classes([AllowAny])
def session(request):
    user = request.user
    return Response(
        {
            "authenticated": user.is_authenticated,
            "username": user.get_username() if user.is_authenticated else None,
        }
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    # DRF normally enforces CSRF only after session authentication.
    SessionAuthentication().enforce_csrf(request)
    username = str(request.data.get("username", "")).strip()
    password = str(request.data.get("password", ""))
    if not username or not password:
        return Response(
            {"detail": "Username and password are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    user = auth.authenticate(request, username=username, password=password)
    if user is None or not user.is_active:
        return Response(
            {"detail": "Invalid username or password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    auth.login(request, user)
    roles = list(user.groups.filter(name__in=MANAGED_ROLES).values_list("name", flat=True))
    return Response(
        {
            "authenticated": True,
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "roles": roles,
        }
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    SessionAuthentication().enforce_csrf(request)
    username = str(request.data.get("username", "")).strip()
    email = str(request.data.get("email", "")).strip()
    password = str(request.data.get("password", ""))
    password_confirm = str(request.data.get("password_confirm", ""))
    if not username or not email or not password:
        return Response(
            {"detail": "Username, email, and password are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if password != password_confirm:
        return Response(
            {"detail": "Passwords do not match."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if len(password) < 10:
        return Response(
            {"detail": "Password must be at least 10 characters."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    User = get_user_model()
    if User.objects.filter(username__iexact=username).exists():
        return Response(
            {"detail": "That username is already in use."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if User.objects.filter(email__iexact=email).exists():
        return Response(
            {"detail": "That email address is already in use."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    user = User.objects.create_user(username=username, email=email, password=password)
    OnboardingProfile.objects.create(user=user)
    auth.login(request, user)
    return Response(
        {
            "authenticated": True,
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "roles": [],
            "onboarding_required": True,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    auth.logout(request)
    return Response({"authenticated": False})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    roles = list(request.user.groups.filter(name__in=MANAGED_ROLES).values_list("name", flat=True))
    return Response(
        {
            "id": request.user.id,
            "username": request.user.username,
            "email": request.user.email,
            "roles": roles,
        }
    )
