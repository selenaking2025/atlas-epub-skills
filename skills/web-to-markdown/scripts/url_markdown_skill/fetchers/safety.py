from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse


PRIVATE_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}


def validate_fetch_url(url: str, allow_private_net: bool = False, allow_file_urls: bool = False) -> None:
    parsed = urlparse(url)
    if parsed.scheme == "file":
        if not allow_file_urls:
            raise ValueError("file:// URLs are disabled unless --allow-file-urls is set")
        return
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"Unsupported URL scheme: {parsed.scheme!r}")
    host = parsed.hostname or ""
    if not host:
        raise ValueError("URL must include a hostname")
    if allow_private_net:
        return
    if host.lower() in PRIVATE_HOSTS:
        raise ValueError("Private or localhost URLs are blocked by default; pass --allow-private-net to override")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
            raise ValueError("Private-network URLs are blocked by default; pass --allow-private-net to override")
        return
    except ValueError as exc:
        # If host looked like an IP and failed safety, re-raise. Otherwise resolve hostname.
        if any(ch.isdigit() for ch in host) and ":" in host or host.replace(".", "").isdigit():
            raise
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        # Let the HTTP request surface the actual network failure.
        return
    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            continue
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
            raise ValueError("Resolved host points to a private network; pass --allow-private-net to override")
