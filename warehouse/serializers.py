from rest_framework import serializers

from .models import LOCATION_CODES, Pallet, StorageLocation, TRANSFER_POINT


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


class LoadSerializer(serializers.Serializer):
    location = serializers.ChoiceField(choices=LOCATION_CODES)
    number = serializers.CharField(max_length=64)
    barcode = serializers.CharField(max_length=64)
    product_name = serializers.CharField(max_length=120)
    quantity = serializers.IntegerField(min_value=1, max_value=2147483647)


class UnloadSerializer(serializers.Serializer):
    location = serializers.ChoiceField(choices=LOCATION_CODES)
    pallet_id = serializers.IntegerField(min_value=1, max_value=9223372036854775807)


class InventoryPalletSerializer(PalletSerializer):
    location = serializers.CharField(source="location_id")

    class Meta(PalletSerializer.Meta):
        fields = (*PalletSerializer.Meta.fields, "location")
