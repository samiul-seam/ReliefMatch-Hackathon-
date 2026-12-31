from django.conf import settings
from django.db import models


class AccountProfile(models.Model):
    class Role(models.TextChoices):
        USER = "user", "Community user"
        VOLUNTEER = "volunteer", "Volunteer"
        NGO = "ngo", "NGO"
        ADMIN = "admin", "Admin"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, related_name="profile", on_delete=models.CASCADE)
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.VOLUNTEER)
    organization_name = models.CharField(max_length=160, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    skills = models.CharField(max_length=500, blank=True)
    preferred_areas = models.CharField(max_length=500, blank=True)
    availability = models.CharField(max_length=24, default="available", choices=(("available", "Available"), ("limited", "Limited availability"), ("unavailable", "Unavailable")))
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.email or self.user.username} ({self.role})"
