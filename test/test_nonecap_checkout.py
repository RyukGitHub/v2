import unittest

from ubb.func.stripe_checkout import extract_passive_captcha, _challenge_sitekey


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


if __name__ == "__main__":
    unittest.main()