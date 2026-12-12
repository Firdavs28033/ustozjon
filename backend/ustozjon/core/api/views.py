from django.db import connection
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from ustozjon.core.permissions import AllowAnonymousEndpoint


class HealthView(APIView):
    """Liveness/readiness probe. Reveals no version or configuration details."""

    permission_classes = [AllowAnonymousEndpoint]
    authentication_classes: list[type] = []

    @extend_schema(responses=inline_serializer("Health", {"status": serializers.CharField()}))
    def get(self, request: Request) -> Response:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return Response({"status": "ok"})
