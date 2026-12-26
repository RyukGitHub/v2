import unittest

from ubb.func.proxy_probe import ProbeLine, _stripe_api_ok, format_probe_report


class ProxyProbeTests(unittest.TestCase):
    def test_stripe_api_tunnel_401(self):
        self.assertTrue(_stripe_api_ok(401, '{"error":{"type":"invalid_request_error"}}'))

    def test_stripe_api_proxy_403(self):
        self.assertFalse(_stripe_api_ok(403, "403 Forbidden from proxy after CONNECT"))

    def test_format_report(self):
        text = format_probe_report(
            [ProbeLine("Exit IP (proxy)", True, "HTTP 200 · 1.2.3.4"), ProbeLine("x", False, "fail")]
        )
        self.assertIn("Proxy probe", text)
        self.assertIn("✅", text)
        self.assertIn("❌", text)


if __name__ == "__main__":
    unittest.main()