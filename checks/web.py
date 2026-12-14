"""Automated checks of the practice's public website.

Only public facts are recorded (TLS version, certificate validity window); the
host name stays out of results so reports can be shared as they are.
"""

from __future__ import annotations

import os
import socket
import ssl
from datetime import datetime, timezone
from typing import Callable, Optional

from checks import CheckResult

SITE_HOST_ENV = "TOM_SITE_HOST"
_ACCEPTED_TLS = {"TLSv1.2", "TLSv1.3"}


def _fetch_tls_facts(host: str, port: int, timeout: float) -> tuple[str, datetime]:
    """Open a verified TLS connection; return (protocol version, cert notAfter)."""
    context = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with context.wrap_socket(sock, server_hostname=host) as tls:
            cert = tls.getpeercert() or {}
            version = tls.version() or "unknown"
    not_after = datetime.fromtimestamp(
        ssl.cert_time_to_seconds(cert["notAfter"]), tz=timezone.utc
    )
    return version, not_after


def check_site_tls(
    host: Optional[str] = None,
    min_days_valid: int = 14,
    port: int = 443,
    timeout: float = 10.0,
    fetch: Callable[[str, int, float], tuple[str, datetime]] = _fetch_tls_facts,
    now: Optional[datetime] = None,
) -> CheckResult:
    """Pass if the site serves a trusted certificate over TLS 1.2+ that stays
    valid for at least `min_days_valid` more days."""
    target = (host or os.environ.get(SITE_HOST_ENV, "")).strip()
    if not target:
        return CheckResult(
            status="error",
            method="TEST",
            summary=f"Website host not configured (set params.host or {SITE_HOST_ENV}).",
        )
    try:
        version, not_after = fetch(target, port, timeout)
    except ssl.SSLCertVerificationError:
        return CheckResult(
            status="fail",
            method="TEST",
            summary="Website certificate is not trusted (verification failed).",
        )
    except (OSError, KeyError, ValueError) as exc:
        return CheckResult(
            status="error",
            method="TEST",
            summary=f"Unable to reach website over TLS: {type(exc).__name__}.",
        )

    ref_now = now or datetime.now(timezone.utc)
    days_left = (not_after - ref_now).days
    details = {"tls_version": version, "cert_days_left": days_left}
    if version not in _ACCEPTED_TLS:
        return CheckResult(
            status="fail",
            method="TEST",
            summary=f"Website negotiated {version}; TLS 1.2 or newer required.",
            details=details,
        )
    if days_left < min_days_valid:
        return CheckResult(
            status="fail",
            method="TEST",
            summary=f"Website certificate expires in {days_left} day(s) (minimum {min_days_valid}).",
            details=details,
        )
    return CheckResult(
        status="pass",
        method="TEST",
        summary=f"Website serves a trusted certificate over {version}, valid {days_left} more day(s).",
        details=details,
    )
