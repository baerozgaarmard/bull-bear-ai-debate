"""Shared httpx client factory.

The VM's egress proxy URL (in env) can contain unquoted special characters
in its password, which httpx refuses to parse. Rebuild it with the password
percent-encoded; fall back to no proxy if the env value is unusable.
The proxy also terminates TLS with its own CA, so the VM's hatch egress CA
is added to the trust store (system CAs alone are not enough for httpx,
which uses certifi's bundle).
"""
import os
import ssl
from urllib.parse import quote, urlsplit, urlunsplit

import httpx

HATCH_CA = "/usr/local/share/ca-certificates/hatch-egress-ca.crt"


def _ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    if os.path.exists(HATCH_CA):
        ctx.load_verify_locations(HATCH_CA)
    return ctx


def _proxy_url() -> str | None:
    raw = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    if not raw:
        return None
    try:
        parts = urlsplit(raw)
        if parts.username and parts.password:
            netloc = (f"{parts.username}:{quote(parts.password, safe='')}"
                      f"@{parts.hostname}")
            if parts.port:
                netloc += f":{parts.port}"
            return urlunsplit((parts.scheme, netloc, "", "", ""))
        return raw
    except ValueError:
        return None


def client(headers: dict | None = None, timeout: float = 30.0,
           proxy: str | None = "auto") -> httpx.Client:
    """proxy="auto" (default) uses the env egress proxy; proxy=None is direct
    (required for localhost, e.g. Ollama — the egress proxy must not see it)."""
    resolved = _proxy_url() if proxy == "auto" else proxy
    return httpx.Client(headers=headers, timeout=timeout, follow_redirects=True,
                        proxy=resolved, trust_env=False, verify=_ssl_context())
