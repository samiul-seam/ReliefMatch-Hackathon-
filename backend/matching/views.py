import logging
from datetime import date
from math import asin, cos, radians, sin, sqrt

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db import transaction

from inventory.models import StockItem
from needs.models import Need
from accounts.models import AccountProfile
from deliveries.models import Delivery, MatchDecline, notify

logger = logging.getLogger("reliefmatch")


def distance_km(lat1, lon1, lat2, lon2):
    radius = 6371
    d_lat, d_lon = radians(float(lat2) - float(lat1)), radians(float(lon2) - float(lon1))
    value = sin(d_lat / 2) ** 2 + cos(radians(float(lat1))) * cos(radians(float(lat2))) * sin(d_lon / 2) ** 2
    return 2 * radius * asin(sqrt(value))


class MatchSuggestionViewSet(viewsets.ViewSet):
    """Read-only, explainable donor suggestions; no stock is reserved here."""

    permission_classes = [IsAuthenticated]

    def list(self, request):
        need_id = request.query_params.get("need_id")
        if not need_id:
            return Response([])
        try:
            need = Need.objects.get(pk=need_id)
        except (Need.DoesNotExist, ValueError):
            raise ValidationError({"need_id": "Choose an existing need."})
        if need.status not in (Need.Status.VERIFIED, Need.Status.ASSIGNED, Need.Status.IN_PROGRESS):
            return Response([])

        committed = sum(Delivery.objects.filter(need=need, status__in=(Delivery.Status.ASSIGNED, Delivery.Status.IN_PROGRESS, Delivery.Status.RESOLVED)).values_list("quantity", flat=True))
        remaining = max(need.quantity - committed, 0)
        if not remaining:
            return Response([])

        today = date.today()
        candidates = StockItem.objects.select_related("organization", "organization__profile").filter(category=need.category, unit__iexact=need.unit, organization__profile__is_verified=True, organization__profile__role=AccountProfile.Role.NGO)
        declined = set(MatchDecline.objects.filter(need=need).values_list("organization_id", "stock_item_id"))
        results = []
        for item in candidates:
            if (item.organization_id, item.id) in declined:
                continue
            available = item.available_quantity
            if available <= 0 or (item.expiry_date and item.expiry_date < today):
                continue
            distance = None
            if need.latitude is not None and item.latitude is not None:
                distance = distance_km(need.latitude, need.longitude, item.latitude, item.longitude)
            coverage = min(available / max(remaining, 1), 1)
            quantity_score = coverage * 100
            proximity_score = max(0, 100 - (distance if distance is not None else (0 if item.district.lower() == need.district.lower() else 100)) / 5)
            urgency_score = {Need.Urgency.LOW: 45, Need.Urgency.NORMAL: 65, Need.Urgency.HIGH: 85, Need.Urgency.CRITICAL: 100}.get(need.urgency, 65)
            expiry_days = (item.expiry_date - today).days if item.expiry_date else None
            expiry_score = 60 if expiry_days is None else max(20, min(100, 40 + expiry_days))
            score = round(0.35 * quantity_score + 0.30 * proximity_score + 0.20 * urgency_score + 0.15 * expiry_score)
            reasons = [f"{available} {item.unit} available ({round(coverage * 100)}% of remaining amount)"]
            reasons.append(f"about {round(distance)} km away" if distance is not None else ("in the same district" if item.district.lower() == need.district.lower() else "distance not provided"))
            reasons.append(f"request priority is {need.urgency}")
            reasons.append("expiry not provided" if expiry_days is None else f"expires in {expiry_days} days")
            profile = getattr(item.organization, "profile", None)
            org_name = (profile.organization_name if profile else "") or item.organization.get_full_name().strip() or item.organization.email or item.organization.username
            results.append({
                "id": item.id, "need_id": need.id, "score": score, "reasons": reasons,
                "score_breakdown": {"quantity": round(quantity_score * 0.35), "distance": round(proximity_score * 0.30), "urgency": round(urgency_score * 0.20), "expiry": round(expiry_score * 0.15)},
                "distance_km": round(distance, 1) if distance is not None else None,
                "coverage_percent": round(coverage * 100),
                "stock": {"id": item.id, "name": item.name, "category": item.category, "available_quantity": available, "unit": item.unit, "expiry_date": item.expiry_date, "location_name": item.location_name, "district": item.district, "upazila": item.upazila, "latitude": item.latitude, "longitude": item.longitude},
                "organization": {"id": item.organization_id, "name": org_name, "email": item.organization.email},
            })
        results.sort(key=lambda row: (-row["score"], row["distance_km"] if row["distance_km"] is not None else 999999))
        return Response(results[:20])

    @action(detail=True, methods=["post"], url_path="accept")
    @transaction.atomic
    def accept(self, request, pk=None):
        profile = getattr(request.user, "profile", None)
        if not (profile and profile.role == AccountProfile.Role.NGO and profile.is_verified):
            raise PermissionDenied("Only a verified NGO can accept a relief match.")
        try:
            need_id = int(request.data.get("need_id"))
        except (TypeError, ValueError):
            raise ValidationError({"need_id": "Choose a valid emergency request."})
        need = Need.objects.select_for_update().filter(pk=need_id).first()
        stock = StockItem.objects.select_for_update().filter(pk=pk, organization=request.user).first()
        if not need or not stock:
            raise ValidationError("The request or stock record is unavailable to this organization.")
        if need.status not in (Need.Status.VERIFIED, Need.Status.ASSIGNED, Need.Status.IN_PROGRESS):
            raise ValidationError("Only verified, unfilled requests can be accepted.")
        if stock.category != need.category or stock.unit.casefold() != need.unit.casefold() or (stock.expiry_date and stock.expiry_date < date.today()):
            raise ValidationError("This stock is not eligible for the request.")
        if Delivery.objects.filter(need=need, stock_item=stock, status__in=(Delivery.Status.ASSIGNED, Delivery.Status.IN_PROGRESS)).exists():
            raise ValidationError("This stock has already been assigned to this request.")
        remaining = max(need.quantity - sum(Delivery.objects.filter(need=need, status__in=(Delivery.Status.ASSIGNED, Delivery.Status.IN_PROGRESS, Delivery.Status.RESOLVED)).values_list("quantity", flat=True)), 0)
        available = stock.available_quantity
        quantity = request.data.get("quantity", min(remaining, available))
        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            raise ValidationError({"quantity": "Enter a positive whole number."})
        if quantity < 1 or quantity > remaining or quantity > available:
            raise ValidationError({"quantity": f"Choose between 1 and the available request/stock amount ({min(remaining, available)})."})
        delivery = Delivery.objects.create(need=need, stock_item=stock, organization=request.user, quantity=quantity)
        logger.info("Relief stock reserved need_id=%s delivery_id=%s org_id=%s quantity=%s", need.pk, delivery.pk, request.user.pk, quantity)
        stock.reserved_quantity += quantity
        stock.save(update_fields=("reserved_quantity", "updated_at"))
        if need.status == Need.Status.VERIFIED:
            need.status = Need.Status.ASSIGNED
            need.save(update_fields=("status", "updated_at"))
        notify(need.created_by, "A verified NGO accepted your request", f"{profile.organization_name or request.user.email} reserved {quantity} {stock.unit} for {need.title}.", "request", f"/needs/{need.id}")
        return Response({"delivery_id": delivery.id, "need_id": need.id, "quantity": quantity, "status": delivery.status}, status=201)

    @action(detail=True, methods=["post"], url_path="decline")
    @transaction.atomic
    def decline(self, request, pk=None):
        profile = getattr(request.user, "profile", None)
        if not (profile and profile.role == AccountProfile.Role.NGO and profile.is_verified):
            raise PermissionDenied("Only a verified NGO can decline a relief match.")
        try:
            need_id = int(request.data.get("need_id"))
        except (TypeError, ValueError):
            raise ValidationError({"need_id": "Choose a valid emergency request."})
        need = Need.objects.filter(pk=need_id, status__in=(Need.Status.VERIFIED, Need.Status.ASSIGNED, Need.Status.IN_PROGRESS)).first()
        stock = StockItem.objects.filter(pk=pk, organization=request.user).first()
        if not need or not stock or stock.category != need.category or stock.unit.casefold() != need.unit.casefold() or stock.available_quantity < 1 or (stock.expiry_date and stock.expiry_date < date.today()):
            raise ValidationError("This request and stock combination is unavailable.")
        if Delivery.objects.filter(need=need, stock_item=stock).exists():
            raise ValidationError("An accepted match cannot be declined.")
        MatchDecline.objects.get_or_create(need=need, stock_item=stock, defaults={"organization": request.user})
        return Response({"declined": True}, status=200)
