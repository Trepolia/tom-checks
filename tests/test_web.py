"""Unit tests for the website TLS check (no network access)."""

from __future__ import annotations

import ssl
import unittest
from datetime import datetime, timedelta, timezone

from checks import web

NOW = datetime(2026, 12, 14, tzinfo=timezone.utc)


def _fake(version: str, days: int):
    return lambda host, port, timeout: (version, NOW + timedelta(days=days))


class TestSiteTls(unittest.TestCase):
    def test_valid_tls13_passes_without_host_in_summary(self) -> None:
        res = web.check_site_tls("example.org", fetch=_fake("TLSv1.3", 60), now=NOW)
        self.assertEqual(res.status, "pass")
        self.assertNotIn("example.org", res.summary)

    def test_expiring_certificate_fails(self) -> None:
        res = web.check_site_tls("example.org", min_days_valid=14, fetch=_fake("TLSv1.3", 5), now=NOW)
        self.assertEqual(res.status, "fail")

    def test_old_tls_fails(self) -> None:
        res = web.check_site_tls("example.org", fetch=_fake("TLSv1.1", 60), now=NOW)
        self.assertEqual(res.status, "fail")

    def test_untrusted_certificate_fails(self) -> None:
        def boom(host, port, timeout):
            raise ssl.SSLCertVerificationError("self-signed")
        res = web.check_site_tls("example.org", fetch=boom, now=NOW)
        self.assertEqual(res.status, "fail")

    def test_missing_host_is_error(self) -> None:
        import os
        old = os.environ.pop(web.SITE_HOST_ENV, None)
        try:
            res = web.check_site_tls(None, fetch=_fake("TLSv1.3", 60), now=NOW)
        finally:
            if old is not None:
                os.environ[web.SITE_HOST_ENV] = old
        self.assertEqual(res.status, "error")


if __name__ == "__main__":
    unittest.main()
