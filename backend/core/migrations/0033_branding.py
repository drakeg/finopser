import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0032_cloudaccount_azure_provider")]

    operations = [
        migrations.CreateModel(
            name="DeploymentBranding",
            fields=[
                ("id", models.PositiveSmallIntegerField(default=1, editable=False, primary_key=True, serialize=False)),
                ("display_name", models.CharField(blank=True, max_length=80)),
                ("tagline", models.CharField(blank=True, max_length=160)),
                ("accent_color", models.CharField(blank=True, max_length=7)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"constraints": [models.CheckConstraint(condition=models.Q(("id", 1)), name="singleton_deployment_branding")]},
        ),
        migrations.CreateModel(
            name="OrganizationBranding",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("display_name", models.CharField(blank=True, max_length=80)),
                ("tagline", models.CharField(blank=True, max_length=160)),
                ("accent_color", models.CharField(blank=True, max_length=7)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("organization", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="branding", to="core.organization")),
            ],
        ),
    ]
