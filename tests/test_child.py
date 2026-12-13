from entities import Child
from datetime import date
import unittest
from unittest.mock import patch


class TestChild(unittest.TestCase):
    def setUp(self):
        self.child = Child(name='Aiden Chan', date_of_birth=date(2023, 7, 26))

    def test_modify_date_of_birth(self):
        self.child.modify_date_of_birth(date(2023, 8, 26))
        self.assertEqual(self.child.date_of_birth, date(2023, 8, 26))

    def test_add_infant(self):
        self.child.add_infant(classroom='INFANT1', start_date=date(2024, 8, 6), transition_date=date(2025, 1, 6))
        self.assertEqual(self.child.infant, 
                         {"classroom": 'INFANT1', "start_date": date(2024, 8, 6), "transition_date": date(2025, 1, 6)})
        
    def test_compute_age_in_months(self):
        age_in_month1 = self.child.compute_age_in_months(date(2024, 9, 8))
        age_in_month2 = self.child.compute_age_in_months(date(2024, 9, 26))
        age_in_month3 = self.child.compute_age_in_months(date(2024, 9, 29))
        
        self.assertEqual(age_in_month1, 13)
        self.assertEqual(age_in_month2, 14)
        self.assertEqual(age_in_month3, 14)


    def test_child_identity_is_unique_and_can_be_restored(self):
        other = Child(self.child.name, self.child.date_of_birth)
        self.assertNotEqual(self.child.child_id, other.child_id)
        restored = Child(self.child.name, self.child.date_of_birth,
                         child_id=self.child.child_id)
        self.assertEqual(restored.child_id, self.child.child_id)

    def test_direct_entry_and_unknown_future_dates(self):
        self.child.add_toddler('TODDLER1', date(2025, 1, 6))
        self.assertIsNone(self.child.toddler['transition_date'])
        self.assertIsNone(self.child.departure_date)
        self.assertEqual(self.child.validate_journey(), [])
        self.child.add_preschool('PRESCHOOL1', None)
        self.assertEqual(self.child.validate_journey(), [])

    def test_valid_complete_journey(self):
        self.child.add_infant('INFANT1', date(2024, 1, 1), date(2025, 1, 6))
        self.child.add_toddler('TODDLER1', date(2025, 1, 6), date(2026, 1, 5))
        self.child.add_preschool('PRESCHOOL1', date(2026, 1, 5))
        self.child.modify_departure_date(date(2028, 7, 25))
        self.assertEqual(self.child.validate_journey(), [])

    def test_departure_can_be_corrected_cleared_or_on_entry_day(self):
        self.child.add_toddler('TODDLER1', date(2025, 1, 6))
        self.child.modify_departure_date(date(2025, 1, 6))
        self.assertEqual(self.child.validate_journey(), [])
        self.child.modify_departure_date(None)
        self.assertIsNone(self.child.departure_date)
        self.assertEqual(self.child.validate_journey(), [])

    def test_early_departure_can_precede_a_forecast_transition(self):
        self.child.add_infant('INFANT1', date(2024, 1, 1), date(2025, 1, 6))
        self.child.modify_departure_date(date(2024, 6, 30))
        self.assertEqual(self.child.validate_journey(), [])

    def test_dates_before_birth_are_reported(self):
        self.child.add_infant('INFANT1', date(2023, 1, 1), date(2023, 2, 6))
        self.child.modify_departure_date(date(2023, 3, 1))
        self.assertEqual(len(self.child.validate_journey()), 3)

    def test_transition_must_follow_entry(self):
        for transition in (date(2024, 1, 1), date(2023, 12, 31)):
            with self.subTest(transition=transition):
                self.child.add_infant('INFANT1', date(2024, 1, 1), transition)
                self.assertTrue(self.child.validate_journey())

    def test_transition_must_equal_next_entry(self):
        self.child.add_infant('INFANT1', date(2024, 1, 1), date(2025, 1, 6))
        for next_start in (date(2024, 12, 31), date(2025, 1, 2)):
            with self.subTest(next_start=next_start):
                self.child.add_toddler('TODDLER1', next_start)
                self.assertTrue(self.child.validate_journey())

    def test_levels_must_follow_chronological_order(self):
        self.child.add_infant('INFANT1', date(2025, 1, 6))
        self.child.add_preschool('PRESCHOOL1', date(2024, 1, 1))
        self.assertTrue(self.child.validate_journey())

    def test_entry_after_departure_is_reported(self):
        self.child.modify_departure_date(date(2024, 12, 31))
        self.child.add_toddler('TODDLER1', date(2025, 1, 6))
        self.assertTrue(self.child.validate_journey())

    def test_validation_reports_errors_without_changing_data(self):
        self.child.add_infant('INFANT1', date(2023, 1, 1))
        before = self.child.infant.copy()
        errors = self.child.validate_journey()
        self.assertTrue(errors)
        self.assertEqual(self.child.infant, before)
        self.child.modify_date_of_birth(date(2022, 1, 1))
        self.assertEqual(self.child.validate_journey(), [])


    def test_transition_weekday_rules_for_both_levels(self):
        monday = date(2025, 1, 6)
        tuesday = date(2025, 1, 7)
        cases = [
            (monday, set(), True),
            (monday, {monday}, False),
            (tuesday, set(), False),
            (tuesday, {monday}, True),
            (tuesday, {monday, tuesday}, False),
            (tuesday, {tuesday}, False),
            (date(2025, 1, 8), {monday}, False),
            (date(2025, 1, 9), set(), False),
            (date(2025, 1, 10), set(), False),
            (date(2025, 1, 11), set(), False),
            (date(2025, 1, 12), set(), False),
        ]
        for level in ('infant', 'toddler'):
            for transition, holidays, valid in cases:
                with self.subTest(level=level, transition=transition, holidays=holidays):
                    child = Child('Example', date(2023, 1, 1))
                    assign = getattr(child, 'add_' + level)
                    assign(level.upper() + '1', date(2024, 1, 1), transition)
                    with patch('entities.child.HOLIDAYS', holidays):
                        self.assertEqual(child.validate_journey() == [], valid)
                    self.assertEqual(getattr(child, level)['transition_date'], transition)

    def test_transition_and_next_entry_on_tuesday_after_holiday(self):
        self.child.add_infant('INFANT1', date(2024, 1, 1), date(2024, 1, 2))
        self.child.add_toddler('TODDLER1', date(2024, 1, 2))
        with patch('entities.child.HOLIDAYS', {date(2024, 1, 1)}):
            self.assertEqual(self.child.validate_journey(), [])

    def test_initial_entry_and_departure_are_not_transitions(self):
        self.child.add_preschool('PRESCHOOL1', date(2026, 1, 7))
        self.child.modify_departure_date(date(2026, 1, 9))
        self.assertEqual(self.child.validate_journey(), [])


if __name__ == '__main__':
    unittest.main()