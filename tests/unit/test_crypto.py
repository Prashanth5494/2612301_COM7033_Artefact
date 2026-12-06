# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Unit tests for field encryption (app/security/crypto.py)."""

import pytest
from cryptography.fernet import Fernet

from app.security.crypto import DecryptionError, FieldCipher, generate_key


def test_encrypt_decrypt_round_trip():
    """TC-U-01: text survives encryption and decryption unchanged, and the
    stored token does not contain the plain text."""
    cipher = FieldCipher([generate_key()])
    secret = "I have been struggling with anxiety and need an extension."
    token = cipher.encrypt(secret)
    assert secret not in token
    assert "anxiety" not in token
    assert cipher.decrypt(token) == secret


def test_same_text_gives_different_tokens():
    """TC-U-01: a random IV is used, so equal values cannot be spotted in the database."""
    cipher = FieldCipher([generate_key()])
    assert cipher.encrypt("Wellbeing") != cipher.encrypt("Wellbeing")


def test_unicode_text_round_trip():
    """TC-U-01: names and text in other scripts are handled correctly."""
    cipher = FieldCipher([generate_key()])
    text = "Priya नायर - café résumé"
    assert cipher.decrypt(cipher.encrypt(text)) == text


def test_tampered_token_is_rejected():
    """TC-U-02: changing one character of the stored token is detected (HMAC check)."""
    cipher = FieldCipher([generate_key()])
    token = cipher.encrypt("Financial hardship details")
    middle = len(token) // 2
    tampered = token[:middle] + ("A" if token[middle] != "A" else "B") + token[middle + 1:]
    with pytest.raises(DecryptionError):
        cipher.decrypt(tampered)


def test_wrong_key_cannot_decrypt():
    """TC-U-02: a database copied to another system is useless without the key."""
    token = FieldCipher([generate_key()]).encrypt("Disability support request")
    with pytest.raises(DecryptionError):
        FieldCipher([generate_key()]).decrypt(token)


def test_decryption_error_message_is_generic():
    """TC-U-02: the error does not reveal key material or library internals."""
    with pytest.raises(DecryptionError) as info:
        FieldCipher([generate_key()]).decrypt("not-a-token")
    assert str(info.value) == "Stored value could not be decrypted"


def test_key_rotation_keeps_old_data_readable():
    """TC-U-02: with [new, old] keys, old data still decrypts and rotate()
    re-encrypts it so that only the new key is needed."""
    old_key, new_key = generate_key(), generate_key()
    old_token = FieldCipher([old_key]).encrypt("Accommodation issue")
    both = FieldCipher([new_key, old_key])
    assert both.decrypt(old_token) == "Accommodation issue"
    rotated = both.rotate(old_token)
    assert FieldCipher([new_key]).decrypt(rotated) == "Accommodation issue"


def test_cipher_needs_at_least_one_key():
    """TC-U-02: the cipher cannot be created without a key (fail securely)."""
    with pytest.raises(ValueError):
        FieldCipher([])


def test_generated_keys_are_valid_fernet_keys():
    """TC-U-01: generate-keys produces valid, different Fernet keys."""
    key = generate_key()
    Fernet(key.encode())  # raises if the key is not valid
    assert key != generate_key()
