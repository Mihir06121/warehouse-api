from django.db import transaction
from rest_framework.exceptions import APIException, NotFound, ValidationError

from .models import Pallet, StockMovement, StorageLocation, TRANSFER_POINT


class StockConflict(APIException):
    status_code = 409


class StockUnavailable(APIException):
    status_code = 503
    default_detail = "Warehouse is busy. Refresh the map and try again."


def lock_storage(code):
    if code == TRANSFER_POINT:
        raise ValidationError({"location": "A1 is the transfer point."})
    try:
        return StorageLocation.objects.select_for_update().get(pk=code)
    except StorageLocation.DoesNotExist:
        raise NotFound("Storage location is unavailable.") from None


@transaction.atomic
def load_pallet(*, location, actor, **details):
    slot = lock_storage(location)
    if Pallet.objects.filter(location=slot).exists():
        raise StockConflict("This location is occupied.")
    if Pallet.objects.filter(number=details["number"]).exists():
        raise StockConflict("This pallet number is already in stock.")
    if Pallet.objects.filter(barcode=details["barcode"]).exists():
        raise StockConflict("This barcode is already in stock.")

    pallet = Pallet.objects.create(location=slot, **details)
    StockMovement.objects.create(
        kind=StockMovement.Kind.LOAD, location=slot, pallet_number=pallet.number,
        actor=actor, occurred_at=pallet.loaded_at,
    )
    return pallet


@transaction.atomic
def unload_pallet(*, location, pallet_id, actor):
    slot = lock_storage(location)
    pallet = Pallet.objects.filter(location=slot).first()
    if not pallet or pallet.pk != pallet_id:
        raise StockConflict("The selected pallet is no longer at this location.")

    StockMovement.objects.create(
        kind=StockMovement.Kind.UNLOAD, location=slot, pallet_number=pallet.number, actor=actor,
    )
    pallet.delete()
