from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]
    operations = [
        migrations.AddField(model_name="accountprofile", name="skills", field=models.CharField(blank=True, max_length=500)),
        migrations.AddField(model_name="accountprofile", name="preferred_areas", field=models.CharField(blank=True, max_length=500)),
        migrations.AddField(model_name="accountprofile", name="availability", field=models.CharField(choices=[("available", "Available"), ("limited", "Limited availability"), ("unavailable", "Unavailable")], default="available", max_length=24)),
    ]
