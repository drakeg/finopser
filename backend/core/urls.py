from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import (
    account_api,
    audit_integrity_api,
    billing_api,
    branding_api,
    budget_api,
    compliance_api,
    identity_api,
    integration_api,
    integration_destination_api,
    notification_api,
    notification_channel_api,
    policy_api,
    recommendation_api,
    remediation_api,
    report_api,
    report_schedule_api,
    vending_api,
    views,
)
from .api import (
    AuditEventViewSet,
    CloudAccountViewSet,
    CloudResourceViewSet,
    InventorySyncViewSet,
    OrganizationNodeViewSet,
    OrganizationViewSet,
    ProjectViewSet,
    UserRoleViewSet,
)
from .cost_api import CostRecordViewSet, CostSyncViewSet, sync_account_costs
from .dashboard_api import operational_dashboard

router = DefaultRouter()
router.register("organizations", OrganizationViewSet, basename="organization")
router.register("organization-nodes", OrganizationNodeViewSet, basename="organization-node")
router.register("projects", ProjectViewSet, basename="project")
router.register("cloud-accounts", CloudAccountViewSet, basename="cloud-account")
router.register("resources", CloudResourceViewSet, basename="resource")
router.register("inventory-syncs", InventorySyncViewSet, basename="inventory-sync")
router.register("costs", CostRecordViewSet, basename="cost")
router.register("cost-syncs", CostSyncViewSet, basename="cost-sync")
router.register("compliance/frameworks", compliance_api.FrameworkViewSet, basename="compliance-framework")
router.register("compliance/controls", compliance_api.ControlViewSet, basename="compliance-control")
router.register("compliance/findings", compliance_api.FindingViewSet, basename="compliance-finding")
router.register("compliance/exceptions", compliance_api.ExceptionViewSet, basename="compliance-exception")
router.register("compliance/runs", compliance_api.RunViewSet, basename="compliance-run")
router.register("policies", policy_api.PolicyViewSet, basename="policy")
router.register("policy-violations", policy_api.ViolationViewSet, basename="policy-violation")
router.register("policy-runs", policy_api.PolicyRunViewSet, basename="policy-run")
router.register("budgets", budget_api.BudgetViewSet, basename="budget")
router.register("budget-alerts", budget_api.BudgetAlertViewSet, basename="budget-alert")
router.register("recommendations", recommendation_api.RecommendationViewSet, basename="recommendation")
router.register("recommendation-runs", recommendation_api.RecommendationRunViewSet, basename="recommendation-run")
router.register("remediations", remediation_api.RemediationActionViewSet, basename="remediation")
router.register("audit-events", AuditEventViewSet, basename="audit-event")
router.register("users", UserRoleViewSet, basename="user-role")

