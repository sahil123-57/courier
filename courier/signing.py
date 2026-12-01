
import hashlib
import hmac


def _sig(name, secret):
    """Generate a secure signature for a booking name."""
    return hmac.new(
        secret.encode("utf-8"),
        name.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:24]


def make_token(name, secret):
    """Create a signed tracking token for a booking."""
    if not name:
        raise ValueError("Booking name is required")

    if not secret:
        raise ValueError("Signing secret is required")

    signature = _sig(name, secret)

    return f"{name}.{signature}"


def read_token(token, secret):
    """Verify a tracking token and return its booking name."""
    if not token or not secret:
        return None

    if not isinstance(token, str):
        return None

    name, separator, signature = token.rpartition(".")

    if not separator or not name or not signature:
        return None

    expected_signature = _sig(name, secret)

    if not hmac.compare_digest(signature, expected_signature):
        return None

    return name
