from django.contrib import admin

from .models import Delivery, MatchDecline, Notification


@admin.register(Delivery)
class DeliveryAdmin(admin.ModelAdmin):
    list_display = ("id", "need", "organization", "assigned_volunteer", "quantity", "status", "created_at", "completed_at")
    list_filter = ("status", "created_at")
    search_fields = ("need__title", "organization__email", "assigned_volunteer__email")
    readonly_fields = ("created_at", "updated_at", "completed_at")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("recipient", "title", "kind", "is_read", "created_at")
    list_filter = ("kind", "is_read", "created_at")
    search_fields = ("recipient__email", "title", "body")
    readonly_fields = ("recipient", "title", "body", "kind", "target", "created_at")


@admin.register(MatchDecline)
class MatchDeclineAdmin(admin.ModelAdmin):
    list_display = ("need", "stock_item", "organization", "created_at")
    list_filter = ("created_at",)
    search_fields = ("need__title", "stock_item__name", "organization__email")
    readonly_fields = ("need", "stock_item", "organization", "created_at")
