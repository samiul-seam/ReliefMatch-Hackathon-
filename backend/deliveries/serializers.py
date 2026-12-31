from rest_framework import serializers

from .models import Delivery, Notification


class DeliverySerializer(serializers.ModelSerializer):
    need_title = serializers.CharField(source="need.title", read_only=True)
    category = serializers.CharField(source="need.category", read_only=True)
    location_name = serializers.CharField(source="need.location_name", read_only=True)
    district = serializers.CharField(source="need.district", read_only=True)
    urgency = serializers.CharField(source="need.urgency", read_only=True)
    people_affected = serializers.IntegerField(source="need.people_affected", read_only=True)
    latitude = serializers.SerializerMethodField()
    longitude = serializers.SerializerMethodField()
    organization_name = serializers.SerializerMethodField()
    volunteer_name = serializers.SerializerMethodField()
    stock_name = serializers.CharField(source="stock_item.name", read_only=True)
    unit = serializers.CharField(source="stock_item.unit", read_only=True)

    class Meta:
        model = Delivery
        fields = ("id", "need", "need_title", "category", "urgency", "people_affected", "location_name", "district", "latitude", "longitude", "stock_item", "stock_name", "unit", "organization", "organization_name", "assigned_volunteer", "volunteer_name", "quantity", "status", "created_at", "updated_at", "completed_at")
        read_only_fields = fields

    def get_organization_name(self, obj):
        profile = getattr(obj.organization, "profile", None)
        return (profile.organization_name if profile else "") or obj.organization.get_full_name().strip() or obj.organization.email

    def get_volunteer_name(self, obj):
        if not obj.assigned_volunteer_id:
            return ""
        return obj.assigned_volunteer.get_full_name().strip() or obj.assigned_volunteer.email

    def _coordinate(self, obj, field):
        point = getattr(obj.need, field)
        if point is None:
            return None
        request = self.context.get("request")
        user = getattr(request, "user", None)
        exact = bool(user and user.is_authenticated and (user.is_staff or obj.organization_id == user.id or obj.assigned_volunteer_id == user.id))
        return point if exact else round(float(point), 2)

    def get_latitude(self, obj):
        return self._coordinate(obj, "latitude")

    def get_longitude(self, obj):
        return self._coordinate(obj, "longitude")


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ("id", "title", "body", "kind", "target", "is_read", "created_at")
        read_only_fields = ("id", "title", "body", "kind", "target", "created_at")
