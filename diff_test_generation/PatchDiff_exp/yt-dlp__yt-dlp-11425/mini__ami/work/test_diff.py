"""Constructor metadata controls whether Linux cookies require a hash prefix.

Patch 1 slices even a truncated prefix into an empty, successful value.
Patch 2 rejects plaintext shorter than the required 32-byte domain hash.
These tests expect Patch 2's behavior, without accessing a system keyring.
"""

from unittest.mock import Mock, patch

import pytest

from yt_dlp.aes import aes_cbc_encrypt_bytes
from yt_dlp.cookies import LinuxChromeCookieDecryptor


def encrypt_cookie(version, plaintext, key):
    # The chosen lengths are not block-aligned; the AES helper adds PKCS#7.
    return version + aes_cbc_encrypt_bytes(plaintext, key, b' ' * 16)


@pytest.mark.parametrize('version', [b'v10', b'v11'])
@pytest.mark.parametrize('meta_version', [24, 25])
@pytest.mark.parametrize('length', [1, 15, 31])
def test_constructor_metadata_rejects_truncated_domain_hash(version, meta_version, length):
    logger = Mock()
    with patch('yt_dlp.cookies._get_linux_keyring_password', return_value=b'peanuts'):
        decryptor = LinuxChromeCookieDecryptor('Chrome', logger, meta_version=meta_version)
        encrypted = encrypt_cookie(version, b'x' * length, decryptor._v10_key)
        # Both candidate keys produce fewer than 32 unpadded bytes here.
        # Patch 1 incorrectly returns '' immediately for the first key.
        assert decryptor.decrypt(encrypted) is None
        assert decryptor._cookie_counts[version.decode()] == 1
        assert logger.warning.called


@pytest.mark.parametrize('version', [b'v10', b'v11'])
@pytest.mark.parametrize('meta_version', [23, 24])
def test_constructor_metadata_preserves_valid_cookie_values(version, meta_version):
    with patch('yt_dlp.cookies._get_linux_keyring_password', return_value=b'peanuts'):
        decryptor = LinuxChromeCookieDecryptor('Chrome', Mock(), meta_version=meta_version)
        plaintext = (b'h' * 32 if meta_version >= 24 else b'') + b'value'
        encrypted = encrypt_cookie(version, plaintext, decryptor._v10_key)
        assert decryptor.decrypt(encrypted) == 'value'
