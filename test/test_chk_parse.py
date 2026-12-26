import unittest

from ubb.func.cardparse import MAX_CARDS, extract_cards, extract_checkout_session_id, prepare_st_input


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

    def test_extract_checkout_from_url(self):
        url = (
            "https://checkout.stripe.com/c/pay/cs_live_abc123XYZ#fragment"
        )
        self.assertEqual(extract_checkout_session_id(url), "cs_live_abc123XYZ")

    def test_prepare_st_strips_link_before_cards(self):
        body = (
            "https://checkout.stripe.com/g/pay/cs_live_bgQp7yR01f0r7ZS5\n"
            "4111111111111111|12|2027|123"
        )
        cs_id, cleaned = prepare_st_input(body)
        self.assertEqual(cs_id, "cs_live_bgQp7yR01f0r7ZS5")
        self.assertEqual(
            extract_cards(cleaned),
            [("4111111111111111", "12", "2027", "123")],
        )


if __name__ == "__main__":
    unittest.main()
