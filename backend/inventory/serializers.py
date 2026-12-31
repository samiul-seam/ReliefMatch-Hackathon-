from rest_framework import serializers

from .models import StockItem


class StockItemSerializer(serializers.ModelSerializer):
    organization_email = serializers.EmailField(source="organization.email", read_only=True)
    organization_name = serializers.SerializerMethodField()
    available_quantity = serializers.IntegerField(read_only=True)

    class Meta:
        model = StockItem
        fields = "__all__"
        read_only_fields = ("id", "organization", "reserved_quantity", "available_quantity", "created_at", "updated_at")

    def get_organization_name(self, obj):
        profile = getattr(obj.organization, "profile", None)
        return (profile.organization_name if profile else "") or obj.organization.get_full_name().strip() or obj.organization.email or obj.organization.username

    def validate(self, attrs):
        quantity = attrs.get("quantity", getattr(self.instance, "quantity", 0))
        reserved = getattr(self.instance, "reserved_quantity", 0)
        if quantity < 1:
            raise serializers.ValidationError({"quantity": "Quantity must be at least 1."})
        if quantity < reserved:
            raise serializers.ValidationError({"quantity": f"Quantity cannot be below the {reserved} units already reserved."})
        latitude = attrs.get("latitude", getattr(self.instance, "latitude", None))
        longitude = attrs.get("longitude", getattr(self.instance, "longitude", None))
        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError("Latitude and longitude must be provided together.")
        if latitude is not None and not (-90 <= latitude <= 90):
            raise serializers.ValidationError({"latitude": "Latitude must be between -90 and 90."})
        if longitude is not None and not (-180 <= longitude <= 180):
            raise serializers.ValidationError({"longitude": "Longitude must be between -180 and 180."})
        return attrs
