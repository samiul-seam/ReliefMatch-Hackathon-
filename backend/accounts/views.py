from django.contrib.auth.models import User
from django.db.models.deletion import ProtectedError
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import AccountSerializer, RegisterSerializer


class AccountViewSet(viewsets.ViewSet):
    """Read, list (admin only), and delete ReliefMatch accounts."""

    permission_classes = [IsAuthenticated]

    def list(self, request):
        if not request.user.is_staff:
            return Response({"detail": "Admin access is required."}, status=status.HTTP_403_FORBIDDEN)
        return Response(AccountSerializer(User.objects.all().order_by("id"), many=True).data)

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

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(AccountSerializer(user).data, status=status.HTTP_201_CREATED)
