"""Pin HTTPS to a validated public address, preserving TLS name verification."""

import ipaddress
import os
import socket
import time
from urllib.parse import urlsplit

import urllib3

MAX = 12 * 1024 * 1024


def fetch(url):
    u = urlsplit(url)
    host = u.hostname
    allowed = os.getenv("FILE_HOSTS", "").split(",")
    if (
        not host
        or u.scheme != "https"
        or u.port not in (443, None)
        or u.username is not None
        or (allowed[0] and host not in allowed)
    ):
        raise ValueError("Invalid file origin")
    ip = socket.getaddrinfo(host, 443, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
    if not ipaddress.ip_address(ip).is_global or ipaddress.ip_address(ip).is_multicast:
        raise ValueError("Invalid address")
    with urllib3.HTTPSConnectionPool(
        ip,
        443,
        server_hostname=host,
        assert_hostname=host,
        timeout=urllib3.Timeout(connect=4, read=10),
    ) as pool:
        with pool.urlopen(
            "GET",
            (u.path or "/") + ("?" + u.query if u.query else ""),
            headers={"Host": host, "Accept-Encoding": "identity"},
            redirect=False,
            retries=False,
            preload_content=False,
        ) as r:
            if r.status != 200:
                raise ValueError("Download failed")
            data = bytearray()
            start = time.time()
            for block in r.stream(65536, decode_content=False):
                data.extend(block)
                if len(data) > MAX or time.time() - start > 18:
                    raise ValueError("File too large or slow")
            if not data.startswith((b"%PDF", b"\xff\xd8", b"\x89PNG")):
                raise ValueError("Expected JPEG, PNG or PDF")
            return bytes(data)
