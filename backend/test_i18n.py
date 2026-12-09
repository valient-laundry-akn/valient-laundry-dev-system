import re
import unittest

from backend.i18n import DEFAULT_LANG, LANGS, STRINGS, translate


def _placeholders(text: str) -> set[str]:
    return set(re.findall(r"{(\w+)}", text))


class TestTranslations(unittest.TestCase):
    def test_both_languages_have_the_same_keys(self):
        self.assertEqual(set(STRINGS["id"]), set(STRINGS["en"]))

    def test_placeholders_match_between_languages(self):
        for key, text in STRINGS[DEFAULT_LANG].items():
            self.assertEqual(
                _placeholders(text),
                _placeholders(STRINGS["en"][key]),
                f"placeholder mismatch for '{key}'",
            )

    def test_every_status_service_and_method_has_a_label(self):
        wanted = [
            "status_Awaiting pickup", "status_Awaiting drop-off",
            "status_On the way to pickup", "status_Picked up", "status_At branch",
            "status_Processing", "status_Ready for delivery",
            "status_On the way to customer", "status_Delivered",
            "service_Express", "service_Regular", "service_Next Day",
            "task_PICKUP", "task_DELIVERY",
            "pickup_COURIER_PICKUP", "pickup_CUSTOMER_DROPOFF",
            "return_COURIER_DELIVERY", "return_CUSTOMER_PICKUP",
        ]
        for lang in LANGS:
            for key in wanted:
                self.assertIn(key, STRINGS[lang])

    def test_translate_formats_values_and_falls_back_to_the_key(self):
        self.assertEqual(
            translate("en", "order_updated", code="VL-1"), "Order VL-1 updated."
        )
        self.assertEqual(
            translate("id", "order_updated", code="VL-1"),
            "Pesanan VL-1 berhasil diperbarui.",
        )
        self.assertEqual(translate("en", "no_such_key"), "no_such_key")


if __name__ == "__main__":
    unittest.main()
