from django.urls import path

from .views import MyFlagsView

urlpatterns = [path("me/flags/", MyFlagsView.as_view(), name="me-flags")]
