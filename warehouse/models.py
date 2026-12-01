from django.db import models

class Pallet(models.Model):
    pallet_number = models.CharField(max_length=64, db_index=True)
    barcode = models.CharField(max_length=64)
    item_name = models.CharField(max_length=128)
    quantity = models.PositiveIntegerField()
    is_in_stock = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.pallet_number} - {self.item_name} (Qty: {self.quantity})"

class Location(models.Model):
    code = models.CharField(max_length=3, unique=True)  # e.g. "A1", "E5"
    row = models.IntegerField()                         # 1 to 5
    col = models.CharField(max_length=1)                # 'A' to 'E'
    is_transfer_point = models.BooleanField(default=False)  # True for A1
    pallet = models.OneToOneField(
        Pallet,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='location'
    )

    class Meta:
        ordering = ['row', 'col']

    @property
    def is_occupied(self):
        return self.pallet is not None

    def __str__(self):
        status = "Transfer Point" if self.is_transfer_point else ("Occupied" if self.is_occupied else "Free")
        return f"Location {self.code} ({status})"

class Shuttle(models.Model):
    identifier = models.CharField(max_length=50, default="SHUTTLE-01")
    status = models.CharField(max_length=50, default="IDLE")
    battery_percentage = models.IntegerField(default=95)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.identifier} [{self.status}] ({self.battery_percentage}%)"

class OccupancyHistory(models.Model):
    date = models.DateField(unique=True)
    occupied_count = models.IntegerField()
    free_count = models.IntegerField()
    total_capacity = models.IntegerField(default=24)  # 24 storage locations, excluding A1 transfer point

    class Meta:
        ordering = ['date']

    def __str__(self):
        return f"{self.date}: {self.occupied_count} occupied / {self.free_count} free"
