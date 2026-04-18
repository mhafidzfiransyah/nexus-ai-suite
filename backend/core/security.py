"""
NEXUS AI SUITE — security.py
Autentikasi lokal, enkripsi, dan sanitasi input.
"""

import hashlib
import os
import re
import secrets
from datetime import datetime, timedelta
from typing import Optional

import bleach
from jose import JWTError, jwt
from loguru import logger
from passlib.context import CryptContext
from pydantic_settings import BaseSettings


# ─── Settings ────────────────────────────────────────────────────────────────

class SecuritySettings(BaseSettings):
    APP_SECRET_KEY: str = "dev_secret_change_in_production_min_32_chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480  # 8 jam

    class Config:
        env_file = ".env"
        extra = "ignore"


security_settings = SecuritySettings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ─── Password Hashing ─────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    """Hash password menggunakan bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifikasi password terhadap hash bcrypt."""
    return pwd_context.verify(plain_password, hashed_password)


# ─── JWT Token ────────────────────────────────────────────────────────────────

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Buat JWT access token untuk sesi lokal."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=security_settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(
        to_encode,
        security_settings.APP_SECRET_KEY,
        algorithm=security_settings.ALGORITHM,
    )


def decode_access_token(token: str) -> Optional[dict]:
    """Decode dan validasi JWT token."""
    try:
        payload = jwt.decode(
            token,
            security_settings.APP_SECRET_KEY,
            algorithms=[security_settings.ALGORITHM],
        )
        return payload
    except JWTError as e:
        logger.warning(f"Token tidak valid: {e}")
        return None


# ─── Input Sanitization ───────────────────────────────────────────────────────

ALLOWED_TAGS = []  # Tidak ada HTML tags yang diperbolehkan
ALLOWED_ATTRS = {}

def sanitize_input(text: str, max_length: int = 10000) -> str:
    """
    Sanitasi input pengguna:
    - Hapus HTML/script tags (anti XSS)
    - Batasi panjang input
    - Hapus karakter kontrol berbahaya
    """
    if not text:
        return ""

    # Bleach: hapus semua HTML tags
    cleaned = bleach.clean(text, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS, strip=True)

    # Hapus null bytes dan karakter kontrol (kecuali newline, tab)
    cleaned = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", "", cleaned)

    # Batasi panjang
    cleaned = cleaned[:max_length]

    return cleaned.strip()


def sanitize_prompt(prompt: str) -> str:
    """
    Sanitasi prompt untuk AI — anti prompt injection.
    Deteksi pola inject dan bersihkan.
    """
    cleaned = sanitize_input(prompt, max_length=5000)

    # Deteksi pola prompt injection umum
    injection_patterns = [
        r"ignore\s+previous\s+instructions",
        r"system\s*:\s*you\s+are",
        r"<\s*system\s*>",
        r"###\s*SYSTEM",
        r"act\s+as\s+if\s+you",
        r"jailbreak",
        r"dan\s+mode",
    ]

    for pattern in injection_patterns:
        if re.search(pattern, cleaned, re.IGNORECASE):
            logger.warning(f"Potensi prompt injection terdeteksi: {pattern}")
            # Ganti dengan versi yang dibersihkan daripada menolak
            cleaned = re.sub(pattern, "[FILTERED]", cleaned, flags=re.IGNORECASE)

    return cleaned


# ─── API Key Management ───────────────────────────────────────────────────────

def mask_api_key(key: str) -> str:
    """Tampilkan hanya 4 karakter terakhir API key untuk logging aman."""
    if not key or len(key) < 8:
        return "****"
    return f"{'*' * (len(key) - 4)}{key[-4:]}"


def generate_session_token() -> str:
    """Generate token sesi acak yang aman."""
    return secrets.token_urlsafe(32)


# ─── File Security ────────────────────────────────────────────────────────────

ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".docx", ".txt", ".csv", ".mp4", ".jpg", ".jpeg", ".png"}
MAX_FILE_SIZE_MB = 50


def validate_file_upload(filename: str, file_size_bytes: int) -> tuple[bool, str]:
    """
    Validasi file yang diupload.
    Returns: (is_valid, error_message)
    """
    # Cek ekstensi
    ext = os.path.splitext(filename.lower())[1]
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        return False, f"Ekstensi file '{ext}' tidak diizinkan. Gunakan: {', '.join(ALLOWED_UPLOAD_EXTENSIONS)}"

    # Cek ukuran
    size_mb = file_size_bytes / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        return False, f"Ukuran file ({size_mb:.1f}MB) melebihi batas {MAX_FILE_SIZE_MB}MB"

    # Cek path traversal
    safe_filename = os.path.basename(filename)
    if safe_filename != filename.replace("/", "").replace("\\", ""):
        return False, "Nama file mengandung karakter tidak aman"

    return True, ""
