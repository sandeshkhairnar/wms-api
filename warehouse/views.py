from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from django.utils import timezone
from datetime import timedelta

from .models import Location, Pallet, Shuttle, OccupancyHistory
from .serializers import (
    LocationSerializer,
    PalletSerializer,
    LoadPalletRequestSerializer,
    ShuttleSerializer,
    OccupancyHistorySerializer,
)
from users.permissions import IsTechnicianOrAdmin, IsAuditorOrAdmin

class LocationListView(APIView):
    """
    List all 25 locations (A1-E5) with occupancy and pallet details.
    Accessible to all authenticated users (Admin, Auditor, Technician).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        locations = Location.objects.select_related('pallet').all().order_by('row', 'col')
        serializer = LocationSerializer(locations, many=True)
        return Response(serializer.data)

class LocationDetailView(APIView):
    """
    Retrieve details of a single location by code (e.g., 'B2').
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, code):
        code = code.upper().strip()
        try:
            location = Location.objects.select_related('pallet').get(code=code)
        except Location.DoesNotExist:
            return Response({"detail": f"Location {code} not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(LocationSerializer(location).data)

class LoadPalletView(APIView):
    """
    Load a pallet into a destination storage location via A1 transfer point.
    Permitted roles: Technician and Admin.
    """
    permission_classes = [IsAuthenticated, IsTechnicianOrAdmin]

    @transaction.atomic
    def post(self, request, code=None):
        data = request.data.copy()
        target_code = (code or data.get('destination', '')).strip().upper()

        if not target_code:
            return Response({"detail": "Destination storage location is required."}, status=status.HTTP_400_BAD_REQUEST)

        if target_code == 'A1':
            return Response(
                {"detail": "A1 is the transient transfer point and cannot be used as a permanent storage location."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            target_location = Location.objects.select_for_update().get(code=target_code)
        except Location.DoesNotExist:
            return Response({"detail": f"Destination location {target_code} does not exist."}, status=status.HTTP_404_NOT_FOUND)

        if target_location.is_occupied:
            return Response(
                {"detail": f"Location {target_code} is already occupied by pallet {target_location.pallet.pallet_number}."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = LoadPalletRequestSerializer(data=data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        validated = serializer.validated_data
        pallet_number = validated['pallet_number'].strip()
        barcode = validated['barcode'].strip()
        item_name = validated['item_name'].strip()
        quantity = validated['quantity']

        # Ensure pallet number is unique in active warehouse inventory
        if Pallet.objects.filter(pallet_number=pallet_number, is_in_stock=True).exists():
            return Response(
                {"detail": f"An active pallet with number '{pallet_number}' is already in stock."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create pallet at transfer point and immediately transfer to destination location via shuttle
        pallet = Pallet.objects.create(
            pallet_number=pallet_number,
            barcode=barcode,
            item_name=item_name,
            quantity=quantity,
            is_in_stock=True,
        )

        target_location.pallet = pallet
        target_location.save()

        # Update or record shuttle activity
        Shuttle.objects.update_or_create(
            identifier="SHUTTLE-01",
            defaults={"status": "IDLE"}
        )

        return Response({
            "message": f"Pallet {pallet.pallet_number} ({pallet.item_name}) successfully transferred from A1 to {target_code}.",
            "location": LocationSerializer(target_location).data,
        }, status=status.HTTP_201_CREATED)

class UnloadPalletView(APIView):
    """
    Unload a pallet from a storage location: shuttle returns pallet to A1,
    and pallet leaves warehouse stock.
    Permitted roles: Technician and Admin.
    """
    permission_classes = [IsAuthenticated, IsTechnicianOrAdmin]

    @transaction.atomic
    def post(self, request, code):
        code = code.strip().upper()

        if code == 'A1':
            return Response(
                {"detail": "Transfer point A1 cannot be unloaded directly; select an occupied storage location."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            location = Location.objects.select_for_update().select_related('pallet').get(code=code)
        except Location.DoesNotExist:
            return Response({"detail": f"Location {code} does not exist."}, status=status.HTTP_404_NOT_FOUND)

        if not location.is_occupied or not location.pallet:
            return Response({"detail": f"Location {code} is already empty."}, status=status.HTTP_400_BAD_REQUEST)

        unloaded_pallet = location.pallet

        # Mark pallet as no longer in stock and disconnect from location
        unloaded_pallet.is_in_stock = False
        unloaded_pallet.save()

        location.pallet = None
        location.save()

        # Update shuttle status
        Shuttle.objects.update_or_create(
            identifier="SHUTTLE-01",
            defaults={"status": "IDLE"}
        )

        return Response({
            "message": f"Pallet {unloaded_pallet.pallet_number} returned from {code} to A1 and checked out of warehouse stock.",
            "location": LocationSerializer(location).data,
            "unloaded_pallet": PalletSerializer(unloaded_pallet).data,
        }, status=status.HTTP_200_OK)

class ShuttleStatusView(APIView):
    """
    View shuttle identifier, status, and battery percentage.
    Backed by database values. All roles can view it.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        shuttle, _ = Shuttle.objects.get_or_create(
            identifier="SHUTTLE-01",
            defaults={"status": "IDLE", "battery_percentage": 94}
        )
        return Response(ShuttleSerializer(shuttle).data)

class AuditorDashboardView(APIView):
    """
    Auditor dashboard showing:
    - Current occupied / free storage counts (out of 24 storage locations, excluding A1)
    - Total items in stock
    - 7-day occupancy history
    - Detailed list of currently stored pallets for inspection
    Permitted roles: Auditor and Admin.
    """
    permission_classes = [IsAuthenticated, IsAuditorOrAdmin]

    def get(self, request):
        total_storage_locations = 24  # excluding A1 transfer point
        occupied_locations = Location.objects.filter(is_transfer_point=False, pallet__isnull=False).select_related('pallet')
        occupied_count = occupied_locations.count()
        free_count = total_storage_locations - occupied_count
        occupancy_rate = round((occupied_count / total_storage_locations) * 100, 1)

        # 7-day historical records
        history_records = OccupancyHistory.objects.all().order_by('-date')[:7]
        # Reverse to chronological order (oldest to newest)
        history_data = list(reversed(OccupancyHistorySerializer(history_records, many=True).data))

        # Stored pallets inspection list
        inspection_pallets = []
        for loc in occupied_locations:
            inspection_pallets.append({
                "location": loc.code,
                "pallet_number": loc.pallet.pallet_number,
                "barcode": loc.pallet.barcode,
                "item_name": loc.pallet.item_name,
                "quantity": loc.pallet.quantity,
                "loaded_at": loc.pallet.created_at,
            })

        return Response({
            "metrics": {
                "total_storage_locations": total_storage_locations,
                "occupied_count": occupied_count,
                "free_count": free_count,
                "occupancy_rate_percentage": occupancy_rate,
                "total_stored_items": sum(p["quantity"] for p in inspection_pallets),
            },
            "history_last_7_days": history_data,
            "pallets_inspection": inspection_pallets,
        })
