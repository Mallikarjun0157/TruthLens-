from urllib.parse import urlparse
import ipaddress
import socket


def _is_public_ip(value: str) -> bool:
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    return not (
        ip.is_private or ip.is_loopback or ip.is_link_local
        or ip.is_reserved or ip.is_multicast or ip.is_unspecified
    )


def is_safe_url(url: str) -> bool:
    """Reject non-HTTP URLs, credentials, local hosts and any DNS result that is non-public."""
    if not url or not isinstance(url, str) or len(url) > 2048:
        return False
    try:
        parsed = urlparse(url.strip())
        if parsed.scheme.lower() not in {"http", "https"}:
            return False
        if not parsed.hostname or parsed.username is not None or parsed.password is not None:
            return False
        hostname = parsed.hostname.rstrip(".").lower()
        if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith(".localhost"):
            return False
        try:
            ipaddress.ip_address(hostname)
            return _is_public_ip(hostname)
        except ValueError:
            pass

        # Fail closed on DNS errors and reject the hostname if ANY resolved address is unsafe.
        results = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
        addresses = {item[4][0] for item in results}
        return bool(addresses) and all(_is_public_ip(address) for address in addresses)
    except (ValueError, OSError, socket.gaierror, socket.herror):
        return False


def sanitize_text(text: str) -> str:
    if not text:
        return ""
    return str(text).strip()
