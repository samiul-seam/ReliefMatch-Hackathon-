from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from .models import AccountProfile


@admin.register(AccountProfile)
class AccountProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "organization_name", "is_verified", "created_at")
    list_filter = ("role", "is_verified")
    search_fields = ("user__username", "user__email", "organization_name")


class ProfileInline(admin.StackedInline):
    model = AccountProfile
    can_delete = False
    extra = 0


admin.site.unregister(User)


@admin.register(User)
class ReliefMatchUserAdmin(UserAdmin):
    inlines = (ProfileInline,)
