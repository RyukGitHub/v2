import os
import unittest

from ubb.func import http


class ProxyRoutingTests(unittest.TestCase):
    def setUp(self):
        self._saved = {
            k: os.environ.get(k)
            for k in ("PROXY_URL", "STRIPE_PROXY_URL", "STRIPE_PROXY_ALL")
        }
        for k in self._saved:
            os.environ.pop(k, None)

    def tearDown(self):
        for k, v in self._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def test_no_proxy_by_default(self):
        self.assertIsNone(http._proxy_for("https://bodhicitta-vihara.com/wp-admin/admin-ajax.php"))

    def test_proxy_skips_stripe_hosts(self):
        os.environ["PROXY_URL"] = "http://u:p@host:12321"
        self.assertIsNone(http._proxy_for("https://api.stripe.com/v1/tokens"))
        self.assertIsNone(http._proxy_for("https://m.stripe.com/6"))

    def test_proxy_used_for_charge(self):
        os.environ["PROXY_URL"] = "http://u:p@host:12321"
        self.assertEqual(
            http._proxy_for("https://bodhicitta-vihara.com/wp-admin/admin-ajax.php"),
            "http://u:p@host:12321",
        )

    def test_stripe_proxy_all_override(self):
        os.environ["PROXY_URL"] = "http://u:p@host:12321"
        os.environ["STRIPE_PROXY_ALL"] = "1"
        self.assertEqual(
            http._proxy_for("https://api.stripe.com/v1/tokens"),
            "http://u:p@host:12321",
        )


if __name__ == "__main__":
    unittest.main()
