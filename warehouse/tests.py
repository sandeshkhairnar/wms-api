from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APIClient
from warehouse.models import Location, Pallet, Shuttle, OccupancyHistory

User = get_user_model()

class WarehouseAPITests(TestCase):
    def setUp(self):
        call_command('seed_demo')
        self.client = APIClient()
        self.admin = User.objects.get(username='demo_admin')
        self.auditor = User.objects.get(username='demo_auditor')
        self.tech = User.objects.get(username='demo_technician')

    def test_seed_demo_is_idempotent_and_preserves_custom_users(self):
        custom = User.objects.create_user(username='custom_staff', password='CustomPass123!', role='technician')
        call_command('seed_demo')
        self.assertEqual(Location.objects.count(), 25)
        self.assertTrue(Location.objects.get(code='A1').is_transfer_point)
        self.assertEqual(OccupancyHistory.objects.count(), 7)
        self.assertTrue(User.objects.filter(username='custom_staff').exists())
        self.assertEqual(custom.role, 'technician')

    def test_role_based_access_controls(self):
        # Auditor cannot load or manage users
        self.client.force_authenticate(user=self.auditor)
        resp_load = self.client.post('/api/locations/B1/load/', {
            'pallet_number': 'PAL-999',
            'barcode': 'BC-999',
            'item_name': 'Test Item',
            'quantity': 5,
        })
        self.assertEqual(resp_load.status_code, 403)

        resp_users = self.client.get('/api/auth/users/')
        self.assertEqual(resp_users.status_code, 403)

        resp_dash = self.client.get('/api/dashboard/')
        self.assertEqual(resp_dash.status_code, 200)

        # Technician cannot view dashboard or manage users
        self.client.force_authenticate(user=self.tech)
        resp_tech_dash = self.client.get('/api/dashboard/')
        self.assertEqual(resp_tech_dash.status_code, 403)

        resp_tech_users = self.client.get('/api/auth/users/')
        self.assertEqual(resp_tech_users.status_code, 403)

        # All roles can view shuttle status
        resp_shuttle = self.client.get('/api/shuttle/')
        self.assertEqual(resp_shuttle.status_code, 200)
        self.assertEqual(resp_shuttle.data['identifier'], 'SHUTTLE-01')

    def test_load_unload_and_a1_safeguards(self):
        self.client.force_authenticate(user=self.tech)

        # Cannot load into transfer point A1
        resp_a1 = self.client.post('/api/locations/A1/load/', {
            'pallet_number': 'PAL-A1',
            'barcode': 'BC-A1',
            'item_name': 'Blocked',
            'quantity': 1,
        })
        self.assertEqual(resp_a1.status_code, 400)

        # Load into free bay B1
        resp_load = self.client.post('/api/locations/B1/load/', {
            'pallet_number': 'PAL-REUSE',
            'barcode': 'BC-REUSE',
            'item_name': 'Sensors',
            'quantity': 15,
        })
        self.assertEqual(resp_load.status_code, 201)
        self.assertTrue(Location.objects.get(code='B1').is_occupied)

        # Cannot double-load into occupied bay B1
        resp_dup_loc = self.client.post('/api/locations/B1/load/', {
            'pallet_number': 'PAL-OTHER',
            'barcode': 'BC-OTHER',
            'item_name': 'Other',
            'quantity': 2,
        })
        self.assertEqual(resp_dup_loc.status_code, 400)

        # Unload B1 and verify pallet reuse works cleanly
        resp_unload = self.client.post('/api/locations/B1/unload/')
        self.assertEqual(resp_unload.status_code, 200)
        self.assertFalse(Location.objects.get(code='B1').is_occupied)

        resp_reload = self.client.post('/api/locations/B3/load/', {
            'pallet_number': 'PAL-REUSE',
            'barcode': 'BC-REUSE',
            'item_name': 'Sensors',
            'quantity': 15,
        })
        self.assertEqual(resp_reload.status_code, 201)
