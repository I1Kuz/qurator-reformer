"""Signature check of a release: SHA256SUMS.txt must be signed with the owner's key.

RSA PKCS#1 v1.5 with SHA-256, made by scripts/sign_release.ps1 in the release workflow. Checking only
needs the public key and stdlib integer math (the frozen GUI bundle ships no crypto package). The
whole padded block is rebuilt and compared, so nothing in an untrusted signature is ever parsed.
"""

from __future__ import annotations

import base64
import binascii
import hashlib

_EXPONENT = 65537
_MIN_KEY_BITS = 3072
_SHA256_DIGEST_INFO = bytes.fromhex("3031300d060960864801650304020105000420")


def _expected_block(data: bytes, size: int) -> bytes:
    tail = _SHA256_DIGEST_INFO + hashlib.sha256(data).digest()
    return b"\x00\x01" + b"\xff" * (size - len(tail) - 3) + b"\x00" + tail


def verify_signature(data: bytes, signature: bytes, modulus_hex: str) -> bool:
    """True if signature (base64 text) is the key owner's signature of data. No key trusts nothing."""
    try:
        modulus = int(modulus_hex, 16)
        raw = base64.b64decode(signature.strip(), validate=True)
    except (ValueError, binascii.Error):
        return False
    size = (modulus.bit_length() + 7) // 8
    value = int.from_bytes(raw)
    if modulus.bit_length() < _MIN_KEY_BITS or len(raw) != size or value >= modulus:
        return False
    return pow(value, _EXPONENT, modulus).to_bytes(size) == _expected_block(data, size)
