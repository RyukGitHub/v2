import unittest

from ubb.func.stripe_checkout import (
    build_verify_challenge_form,
    extract_passive_captcha,
    _challenge_sitekey,
    _expected_amount_from_init,
    _intent_challenge_context,
)


class PassiveCaptchaExtractTests(unittest.TestCase):
    def test_elements_session_passive_captcha(self):
        init = {
            "elements_session": {
                "passive_captcha": {
                    "sitekey": "11111111-2222-3333-4444-555555555555",
                    "rqdata": "abc123",
                }
            }
        }
        sitekey, rqdata = extract_passive_captcha(init)
        self.assertEqual(sitekey, "11111111-2222-3333-4444-555555555555")
        self.assertEqual(rqdata, "abc123")

    def test_top_level_passive_captcha(self):
        init = {"passive_captcha": {"sitekey": "aaaa", "rqdata": ""}}
        sitekey, rqdata = extract_passive_captcha(init)
        self.assertEqual(sitekey, "aaaa")
        self.assertIsNone(rqdata)

    def test_challenge_sitekey_from_next_action(self):
        pi = {
            "next_action": {
                "use_stripe_sdk": {"stripe_js_site_key": "bbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"}
            }
        }
        self.assertEqual(
            _challenge_sitekey(pi, "fallback"),
            "bbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
        )

    def test_intent_challenge_context_stripe_js(self):
        pi = {
            "next_action": {
                "use_stripe_sdk": {
                    "type": "intent_confirmation_challenge",
                    "stripe_js": {
                        "site_key": "cccc-cccc-cccc-cccc-cccccccccccc",
                        "rqdata": "rqdata_blob",
                        "verification_url": "/v1/payment_intents/pi_x/verify_challenge",
                    },
                }
            }
        }
        sk, rd, url = _intent_challenge_context(pi)
        self.assertEqual(sk, "cccc-cccc-cccc-cccc-cccccccccccc")
        self.assertEqual(rd, "rqdata_blob")
        self.assertEqual(url, "/v1/payment_intents/pi_x/verify_challenge")

    def test_verify_challenge_form_fields(self):
        form = build_verify_challenge_form(
            client_secret="pi_secret",
            pk="pk_live_x",
            challenge_token="P1_token",
        )
        self.assertEqual(form["challenge_response_token"], "P1_token")
        self.assertEqual(form["captcha_vendor_name"], "hcaptcha")
        self.assertNotIn("captcha_response", form)
        self.assertNotIn("expected_amount", form)


class ExpectedAmountTests(unittest.TestCase):
    def test_uses_total_summary(self):
        self.assertEqual(
            _expected_amount_from_init({"total_summary": {"total": 2000}}),
            2000,
        )

    def test_adaptive_pricing_local_currency(self):
        init = {
            "adaptive_pricing_info": {
                "active_presentment_currency": "inr",
                "integration_currency": "usd",
                "local_currency_options": [{"currency": "inr", "amount": 193221}],
            },
            "total_summary": {"total": 2000},
        }
        self.assertEqual(_expected_amount_from_init(init), 193221)

    def test_fallback_default(self):
        self.assertEqual(_expected_amount_from_init({}), 2000)


if __name__ == "__main__":
    unittest.main()