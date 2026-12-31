import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("deliveries", "0001_initial"), ("needs", "0004_need_coordination_statuses"), ("inventory", "0002_stockitem_rescue_category"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="MatchDecline",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("need", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="match_declines", to="needs.need")),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="match_declines", to=settings.AUTH_USER_MODEL)),
                ("stock_item", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="match_declines", to="inventory.stockitem")),
            ],
        ),
        migrations.AddConstraint(model_name="matchdecline", constraint=models.UniqueConstraint(fields=("need", "stock_item"), name="unique_declined_need_stock")),
    ]
