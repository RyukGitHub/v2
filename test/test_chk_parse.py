import unittest

from ubb.func.cardparse import MAX_CARDS, extract_cards


class ExtractCardsTests(unittest.TestCase):
    def test_single_card(self):
        self.assertEqual(
            extract_cards("4111111111111111|12|2027|123"),
            [("4111111111111111", "12", "2027", "123")],
        )

    def test_ten_variations_one_per_line(self):
        lines = "\n".join(f"411111111111111{i}|12|2027|12{i}" for i in range(10))
        cards = extract_cards(lines)
        self.assertEqual(len(cards), 10)
        self.assertEqual(cards[0], ("4111111111111110", "12", "2027", "120"))

    def test_caps_at_max_cards(self):
        lines = "\n".join("4111111111111111|12|2027|123" for _ in range(25))
        self.assertEqual(len(extract_cards(lines)), MAX_CARDS)

    def test_ignores_lines_without_four_fields(self):
        body = "random header\n4111111111111111|12|2027|123\n\nnot a card"
        self.assertEqual(
            extract_cards(body),
            [("4111111111111111", "12", "2027", "123")],
        )

    def test_empty_returns_nothing(self):
        self.assertEqual(extract_cards(""), [])


if __name__ == "__main__":
    unittest.main()
