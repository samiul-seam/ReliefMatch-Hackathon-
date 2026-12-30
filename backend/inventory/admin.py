from django.contrib import admin

from .models import StockItem


@admin.register(StockItem)
class StockItemAdmin(admin.ModelAdmin):
    list_display = ("name", "organization", "category", "quantity", "reserved_quantity", "district", "expiry_date")
    list_filter = ("category", "district", "expiry_date")
    search_fields = ("name", "organization__email", "location_name", "district")
