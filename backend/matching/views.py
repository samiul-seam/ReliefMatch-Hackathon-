from datetime import date
from math import asin, cos, radians, sin, sqrt

from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Q

from inventory.models import StockItem
from needs.models import Need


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
        if need.status == Need.Status.CONFIRMED:
            return Response([])

        today = date.today()
        candidates = StockItem.objects.select_related("organization", "organization__profile").filter(category=need.category).filter(Q(organization__profile__is_verified=True) | Q(organization__is_staff=True))
        results = []
        for item in candidates:
            available = item.available_quantity
            if available <= 0 or (item.expiry_date and item.expiry_date < today):
                continue
            distance = None
            if need.latitude is not None and item.latitude is not None:
                distance = distance_km(need.latitude, need.longitude, item.latitude, item.longitude)
            coverage = min(available / max(need.quantity, 1), 1)
            quantity_score = coverage * 100
            proximity_score = max(0, 100 - (distance or (0 if item.district.lower() == need.district.lower() else 100)) / 5)
            urgency_score = {Need.Urgency.LOW: 45, Need.Urgency.NORMAL: 65, Need.Urgency.HIGH: 85, Need.Urgency.CRITICAL: 100}.get(need.urgency, 65)
            expiry_days = (item.expiry_date - today).days if item.expiry_date else None
            expiry_score = 100 if expiry_days is None else max(20, min(100, 40 + expiry_days))
            score = round(0.35 * quantity_score + 0.30 * proximity_score + 0.20 * urgency_score + 0.15 * expiry_score)
            reasons = [f"{available} {item.unit} available ({round(coverage * 100)}% of requested amount)"]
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
