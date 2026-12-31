from rest_framework import permissions, viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from django.db.models import Q

from .models import StockItem
from .serializers import StockItemSerializer


class StockPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if view.action in ("list", "retrieve"):
            return True
        profile = getattr(request.user, "profile", None)
        return request.user.is_staff or bool(profile and profile.role == "ngo" and profile.is_verified)

    def has_object_permission(self, request, view, obj):
        return request.user.is_staff or obj.organization_id == request.user.id or view.action in ("list", "retrieve")


class StockItemViewSet(viewsets.ModelViewSet):
    queryset = StockItem.objects.select_related("organization").all()
    serializer_class = StockItemSerializer
    permission_classes = [StockPermission]
    filter_backends = (SearchFilter, OrderingFilter)
    search_fields = ("name", "category", "district", "upazila", "location_name")
    ordering_fields = ("created_at", "expiry_date", "quantity")

    def get_queryset(self):
        queryset = super().get_queryset()
        if not self.request.user.is_staff:
            queryset = queryset.filter(Q(organization__profile__is_verified=True) | Q(organization=self.request.user))
        for field in ("category", "district"):
            value = self.request.query_params.get(field)
            if value:
                queryset = queryset.filter(**{f"{field}__iexact": value})
        return queryset

    def perform_create(self, serializer):
        profile = getattr(self.request.user, "profile", None)
        if not (self.request.user.is_staff or (profile and profile.role == "ngo" and profile.is_verified)):
            raise PermissionDenied("Stock can be added by an admin or verified NGO account.")
        serializer.save(organization=self.request.user)

    def perform_destroy(self, instance):
        if instance.reserved_quantity:
            raise ValidationError("This stock has reserved units and cannot be deleted yet.")
        if instance.deliveries.exists():
            raise ValidationError("This stock is part of a relief operation history and cannot be deleted.")
        instance.delete()
