import unittest

from ubb.func.stripe import (
    _build_charge_payload,
    _charge_retries,
    _is_bot_block,
    _normalize_expiry,
    _token_error_implies_ccn,
    resolve_outcome,
)


class StripeOutcomeTests(unittest.TestCase):
    def test_normalize_four_digit_year(self):
        self.assertEqual(_normalize_expiry("08", "2027"), ("8", "27"))

    def test_bodhi_charge_payload(self):
        payload = _build_charge_payload(
            "https://bodhicitta-vihara.com/wp-admin/admin-ajax.php",
            {"name": "a+b", "email": "a@b.com"},
            "tok_123",
            1,
        )
        self.assertEqual(payload["formName"], "Donation")
        self.assertEqual(payload["isCustom"], 1)
        self.assertEqual(payload["formRedirectPostID"], 1556)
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

    def test_imunify360_block_is_detected(self):
        body = '{"message": "Access denied by Imunify360 bot-protection. IPs used for automation should be whitelisted"}'
        self.assertTrue(_is_bot_block(403, body))

    def test_non_403_is_not_bot_block(self):
        self.assertFalse(_is_bot_block(200, "Access denied by Imunify360 bot-protection"))

    def test_plain_decline_is_not_bot_block(self):
        self.assertFalse(_is_bot_block(403, "Your card was declined."))

    def test_charge_retries_default(self):
        self.assertEqual(_charge_retries(), 3)

    def test_ccn_from_embedded_decline_code(self):
        body = '{"success":false,"msg":"declined","decline_code":"incorrect_cvc"}'
        self.assertEqual(resolve_outcome(body), "ccn")

    def test_ccn_from_token_decline_code_on_card_declined(self):
        err = {"code": "card_declined", "decline_code": "incorrect_cvc", "message": "declined"}
        self.assertTrue(_token_error_implies_ccn(err))
        self.assertEqual(
            resolve_outcome("", token_decline_code="incorrect_cvc"),
            "ccn",
        )

    def test_wp_full_pay_security_code_message(self):
        self.assertEqual(
            resolve_outcome("Your card's security code is incorrect."),
            "ccn",
        )

    def test_bodhi_generic_decline_classified_ccn(self):
        msg = "There was an error processing your payment: Your card was declined."
        self.assertEqual(
            resolve_outcome(
                msg,
                cvc_check="unchecked",
                charge_message=msg,
                legacy_generic_ccn=True,
            ),
            "ccn",
        )

    def test_generic_decline_with_cvc_pass_stays_declined(self):
        msg = "There was an error processing your payment: Your card was declined."
        self.assertEqual(
            resolve_outcome(
                msg,
                cvc_check="pass",
                charge_message=msg,
                legacy_generic_ccn=True,
            ),
            "declined",
        )

    def test_legacy_ccn_off_keeps_declined(self):
        msg = "There was an error processing your payment: Your card was declined."
        self.assertEqual(
            resolve_outcome(msg, cvc_check="unchecked", charge_message=msg, legacy_generic_ccn=False),
            "declined",
        )


if __name__ == "__main__":
    unittest.main()