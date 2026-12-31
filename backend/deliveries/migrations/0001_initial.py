import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("needs", "0004_need_coordination_statuses"),
        ("inventory", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(
            name="Delivery",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("quantity", models.PositiveIntegerField()),
                ("status", models.CharField(choices=[("assigned", "Assigned"), ("in_progress", "In progress"), ("resolved", "Resolved"), ("cancelled", "Cancelled")], db_index=True, default="assigned", max_length=16)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("assigned_volunteer", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="volunteer_assignments", to=settings.AUTH_USER_MODEL)),
                ("need", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="deliveries", to="needs.need")),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="relief_deliveries", to=settings.AUTH_USER_MODEL)),
                ("stock_item", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="deliveries", to="inventory.stockitem")),
            ],
            options={"ordering": ("-created_at",)},
        ),
        migrations.AddConstraint(model_name="delivery", constraint=models.CheckConstraint(condition=models.Q(("quantity__gt", 0)), name="delivery_quantity_positive")),
        migrations.CreateModel(
            name="Notification",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=160)),
                ("body", models.CharField(max_length=500)),
                ("kind", models.CharField(default="update", max_length=32)),
                ("target", models.CharField(blank=True, max_length=220)),
                ("is_read", models.BooleanField(db_index=True, default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("recipient", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="relief_notifications", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ("-created_at",)},
        ),
    ]
