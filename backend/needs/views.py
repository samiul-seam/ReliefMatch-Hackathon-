import logging
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from PIL import Image, UnidentifiedImageError
from rest_framework.throttling import ScopedRateThrottle

from .models import Need, NeedComment, NeedInterest, NeedMedia
from .serializers import NeedCommentSerializer, NeedInterestSerializer, NeedMediaSerializer, NeedSerializer
from .services.smart_search import search_needs
from deliveries.models import Delivery, notify
from accounts.models import AccountProfile

logger = logging.getLogger("reliefmatch")


class NeedPermission(permissions.BasePermission):
    public_actions = {"list", "retrieve", "smart_search", "interest", "interests", "comments"}

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if view.action in self.public_actions:
            return True
        profile = getattr(request.user, "profile", None)
        return request.user.is_staff or bool(profile and profile.role in ("volunteer", "user"))

    def has_object_permission(self, request, view, obj):
        if view.action in {"list", "retrieve", "smart_search", "interest", "interests", "comments"}:
            return True
        if view.action in {"verify", "reject"}:
            return request.user.is_staff
        return request.user.is_staff or obj.created_by_id == request.user.id


class NeedViewSet(viewsets.ModelViewSet):
    queryset = Need.objects.select_related("created_by").prefetch_related("media", "interests", "comments").all()
    serializer_class = NeedSerializer
    permission_classes = [NeedPermission]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    filter_backends = (SearchFilter, OrderingFilter)
    search_fields = ("title", "description", "category", "district", "upazila", "location_name")
    ordering_fields = ("created_at", "urgency", "quantity")

    def get_throttles(self):
        if getattr(self, "action", None) == "create":
            self.throttle_scope = "emergency_create"
            return [ScopedRateThrottle()]
        return super().get_throttles()

    def get_queryset(self):
        queryset = super().get_queryset()
        for field in ("category", "status", "urgency", "district"):
            value = self.request.query_params.get(field)
            if value:
                queryset = queryset.filter(**{f"{field}__iexact": value})
        return queryset

    def perform_create(self, serializer):
        profile = getattr(self.request.user, "profile", None)
        if not (self.request.user.is_staff or (profile and profile.role in ("volunteer", "user"))):
            raise PermissionDenied("Only a community user, volunteer, or admin can submit an emergency request.")
        need = serializer.save(created_by=self.request.user)
        logger.info("Emergency request submitted id=%s actor_id=%s", need.pk, self.request.user.pk)
        notify(self.request.user, "Emergency request submitted", f"Your request for {need.title} is pending review. Submitting a request does not guarantee immediate assistance.", "request", f"/needs/{need.id}")
        from django.contrib.auth import get_user_model
        for admin in get_user_model().objects.filter(is_staff=True, is_active=True):
            notify(admin, "Emergency request awaiting review", f"{need.title} was submitted in {need.district}.", "request", f"/needs/{need.id}")

    def perform_destroy(self, instance):
        if instance.deliveries.exists():
            raise ValidationError("This request is part of a relief operation history and cannot be deleted.")
        instance.delete()

    @action(detail=False, methods=["get"], url_path="smart-search")
    def smart_search(self, request):
        query = request.query_params.get("q", "").strip()
        results, mode, intent = search_needs(query)
        data = self.get_serializer(results, many=True).data
        return Response({"results": data, "mode": mode, "intent": intent})

    @action(detail=True, methods=["post", "delete"], url_path="interest")
    def interest(self, request, pk=None):
        need = self.get_object()
        if request.method == "DELETE":
            NeedInterest.objects.filter(need=need, user=request.user).delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        if need.status in (Need.Status.RESOLVED, Need.Status.REJECTED):
            raise ValidationError("This need is already marked solved.")
        serializer = NeedInterestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        state = serializer.validated_data.get("state", NeedInterest.State.INTERESTED)
        interest, _ = NeedInterest.objects.update_or_create(
            need=need,
            user=request.user,
            defaults={"state": state, "note": serializer.validated_data.get("note", "")},
        )
        return Response(NeedInterestSerializer(interest).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"], url_path="interests")
    def interests(self, request, pk=None):
        need = self.get_object()
        rows = need.interests.select_related("user", "user__profile")
        return Response(NeedInterestSerializer(rows, many=True).data)

    @action(detail=True, methods=["get", "post"], url_path="comments")
    def comments(self, request, pk=None):
        need = self.get_object()
        if request.method == "GET":
            rows = need.comments.select_related("author", "author__profile")
            return Response(NeedCommentSerializer(rows, many=True).data)
        serializer = NeedCommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = serializer.save(need=need, author=request.user)
        return Response(NeedCommentSerializer(comment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="media")
    def upload_media(self, request, pk=None):
        need = self.get_object()
        image = request.FILES.get("image")
        if not image:
            raise ValidationError({"image": "Choose an image file to upload."})
        if image.size > 8 * 1024 * 1024:
            raise ValidationError({"image": "Images must be 8 MB or smaller."})
        if not image.content_type or not image.content_type.startswith("image/"):
            raise ValidationError({"image": "Only image files are accepted."})
        try:
            Image.open(image).verify()
            image.seek(0)
        except (UnidentifiedImageError, OSError):
            raise ValidationError({"image": "The uploaded file is not a valid image."})
        media = NeedMedia.objects.create(need=need, uploaded_by=request.user, image=image)
        return Response(NeedMediaSerializer(media, context=self.get_serializer_context()).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="resolve")
    def resolve(self, request, pk=None):
        need = self.get_object()
        if not (request.user.is_staff or need.created_by_id == request.user.id):
            raise PermissionDenied("Only the need owner or an admin can confirm it as solved.")
        completed = sum(Delivery.objects.filter(need=need, status=Delivery.Status.RESOLVED).values_list("quantity", flat=True))
        if completed < need.quantity:
            raise ValidationError("The assigned operation must report the full requested quantity before this request can be resolved.")
        need.status = Need.Status.RESOLVED
        need.resolved_at = timezone.now()
        need.save(update_fields=("status", "resolved_at", "updated_at"))
        return Response(self.get_serializer(need).data)

    @action(detail=True, methods=["post"], url_path="verify")
    def verify(self, request, pk=None):
        if not request.user.is_staff:
            raise PermissionDenied("Only an administrator can verify an emergency request.")
        need = self.get_object()
        if need.status != Need.Status.PENDING:
            raise ValidationError("Only pending requests can be verified.")
        need.status = Need.Status.VERIFIED
        need.save(update_fields=("status", "updated_at"))
        logger.info("Emergency request verified id=%s admin_id=%s", need.pk, request.user.pk)
        notify(need.created_by, "Emergency request verified", f"Your request for {need.title} is verified and available for NGO matching.", "request", f"/needs/{need.id}")
        for profile in AccountProfile.objects.filter(role=AccountProfile.Role.NGO, is_verified=True, user__is_active=True).select_related("user"):
            notify(profile.user, "Verified request available", f"A verified {need.category} request was reported in {need.district}.", "request", "/matches")
        return Response(self.get_serializer(need).data)

    @action(detail=True, methods=["post"], url_path="reject")
    def reject(self, request, pk=None):
        if not request.user.is_staff:
            raise PermissionDenied("Only an administrator can reject an emergency request.")
        need = self.get_object()
        if need.status not in (Need.Status.PENDING, Need.Status.VERIFIED):
            raise ValidationError("This request can no longer be rejected.")
        need.status = Need.Status.REJECTED
        need.save(update_fields=("status", "updated_at"))
        logger.info("Emergency request rejected id=%s admin_id=%s", need.pk, request.user.pk)
        notify(need.created_by, "Emergency request update", f"Your request for {need.title} was rejected by an administrator.", "request", f"/needs/{need.id}")
        return Response(self.get_serializer(need).data)
