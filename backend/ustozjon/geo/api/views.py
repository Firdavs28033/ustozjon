from django.utils.translation import get_language
from rest_framework import generics, serializers

from ustozjon.core.permissions import AllowAnonymousEndpoint
from ustozjon.geo import selectors
from ustozjon.geo.models import District, Region


class LocalizedNameMixin(serializers.Serializer):  # type: ignore[type-arg]
    name = serializers.SerializerMethodField()

    def get_name(self, obj: Region | District) -> str:
        return obj.name_ru if (get_language() or "uz").startswith("ru") else obj.name_uz


class RegionSerializer(LocalizedNameMixin, serializers.ModelSerializer):  # type: ignore[type-arg]
    class Meta:
        model = Region
        fields = ["code", "name"]


class DistrictSerializer(LocalizedNameMixin, serializers.ModelSerializer):  # type: ignore[type-arg]
    class Meta:
        model = District
        fields = ["code", "name"]


class RegionListView(generics.ListAPIView):  # type: ignore[type-arg]
    permission_classes = [AllowAnonymousEndpoint]
    serializer_class = RegionSerializer
    pagination_class = None

    def get_queryset(self):  # type: ignore[no-untyped-def]
        return selectors.regions()


class DistrictListView(generics.ListAPIView):  # type: ignore[type-arg]
    permission_classes = [AllowAnonymousEndpoint]
    serializer_class = DistrictSerializer
    pagination_class = None

    def get_queryset(self):  # type: ignore[no-untyped-def]
        return selectors.districts_of(self.kwargs["region_code"])
