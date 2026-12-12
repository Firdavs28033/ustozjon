from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from ustozjon.platform import services


class MyFlagsView(APIView):
    """Evaluated flags for the current user. Display only: the backend enforces flags itself."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses=inline_serializer("MyFlags", {"flags": serializers.DictField(child=serializers.BooleanField())})
    )
    def get(self, request: Request) -> Response:
        return Response({"flags": services.evaluate_all(request.user)})
