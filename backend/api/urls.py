from django.urls import path
from rest_framework.permissions import AllowAny
from rest_framework.routers import DefaultRouter

from accounts.views import AccountViewSet, RegisterView
from deliveries.views import DeliveryPlaceholderViewSet
from inventory.views import StockItemViewSet
from matching.views import MatchSuggestionViewSet
from needs.views import NeedViewSet
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import HealthViewSet, MapConfigView, ReverseGeocodeView

router = DefaultRouter()
router.APIRootView.permission_classes = [AllowAny]
router.register("health", HealthViewSet, basename="health")
router.register("needs", NeedViewSet, basename="need")
router.register("stock", StockItemViewSet, basename="stock")
router.register("matches", MatchSuggestionViewSet, basename="match")
router.register("deliveries", DeliveryPlaceholderViewSet, basename="delivery")
router.register("accounts", AccountViewSet, basename="account")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("config/map/", MapConfigView.as_view(), name="map-config"),
    path("config/reverse-geocode/", ReverseGeocodeView.as_view(), name="reverse-geocode"),
] + router.urls
