from unittest.mock import Mock, patch

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from api.services.gemini_rotation import GeminiKeyRotator, GeminiUnavailable, read_configured_keys
from accounts.models import AccountProfile
from inventory.models import StockItem
from needs.models import Need
from needs.services.smart_search import search_needs


class FakeProviderError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(f"provider status {code}")


class GeminiKeyConfigurationTests(SimpleTestCase):
    def test_accepts_two_to_five_numbered_keys_and_legacy_single_key(self):
        self.assertEqual(read_configured_keys({"AI_API_KEY_1": " one ", "AI_API_KEY_3": "three"}), ("one", "three"))
        self.assertEqual(read_configured_keys({f"AI_API_KEY_{i}": str(i) for i in range(1, 6)}), ("1", "2", "3", "4", "5"))
        self.assertEqual(read_configured_keys({"GEMINI_API_KEY": "legacy"}), ("legacy",))
        self.assertEqual(read_configured_keys({"AI_API_KEY_1": "only-one"}), ())
        self.assertEqual(read_configured_keys({}), ())

    def test_rotates_after_rate_limit_and_uses_exponential_backoff(self):
        sleep = Mock()
        pool = GeminiKeyRotator(("secret-one", "secret-two", "secret-three"), sleep=sleep)
        calls = []

        def request(key):
            calls.append(key)
            if key == "secret-one":
                raise FakeProviderError(429)
            return "parsed response"

        self.assertEqual(pool.run(request), "parsed response")
        self.assertEqual(calls, ["secret-one", "secret-two"])
        sleep.assert_called_once_with(0.25)

    def test_rotates_after_temporary_server_error(self):
        pool = GeminiKeyRotator(("first", "second"), sleep=lambda _: None)
        calls = []

        def request(key):
            calls.append(key)
            if key == "first":
                raise FakeProviderError(503)
            return "ok"

        self.assertEqual(pool.run(request), "ok")
        self.assertEqual(calls, ["first", "second"])

    def test_permanent_request_error_does_not_retry_another_key(self):
        pool = GeminiKeyRotator(("first", "second"), sleep=lambda _: None)
        calls = []

        def request(key):
            calls.append(key)
            raise FakeProviderError(400)

        with self.assertRaises(FakeProviderError):
            pool.run(request)
        self.assertEqual(calls, ["first"])

    def test_attempts_are_bounded_failed_keys_cool_down_and_logs_hide_secrets(self):
        sleep = Mock()
        pool = GeminiKeyRotator(("hidden-key-a", "hidden-key-b"), max_attempts=2, sleep=sleep)
        request = Mock(side_effect=FakeProviderError(503))
        with self.assertLogs("reliefmatch.ai", level="WARNING") as captured:
            with self.assertRaises(GeminiUnavailable):
                pool.run(request)
        self.assertEqual(request.call_count, 2)
        self.assertEqual(sleep.call_args_list[0].args, (0.25,))
        log_text = "\n".join(captured.output)
        self.assertIn("key_slot=1", log_text)
        self.assertNotIn("hidden-key", log_text)

        request.reset_mock()
        with self.assertRaises(GeminiUnavailable):
            pool.run(request)
        request.assert_not_called()


class GeminiFallbackIntegrationTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner@example.test", password="Strong-test-password-41")
        AccountProfile.objects.create(user=self.owner, role=AccountProfile.Role.USER)
        self.need = Need.objects.create(
            title="Water for families", category=Need.Category.WATER, quantity=30,
            people_affected=30, unit="litres", urgency=Need.Urgency.HIGH,
            location_name="North village", district="Dhaka", created_by=self.owner,
            status=Need.Status.VERIFIED,
        )
        self.ngo = User.objects.create_user("ngo@example.test", password="Strong-test-password-41")
        AccountProfile.objects.create(user=self.ngo, role=AccountProfile.Role.NGO, organization_name="Relief Group", is_verified=True)
        self.stock = StockItem.objects.create(
            organization=self.ngo, name="Drinking water", category=StockItem.Category.WATER,
            quantity=80, unit="litres", location_name="Depot", district="Dhaka",
        )

    @override_settings(AI_API_KEYS=("test-key-a", "test-key-b"))
    @patch("needs.services.smart_search.generate_content", side_effect=GeminiUnavailable("offline"))
    def test_smart_search_keeps_local_results_when_all_ai_keys_fail(self, _generate):
        results, mode, _intent = search_needs("water Dhaka")
        self.assertEqual(mode, "local-fallback")
        self.assertEqual(list(results.values_list("id", flat=True)), [self.need.id])

    @override_settings(AI_API_KEYS=("test-key-a", "test-key-b"))
    @patch("api.views.generate_content", side_effect=GeminiUnavailable("offline"))
    def test_assistant_returns_database_results_when_all_ai_keys_fail(self, _generate):
        response = APIClient().post("/api/assistant/", {"message": "water Dhaka"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["mode"], "local-fallback")
        self.assertEqual(len(response.data["stock"]), 1)
        self.assertEqual(response.data["stock"][0]["item"], "Drinking water")
