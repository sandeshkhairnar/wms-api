import os
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from warehouse.models import Location, Pallet, Shuttle, OccupancyHistory

User = get_user_model()

class Command(BaseCommand):
    help = "Seed demo accounts, 5x5 warehouse grid, initial pallets, shuttle, and 7-day occupancy history reproducibly."

    def handle(self, *args, **options):
        self.stdout.write("Seeding WMS database...")

        # 1. Seed or update demo accounts (respecting evaluation environment variables)
        accounts_spec = [
            {
                "role": "admin",
                "default_username": "demo_admin",
                "user_env": "EVAL_ADMIN_USERNAME",
                "pass_env": "EVAL_ADMIN_PASSWORD",
                "fallback_pass": "AdminEval@Pass2026!",
            },
            {
                "role": "auditor",
                "default_username": "demo_auditor",
                "user_env": "EVAL_AUDITOR_USERNAME",
                "pass_env": "EVAL_AUDITOR_PASSWORD",
                "fallback_pass": "AuditorEval@Pass2026!",
            },
            {
                "role": "technician",
                "default_username": "demo_technician",
                "user_env": "EVAL_TECHNICIAN_USERNAME",
                "pass_env": "EVAL_TECHNICIAN_PASSWORD",
                "fallback_pass": "TechEval@Pass2026!",
            },
        ]

        for acc in accounts_spec:
            username = os.environ.get(acc["user_env"]) or acc["default_username"]
            password = os.environ.get(acc["pass_env"]) or acc["fallback_pass"]

            user, created = User.objects.get_or_create(
                username=username,
                defaults={"role": acc["role"], "email": f"{username}@example.com"}
            )
            user.role = acc["role"]
            user.set_password(password)
            user.is_active = True
            if acc["role"] == "admin":
                user.is_staff = True
            user.save()
            action = "Created" if created else "Updated"
            self.stdout.write(f"  {action} {acc['role']} user: '{username}'")

        # 2. Seed 5x5 warehouse floor grid (A1 to E5)
        cols = ['A', 'B', 'C', 'D', 'E']
        rows = [1, 2, 3, 4, 5]

        for r in rows:
            for c in cols:
                code = f"{c}{r}"
                is_tp = (code == "A1")
                Location.objects.get_or_create(
                    code=code,
                    defaults={
                        "row": r,
                        "col": c,
                        "is_transfer_point": is_tp,
                    }
                )

        # 3. Seed Shuttle
        shuttle, _ = Shuttle.objects.get_or_create(
            identifier="SHUTTLE-01",
            defaults={"status": "IDLE", "battery_percentage": 94}
        )
        shuttle.status = "IDLE"
        shuttle.battery_percentage = 94
        shuttle.save()

        # 4. Seed initial realistic sample pallets in storage locations
        initial_pallets_data = [
            {"code": "B2", "pallet_number": "PAL-1001", "barcode": "BC-1001-A", "item_name": "Solar Inverters", "quantity": 12},
            {"code": "B4", "pallet_number": "PAL-1002", "barcode": "BC-1002-B", "item_name": "Lithium Battery Cells", "quantity": 48},
            {"code": "C1", "pallet_number": "PAL-1003", "barcode": "BC-1003-C", "item_name": "Robotic Grippers", "quantity": 20},
            {"code": "C3", "pallet_number": "PAL-1004", "barcode": "BC-1004-D", "item_name": "Optical Encoders", "quantity": 60},
            {"code": "D2", "pallet_number": "PAL-1005", "barcode": "BC-1005-E", "item_name": "Aluminium Extrusions", "quantity": 30},
            {"code": "D5", "pallet_number": "PAL-1006", "barcode": "BC-1006-F", "item_name": "Microcontroller Boards", "quantity": 100},
            {"code": "E3", "pallet_number": "PAL-1007", "barcode": "BC-1007-G", "item_name": "Stepper Motors", "quantity": 40},
            {"code": "E5", "pallet_number": "PAL-1008", "barcode": "BC-1008-H", "item_name": "Power Supply Units", "quantity": 25},
        ]

        for p_data in initial_pallets_data:
            loc = Location.objects.get(code=p_data["code"])
            if loc.pallet:
                continue
            pallet = Pallet.objects.filter(pallet_number=p_data["pallet_number"], is_in_stock=True).first()
            if not pallet:
                pallet = Pallet.objects.create(
                    pallet_number=p_data["pallet_number"],
                    barcode=p_data["barcode"],
                    item_name=p_data["item_name"],
                    quantity=p_data["quantity"],
                    is_in_stock=True,
                )
            loc.pallet = pallet
            loc.save()

        # 5. Seed 7 days of occupancy history (past 7 days ending today)
        today = date.today()
        # Realistic sample occupancy counts for the past 7 days (out of 24 storage spots)
        sample_counts = [5, 6, 6, 7, 7, 8, 8]
        for i, count in enumerate(sample_counts):
            day = today - timedelta(days=(6 - i))
            free = 24 - count
            OccupancyHistory.objects.update_or_create(
                date=day,
                defaults={
                    "occupied_count": count,
                    "free_count": free,
                    "total_capacity": 24,
                }
            )

        self.stdout.write(self.style.SUCCESS("Successfully seeded WMS demo data and accounts!"))
