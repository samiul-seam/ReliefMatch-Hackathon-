from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from accounts.models import AccountProfile
from deliveries.models import Delivery
from inventory.models import StockItem
from needs.models import Need


class ReliefWorkflowTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("admin@example.test", "admin@example.test", "Strong-test-password-41")
        self.owner = User.objects.create_user("owner@example.test", "owner@example.test", "Strong-test-password-41")
        AccountProfile.objects.create(user=self.owner, role=AccountProfile.Role.USER)
        self.ngo = User.objects.create_user("ngo@example.test", "ngo@example.test", "Strong-test-password-41")
        AccountProfile.objects.create(user=self.ngo, role=AccountProfile.Role.NGO, organization_name="Verified Relief Group", is_verified=True)
        self.volunteer = User.objects.create_user("volunteer@example.test", "volunteer@example.test", "Strong-test-password-41")
        AccountProfile.objects.create(user=self.volunteer, role=AccountProfile.Role.VOLUNTEER)
        self.need = Need.objects.create(title="Drinking water for families", category=Need.Category.WATER, quantity=100, people_affected=100, unit="litres", urgency=Need.Urgency.HIGH, location_name="North village", district="Dhaka", created_by=self.owner)
        self.stock = StockItem.objects.create(organization=self.ngo, name="Safe drinking water", category=StockItem.Category.WATER, quantity=150, unit="litres", location_name="Relief depot", district="Dhaka")

    def test_community_user_can_submit_and_track_pending_request(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/needs/", {"title": "Food for families", "category": "food", "quantity": 40, "people_affected": 40, "unit": "parcels", "urgency": "high", "location_name": "East village", "district": "Dhaka"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], Need.Status.PENDING)

    def test_only_admin_can_verify_then_ngo_can_reserve_and_volunteer_complete(self):
        self.client.force_authenticate(self.owner)
        denied = self.client.post(f"/api/needs/{self.need.id}/verify/", {}, format="json")
        self.assertEqual(denied.status_code, 403)

        self.client.force_authenticate(self.admin)
        verified = self.client.post(f"/api/needs/{self.need.id}/verify/", {}, format="json")
        self.assertEqual(verified.status_code, 200)
        self.assertEqual(verified.data["status"], Need.Status.VERIFIED)

        self.client.force_authenticate(self.ngo)
        accepted = self.client.post(f"/api/matches/{self.stock.id}/accept/", {"need_id": self.need.id}, format="json")
        self.assertEqual(accepted.status_code, 201)
        self.assertEqual(accepted.data["quantity"], 100)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.reserved_quantity, 100)

        delivery = Delivery.objects.get(pk=accepted.data["delivery_id"])
        self.client.force_authenticate(self.admin)
        assigned = self.client.post(f"/api/deliveries/{delivery.id}/assign-volunteer/", {"volunteer_id": self.volunteer.id}, format="json")
        self.assertEqual(assigned.status_code, 200)

        self.client.force_authenticate(self.volunteer)
        started = self.client.post(f"/api/deliveries/{delivery.id}/status/", {"status": "in_progress"}, format="json")
        self.assertEqual(started.status_code, 200)
        completed = self.client.post(f"/api/deliveries/{delivery.id}/status/", {"status": "resolved"}, format="json")
        self.assertEqual(completed.status_code, 200)
        self.need.refresh_from_db()
        self.stock.refresh_from_db()
        self.assertEqual(self.need.status, Need.Status.RESOLVED)
        self.assertEqual(self.stock.reserved_quantity, 0)
        self.assertEqual(self.stock.quantity, 50)

    def test_volunteer_claim_is_atomic_and_assignment_private(self):
        self.client.force_authenticate(self.admin)
        self.client.post(f"/api/needs/{self.need.id}/verify/", {}, format="json")
        self.client.force_authenticate(self.ngo)
        accepted = self.client.post(f"/api/matches/{self.stock.id}/accept/", {"need_id": self.need.id}, format="json")
        self.assertEqual(accepted.status_code, 201)
        delivery_id = accepted.data["delivery_id"]

        stranger = User.objects.create_user("other-volunteer@example.test", "other-volunteer@example.test", "Strong-test-password-41")
        AccountProfile.objects.create(user=stranger, role=AccountProfile.Role.VOLUNTEER)
        self.client.force_authenticate(stranger)
        response = self.client.post(f"/api/deliveries/{delivery_id}/accept/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        second_claim = User.objects.create_user("second-volunteer@example.test", "second-volunteer@example.test", "Strong-test-password-41")
        AccountProfile.objects.create(user=second_claim, role=AccountProfile.Role.VOLUNTEER)
        self.client.force_authenticate(second_claim)
        response = self.client.post(f"/api/deliveries/{delivery_id}/accept/", {}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_registration_creates_community_profile_and_login_works(self):
        response = self.client.post("/api/auth/register/", {"email": "new@example.test", "password": "Another-strong-password-41", "role": "user"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(AccountProfile.objects.get(user__email="new@example.test").role, AccountProfile.Role.USER)
        token = self.client.post("/api/auth/token/", {"username": "new@example.test", "password": "Another-strong-password-41"}, format="json")
        self.assertEqual(token.status_code, 200)
        self.assertIn("access", token.data)

    def test_verified_need_coordinates_are_approximate_until_operation_access(self):
        self.need.latitude = "23.812345"
        self.need.longitude = "90.412345"
        self.need.status = Need.Status.VERIFIED
        self.need.save(update_fields=("latitude", "longitude", "status"))
        self.client.force_authenticate(self.volunteer)
        response = self.client.get(f"/api/needs/{self.need.id}/")
        self.assertEqual(float(response.data["latitude"]), 23.81)
        self.assertEqual(float(response.data["longitude"]), 90.41)
        self.client.force_authenticate(self.owner)
        response = self.client.get(f"/api/needs/{self.need.id}/")
        self.assertEqual(float(response.data["latitude"]), 23.812345)

    def test_verified_ngo_can_decline_its_match_without_rejecting_request(self):
        self.need.status = Need.Status.VERIFIED
        self.need.save(update_fields=("status",))
        self.client.force_authenticate(self.ngo)
        response = self.client.post(f"/api/matches/{self.stock.id}/decline/", {"need_id": self.need.id}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["declined"], True)
        self.need.refresh_from_db()
        self.assertEqual(self.need.status, Need.Status.VERIFIED)
        suggestions = self.client.get(f"/api/matches/?need_id={self.need.id}")
        self.assertEqual(suggestions.data, [])
