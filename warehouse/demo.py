from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone

from .models import LOCATION_CODES, Pallet, Shuttle, StockMovement, StorageLocation

DEMO_SHUTTLE = "SH-01"
DEMO_PALLETS = (
    ("B1", "PLT-001", "Safety gloves", 48, 6),
    ("D2", "PLT-002", "Packing tape", 36, 5),
    ("A3", "PLT-003", "Shipping cartons", 72, 4),
    ("C4", "PLT-004", "Label rolls", 24, 2),
    ("E5", "PLT-005", "Storage bins", 16, 1),
)


def seed_warehouse():
    for code in LOCATION_CODES:
        StorageLocation.objects.get_or_create(code=code)
    # The shuttle is provisioned once and marks successful warehouse initialization.
    _, created = Shuttle.objects.get_or_create(
        identifier=DEMO_SHUTTLE, defaults={"status": "Idle", "battery": 86}
    )
    if not created:
        return

    ist = ZoneInfo("Asia/Kolkata")
    today = timezone.localdate(timezone=ist)
    for index, (code, number, product, quantity, days_ago) in enumerate(DEMO_PALLETS, start=1):
        loaded_at = datetime.combine(today - timedelta(days=days_ago), time(12), tzinfo=ist)
        Pallet.objects.create(
            location_id=code, number=number, barcode=f"000100{index}",
            product_name=product, quantity=quantity, loaded_at=loaded_at,
        )
        StockMovement.objects.create(
            kind=StockMovement.Kind.LOAD, location_id=code, pallet_number=number, occurred_at=loaded_at,
        )
