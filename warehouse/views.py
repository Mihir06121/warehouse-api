import sqlite3

from django.db import IntegrityError, OperationalError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import CanOperateStock, CanViewDashboard

from .demo import DEMO_SHUTTLE
from .models import LOCATION_CODES, Shuttle, StorageLocation
from .reporting import dashboard_data
from .serializers import LoadSerializer, LocationSerializer, PalletSerializer, UnloadSerializer
from .stock import StockConflict, StockUnavailable, load_pallet, unload_pallet


class WarehouseView(APIView):
    def get(self, request):
        locations = {location.code: location for location in StorageLocation.objects.select_related("pallet")}
        if len(locations) != len(LOCATION_CODES):
            return Response({"detail": "The warehouse has not been initialized."}, status=503)
        return Response({"locations": LocationSerializer(
            [locations[code] for code in LOCATION_CODES], many=True
        ).data})



class StockOperationView(APIView):
    permission_classes = (CanOperateStock,)

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            return self.perform_operation(request.user, serializer.validated_data)
        except IntegrityError:
            raise StockConflict("Stock changed during this operation. Refresh and try again.") from None
        except OperationalError as exc:
            code = getattr(exc.__cause__, "sqlite_errorcode", 0)
            if (code & 255) in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise StockUnavailable() from None
            raise


class LoadView(StockOperationView):
    serializer_class = LoadSerializer

    def perform_operation(self, actor, data):
        pallet = load_pallet(actor=actor, **data)
        return Response(PalletSerializer(pallet).data, status=status.HTTP_201_CREATED)


class UnloadView(StockOperationView):
    serializer_class = UnloadSerializer

    def perform_operation(self, actor, data):
        unload_pallet(actor=actor, **data)
        return Response(status=status.HTTP_204_NO_CONTENT)


class DashboardView(APIView):
    permission_classes = (CanViewDashboard,)

    def get(self, request):
        return Response(dashboard_data())


class ShuttleView(APIView):
    def get(self, request):
        shuttle = Shuttle.objects.filter(identifier=DEMO_SHUTTLE).values("identifier", "status", "battery").first()
        if shuttle is None:
            return Response({"detail": "The shuttle has not been initialized."}, status=503)
        return Response(shuttle)
