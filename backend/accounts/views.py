from django.contrib.auth.models import User
from django.db.models.deletion import ProtectedError
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import ScopedRateThrottle

from .serializers import AccountSerializer, RegisterSerializer
from .models import AccountProfile
from deliveries.models import notify


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountProfile
        fields = ("phone", "skills", "preferred_areas", "availability", "organization_name")

    def validate(self, attrs):
        request = self.context.get("request")
        role = getattr(getattr(request.user, "profile", None), "role", None) if request else None
        if "organization_name" in attrs and role != AccountProfile.Role.NGO:
            raise serializers.ValidationError({"organization_name": "Only NGO accounts can update an organization name."})
        if role == AccountProfile.Role.NGO and "organization_name" in attrs and not attrs["organization_name"].strip():
            raise serializers.ValidationError({"organization_name": "Organization name cannot be blank."})
        return attrs


class AccountViewSet(viewsets.ViewSet):
    """Read, list (admin only), and delete ReliefMatch accounts."""

    permission_classes = [IsAuthenticated]

    def list(self, request):
        if not request.user.is_staff:
            return Response({"detail": "Admin access is required."}, status=status.HTTP_403_FORBIDDEN)
        queryset = User.objects.select_related("profile").all().order_by("id")
        role = request.query_params.get("role")
        if role in {choice.value for choice in AccountProfile.Role}:
            queryset = queryset.filter(profile__role=role)
        return Response(AccountSerializer(queryset, many=True).data)

    def retrieve(self, request, pk=None):
        user = request.user if pk == str(request.user.pk) else None
        if request.user.is_staff:
            user = User.objects.filter(pk=pk).first()
        if not user:
            return Response({"detail": "Account not found or access denied."}, status=status.HTTP_404_NOT_FOUND)
        return Response(AccountSerializer(user).data)

    @action(detail=False, methods=["get"], url_path="me")
    def me(self, request):
        return Response(AccountSerializer(request.user).data)

    @action(detail=False, methods=["patch"], url_path="profile")
    def update_profile(self, request):
        profile, _ = AccountProfile.objects.get_or_create(user=request.user)
        serializer = ProfileUpdateSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(AccountSerializer(request.user).data)

    @action(detail=True, methods=["post"], url_path="verify-ngo")
    def verify_ngo(self, request, pk=None):
        if not request.user.is_staff:
            return Response({"detail": "Admin access is required."}, status=status.HTTP_403_FORBIDDEN)
        profile = AccountProfile.objects.filter(user_id=pk, role=AccountProfile.Role.NGO).select_related("user").first()
        if not profile:
            return Response({"detail": "NGO account not found."}, status=status.HTTP_404_NOT_FOUND)
        profile.is_verified = True
        profile.save(update_fields=("is_verified",))
        notify(profile.user, "NGO profile verified", "Your organization can now publish and accept relief stock matches.", "account", "/stock")
        return Response(AccountSerializer(profile.user).data)

    def destroy(self, request, pk=None):
        user = User.objects.filter(pk=pk).first()
        if not user or (user.pk != request.user.pk and not request.user.is_staff):
            return Response({"detail": "Account not found or access denied."}, status=status.HTTP_404_NOT_FOUND)
        if user.is_staff and user.pk == request.user.pk:
            return Response({"detail": "An admin cannot delete their own account here."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user.delete()
        except ProtectedError:
            return Response({"detail": "This account owns need or stock records. Remove or transfer those records before permanently deleting the account."}, status=status.HTTP_409_CONFLICT)
        return Response(status=status.HTTP_204_NO_CONTENT)


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "registration"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(AccountSerializer(user).data, status=status.HTTP_201_CREATED)
