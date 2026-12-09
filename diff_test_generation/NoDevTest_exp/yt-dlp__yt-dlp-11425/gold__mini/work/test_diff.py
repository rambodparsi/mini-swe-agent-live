"""Behavioral tests for Chromium's 32-byte cookie hash prefix."""
import sqlite3
from unittest.mock import MagicMock, Mock

import pytest

from yt_dlp import cookies
from yt_dlp.aes import aes_cbc_encrypt_bytes


IV = b' ' * 16
KEY = b'0123456789abcdef'


def encrypt(plaintext, key=KEY):
    padding = 16 - len(plaintext) % 16
    return aes_cbc_encrypt_bytes(plaintext + bytes([padding]) * padding, key, IV)


@pytest.mark.parametrize('length', [1, 15, 16, 31])
def test_cbc_rejects_incomplete_hash_prefix(length):
    logger = Mock()
    result = cookies._decrypt_aes_cbc_multi(
        encrypt(b'x' * length), (KEY,), logger, hash_prefix=True)
    assert result is None
    assert logger.warning.call_count == 1


def test_cbc_tries_next_key_after_short_plaintext(monkeypatch):
    # Isolate key selection: the first candidate yields a short plaintext,
    # while the second yields a full hash followed by the cookie value.
    def padded(value):
        size = 16 - len(value) % 16
        return value + bytes([size]) * size

    decrypt = Mock(side_effect=[padded(b'bad'), padded(b'h' * 32 + b'correct')])
    monkeypatch.setattr(cookies, 'aes_cbc_decrypt_bytes', decrypt)
    result = cookies._decrypt_aes_cbc_multi(
        b'ciphertext', (b'first', b'second'), Mock(), hash_prefix=True)
    assert result == 'correct'
    assert decrypt.call_count == 2


@pytest.mark.parametrize('kind', ['linux-v10', 'linux-v11', 'mac-v10'])
@pytest.mark.parametrize('length', [1, 15, 31])
def test_decryptor_rejects_incomplete_hash_prefix(monkeypatch, kind, length):
    if kind.startswith('linux'):
        decryptor = cookies.LinuxChromeCookieDecryptor('Chrome', Mock(), meta_version=24)
        decryptor._v10_key = KEY
        decryptor._empty_key = KEY
        decryptor.__dict__['_v11_key'] = KEY
    else:
        monkeypatch.setattr(cookies, '_get_mac_keyring_password', lambda *args: b'password')
        decryptor = cookies.MacChromeCookieDecryptor('Chrome', Mock(), meta_version=24)
        decryptor._v10_key = KEY
    version = b'v11' if kind.endswith('v11') else b'v10'
    assert decryptor.decrypt(version + encrypt(b'x' * length)) is None


@pytest.mark.parametrize('length', [1, 15, 31])
def test_extraction_skips_cookie_with_truncated_hash(monkeypatch, tmp_path, length):
    database = tmp_path / 'Cookies'
    key = cookies.LinuxChromeCookieDecryptor.derive_key(b'peanuts')
    with sqlite3.connect(str(database)) as connection:
        connection.execute('CREATE TABLE meta (key TEXT, value TEXT)')
        connection.execute('INSERT INTO meta VALUES (?, ?)', ('version', '24'))
        connection.execute('''CREATE TABLE cookies (
            host_key TEXT, name TEXT, value TEXT, encrypted_value BLOB,
            path TEXT, expires_utc INTEGER, is_secure INTEGER)''')
        for name, plaintext in [('truncated', b'x' * length),
                                ('valid', b'h' * 32 + b'kept'),
                                ('empty', b'h' * 32)]:
            connection.execute('INSERT INTO cookies VALUES (?, ?, ?, ?, ?, ?, ?)',
                               ('.example.com', name, '', b'v10' + encrypt(plaintext, key), '/', 0, 1))
    monkeypatch.setattr(cookies.sys, 'platform', 'linux')
    monkeypatch.setattr(cookies, '_get_chromium_based_browser_settings', lambda name: {
        'browser_dir': str(tmp_path), 'keyring_name': 'Chrome', 'supports_profiles': True})
    monkeypatch.setattr(cookies, '_create_progress_bar', lambda logger: MagicMock())
    logger = Mock()
    jar = cookies._extract_chrome_cookies('chrome', None, None, logger)
    assert {cookie.name: cookie.value for cookie in jar} == {'valid': 'kept', 'empty': ''}
    assert any('(1 could not be decrypted)' in call.args[0] for call in logger.info.call_args_list)
