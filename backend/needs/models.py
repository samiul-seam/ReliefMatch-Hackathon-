from django.conf import settings
from django.db import models


class Need(models.Model):
    class Category(models.TextChoices):
        FOOD = "food", "Food"
        WATER = "water", "Water"
        MEDICINE = "medicine", "Medicine / health"
        SHELTER = "shelter", "Shelter"
        RESCUE = "rescue", "Rescue"
        CLOTHING = "clothing", "Clothing"
        OTHER = "other", "Other"

    class Urgency(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        VERIFIED = "verified", "Verified"
        ASSIGNED = "assigned", "Assigned"
        IN_PROGRESS = "in_progress", "In progress"
        RESOLVED = "resolved", "Resolved"
        REJECTED = "rejected", "Rejected"

    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    source_text = models.TextField(blank=True, help_text="Original volunteer text, if provided.")
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    quantity = models.PositiveIntegerField()
    people_affected = models.PositiveIntegerField(default=1, help_text="Number of people currently affected by this need.")
    unit = models.CharField(max_length=48, default="families")
    urgency = models.CharField(max_length=16, choices=Urgency.choices, default=Urgency.NORMAL)
    location_name = models.CharField(max_length=180)
    district = models.CharField(max_length=100, db_index=True)
    upazila = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="needs", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.title} - {self.location_name}"


class NeedInterest(models.Model):
    class State(models.TextChoices):
        INTERESTED = "interested", "Interested"
        GOING = "going", "Going to help"
        HELPED = "helped", "Helped"

    need = models.ForeignKey(Need, related_name="interests", on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="need_interests", on_delete=models.CASCADE)
    state = models.CharField(max_length=16, choices=State.choices, default=State.INTERESTED)
    note = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("need", "user"), name="unique_user_need_interest")]
        ordering = ("-updated_at",)

    def __str__(self):
        return f"{self.user} - {self.need} ({self.state})"


class NeedComment(models.Model):
    need = models.ForeignKey(Need, related_name="comments", on_delete=models.CASCADE)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="need_comments", on_delete=models.CASCADE)
    body = models.CharField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at",)

    def __str__(self):
        return f"Comment by {self.author} on {self.need}"


class NeedMedia(models.Model):
    need = models.ForeignKey(Need, related_name="media", on_delete=models.CASCADE)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="need_media", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="need_media/%Y/%m/")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at",)

    def __str__(self):
        return f"Image for {self.need_id}"
