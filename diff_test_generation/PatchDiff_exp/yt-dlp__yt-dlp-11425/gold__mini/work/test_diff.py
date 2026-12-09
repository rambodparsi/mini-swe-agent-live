"""Constructor-driven behavioral differences; expectations match Patch 1.

No OS keyring is accessed. Real AES cookies exercise the version state saved
by LinuxChromeCookieDecryptor.__init__, not just its private attributes.
"""
from unittest.mock import Mock, patch

import pytest

from yt_dlp import cookies
from yt_dlp.aes import aes_cbc_encrypt_bytes


def encrypted_cookie(version, plaintext):
    password = b'peanuts' if version == b'v10' else b'test-keyring-password'
    key = cookies.LinuxChromeCookieDecryptor.derive_key(password)
    return version + aes_cbc_encrypt_bytes(plaintext, key, b' ' * 16)


@pytest.mark.parametrize('version', [b'v10', b'v11'])
def test_explicit_none_version_behaves_like_default(version):
    """Patch 1 normalizes None; Patch 2 raises at None >= 24."""
    logger = Mock()
    encrypted = encrypted_cookie(version, b'cookie-value')
    with patch.object(cookies, '_get_linux_keyring_password', return_value=b'test-keyring-password'):
        default = cookies.LinuxChromeCookieDecryptor('Chrome', logger)
        explicit_none = cookies.LinuxChromeCookieDecryptor('Chrome', logger, meta_version=None)
        assert default.decrypt(encrypted) == 'cookie-value'
        assert explicit_none.decrypt(encrypted) == 'cookie-value'


@pytest.mark.parametrize('version', [b'v10', b'v11'])
@pytest.mark.parametrize('meta_version', [24, 25])
@pytest.mark.parametrize('plaintext', [b'x', b'USD', b'123456789abcdef'])
def test_modern_version_short_plaintext_is_sliced_to_empty(version, meta_version, plaintext):
    """Patch 1 slices short plaintext; Patch 2 rejects both short candidates.

    A single ciphertext block ensures even the fallback key's unpadded result
    is shorter than 32 bytes, so Patch 2 must return None rather than ''.
    """
    encrypted = encrypted_cookie(version, plaintext)
    assert len(encrypted) == 19
    with patch.object(cookies, '_get_linux_keyring_password', return_value=b'test-keyring-password'):
        decryptor = cookies.LinuxChromeCookieDecryptor('Chrome', Mock(), meta_version=meta_version)
        assert decryptor.decrypt(encrypted) == ''


@pytest.mark.parametrize('version', [b'v10', b'v11'])
@pytest.mark.parametrize('meta_version', [23, 24])
def test_valid_cookie_version_boundary(version, meta_version):
    """Control: both patches preserve legacy data and strip a full modern prefix."""
    plaintext = b'cookie-value'
    if meta_version >= 24:
        plaintext = b'\xff' * 32 + plaintext
    with patch.object(cookies, '_get_linux_keyring_password', return_value=b'test-keyring-password'):
        decryptor = cookies.LinuxChromeCookieDecryptor('Chrome', Mock(), meta_version=meta_version)
        assert decryptor.decrypt(encrypted_cookie(version, plaintext)) == 'cookie-value'
