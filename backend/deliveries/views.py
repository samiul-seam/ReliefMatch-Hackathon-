from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response


class DeliveryPlaceholderViewSet(viewsets.ViewSet):
    """Temporary empty endpoint; delivery workflow is not implemented yet."""

    permission_classes = [IsAuthenticated]

    def list(self, request):
        return Response([])
