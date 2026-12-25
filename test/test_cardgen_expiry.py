import unittest
from datetime import datetime

from ubb.func.card_generate import generate_valid_cards


class CardGenExpiryTests(unittest.TestCase):
    def test_generated_expiry_is_never_in_the_past(self):
        now = datetime.utcnow()
        cards = generate_valid_cards(
            "4111xxxxxxxxxxxx",
            quantity=200,
            auto_generate_month=True,
            auto_generate_year=True,
            auto_generate_cvv=True,
        )
        self.assertEqual(len(cards), 200)
        for line in cards:
            pan, mm, yy, _cvc = line.split("|")
            month, year = int(mm), int(yy)
            self.assertTrue(1 <= month <= 12, f"bad month in {line}")
            self.assertGreaterEqual(
                (year, month),
                (now.year, now.month),
                f"expired date generated: {line}",
            )


if __name__ == "__main__":
    unittest.main()
