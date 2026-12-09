from unittest.mock import MagicMock, Mock

import pytest

from yt_dlp import cookies
from yt_dlp.aes import aes_cbc_encrypt_bytes


IV = b' ' * 16
KEY = b'0123456789abcdef'


def encrypt(plaintext, key=KEY):
    padding = 16 - len(plaintext) % 16
    return aes_cbc_encrypt_bytes(plaintext + bytes([padding]) * padding, key, IV)


@pytest.mark.parametrize('length', [0, 1, 15, 16, 31])
def test_cbc_rejects_incomplete_domain_hash(length):
    # Patch 1 slices a short plaintext to b''; Patch 2 rejects it.
    result = cookies._decrypt_aes_cbc_multi(
        encrypt(b'x' * length), (KEY,), Mock(), hash_prefix=True)
    assert result is None


@pytest.mark.parametrize('length', [0, 1, 15, 31])
def test_cbc_tries_next_key_after_incomplete_hash(monkeypatch, length):
    # Simulate a wrong key producing a short, padded plaintext, followed by
    # a key producing a complete hash and a valid cookie value.
    short = b'x' * length
    full = b'\xff' * 32 + b'correct-value'

    def padded(data):
        n = 16 - len(data) % 16
        return data + bytes([n]) * n

    decrypt = Mock(side_effect=[padded(short), padded(full)])
    monkeypatch.setattr(cookies, 'aes_cbc_decrypt_bytes', decrypt)
    result = cookies._decrypt_aes_cbc_multi(
        b'ciphertext', (KEY, b'fedcba9876543210'), Mock(), hash_prefix=True)
    assert result == 'correct-value'
    assert decrypt.call_count == 2


@pytest.mark.parametrize('version', [24, 25])
@pytest.mark.parametrize('kind', ['linux-v10', 'linux-v11', 'mac'])
def test_decryptor_rejects_incomplete_hash(monkeypatch, version, kind):
    logger = Mock()
    if kind == 'mac':
        monkeypatch.setattr(cookies, '_get_mac_keyring_password', lambda *a: b'password')
        decryptor = cookies.MacChromeCookieDecryptor('Chrome', logger, meta_version=version)
        prefix = b'v10'
        key = decryptor._v10_key
    else:
        decryptor = cookies.LinuxChromeCookieDecryptor('Chrome', logger, meta_version=version)
        key = decryptor._v10_key
        # Both attempts deliberately use the same key to isolate the short
        # plaintext condition from unrelated wrong-key padding outcomes.
        decryptor._empty_key = key
        decryptor.__dict__['_v11_key'] = key
        prefix = b'v11' if kind == 'linux-v11' else b'v10'
    assert decryptor.decrypt(prefix + encrypt(b'incomplete hash', key)) is None


def test_extraction_skips_cookie_with_incomplete_hash(tmp_path, monkeypatch):
    import sqlite3

    database = tmp_path / 'Cookies'
    logger = MagicMock()
    monkeypatch.setattr(cookies, '_get_mac_keyring_password', lambda *a: b'password')
    key = cookies.MacChromeCookieDecryptor.derive_key(b'password')
    with sqlite3.connect(database) as connection:
        connection.execute('CREATE TABLE meta (key TEXT, value TEXT)')
        connection.execute("INSERT INTO meta VALUES ('version', '24')")
        connection.execute('CREATE TABLE cookies (host_key TEXT, name TEXT, value TEXT, '
                           'encrypted_value BLOB, path TEXT, expires_utc INTEGER, is_secure INTEGER)')
        connection.execute('INSERT INTO cookies VALUES (?, ?, ?, ?, ?, ?, ?)',
                           ('.example.com', 'broken', '', b'v10' + encrypt(b'too short', key), '/', 0, 1))

    monkeypatch.setattr(cookies, '_get_chromium_based_browser_settings', lambda browser: {
        'browser_dir': str(tmp_path), 'keyring_name': 'Chrome', 'supports_profiles': True})

    def factory(root, name, logger, *, keyring=None, meta_version=0):
        return cookies.MacChromeCookieDecryptor(name, logger, meta_version=meta_version)

    monkeypatch.setattr(cookies, 'get_cookie_decryptor', factory)
    jar = cookies._extract_chrome_cookies('chrome', None, None, logger)
    # Patch 1 inserts a cookie with value ''; Patch 2 skips the failed cookie.
    assert len(jar) == 0
