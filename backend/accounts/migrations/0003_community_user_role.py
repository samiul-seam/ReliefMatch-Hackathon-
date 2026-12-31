from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_volunteer_profile_fields")]
    operations = [migrations.AlterField(model_name="accountprofile", name="role", field=models.CharField(choices=[("user", "Community user"), ("volunteer", "Volunteer"), ("ngo", "NGO"), ("admin", "Admin")], default="volunteer", max_length=16))]
