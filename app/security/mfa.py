# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Time-based one-time passwords (TOTP, RFC 6238) for multi-factor authentication.

Threat T-02: a stolen staff or admin password is not enough on its own,
because the attacker also needs the code from the user's authenticator app.

* Secrets are 160 random bits (pyotp.random_base32) and are stored encrypted.
* A code is accepted for the current 30-second step and one step either side,
  to allow for small clock differences.
* The last accepted step is saved, and a code from that step or earlier is
  refused, so a code seen over someone's shoulder cannot be used again.
"""

import hmac
import io
import time

import pyotp
import qrcode


def new_secret() -> str:
    return pyotp.random_base32()


def provisioning_uri(secret: str, email: str, issuer: str) -> str:
    """The otpauth:// link that authenticator apps read from the QR code."""
    return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name=issuer)


def qr_png(uri: str) -> bytes:
    """Draw the QR code as a PNG. It is served from our own URL as an image,
    so no inline script or data: URL is needed (keeps the CSP strict)."""
    image = qrcode.make(uri, box_size=6, border=2)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def current_code(secret: str, now: float | None = None) -> str:
    totp = pyotp.TOTP(secret)
    return totp.generate_otp(int(now if now is not None else time.time()) // totp.interval)


def verify_code(secret: str, code: str, last_timestep: int | None = None,
                now: float | None = None, window: int = 1) -> int | None:
    """Return the accepted time step, or None if the code is wrong or reused."""
    if not code or not code.isdigit() or len(code) != 6:
        return None
    totp = pyotp.TOTP(secret)
    current = int(now if now is not None else time.time()) // totp.interval
    for step in range(current - window, current + window + 1):
        # compare_digest: the comparison time does not depend on how many digits match.
        if hmac.compare_digest(totp.generate_otp(step), code):
            if last_timestep is not None and step <= last_timestep:
                return None  # replay of an already used code
            return step
    return None
