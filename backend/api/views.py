import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.core.cache import cache
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny
from django.conf import settings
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
