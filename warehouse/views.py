from rest_framework.response import Response
from rest_framework.views import APIView

from .models import LOCATION_CODES, StorageLocation
from .serializers import LocationSerializer


class WarehouseView(APIView):
    def get(self, request):
        locations = {location.code: location for location in StorageLocation.objects.select_related("pallet")}
        if len(locations) != len(LOCATION_CODES):
            return Response({"detail": "The warehouse has not been initialized."}, status=503)
        return Response({"locations": LocationSerializer(
            [locations[code] for code in LOCATION_CODES], many=True
        ).data})
