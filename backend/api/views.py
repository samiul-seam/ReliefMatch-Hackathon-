import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.core.cache import cache
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny
from django.conf import settings
from django.db.models import Count, Sum
from django.db.models import F, Q
from django.utils import timezone
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthViewSet(viewsets.ViewSet):
    """Public API connectivity check, exposed at GET /api/health/."""

    permission_classes = [AllowAny]

    def list(self, request):
        return Response({"status": "ok", "service": "ReliefMatch API"})


class MapConfigView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "tile_url": settings.MAP_TILE_URL,
            "attribution": settings.MAP_ATTRIBUTION,
            "public_link": settings.MAP_PUBLIC_LINK,
        })


class ReverseGeocodeView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            latitude = float(request.query_params["lat"])
            longitude = float(request.query_params["lon"])
        except (KeyError, TypeError, ValueError):
            return Response({"detail": "Provide valid lat and lon coordinates."}, status=status.HTTP_400_BAD_REQUEST)
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            return Response({"detail": "Coordinates are outside the valid range."}, status=status.HTTP_400_BAD_REQUEST)

        cache_key = f"reliefmatch:reverse:{latitude:.5f}:{longitude:.5f}"
        cached = cache.get(cache_key)
        if cached:
            return Response(cached)
        if not cache.add("reliefmatch:nominatim:request-lock", True, timeout=2):
            return Response({"detail": "Location lookup is busy. Try again in a moment."}, status=status.HTTP_429_TOO_MANY_REQUESTS, headers={"Retry-After": "2"})

        query = urlencode({"format": "jsonv2", "addressdetails": 1, "zoom": 14, "lat": latitude, "lon": longitude, "accept-language": "en"})
        upstream = Request(
            f"https://nominatim.openstreetmap.org/reverse?{query}",
            headers={"User-Agent": "ReliefMatch/0.1 (relief coordination web application)", "Accept": "application/json"},
        )
        try:
            with urlopen(upstream, timeout=8) as response:
                result = json.loads(response.read().decode("utf-8"))
        except Exception:
            return Response({"detail": "Could not look up this map location. You can enter its place and district manually."}, status=status.HTTP_502_BAD_GATEWAY)

        address = result.get("address", {})
        district = address.get("state_district") or address.get("district") or ""
        county = address.get("county") or ""
        upazila = county if county and county != district else (address.get("city_district") or address.get("municipality") or "")
        district = district or (county if county != upazila else "")
        location_name = next((address.get(key) for key in ("village", "hamlet", "neighbourhood", "suburb", "town", "city", "municipality", "residential", "road") if address.get(key)), "")
        if not location_name and result.get("display_name"):
            location_name = result["display_name"].split(",")[0].strip()
        data = {"location_name": location_name, "district": district, "upazila": upazila, "display_name": result.get("display_name", "")}
        cache.set(cache_key, data, timeout=60 * 60 * 24 * 30)
        return Response(data)


class DashboardSummaryView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        from accounts.models import AccountProfile
        from deliveries.models import Delivery
        from needs.models import Need
        from inventory.models import StockItem

        resolved = Need.objects.filter(status=Need.Status.RESOLVED)
        regional = list(Need.objects.filter(status__in=(Need.Status.VERIFIED, Need.Status.ASSIGNED, Need.Status.IN_PROGRESS, Need.Status.RESOLVED)).values("district").annotate(requests=Count("id")).order_by("-requests", "district")[:8])
        available_stock_records = StockItem.objects.filter(organization__profile__role=AccountProfile.Role.NGO, organization__profile__is_verified=True, quantity__gt=F("reserved_quantity")).filter(Q(expiry_date__isnull=True) | Q(expiry_date__gte=timezone.localdate())).count()
        return Response({
            "requests_total": Need.objects.count(),
            "requests_pending": Need.objects.filter(status=Need.Status.PENDING).count(),
            "requests_verified": Need.objects.filter(status=Need.Status.VERIFIED).count(),
            "requests_active": Need.objects.filter(status__in=(Need.Status.ASSIGNED, Need.Status.IN_PROGRESS)).count(),
            "requests_resolved": resolved.count(),
            "active_ngos": AccountProfile.objects.filter(role=AccountProfile.Role.NGO, is_verified=True, user__is_active=True).count(),
            "verified_organizations": list(AccountProfile.objects.filter(role=AccountProfile.Role.NGO, is_verified=True, user__is_active=True).exclude(organization_name="").values_list("organization_name", flat=True).distinct()[:8]),
            "volunteers": AccountProfile.objects.filter(role=AccountProfile.Role.VOLUNTEER, user__is_active=True).count(),
            "resources_distributed": Delivery.objects.filter(status=Delivery.Status.RESOLVED).count(),
            "people_assisted": resolved.aggregate(total=Sum("people_affected"))["total"] or 0,
            "stock_available": available_stock_records,
            "regional_distribution": regional,
        })


