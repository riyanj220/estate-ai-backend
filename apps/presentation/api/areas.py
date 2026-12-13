"""The maps of areas, for the public pages."""

from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog import selectors
from apps.presentation.api.permissions import AllowPublic


class AreaPlaceSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(
        choices=[(k, k) for k in ("mosque", "school", "hospital", "park", "gym")]
    )
    name = serializers.CharField()
    metres = serializers.IntegerField()
    lat = serializers.FloatField()
    lon = serializers.FloatField()


class AreaMapSerializer(serializers.Serializer):
    """Allowlist. A locality's centre and surroundings: nothing of any Listing."""

    locality_id = serializers.UUIDField()
    name = serializers.CharField()
    lat = serializers.FloatField()
    lon = serializers.FloatField()
    places = AreaPlaceSerializer(many=True)


class AreaMapListSerializer(serializers.Serializer):
    items = AreaMapSerializer(many=True)


class AreaMapsView(APIView):
    permission_classes = [AllowPublic]
    authentication_classes: list = []

    @extend_schema(
        operation_id="list_area_maps",
        summary="The maps of some localities",
        description=(
            "Public. For each `locality` id asked (at most 50), its centre and the places around "
            "it, from OpenStreetMap (© OpenStreetMap contributors). A locality with no map, and an "
            "unknown or malformed id, is left out."
        ),
        parameters=[OpenApiParameter("locality", str, many=True, description="Locality ids")],
        responses={200: OpenApiResponse(AreaMapListSerializer, description="The maps there are")},
    )
    def get(self, request):
        ids = request.query_params.getlist("locality")[: selectors.AREA_MAPS_MAX]
        return Response({"items": AreaMapSerializer(selectors.area_maps(ids), many=True).data})
