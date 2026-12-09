import os
import unittest
from datetime import datetime
from unittest.mock import MagicMock, patch

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("SUPABASE_PUBLISHABLE_KEY", "test-publishable-key")

from backend import dispatch_service
from backend.demo_config import (
    DEMO_AREA_TO_ZONE,
    STAGING_SUPABASE_URL,
    get_demo_config_value,
    get_demo_zone_for_area,
    is_staging_supabase_url,
)
from backend.dispatch_service import (
    _build_whatsapp_template_payload,
    _validate_service_request,
    JAKARTA_TIMEZONE,
    generate_whatsapp_customer_link,
    group_tasks_by_zone,
)


class TestDispatchService(unittest.TestCase):
    def test_demo_only_accepts_the_staging_supabase_url(self):
        self.assertTrue(is_staging_supabase_url(STAGING_SUPABASE_URL))
        self.assertTrue(is_staging_supabase_url(f"{STAGING_SUPABASE_URL}/"))
        self.assertFalse(is_staging_supabase_url("https://production.example.supabase.co"))
        self.assertFalse(is_staging_supabase_url(None))

    def test_demo_pickup_area_determines_zone_and_rejects_unknown_areas(self):
        self.assertEqual(
            {
                area: get_demo_zone_for_area(area)
                for area in DEMO_AREA_TO_ZONE
            },
            {
                "Jababeka I": "Jababeka I",
                "Jababeka II": "Jababeka II",
                "Jababeka III": "Jababeka III",
            },
        )
        with self.assertRaisesRegex(ValueError, "Unknown demo pickup area"):
            get_demo_zone_for_area("Unknown area")

    def test_demo_config_uses_environment_before_streamlit_secrets(self):
        self.assertEqual(
            get_demo_config_value(
                "SUPABASE_URL",
                {"SUPABASE_URL": "local-url"},
                {"SUPABASE_URL": "cloud-url"},
            ),
            "local-url",
        )
        self.assertEqual(
            get_demo_config_value(
                "SUPABASE_URL",
                {},
                {"SUPABASE_URL": "cloud-url"},
            ),
            "cloud-url",
        )
        self.assertEqual(get_demo_config_value("SUPABASE_URL", {}, {}), "")

    def test_client_uses_publishable_key_and_staff_jwt(self):
        with (
            patch.dict(
                os.environ,
                {
                    "SUPABASE_URL": "https://example.supabase.co",
                    "SUPABASE_PUBLISHABLE_KEY": "test-publishable-key",
                },
                clear=True,
            ),
            patch.object(dispatch_service, "create_client") as create_client,
        ):
            dispatch_service.get_supabase_client("staff-jwt")

        options = create_client.call_args.kwargs["options"]
        self.assertEqual(
            options.headers,
            {"Authorization": "Bearer staff-jwt"},
        )
        create_client.assert_called_once_with(
            "https://example.supabase.co",
            "test-publishable-key",
            options=options,
        )

    def test_admin_courier_list_only_requests_courier_profiles(self):
        client = MagicMock()
        query = client.table.return_value
        query.select.return_value = query
        query.eq.return_value = query
        query.order.return_value = query
        expected = [{"user_id": "courier-1", "name": "Demo Courier"}]
        query.execute.return_value.data = expected

        with patch.object(dispatch_service, "get_supabase_client", return_value=client):
            couriers = dispatch_service.get_courier_staff("staff-jwt")

        self.assertEqual(couriers, expected)
        client.table.assert_called_once_with("users")
        query.select.assert_called_once_with("user_id, name, phone_number")
        query.eq.assert_called_once_with("role", "Courier")

    def test_admin_workflow_orders_are_limited_to_recent_records(self):
        client = MagicMock()
        query = client.table.return_value
        query.select.return_value = query
        query.order.return_value = query
        query.limit.return_value = query
        expected = [{"order_id": "order-1", "status": "Processing"}]
        query.execute.return_value.data = expected

        with patch.object(dispatch_service, "get_supabase_client", return_value=client):
            orders = dispatch_service.get_admin_workflow_orders("staff-jwt")

        self.assertEqual(orders, expected)
        client.table.assert_called_once_with("orders")
        query.order.assert_called_once_with("created_at", desc=True)
        query.limit.assert_called_once_with(50)

    def test_unassigned_task_query_filters_pending_tasks_without_courier(self):
        client = MagicMock()
        query = client.table.return_value
        query.select.return_value = query
        query.eq.return_value = query
        query.is_.return_value = query
        query.order.return_value = query
        expected = [{"task_id": "task-1"}]
        query.execute.return_value.data = expected

        with patch.object(dispatch_service, "get_supabase_client", return_value=client):
            tasks = dispatch_service.get_unassigned_courier_tasks(
                "staff-jwt",
                "2026-12-07",
            )

        self.assertEqual(tasks, expected)
        client.table.assert_called_once_with("courier_tasks")
        query.select.assert_called_once_with(
            "task_id, order_id, task_type, priority_rank, shift_date, "
            "orders(order_code, customer_name, zone_area, service_type, status)"
        )
        query.eq.assert_any_call("shift_date", "2026-12-07")
        query.eq.assert_any_call("status", "PENDING")
        query.is_.assert_called_once_with("courier_id", "null")

    def test_express_is_available_until_five_pm_jakarta_time(self):
        before_cutoff = datetime(
            2026,
            12,
            7,
            17,
            0,
            tzinfo=JAKARTA_TIMEZONE,
        )
        _validate_service_request(
            "Express",
            "COURIER_PICKUP",
            "COURIER_DELIVERY",
            before_cutoff,
        )

        after_cutoff = before_cutoff.replace(hour=17, minute=1)
        with self.assertRaisesRegex(ValueError, "17:00 WIB"):
            _validate_service_request(
                "Express",
                "COURIER_PICKUP",
                "COURIER_DELIVERY",
                after_cutoff,
            )

    def test_route_groups_by_zone_and_prioritizes_tasks_within_zone(self):
        tasks = [
            {
                "task_id": "later",
                "task_type": "DELIVERY",
                "priority_rank": 3,
                "orders": {"zone_area": "Jababeka II", "order_code": "VL-0250"},
            },
            {
                "task_id": "regular",
                "task_type": "PICKUP",
                "priority_rank": 3,
                "orders": {"zone_area": "Jababeka I", "order_code": "VL-0251"},
            },
            {
                "task_id": "express",
                "task_type": "DELIVERY",
                "priority_rank": 1,
                "orders": [
                    {"zone_area": "Jababeka I", "order_code": "VL-0249"},
                ],
            },
        ]

        route = group_tasks_by_zone(tasks)

        self.assertEqual(
            [zone["zone_area"] for zone in route],
            ["Jababeka I", "Jababeka II"],
        )
        self.assertEqual(
            [task["task_id"] for task in route[0]["tasks"]],
            ["express", "regular"],
        )

    def test_whatsapp_template_includes_proof_image_header(self):
        payload = _build_whatsapp_template_payload(
            "08123456789",
            "Budi",
            "VL-0249",
            "Delivered",
            "valient_order_proof",
            "id",
            "https://example.supabase.co/private-proof",
        )

        self.assertEqual(payload["to"], "628123456789")
        self.assertEqual(payload["template"]["name"], "valient_order_proof")
        self.assertEqual(
            payload["template"]["components"][0]["parameters"][0]["image"]["link"],
            "https://example.supabase.co/private-proof",
        )

    def test_manual_whatsapp_link_formats_indonesian_phone(self):
        link = generate_whatsapp_customer_link(
            "08123456789",
            "Budi",
            "VL-0249",
            "On the way to pickup",
        )

        self.assertTrue(link.startswith("https://wa.me/628123456789?text="))
        self.assertIn("VL-0249", link)
        self.assertIn("Kurir%20sedang%20menuju", link)

    def test_manual_whatsapp_link_rejects_unknown_status(self):
        with self.assertRaises(ValueError):
            generate_whatsapp_customer_link(
                "08123456789",
                "Budi",
                "VL-0249",
                "Unknown",
            )

    def test_proof_status_requires_a_photo_before_database_update(self):
        with self.assertRaisesRegex(ValueError, "proof photo is required"):
            dispatch_service.update_delivery_progress(
                "staff-jwt",
                "order-id",
                "task-id",
                "Delivered",
            )


if __name__ == "__main__":
    unittest.main()
