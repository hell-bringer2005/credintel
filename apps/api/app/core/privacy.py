"""Encrypt policy text separately from login signing keys."""
import base64
import hashlib
from cryptography.fernet import Fernet, InvalidToken
from app.core.config import settings

key = settings.RAG_ENCRYPTION_KEY.encode("ascii") if settings.RAG_ENCRYPTION_KEY else base64.urlsafe_b64encode(hashlib.sha256(("rag-storage:" + settings.JWT_SECRET_KEY).encode()).digest())
cipher = Fernet(key)

def encrypt_text(text):
    return "enc:v1:" + cipher.encrypt(text.encode("utf-8")).decode("ascii") if text else None

def decrypt_text(value):
    if not value or not value.startswith("enc:v1:"):
        return None
    try:
        return cipher.decrypt(value[7:].encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError):
        return None
