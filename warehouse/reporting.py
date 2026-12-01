from collections import Counter
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db import connection, transaction
from django.utils import timezone
from rest_framework.exceptions import APIException

from .models import STORAGE_CAPACITY, Pallet, StockMovement
from .serializers import InventoryPalletSerializer

IST = ZoneInfo("Asia/Kolkata")


@transaction.atomic
def dashboard_data():
    if connection.vendor == "postgresql":
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")

    today = timezone.localdate(timezone=IST)
    first_day = today - timedelta(days=6)
    # Only movements on the six days after the first snapshot change earlier values.
    cutoff = datetime.combine(first_day + timedelta(days=1), time.min, tzinfo=IST)
    inventory = list(Pallet.objects.order_by("location_id"))
    changes = Counter()
    for kind, timestamp in StockMovement.objects.filter(occurred_at__gte=cutoff).values_list("kind", "occurred_at"):
        changes[timestamp.astimezone(IST).date()] += 1 if kind == StockMovement.Kind.LOAD else -1

    occupied = len(inventory)
    history = []
    for offset in range(7):
        day = today - timedelta(days=offset)
        if not 0 <= occupied <= STORAGE_CAPACITY:
            raise APIException("Inventory and movement history are inconsistent.", code="inconsistent_history")
        history.append({"date": day.isoformat(), "occupied": occupied, "free": STORAGE_CAPACITY - occupied})
        occupied -= changes[day]

    return {
        "occupied": len(inventory),
        "free": STORAGE_CAPACITY - len(inventory),
        "history": list(reversed(history)),
        "inventory": InventoryPalletSerializer(inventory, many=True).data,
    }
