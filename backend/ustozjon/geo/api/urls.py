from django.urls import path

from .views import DistrictListView, RegionListView

urlpatterns = [
    path("geo/regions/", RegionListView.as_view(), name="geo-regions"),
    path("geo/regions/<str:region_code>/districts/", DistrictListView.as_view(), name="geo-districts"),
]
