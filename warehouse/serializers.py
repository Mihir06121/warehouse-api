from rest_framework import serializers

from .models import Pallet, StorageLocation, TRANSFER_POINT


class PalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pallet
        fields = ("id", "number", "barcode", "product_name", "quantity", "loaded_at")


class LocationSerializer(serializers.ModelSerializer):
    kind = serializers.SerializerMethodField()
    pallet = PalletSerializer(read_only=True)

    class Meta:
        model = StorageLocation
        fields = ("code", "kind", "pallet")

    def get_kind(self, location):
        return "transfer" if location.code == TRANSFER_POINT else "storage"
