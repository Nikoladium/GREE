import unittest
from datetime import date

from services import reservation_rules


class ApprovalRulesTest(unittest.TestCase):
    TODAY = date(2026, 7, 11)  # Sabado

    def test_window_starts_on_previous_monday(self):
        self.assertEqual(
            reservation_rules.earliest_allowed_date(self.TODAY),
            date(2026, 6, 29),
        )
        self.assertFalse(
            reservation_rules.is_outside_time_window(
                date(2026, 6, 29),
                self.TODAY,
            )
        )
        self.assertTrue(
            reservation_rules.is_outside_time_window(
                date(2026, 6, 28),
                self.TODAY,
            )
        )

    def test_cafeteria_can_create_yesterday_without_approval(self):
        self.assertFalse(
            reservation_rules.requires_financial_approval(
                date(2026, 7, 10),
                "10:00",
                "admin_cafeteria",
                "creacion",
                today=self.TODAY,
            )
        )
        self.assertTrue(
            reservation_rules.requires_financial_approval(
                date(2026, 7, 10),
                "10:00",
                "admin_secretaria",
                "creacion",
                today=self.TODAY,
            )
        )

    def test_older_past_actions_require_approval_for_both_roles(self):
        for role in ("admin_cafeteria", "admin_secretaria"):
            self.assertTrue(
                reservation_rules.requires_financial_approval(
                    date(2026, 7, 9),
                    "10:00",
                    role,
                    "creacion",
                    today=self.TODAY,
                )
            )

    def test_today_requires_approval_only_after_start_time(self):
        self.assertFalse(
            reservation_rules.requires_financial_approval(
                self.TODAY,
                "10:00",
                "admin_secretaria",
                "modificacion",
                today=self.TODAY,
                current_minutes=10 * 60,
            )
        )
        self.assertTrue(
            reservation_rules.requires_financial_approval(
                self.TODAY,
                "10:00",
                "admin_secretaria",
                "modificacion",
                today=self.TODAY,
                current_minutes=10 * 60 + 1,
            )
        )

    def test_next_day_creation_depends_on_role(self):
        self.assertTrue(
            reservation_rules.requires_financial_approval(
                date(2026, 7, 12),
                "10:00",
                "admin_secretaria",
                "creacion",
                today=self.TODAY,
            )
        )
        self.assertFalse(
            reservation_rules.requires_financial_approval(
                date(2026, 7, 12),
                "10:00",
                "admin_cafeteria",
                "creacion",
                today=self.TODAY,
            )
        )
        self.assertFalse(
            reservation_rules.requires_financial_approval(
                date(2026, 7, 13),
                "10:00",
                "admin_secretaria",
                "creacion",
                today=self.TODAY,
            )
        )


if __name__ == "__main__":
    unittest.main()
