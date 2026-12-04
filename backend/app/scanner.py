
import socket
import ssl
import hashlib
import ipaddress

from datetime import datetime, timezone
from ssl import match_hostname


def _safe_resolve(host: str):
    infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    ips = {info[4][0] for info in infos}

    if not ips:
        raise ValueError("DNS returned no addresses")

    for raw in ips:
        ip = ipaddress.ip_address(raw)
        if not ip.is_global:
            raise ValueError("Target resolves to a non-public IP; scan blocked")

    return sorted(ips)


def inspect_certificate(hostname: str) -> dict:
    host = hostname.strip().lower().rstrip(".")

    if not host or "/" in host or ":" in host or "@" in host:
        raise ValueError("Provide a hostname only, without scheme, path, or port")

    ips = _safe_resolve(host)
    context = ssl.create_default_context()
    last_error = None

    for ip in ips:
        try:
            with socket.create_connection((ip, 443), timeout=8) as raw:
                with context.wrap_socket(raw, server_hostname=host) as tls:
                    cert = tls.getpeercert()
                    der = tls.getpeercert(binary_form=True)

            san_entries = cert.get("subjectAltName", ())
            san_names = [
                value for kind, value in san_entries
                if kind == "DNS"
            ]

            # TLS verification already checks the hostname against the certificate.
            hostname_match = True

            not_before = datetime.strptime(
                cert["notBefore"], "%b %d %H:%M:%S %Y %Z"
            ).replace(tzinfo=timezone.utc)

            not_after = datetime.strptime(
                cert["notAfter"], "%b %d %H:%M:%S %Y %Z"
            ).replace(tzinfo=timezone.utc)

            now = datetime.now(timezone.utc)
            days = (not_after - now).days

            status = (
                "EXPIRED" if days < 0
                else "NEED_RENEW" if days <= 30
                else "WARNING" if days <= 60
                else "VALID"
            )

            issuer = ", ".join(
                "=".join(x)
                for rdn in cert.get("issuer", ())
                for x in rdn
            )

            subject = ", ".join(
                "=".join(x)
                for rdn in cert.get("subject", ())
                for x in rdn
            )

            return {
                "issuer": issuer,
                "subject": subject,
                "subject_alt_names": ", ".join(san_names),
                "hostname_match": hostname_match,
                "serial_number": cert.get("serialNumber"),
                "fingerprint_sha256": hashlib.sha256(der).hexdigest(),
                "valid_from": not_before,
                "valid_until": not_after,
                "days_remaining": days,
                "status": status,
            }

        except Exception as exc:
            last_error = exc

    raise RuntimeError(f"TLS inspection failed: {last_error}")
