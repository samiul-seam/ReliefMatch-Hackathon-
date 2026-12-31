from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("inventory", "0001_initial")]
    operations = [migrations.AlterField(model_name="stockitem", name="category", field=models.CharField(choices=[("food", "Food"), ("water", "Water"), ("medicine", "Medicine / health"), ("shelter", "Shelter"), ("rescue", "Rescue"), ("clothing", "Clothing"), ("other", "Other")], default="other", max_length=20))]
