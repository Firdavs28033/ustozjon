from django.http import Http404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from ustozjon.notifications import selectors, services
from ustozjon.notifications.models import Notification


class NotificationSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = Notification
        fields = ["id", "kind", "params", "created_at", "read_at"]


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses=inline_serializer(
            "NotificationList",
            {"results": NotificationSerializer(many=True), "unread": serializers.IntegerField()},
        )
    )
    def get(self, request: Request) -> Response:
        qs = selectors.for_recipient(request.user)[:50]
        return Response(
            {
                "results": NotificationSerializer(qs, many=True).data,
                "unread": selectors.unread_count(request.user),
            }
        )


class NotificationReadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={204: None})
    def post(self, request: Request, notification_id: str) -> Response:
        # Scoped to the recipient: another user's notification is indistinguishable from a missing one.
        if (
            not services.mark_read(request.user, notification_id)
            and not selectors.for_recipient(request.user).filter(public_id=notification_id).exists()
        ):
            raise Http404
        return Response(status=status.HTTP_204_NO_CONTENT)


class NotificationReadAllView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={204: None})
    def post(self, request: Request) -> Response:
        services.mark_all_read(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
