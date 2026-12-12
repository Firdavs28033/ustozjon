import hashlib
import hmac

from django.conf import settings


def salted_hash(value: str) -> str:
    """Keyed hash for IPs and user agents in audit/consent records. Not reversible."""
    if not value:
        return ""
    return hmac.new(settings.AUDIT_HASH_SALT.encode(), value.encode(), hashlib.sha256).hexdigest()


def client_ip(request: object) -> str:
    meta = getattr(request, "META", {})
    return str(meta.get("REMOTE_ADDR", ""))
