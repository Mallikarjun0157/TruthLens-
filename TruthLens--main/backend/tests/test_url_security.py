import unittest
from unittest.mock import patch

from utils.security import is_safe_url


class URLSecurityTests(unittest.TestCase):
    def test_rejects_non_http_scheme(self):
        self.assertFalse(is_safe_url("file:///etc/passwd"))

    def test_rejects_embedded_credentials(self):
        self.assertFalse(is_safe_url("https://user:pass@example.com/"))

    def test_rejects_localhost(self):
        self.assertFalse(is_safe_url("http://localhost/"))

    @patch("utils.security.socket.getaddrinfo")
    def test_rejects_domain_resolving_to_private_ip(self, getaddrinfo):
        getaddrinfo.return_value = [(None, None, None, None, ("10.0.0.5", 443))]
        self.assertFalse(is_safe_url("https://example.test/"))

    @patch("utils.security.socket.getaddrinfo")
    def test_allows_public_ip_resolution(self, getaddrinfo):
        getaddrinfo.return_value = [(None, None, None, None, ("93.184.216.34", 443))]
        self.assertTrue(is_safe_url("https://example.test/"))

    @patch("utils.security.socket.getaddrinfo", side_effect=OSError("DNS failed"))
    def test_fails_closed_when_dns_fails(self, _getaddrinfo):
        self.assertFalse(is_safe_url("https://example.test/"))


if __name__ == "__main__":
    unittest.main()
