import base64
import hashlib
import logging
from django.conf import settings
from cryptography.fernet import Fernet, InvalidToken
from config.auth_config import AuthConfig

logger = logging.getLogger(__name__)

def _derive_fernet_key(raw_key: str) -> bytes:
    """Derives a deterministic 32-byte URL-safe base64 key from raw key using SHA-256."""
    hashed = hashlib.sha256(raw_key.encode('utf-8')).digest()
    return base64.urlsafe_b64encode(hashed)

def get_mfa_fernet() -> Fernet:
    """Gets primary Fernet instance derived from AuthConfig.MFA_ENCRYPTION_KEY or settings.SECRET_KEY."""
    raw_key = AuthConfig.MFA_ENCRYPTION_KEY or settings.SECRET_KEY
    key = _derive_fernet_key(raw_key)
    return Fernet(key)

def get_fallback_fernet() -> list[Fernet]:
    """Gets list of fallback Fernet instances (e.g. derived from settings.SECRET_KEY if primary key is configured)."""
    fallbacks = []
    # If a primary key is configured, fallback to SECRET_KEY derived key
    if AuthConfig.MFA_ENCRYPTION_KEY:
        key = _derive_fernet_key(settings.SECRET_KEY)
        fallbacks.append(Fernet(key))
    return fallbacks

def encrypt_mfa_secret(secret: str) -> str:
    """Encrypts a plaintext secret string and returns a base64 encoded token."""
    if not secret:
        return ""
    fernet = get_mfa_fernet()
    encrypted_bytes = fernet.encrypt(secret.encode('utf-8'))
    return encrypted_bytes.decode('utf-8')

def decrypt_mfa_secret(encrypted_secret: str) -> str:
    """
    Decrypts a base64 encoded token and returns the plaintext secret string.
    Falls back to secondary key(s) if primary key decryption fails.
    Never logs the keys or raw secrets.
    """
    if not encrypted_secret:
        return ""
    
    # Try primary key
    fernet = get_mfa_fernet()
    try:
        decrypted_bytes = fernet.decrypt(encrypted_secret.encode('utf-8'))
        return decrypted_bytes.decode('utf-8')
    except InvalidToken:
        # Fallback to secondary keys
        for fallback_fernet in get_fallback_fernet():
            try:
                decrypted_bytes = fallback_fernet.decrypt(encrypted_secret.encode('utf-8'))
                return decrypted_bytes.decode('utf-8')
            except InvalidToken:
                continue
        logger.error("Failed to decrypt MFA secret with all configured encryption keys.")
        raise
