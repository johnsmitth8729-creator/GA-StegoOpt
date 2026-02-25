import base64
import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

def _generate_key(password: str, salt: bytes) -> bytes:
    """Generates a Fernet key from a password and salt."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key


def encrypt_text(text: str, password: str) -> (bytes, bytes):
    """
    Encrypts text using a password.
    Returns the encrypted data (including salt) to be embedded.
    Format: 16 bytes salt + ciphertext
    """
    if not password:
        # If no password is provided, we just return the raw text encoded (not encrypted safely)
        # But wait, better to always use encryption or use a default key if none provided
        # Or if no password, just return the text as bytes directly, but prefixed with 0x00 salt to indicate no encryption?
        # A simple choice: if no password, just encode as UTF-8 directly.
        return text.encode('utf-8')
        
    salt = os.urandom(16)
    key = _generate_key(password, salt)
    f = Fernet(key)
    ciphertext = f.encrypt(text.encode('utf-8'))
    # Prepend the salt to the ciphertext so we can generate the key during decryption
    return salt + ciphertext


def decrypt_text(data: bytes, password: str) -> str:
    """
    Decrypts the data using the password.
    If no password is provided, assumes it was not encrypted.
    """
    if not password:
        try:
            return data.decode('utf-8')
        except UnicodeDecodeError:
            raise ValueError("Data seems to be encrypted, but no password was provided.")

    try:
        salt = data[:16]
        ciphertext = data[16:]
        key = _generate_key(password, salt)
        f = Fernet(key)
        plaintext = f.decrypt(ciphertext)
        return plaintext.decode('utf-8')
    except Exception as e:
        raise ValueError("Invalid password or corrupted data.")
