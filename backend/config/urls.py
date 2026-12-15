from django.conf import settings
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView

from ustozjon.identity.permissions import IsStaffWithMfa

api_v1 = [
    path("", include("ustozjon.core.api.urls")),
    path("", include("ustozjon.platform.api.urls")),
    path("", include("ustozjon.geo.api.urls")),
    path("", include("ustozjon.identity.api.urls")),
    path("", include("ustozjon.notifications.api.urls")),
    path("", include("ustozjon.cms.api.urls")),
]

# OpenAPI schema: public in development, staff-with-MFA only elsewhere (API_SPEC).
schema_permissions = [] if settings.ENVIRONMENT == "development" else [IsStaffWithMfa]

urlpatterns = [
    path("api/v1/", include(api_v1)),
    path("api/v1/schema/", SpectacularAPIView.as_view(permission_classes=schema_permissions), name="schema"),
]
