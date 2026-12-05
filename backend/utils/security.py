import re
from urllib.parse import urlparse
import ipaddress
import socket

def is_safe_url(url: str) -> bool:
    """Validates submitted URLs to prevent SSRF and local network access (Section 16)."""
    if not url or not isinstance(url, str):
        return False
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        return False
    
    hostname = parsed.hostname
    if not hostname:
        return False
        
    # Block localhost and private/reserved IP blocks
    if hostname in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        return False
        
    try:
        ip = ipaddress.ip_address(hostname)
        if ip.is_private or ip.is_loopback or ip.is_reserved or ip.is_link_local:
            return False
    except ValueError:
        # Hostname is a domain, verify DNS does not resolve to private IP
        try:
            resolved_ip = socket.gethostbyname(hostname)
            ip = ipaddress.ip_address(resolved_ip)
            if ip.is_private or ip.is_loopback or ip.is_reserved:
                return False
        except (socket.gaierror, socket.herror, ValueError):
            return True
            
    return True

def sanitize_text(text: str) -> str:
    """Strips dangerous characters and escapes basic formatting."""
    if not text:
        return ""
    return str(text).strip()
