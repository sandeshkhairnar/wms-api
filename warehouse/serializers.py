from rest_framework import serializers
from .models import Location, Pallet, Shuttle, OccupancyHistory

class PalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pallet
        fields = ['id', 'pallet_number', 'barcode', 'item_name', 'quantity', 'is_in_stock', 'created_at', 'updated_at']

class LocationSerializer(serializers.ModelSerializer):
    pallet = PalletSerializer(read_only=True)
    is_occupied = serializers.BooleanField(read_only=True)

    class Meta:
        model = Location
        fields = ['id', 'code', 'row', 'col', 'is_transfer_point', 'is_occupied', 'pallet']

class LoadPalletRequestSerializer(serializers.Serializer):
    pallet_number = serializers.CharField(max_length=64)
    barcode = serializers.CharField(max_length=64)
    item_name = serializers.CharField(max_length=128)
    quantity = serializers.IntegerField(min_value=1)
    destination = serializers.CharField(max_length=3, required=False)

    def validate_destination(self, value):
        if not value:
            return value
        code = value.strip().upper()
        if code == 'A1':
            raise serializers.ValidationError("A1 is the transfer point and cannot be used for storage.")
        try:
            loc = Location.objects.get(code=code)
            if loc.is_occupied:
                raise serializers.ValidationError(f"Location {code} is already occupied.")
        except Location.DoesNotExist:
            raise serializers.ValidationError(f"Location {code} does not exist.")
        return code

class ShuttleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shuttle
        fields = ['id', 'identifier', 'status', 'battery_percentage', 'updated_at']

class OccupancyHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = OccupancyHistory
        fields = ['id', 'date', 'occupied_count', 'free_count', 'total_capacity']
