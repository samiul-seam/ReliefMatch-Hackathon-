from django.db import migrations, models


def map_legacy_statuses(apps, schema_editor):
    Need = apps.get_model("needs", "Need")
    mapping = {"requested": "pending", "matched": "assigned", "delivered": "resolved", "confirmed": "resolved"}
    for old, new in mapping.items():
        Need.objects.filter(status=old).update(status=new)


class Migration(migrations.Migration):
    dependencies = [("needs", "0003_need_people_affected")]
    operations = [
        migrations.RunPython(map_legacy_statuses, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="need",
            name="status",
            field=models.CharField(choices=[("pending", "Pending"), ("verified", "Verified"), ("assigned", "Assigned"), ("in_progress", "In progress"), ("resolved", "Resolved"), ("rejected", "Rejected")], db_index=True, default="pending", max_length=16),
        ),
        migrations.AlterField(
            model_name="need",
            name="category",
            field=models.CharField(choices=[("food", "Food"), ("water", "Water"), ("medicine", "Medicine / health"), ("shelter", "Shelter"), ("rescue", "Rescue"), ("clothing", "Clothing"), ("other", "Other")], default="other", max_length=20),
        ),
    ]
