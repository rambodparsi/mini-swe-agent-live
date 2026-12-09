"""Constructor-driven regression tests that select Patch 1's semantics.

Explicit None is normalized by Patch 1, but retained by Patch 2.  The
constructor's version also controls CBC hash-prefix handling: Patch 1 slices
short plaintext to an empty value; Patch 2 rejects it instead.
"""
from unittest.mock import Mock, patch

import pytest

from yt_dlp.aes import aes_cbc_encrypt_bytes
from yt_dlp.cookies import LinuxChromeCookieDecryptor


def encrypted_cookie(version, plaintext):
    key = LinuxChromeCookieDecryptor.derive_key(b'peanuts')
    padding = 16 - len(plaintext) % 16
    padded = plaintext + bytes([padding]) * padding
    return version + aes_cbc_encrypt_bytes(padded, key, b' ' * 16)


@pytest.mark.parametrize('version', [b'v10', b'v11'])
def test_explicit_none_preserves_legacy_cookie(version):
    # Neither branch should consult a real desktop keyring.
    with patch('yt_dlp.cookies._get_linux_keyring_password', return_value=b'peanuts'):
        decryptor = LinuxChromeCookieDecryptor('Chrome', Mock(), meta_version=None)
        # This observable decryption fails with TypeError under Patch 2.
        assert decryptor.decrypt(encrypted_cookie(version, b'legacy-value')) == 'legacy-value'
        assert decryptor._meta_version == 0


@pytest.mark.parametrize('version', [b'v10', b'v11'])
@pytest.mark.parametrize('meta_version', [24, 25])
@pytest.mark.parametrize('length', [0, 1, 15, 16, 31])
def test_short_hash_prefixed_plaintext_becomes_empty(version, meta_version, length):
    with patch('yt_dlp.cookies._get_linux_keyring_password', return_value=b'peanuts'):
        decryptor = LinuxChromeCookieDecryptor('Chrome', Mock(), meta_version=meta_version)
        # With fewer than 32 plaintext bytes, Patch 1's slice is empty.
        # Patch 2 skips both candidate keys and returns None instead.
        assert decryptor.decrypt(encrypted_cookie(version, b'x' * length)) == ''


@pytest.mark.parametrize('meta_version, plaintext, expected', [
    (23, b'legacy-value', 'legacy-value'),
    (24, b'x' * 32, ''),
    (24, b'\xff' * 32 + b'value', 'value'),
])
def test_version_boundary_controls(meta_version, plaintext, expected):
    # Valid inputs establish the shared version boundary and prefix length.
    decryptor = LinuxChromeCookieDecryptor('Chrome', Mock(), meta_version=meta_version)
    assert decryptor.decrypt(encrypted_cookie(b'v10', plaintext)) == expected
