from django.conf import settings
from django.db import models
from django.utils import timezone

TRANSFER_POINT = "A1"
LOCATION_CODES = tuple(f"{column}{row}" for row in range(1, 6) for column in "ABCDE")
STORAGE_CAPACITY = len(LOCATION_CODES) - 1


class StorageLocation(models.Model):
    code = models.CharField(max_length=2, primary_key=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(code__in=LOCATION_CODES), name="valid_location_code"),
        ]


class Pallet(models.Model):
    number = models.CharField(max_length=64, unique=True)
    barcode = models.CharField(max_length=64, unique=True)
    product_name = models.CharField(max_length=120)
    quantity = models.PositiveIntegerField()
    location = models.OneToOneField(StorageLocation, on_delete=models.PROTECT, related_name="pallet")
    loaded_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="positive_pallet_quantity"),
            models.CheckConstraint(condition=~models.Q(location=TRANSFER_POINT), name="pallet_requires_storage"),
        ]


class StockMovement(models.Model):
    class Kind(models.TextChoices):
        LOAD = "load", "Load"
        UNLOAD = "unload", "Unload"

    kind = models.CharField(max_length=6, choices=Kind.choices)
    location = models.ForeignKey(StorageLocation, on_delete=models.PROTECT)
    pallet_number = models.CharField(max_length=64)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    occurred_at = models.DateTimeField(default=timezone.now, db_index=True)


class Shuttle(models.Model):
    identifier = models.CharField(max_length=32, unique=True)
    status = models.CharField(max_length=32)
    battery = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(battery__lte=100), name="valid_shuttle_battery"),
        ]
