import os
import unittest

from ubb.func import http


class ProxyRoutingTests(unittest.TestCase):
    def setUp(self):
        self._saved = {
            k: os.environ.get(k)
            for k in (
            "PROXY_URL",
            "STRIPE_PROXY_URL",
            "STRIPE_PROXY_ALL",
            "STRIPE_TOKEN_VIA_PROXY",
            "PROXY_SESSION_MODE",
            "RIMEPROXIES_COUNTRY",
            "RIMEPROXIES_SESSION_TIME",
        )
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

    def test_session_pins_exit_ip(self):
        os.environ["PROXY_URL"] = "http://u:p@host:12321"
        self.assertEqual(
            http._proxy_for(
                "https://bodhicitta-vihara.com/wp-admin/admin-ajax.php",
                session="abc123",
            ),
            "http://u:p_session-abc123@host:12321",
        )

    def test_distinct_sessions_yield_distinct_proxies(self):
        os.environ["PROXY_URL"] = "http://u:p@host:12321"
        url = "https://bodhicitta-vihara.com/wp-admin/admin-ajax.php"
        self.assertNotEqual(
            http._proxy_for(url, session="one"),
            http._proxy_for(url, session="two"),
        )

    def test_session_without_credentials_is_noop(self):
        self.assertEqual(http._inject_session("http://host:12321", "abc"), "http://host:12321")

    def test_empty_session_is_noop(self):
        self.assertEqual(http._inject_session("http://u:p@host:12321", None), "http://u:p@host:12321")

    def test_brightdata_session_in_username(self):
        os.environ["PROXY_SESSION_MODE"] = "brightdata"
        self.assertEqual(
            http._inject_session("http://brd-customer-c1-zone-res:pw@brd.superproxy.io:22225", "abc"),
            "http://brd-customer-c1-zone-res-session-abc:pw@brd.superproxy.io:22225",
        )

    def test_oxylabs_session_in_username(self):
        os.environ["PROXY_SESSION_MODE"] = "oxylabs"
        self.assertEqual(
            http._inject_session("http://customer-user-cc-US:pw@pr.oxylabs.io:7777", "abc"),
            "http://customer-user-cc-US-sessid-abc:pw@pr.oxylabs.io:7777",
        )

    def test_session_mode_off_disables_injection(self):
        os.environ["PROXY_SESSION_MODE"] = "off"
        self.assertEqual(
            http._inject_session("http://u:p@host:12321", "abc"),
            "http://u:p@host:12321",
        )

    def test_token_via_proxy_routes_stripe(self):
        os.environ["PROXY_URL"] = "http://u:p@host:12321"
        os.environ["STRIPE_TOKEN_VIA_PROXY"] = "1"
        self.assertEqual(
            http._proxy_for("https://api.stripe.com/v1/tokens"),
            "http://u:p@host:12321",
        )

    def test_trueproxies_sticky_strips_rotate(self):
        os.environ["PROXY_SESSION_MODE"] = "trueproxies"
        out = http._inject_session("http://kojdpukr7i0w-rotate:secret@gw.tprx.io:8080", "card01")
        self.assertIn("kojdpukr7i0w-session-card01-lifetime-600", out)
        self.assertNotIn("-rotate", out.split("@", 1)[0])

    def test_rimeproxies_sticky_country_session(self):
        os.environ["PROXY_SESSION_MODE"] = "rimeproxies"
        out = http._inject_session(
            "http://7ol643km1o:pw@budget.gw.rimeproxies.com:6969",
            "abc123def456",
        )
        self.assertIn(
            "7ol643km1o-country-us-session-abc123def456-time-600",
            out.split("@", 1)[0],
        )

    def test_rimeproxies_residential_host(self):
        os.environ["PROXY_SESSION_MODE"] = "rimeproxies"
        os.environ["RIMEPROXIES_SESSION_TIME"] = "1800"
        out = http._inject_session(
            "http://resuser:pw@geo.gw.rimeproxies.com:8080",
            "cardabc123",
        )
        self.assertIn(
            "resuser-country-us-session-cardabc123-time-1800",
            out.split("@", 1)[0],
        )
        self.assertTrue(out.endswith("@geo.gw.rimeproxies.com:8080"))

    def test_rimeproxies_session_time_clamped(self):
        os.environ["PROXY_SESSION_MODE"] = "rimeproxies"
        os.environ["RIMEPROXIES_SESSION_TIME"] = "999999"
        out = http._inject_session("http://u:pw@geo.gw.rimeproxies.com:8080", "xyz")
        self.assertIn("-time-600", out)


if __name__ == "__main__":
    unittest.main()
