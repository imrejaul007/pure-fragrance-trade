import unittest
from price_observation import money

class ObservationMoneyTest(unittest.TestCase):
    def test_exact_and_approximate_usd(self):
        self.assertEqual(money("$1,234.50",allow_approx=False),123450)
        self.assertEqual(money("≈$1.39"),139)
        self.assertEqual(money("$2"),200)
    def test_invalid_numeric_inputs_fail_closed(self):
        for value in ("", "$0", "$-1", "$1.001", "$1,2", "1.50", "€1.50", "$NaN", "$1e5", "$$1", "$99999999999999999999",None):
            with self.subTest(value=value),self.assertRaises(ValueError):money(value)
        with self.assertRaises(ValueError):money("≈$1.39",allow_approx=False)
