import ipaddress
import re
import socket
from pathlib import Path
from urllib.parse import urlparse


ALLOWED_SCHEMES = {"http", "https"}
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def is_safe_public_url(url: str) -> tuple[bool, str]:
    """Validate that URL uses http/https and does not resolve to loopback, private, link-local, or metadata IPs."""
    try:
        parsed = urlparse(url.strip())
    except Exception:
        return False, "Invalid URL format"

    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        return False, f"Disallowed URL scheme: {parsed.scheme}"

    hostname = parsed.hostname
    if not hostname:
        return False, "Missing hostname"

    lower_host = hostname.lower()
    if lower_host in {"localhost", "127.0.0.1", "::1", "0.0.0.0", "169.254.169.254"}:
        return False, "Loopback or metadata host blocked"

    # Check if hostname is a direct IP
    try:
        ip = ipaddress.ip_address(hostname)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
            return False, f"Blocked IP address range: {ip}"
        return True, "ok"
    except ValueError:
        pass

    # Resolve hostname to IP(s) and check each
    try:
        addr_info = socket.getaddrinfo(hostname, None)
        for info in addr_info:
            ip_str = info[4][0]
            ip = ipaddress.ip_address(ip_str)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
                return False, f"Hostname resolves to blocked IP: {ip}"
    except socket.gaierror:
        # DNS resolution failed; treat as unavailable rather than SSRF bypass
        return False, "Hostname could not be resolved"
    except Exception as exc:
        return False, f"URL validation error: {exc}"

    return True, "ok"


def sanitize_filename(name: str, default: str = "export") -> str:
    """Strip unsafe path characters and return a safe single-segment filename."""
    base = Path(name).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned or default


def sanitize_csv_cell(value: object) -> str:
    """Prevent CSV formula injection by prefixing dangerous leading characters with a single quote."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in FORMULA_PREFIXES:
        return "'" + text
    return text
