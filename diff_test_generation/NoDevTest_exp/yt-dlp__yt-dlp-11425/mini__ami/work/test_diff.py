"""Behavioral regression tests: these assertions target Patch 2."""
import hashlib
import sqlite3
from unittest.mock import Mock

import pytest

from yt_dlp import cookies
from yt_dlp.aes import aes_cbc_encrypt_bytes


@pytest.mark.parametrize('version', [24, 25])
@pytest.mark.parametrize('prefix', [b'A' * 32, hashlib.sha256(b'.example.com').digest()])
@pytest.mark.parametrize('cookie_version', [b'v10', b'v11'])
def test_extraction_uses_database_version(tmp_path, monkeypatch, version, prefix, cookie_version):
    """Without version propagation, the hash leaks into the value or decoding fails."""
    monkeypatch.setattr(cookies.sys, 'platform', 'linux')
    monkeypatch.setattr(cookies, '_get_linux_keyring_password', lambda *a, **kw: b'secret')
    monkeypatch.setattr(cookies, '_get_chromium_based_browser_settings', lambda _: {
        'browser_dir': str(tmp_path), 'keyring_name': 'Chrome', 'supports_profiles': True,
    })
    password = b'peanuts' if cookie_version == b'v10' else b'secret'
    key = cookies.LinuxChromeCookieDecryptor.derive_key(password)
    expected = 'session-value-\u2603'
    encrypted = cookie_version + aes_cbc_encrypt_bytes(
        prefix + expected.encode(), key, b' ' * 16)
    with sqlite3.connect(str(tmp_path / 'Cookies')) as connection:
        connection.execute('CREATE TABLE meta (key TEXT, value TEXT)')
        connection.execute('INSERT INTO meta VALUES (?, ?)', ('version', str(version)))
        connection.execute('''CREATE TABLE cookies (
            host_key TEXT, name TEXT, value TEXT, encrypted_value BLOB,
            path TEXT, expires_utc INTEGER, is_secure INTEGER)''')
        connection.execute('INSERT INTO cookies VALUES (?, ?, ?, ?, ?, ?, ?)',
                           ('.example.com', 'session', '', encrypted, '/', 0, 1))

    jar = cookies._extract_chrome_cookies(
        'chrome', None, None, Mock(spec=['info', 'debug', 'warning', 'error']))

    assert [(c.name, c.value) for c in jar] == [('session', expected)]


@pytest.mark.parametrize('length', [0, 1, 16, 31])
def test_short_cbc_plaintext_tries_next_key(monkeypatch, length):
    """A short first result must not be accepted as an empty cookie."""
    attempts = []

    def decrypt(ciphertext, key, iv):
        attempts.append(key)
        plaintext = b'x' * length if key == b'first' else b'H' * 32 + b'fallback-value'
        padding = 16 - len(plaintext) % 16
        return plaintext + bytes([padding]) * padding

    monkeypatch.setattr(cookies, 'aes_cbc_decrypt_bytes', decrypt)
    result = cookies._decrypt_aes_cbc_multi(
        b'ciphertext', (b'first', b'second'), Mock(), hash_prefix=True)
    assert result == 'fallback-value'
    assert attempts == [b'first', b'second']


@pytest.mark.parametrize('length', [0, 1, 16, 31])
def test_short_cbc_plaintext_is_failure_when_no_key_remains(monkeypatch, length):
    plaintext = b'x' * length
    padding = 16 - length % 16
    monkeypatch.setattr(cookies, 'aes_cbc_decrypt_bytes',
                        lambda *args: plaintext + bytes([padding]) * padding)
    assert cookies._decrypt_aes_cbc_multi(
        b'ciphertext', (b'key',), Mock(), hash_prefix=True) is None
