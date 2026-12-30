from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from PIL import Image, UnidentifiedImageError

from .models import Need, NeedComment, NeedInterest, NeedMedia
from .serializers import NeedCommentSerializer, NeedInterestSerializer, NeedMediaSerializer, NeedSerializer
from .services.smart_search import search_needs


class NeedPermission(permissions.BasePermission):
    public_actions = {"list", "retrieve", "smart_search", "interest", "interests", "comments"}

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if view.action in self.public_actions:
            return True
        profile = getattr(request.user, "profile", None)
        return request.user.is_staff or bool(profile and profile.role == "volunteer")

    def has_object_permission(self, request, view, obj):
        if view.action in {"list", "retrieve", "smart_search", "interest", "interests", "comments"}:
            return True
        return request.user.is_staff or obj.created_by_id == request.user.id


class NeedViewSet(viewsets.ModelViewSet):
    queryset = Need.objects.select_related("created_by").prefetch_related("media", "interests", "comments").all()
    serializer_class = NeedSerializer
    permission_classes = [NeedPermission]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    filter_backends = (SearchFilter, OrderingFilter)
    search_fields = ("title", "description", "category", "district", "upazila", "location_name")
    ordering_fields = ("created_at", "urgency", "quantity")

    def get_queryset(self):
        queryset = super().get_queryset()
        for field in ("category", "status", "urgency", "district"):
            value = self.request.query_params.get(field)
            if value:
                queryset = queryset.filter(**{f"{field}__iexact": value})
        return queryset

    def perform_create(self, serializer):
        profile = getattr(self.request.user, "profile", None)
        if not (self.request.user.is_staff or (profile and profile.role == "volunteer")):
            raise PermissionDenied("Only a volunteer or admin can submit a need.")
        serializer.save(created_by=self.request.user)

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
        if need.status == Need.Status.CONFIRMED:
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
        need.status = Need.Status.CONFIRMED
        need.resolved_at = timezone.now()
        need.save(update_fields=("status", "resolved_at", "updated_at"))
        return Response(self.get_serializer(need).data)
