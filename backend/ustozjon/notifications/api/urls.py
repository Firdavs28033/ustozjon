from django.urls import path

from .views import NotificationListView, NotificationReadAllView, NotificationReadView

urlpatterns = [
    path("me/notifications/", NotificationListView.as_view(), name="me-notifications"),
    path("me/notifications/read-all/", NotificationReadAllView.as_view(), name="me-notifications-read-all"),
    path("me/notifications/<uuid:notification_id>/read/", NotificationReadView.as_view(), name="me-notification-read"),
]