class ReliefAssistantView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "assistant"

    def post(self, request):
        import re
        from django.db.models import Q
        from inventory.models import StockItem
        from needs.models import Need

        message = request.data.get("message", "")
        if not isinstance(message, str) or not message.strip():
            return Response({"detail": "Enter a question in Bengali or English."}, status=status.HTTP_400_BAD_REQUEST)
        message = message.strip()[:2000]
        language = "bn" if re.search(r"[\u0980-\u09FF]", message) else "en"
        intent = {"category": "", "district": "", "keywords": []}
        mode = "local"
        if settings.GEMINI_API_KEY:
            try:
                from google import genai
                from google.genai import types
                schema = {"type": "OBJECT", "properties": {"category": {"type": "STRING", "enum": ["", "food", "water", "medicine", "shelter", "rescue", "clothing", "other"]}, "district": {"type": "STRING"}, "keywords": {"type": "ARRAY", "items": {"type": "STRING"}}}, "required": ["category", "district", "keywords"]}
                response = genai.Client(api_key=settings.GEMINI_API_KEY).models.generate_content(
                    model=settings.GEMINI_MODEL,
                    contents="Extract only the need category, district and short search terms explicitly present in this Bengali or English relief question. Never invent a place or category. Question: " + message,
                    config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=schema, temperature=0),
                )
                import json
                intent = json.loads(response.text)
                mode = "gemini-grounded"
            except Exception:
                intent = {"category": "", "district": "", "keywords": []}
                mode = "local-fallback"
        if mode != "gemini-grounded":
            words = {"food": ("food", "meal", "rice", "খাবার", "খাদ্য", "চাল"), "water": ("water", "পানি", "জল"), "medicine": ("medical", "medicine", "health", "ওষুধ", "চিকিৎসা"), "shelter": ("shelter", "আশ্রয়"), "rescue": ("rescue", "উদ্ধার"), "clothing": ("clothing", "কাপড়")}
            intent["category"] = next((category for category, aliases in words.items() if any(alias in message.casefold() for alias in aliases)), "")
            intent["district"] = next((name for name in Need.objects.values_list("district", flat=True).distinct() if name.casefold() in message.casefold()), "")

        needs = Need.objects.filter(status=Need.Status.VERIFIED)
        stocks = StockItem.objects.filter(organization__profile__role="ngo", organization__profile__is_verified=True)
        if intent.get("category"):
            needs = needs.filter(category=intent["category"])
            stocks = stocks.filter(category=intent["category"])
        district = str(intent.get("district", "")).strip()[:100]
        if district:
            needs = needs.filter(district__icontains=district)
            stocks = stocks.filter(district__icontains=district)
        for keyword in intent.get("keywords", [])[:3]:
            keyword = str(keyword).strip()[:60]
            if keyword:
                needs = needs.filter(Q(title__icontains=keyword) | Q(description__icontains=keyword) | Q(location_name__icontains=keyword))
                stocks = stocks.filter(Q(name__icontains=keyword) | Q(location_name__icontains=keyword))
        from datetime import date
        stocks = stocks.filter(quantity__gt=F("reserved_quantity")).filter(Q(expiry_date__isnull=True) | Q(expiry_date__gte=date.today()))
        stock_count = stocks.count()
        need_count = needs.count()
        stock_rows = [{"item": item.name, "category": item.category, "available": item.available_quantity, "unit": item.unit, "organization": getattr(getattr(item.organization, "profile", None), "organization_name", "") or f"Verified NGO {item.organization_id}", "location": f"{item.location_name}, {item.district}"} for item in stocks.select_related("organization", "organization__profile")[:10]]
        need_rows = [{"title": need.title, "category": need.category, "people_affected": need.people_affected, "location": f"{need.location_name}, {need.district}"} for need in needs[:10]]
        if language == "bn":
            answer = "ReliefMatch-এর যাচাইকৃত বর্তমান রেকর্ড থেকে তথ্য: "
            answer += f"পাওয়া গেছে {stock_count}টি উপলভ্য মজুতের রেকর্ড এবং {need_count}টি যাচাইকৃত অনুরোধ। প্রতিটি তালিকায় সর্বোচ্চ ১০টি দেখানো হয়েছে।" if stock_count or need_count else "এই ফিল্টারে কোনো যাচাইকৃত অনুরোধ বা উপলভ্য NGO মজুত পাওয়া যায়নি। তথ্য না থাকা মানে এলাকায় সহায়তা নেই—এমন নয়।"
            answer += " জরুরি অনুরোধ জমা দিতে ‘নতুন অনুরোধ’ ব্যবহার করুন। অনুরোধ জমা দিলেই দ্রুত উদ্ধার নিশ্চিত হয় না।" if "submit" in message.casefold() or "request" in message.casefold() or "জমা" in message else ""
        else:
            answer = f"I checked ReliefMatch's current verified records: {stock_count} eligible stock records and {need_count} verified requests match. Up to 10 of each are shown below."
            if not stock_count and not need_count:
                answer = "I couldn't find a verified request or available NGO stock record for those filters. Missing records do not mean help is unavailable in the area."
            if any(term in message.casefold() for term in ("submit", "request", "sos", "emergency")):
                answer += " You can submit an emergency request from the workspace. Submitting a request does not guarantee immediate rescue."
        return Response({"answer": answer, "language": language, "mode": mode, "stock": stock_rows, "verified_requests": need_rows, "data_as_of": timezone.now().isoformat()})