urlpatterns = [
    path("", views.root, name="api-root"),
    path("health/", views.health, name="health"),
    path("branding/", branding_api.branding, name="branding"),
    path("branding/deployment/", branding_api.deployment_branding, name="deployment-branding"),
    path("branding/organization/", branding_api.organization_branding, name="organization-branding"),
    path("ready/", views.ready, name="ready"),
    path("auth/session/", views.session, name="session"),
    path("auth/login/", views.login, name="login"),
    path("auth/register/", views.register, name="register"),
    path("auth/logout/", views.logout, name="logout"),
    path("auth/me/", views.me, name="me"),
    path("auth/sso/discover/", identity_api.discover, name="enterprise-identity-discover"),
    path("auth/sso/oidc/authorize/", identity_api.begin_oidc_authorization, name="enterprise-identity-oidc-authorize"),
    path("auth/sso/oidc/callback/", identity_api.oidc_callback, name="enterprise-identity-oidc-callback"),
    path("enterprise-identity/", identity_api.configuration, name="enterprise-identity-configuration"),
    path("integrations/destinations/", integration_destination_api.destinations, name="integration-destinations"),
    path("integrations/destinations/<int:pk>/", integration_destination_api.destination_detail, name="integration-destination-detail"),
    path("integrations/destinations/<int:pk>/disable/", integration_destination_api.disable_destination, name="integration-destination-disable"),
    path("integrations/destinations/<int:pk>/enable/", integration_destination_api.enable_destination, name="integration-destination-enable"),
    path("integrations/destinations/<int:pk>/deliveries/", integration_destination_api.destination_deliveries, name="integration-destination-deliveries"),
    path("integrations/destinations/<int:pk>/test/", integration_destination_api.destination_test, name="integration-destination-test"),
    path(
        "integrations/service-principals/",
        integration_api.service_principals,
        name="integration-service-principals",
    ),
    path(
        "integrations/service-principals/<int:pk>/",
        integration_api.service_principal_detail,
        name="integration-service-principal-detail",
    ),
    path(
        "integrations/service-principals/<int:pk>/disable/",
        integration_api.disable_service_principal,
        name="integration-service-principal-disable",
    ),
    path(
        "integrations/service-principals/<int:pk>/enable/",
        integration_api.enable_service_principal,
        name="integration-service-principal-enable",
    ),
    path("integrations/tokens/", integration_api.tokens, name="integration-tokens"),
    path("integrations/tokens/<int:pk>/rotate/", integration_api.rotate_token, name="integration-token-rotate"),
    path("integrations/tokens/<int:pk>/revoke/", integration_api.revoke_token, name="integration-token-revoke"),
    path("account-vending/requests/", vending_api.requests, name="account-vending-requests"),
    path("account-vending/requests/<int:pk>/approve/", vending_api.approve, name="account-vending-approve"),
    path("account-vending/requests/<int:pk>/reject/", vending_api.reject, name="account-vending-reject"),
    path("account-vending/requests/<int:pk>/preview/", vending_api.preview, name="account-vending-preview"),
    path("account-vending/requests/<int:pk>/plan/", vending_api.provisioning_plan, name="account-vending-plan"),
    path("account-vending/requests/<int:pk>/executions/", vending_api.provisioning_executions, name="account-vending-executions"),
    path("plans/", account_api.plan_catalog, name="plan-catalog"),
    path("billing/status/", billing_api.billing_status, name="billing-status"),
    path("billing/checkout/", billing_api.checkout, name="billing-checkout"),
    path("billing/portal/", billing_api.portal, name="billing-portal"),
    path("billing/webhooks/stripe/", billing_api.stripe_webhook, name="billing-stripe-webhook"),
    path("notifications/", notification_api.notification_list, name="notification-list"),
    path("notification-channels/", notification_channel_api.channels, name="notification-channels"),
    path("notification-channels/<int:pk>/", notification_channel_api.channel_detail, name="notification-channel-detail"),
    path("notification-channels/<int:pk>/disable/", notification_channel_api.disable_channel, name="notification-channel-disable"),
    path("notification-channels/<int:pk>/enable/", notification_channel_api.enable_channel, name="notification-channel-enable"),
    path("notification-channels/<int:pk>/deliveries/", notification_channel_api.channel_deliveries, name="notification-channel-deliveries"),
    path("notification-channels/<int:pk>/test/", notification_channel_api.test_channel, name="notification-channel-test"),
    path("notifications/unread-count/", notification_api.unread_count, name="notification-unread-count"),
    path("notifications/mark-all-read/", notification_api.mark_all_read, name="notification-mark-all-read"),
    path("notifications/<int:pk>/read/", notification_api.mark_read, name="notification-mark-read"),
    path("notifications/<int:pk>/unread/", notification_api.mark_unread, name="notification-mark-unread"),
    path("audit-integrity/", audit_integrity_api.integrity, name="audit-integrity"),
    path("reports/", report_api.catalog, name="report-catalog"),
    path("report-schedules/", report_schedule_api.schedules, name="report-schedules"),
    path("report-schedules/<int:pk>/disable/", report_schedule_api.disable_schedule, name="report-schedule-disable"),
    path("report-schedules/<int:pk>/enable/", report_schedule_api.enable_schedule, name="report-schedule-enable"),
    path("report-schedules/<int:pk>/generate/", report_schedule_api.generate_schedule, name="report-schedule-generate"),
    path("report-generations/", report_schedule_api.generations, name="report-generations"),
    path("reports/resource-inventory.csv", report_api.resource_inventory_csv, name="report-resource-inventory-csv"),
    path("reports/cost-detail.csv", report_api.cost_detail_csv, name="report-cost-detail-csv"),
    path("reports/compliance-findings.csv", report_api.compliance_findings_csv, name="report-compliance-findings-csv"),
    path("reports/policy-violations.csv", report_api.policy_violations_csv, name="report-policy-violations-csv"),
    path("reports/recommendations.csv", report_api.recommendations_csv, name="report-recommendations-csv"),
    path("reports/remediation-history.csv", report_api.remediation_history_csv, name="report-remediation-history-csv"),
    path("reports/audit-events.csv", report_api.audit_events_csv, name="report-audit-events-csv"),
    path("account/bootstrap/", account_api.bootstrap, name="account-bootstrap"),
    path(
        "onboarding/organization/",
        account_api.create_organization,
        name="onboarding-create-organization",
    ),
    path(
        "onboarding/cloud-account/",
        account_api.connect_cloud_account,
        name="onboarding-connect-cloud-account",
    ),
    path(
        "onboarding/cloud-account/<int:pk>/validate/",
        account_api.validate_cloud_account,
        name="onboarding-validate-cloud-account",
    ),
    path(
        "onboarding/cloud-account/<int:pk>/remove-preview/",
        account_api.remove_azure_preview,
        name="onboarding-remove-azure-preview",
    ),
    path(
        "onboarding/cloud-account/<int:pk>/sync/",
        account_api.initial_sync,
        name="onboarding-initial-sync",
    ),
    path("dashboard/", operational_dashboard, name="operational-dashboard"),
    path("compliance/evaluate/", compliance_api.evaluate, name="compliance-evaluate"),
    path("compliance/summary/", compliance_api.summary, name="compliance-summary"),
    path("policies/evaluate/", policy_api.evaluate, name="policy-evaluate"),
    path("policies/summary/", policy_api.summary, name="policy-summary"),
    path("budgets/evaluate/", budget_api.evaluate, name="budget-evaluate"),
    path("budgets/summary/", budget_api.summary, name="budget-summary"),
    path("recommendations/generate/", recommendation_api.generate, name="recommendation-generate"),
    path("recommendations/summary/", recommendation_api.summary, name="recommendation-summary"),
    path("remediations/catalog/", remediation_api.action_catalog, name="remediation-catalog"),
    path("remediations/summary/", remediation_api.summary, name="remediation-summary"),
    path("cloud-accounts/<int:pk>/sync-costs/", sync_account_costs, name="sync-account-costs"),
    path("", include(router.urls)),
]
