import logging
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import AccountProfile
from needs.models import Need
from inventory.models import StockItem
from .models import Delivery, Notification, notify
from .serializers import DeliverySerializer, NotificationSerializer

User = get_user_model()
logger = logging.getLogger("reliefmatch")


class DeliveryViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = DeliverySerializer
    queryset = Delivery.objects.select_related("need", "stock_item", "organization", "assigned_volunteer")

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return self.queryset.all()
        profile = getattr(user, "profile", None)
        if profile and profile.role == AccountProfile.Role.NGO:
            return self.queryset.filter(organization=user)
        if profile and profile.role == AccountProfile.Role.VOLUNTEER:
            return self.queryset.filter(Q(assigned_volunteer=user) | Q(assigned_volunteer__isnull=True, status=Delivery.Status.ASSIGNED)).distinct()
        return self.queryset.none()

    @action(detail=True, methods=["post"], url_path="accept")
    @transaction.atomic
    def accept(self, request, pk=None):
        profile = getattr(request.user, "profile", None)
        if not (profile and profile.role == AccountProfile.Role.VOLUNTEER and profile.availability != "unavailable"):
            raise PermissionDenied("Only an available volunteer can accept an assignment.")
        delivery = Delivery.objects.select_for_update().select_related("need", "organization").filter(pk=pk).first()
        if not delivery or delivery.status != Delivery.Status.ASSIGNED or delivery.assigned_volunteer_id:
            raise ValidationError("This assignment is no longer available.")
        delivery.assigned_volunteer = request.user
        delivery.save(update_fields=("assigned_volunteer", "updated_at"))
        notify(delivery.organization, "A volunteer accepted an operation", f"{request.user.get_full_name().strip() or request.user.email} accepted {delivery.need.title}.", "assignment", "/tasks")
        return Response(self.get_serializer(delivery).data)

    @action(detail=True, methods=["post"], url_path="assign-volunteer")
    @transaction.atomic
    def assign_volunteer(self, request, pk=None):
        if not request.user.is_staff:
            raise PermissionDenied("Only an administrator can assign volunteers.")
        try:
            volunteer_id = int(request.data.get("volunteer_id"))
        except (TypeError, ValueError):
            raise ValidationError({"volunteer_id": "Choose a volunteer account."})
        volunteer = User.objects.filter(pk=volunteer_id, is_active=True, is_staff=False, profile__role=AccountProfile.Role.VOLUNTEER, profile__availability__in=("available", "limited")).first()
        if not volunteer:
            raise ValidationError({"volunteer_id": "The selected account is not an active volunteer."})
        from django.shortcuts import get_object_or_404
        delivery = get_object_or_404(Delivery.objects.select_for_update(), pk=pk)
        if delivery.status in (Delivery.Status.RESOLVED, Delivery.Status.CANCELLED):
            raise ValidationError("A completed or cancelled assignment cannot be reassigned.")
        delivery.assigned_volunteer = volunteer
        delivery.save(update_fields=("assigned_volunteer", "updated_at"))
        notify(volunteer, "A relief task was assigned to you", f"{delivery.need.title} · {delivery.need.location_name}, {delivery.need.district}", "assignment", f"/activity")
        return Response(self.get_serializer(delivery).data)

    @action(detail=True, methods=["post"], url_path="status")
    @transaction.atomic
    def update_status(self, request, pk=None):
        from django.shortcuts import get_object_or_404
        delivery = get_object_or_404(Delivery.objects.select_for_update().select_related("need", "stock_item", "organization"), pk=pk)
        user = request.user
        profile = getattr(user, "profile", None)
        is_org = delivery.organization_id == user.id and profile and profile.role == AccountProfile.Role.NGO
        is_volunteer = delivery.assigned_volunteer_id == user.id
        if not (user.is_staff or is_org or is_volunteer):
            raise PermissionDenied("This assignment is not available to your account.")
        new_status = request.data.get("status")
        if new_status == Delivery.Status.IN_PROGRESS:
            if delivery.status != Delivery.Status.ASSIGNED:
                raise ValidationError("Only assigned tasks can be started.")
            if not (user.is_staff or is_org or is_volunteer):
                raise PermissionDenied("You cannot start this task.")
            delivery.status = Delivery.Status.IN_PROGRESS
            delivery.need.status = Need.Status.IN_PROGRESS
            delivery.need.save(update_fields=("status", "updated_at"))
        elif new_status == Delivery.Status.RESOLVED:
            if delivery.status != Delivery.Status.IN_PROGRESS:
                raise ValidationError("Only in-progress tasks can be reported complete.")
            stock = StockItem.objects.select_for_update().get(pk=delivery.stock_item_id)
            stock.reserved_quantity = max(0, stock.reserved_quantity - delivery.quantity)
            stock.quantity = max(0, stock.quantity - delivery.quantity)
            stock.save(update_fields=("reserved_quantity", "quantity", "updated_at"))
            delivery.status = Delivery.Status.RESOLVED
            delivery.completed_at = timezone.now()
            completed = sum(delivery.need.deliveries.filter(status=Delivery.Status.RESOLVED).values_list("quantity", flat=True)) + delivery.quantity
            if completed >= delivery.need.quantity:
                delivery.need.status = Need.Status.RESOLVED
                delivery.need.resolved_at = timezone.now()
            delivery.need.save(update_fields=("status", "resolved_at", "updated_at"))
        else:
            raise ValidationError({"status": "Choose in_progress or resolved."})
        delivery.save(update_fields=("status", "completed_at", "updated_at"))
        logger.info("Relief operation status updated delivery_id=%s status=%s actor_id=%s", delivery.pk, delivery.status, user.pk)
        notify(delivery.need.created_by, "Relief request updated", f"{delivery.need.title} is now {delivery.need.get_status_display().lower()}.", "request", f"/needs/{delivery.need_id}")
        notify(delivery.organization, "Relief operation updated", f"{delivery.need.title} is now {delivery.get_status_display().lower()}.", "assignment", "/tasks")
        if delivery.assigned_volunteer_id:
            notify(delivery.assigned_volunteer, "Assignment updated", f"{delivery.need.title} is now {delivery.get_status_display().lower()}.", "assignment", "/tasks")
        return Response(self.get_serializer(delivery).data)


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = NotificationSerializer

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)

    @action(detail=True, methods=["post"], url_path="read")
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        if not notification.is_read:
            notification.is_read = True
            notification.save(update_fields=("is_read",))
        return Response(self.get_serializer(notification).data)

    @action(detail=False, methods=["post"], url_path="read-all")
    def mark_all_read(self, request):
        self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"updated": True})
