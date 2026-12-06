# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Field-level encryption for sensitive data at rest.

We use Fernet from the `cryptography` library (taught in Week 5). Fernet is
authenticated encryption: AES-128 in CBC mode for secrecy plus an HMAC-SHA256
tag for integrity. If anyone changes even one character of a stored value,
decryption fails instead of returning wrong data, so tampering is detected.

MultiFernet holds a list of keys. The first key encrypts new data; all keys
can decrypt. This lets us rotate keys: add a new key at the front, run the
rotate-encryption-key command to re-encrypt old rows, then remove the old key.
Keys come only from the environment (FIELD_ENCRYPTION_KEYS), never from code.
"""

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from flask import current_app


class DecryptionError(Exception):
    """Raised when a stored value cannot be decrypted (wrong key or tampered data)."""


class FieldCipher:
    def __init__(self, keys: list[str]):
        if not keys:
            raise ValueError("At least one encryption key is required")
        self._fernet = MultiFernet([Fernet(key.encode("ascii")) for key in keys])

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("ascii")

    def decrypt(self, token: str) -> str:
        try:
            return self._fernet.decrypt(token.encode("ascii")).decode("utf-8")
        except (InvalidToken, ValueError, UnicodeError):
            # "from None" hides the internal details; the message is generic.
            raise DecryptionError("Stored value could not be decrypted") from None

    def rotate(self, token: str) -> str:
        """Re-encrypt an existing value with the current primary key."""
        try:
            return self._fernet.rotate(token.encode("ascii")).decode("ascii")
        except (InvalidToken, ValueError):
            raise DecryptionError("Stored value could not be re-encrypted") from None


def generate_key() -> str:
    """A new random Fernet key (32 bytes from the OS, URL-safe base64)."""
    return Fernet.generate_key().decode("ascii")


def init_cipher(app) -> None:
    app.extensions["field_cipher"] = FieldCipher(app.config["FIELD_ENCRYPTION_KEYS"])


def get_cipher() -> FieldCipher:
    return current_app.extensions["field_cipher"]


def encrypt_text(plaintext: str) -> str:
    return get_cipher().encrypt(plaintext)


def decrypt_text(token: str) -> str:
    return get_cipher().decrypt(token)
