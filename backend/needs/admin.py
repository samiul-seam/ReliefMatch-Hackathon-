from django.contrib import admin

from .models import Need, NeedComment, NeedInterest, NeedMedia


@admin.register(Need)
class NeedAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "quantity", "district", "urgency", "status", "created_by", "created_at")
    list_filter = ("category", "urgency", "status", "district")
    search_fields = ("title", "description", "location_name", "district", "upazila")


@admin.register(NeedInterest)
class NeedInterestAdmin(admin.ModelAdmin):
    list_display = ("need", "user", "state", "updated_at")
    list_filter = ("state",)


@admin.register(NeedComment)
class NeedCommentAdmin(admin.ModelAdmin):
    list_display = ("need", "author", "created_at")
    search_fields = ("body", "need__title", "author__email")


@admin.register(NeedMedia)
class NeedMediaAdmin(admin.ModelAdmin):
    list_display = ("need", "uploaded_by", "created_at")
