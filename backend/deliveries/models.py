from django.conf import settings
from django.db import models


class Delivery(models.Model):
    class Status(models.TextChoices):
        ASSIGNED = "assigned", "Assigned"
        IN_PROGRESS = "in_progress", "In progress"
        RESOLVED = "resolved", "Resolved"
        CANCELLED = "cancelled", "Cancelled"

    need = models.ForeignKey("needs.Need", related_name="deliveries", on_delete=models.PROTECT)
    stock_item = models.ForeignKey("inventory.StockItem", related_name="deliveries", on_delete=models.PROTECT)
    organization = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="relief_deliveries", on_delete=models.PROTECT)
    assigned_volunteer = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="volunteer_assignments", null=True, blank=True, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ASSIGNED, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="delivery_quantity_positive")]

    def __str__(self):
        return f"Delivery {self.pk}: {self.quantity} {self.stock_item.unit} for need {self.need_id}"


class Notification(models.Model):
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="relief_notifications", on_delete=models.CASCADE)
    title = models.CharField(max_length=160)
    body = models.CharField(max_length=500)
    kind = models.CharField(max_length=32, default="update")
    target = models.CharField(max_length=220, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("-created_at",)


class MatchDecline(models.Model):
    need = models.ForeignKey("needs.Need", related_name="match_declines", on_delete=models.CASCADE)
    stock_item = models.ForeignKey("inventory.StockItem", related_name="match_declines", on_delete=models.CASCADE)
    organization = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="match_declines", on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("need", "stock_item"), name="unique_declined_need_stock")]


def notify(user, title, body, kind="update", target=""):
    if user and user.is_authenticated:
        return Notification.objects.create(recipient=user, title=title, body=body, kind=kind, target=target)
    return None
