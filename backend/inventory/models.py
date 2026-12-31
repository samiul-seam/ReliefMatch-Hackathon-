from django.conf import settings
from django.db import models

class StockItem(models.Model):
    class Category(models.TextChoices):
        FOOD = "food", "Food"
        WATER = "water", "Water"
        MEDICINE = "medicine", "Medicine / health"
        SHELTER = "shelter", "Shelter"
        RESCUE = "rescue", "Rescue"
        CLOTHING = "clothing", "Clothing"
        OTHER = "other", "Other"

    organization = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="stock_items", on_delete=models.PROTECT)
    name = models.CharField(max_length=160)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    quantity = models.PositiveIntegerField()
    unit = models.CharField(max_length=48, default="items")
    reserved_quantity = models.PositiveIntegerField(default=0)
    expiry_date = models.DateField(null=True, blank=True)
    location_name = models.CharField(max_length=180)
    district = models.CharField(max_length=100, db_index=True)
    upazila = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("expiry_date", "-created_at")

    @property
    def available_quantity(self):
        return max(self.quantity - self.reserved_quantity, 0)

    def __str__(self):
        return f"{self.name} ({self.available_quantity} {self.unit} available)"
