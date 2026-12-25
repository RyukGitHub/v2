import unittest

from ubb.func.stripe import resolve_outcome


class StripeOutcomeTests(unittest.TestCase):
    def test_declined_without_cvc_signal(self):
        msg = "There was an error processing your payment: Your card was declined."
        self.assertEqual(resolve_outcome(msg), "declined")

    def test_ccn_from_cvc_check_fail(self):
        msg = "There was an error processing your payment: Your card was declined."
        self.assertEqual(resolve_outcome(msg, cvc_check="fail"), "ccn")

    def test_ccn_from_security_code_text(self):
        self.assertEqual(
            resolve_outcome("Your card's security code is incorrect."),
            "ccn",
        )

    def test_ccn_from_token_error_code(self):
        self.assertEqual(
            resolve_outcome("", token_error_code="incorrect_cvc"),
            "ccn",
        )

    def test_live_wins_over_cvc_fail_text(self):
        self.assertEqual(
            resolve_outcome('{"success": true, "msg": "payment successful"}', cvc_check="fail"),
            "live",
        )


if __name__ == "__main__":
    unittest.main()