"""
NEXUS AI SUITE — database.py
SQLAlchemy + SQLCipher AES-256 encrypted database setup.
Data finansial TIDAK pernah meninggalkan laptop pengguna.
"""

import os
from contextlib import contextmanager
from typing import Generator

from loguru import logger
from pydantic_settings import BaseSettings
from sqlalchemy import Column, DateTime, Float, Integer, String, Text, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.sql import func


# ─── Settings ────────────────────────────────────────────────────────────────

class DatabaseSettings(BaseSettings):
    DB_PATH: str = "./data_storage/encrypted_local.db"
    DB_PASSPHRASE: str = "change_me_in_env_file"

    class Config:
        env_file = ".env"
        extra = "ignore"


db_settings = DatabaseSettings()


# ─── Engine Setup ─────────────────────────────────────────────────────────────

def _get_engine():
    """
    Buat SQLAlchemy engine dengan SQLCipher encryption.
    Fallback ke SQLite biasa jika pysqlcipher3 tidak tersedia (dev mode).
    """
    db_dir = os.path.dirname(db_settings.DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    try:
        from pysqlcipher3 import dbapi2 as sqlcipher

        engine = create_engine(
            f"sqlite+pysqlcipher://:{db_settings.DB_PASSPHRASE}@/{db_settings.DB_PATH}",
            echo=False,
            connect_args={"check_same_thread": False},
        )
        logger.info("Database: SQLCipher AES-256 encryption aktif ✓")
    except ImportError:
        logger.warning(
            "pysqlcipher3 tidak ditemukan — menggunakan SQLite biasa (DEV MODE). "
            "Install libsqlcipher-dev dan pysqlcipher3 untuk enkripsi penuh."
        )
        engine = create_engine(
            f"sqlite:///{db_settings.DB_PATH}",
            echo=False,
            connect_args={"check_same_thread": False},
        )

    return engine


engine = _get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# ─── Base Model ───────────────────────────────────────────────────────────────

class Base(DeclarativeBase):
    pass


# ─── Models ───────────────────────────────────────────────────────────────────

class Transaction(Base):
    """Model transaksi keuangan dari berbagai sumber."""
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, nullable=False)
    description = Column(Text, nullable=False)
    amount = Column(Float, nullable=False)           # Positif = pemasukan, negatif = pengeluaran
    category = Column(String(100), nullable=True)    # Hasil kategorisasi AI
    source = Column(String(50), nullable=False)      # BRImo, DANA, GoPay, Manual, dll
    raw_text = Column(Text, nullable=True)           # Teks asli dari PDF
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


class Budget(Base):
    """Budget per kategori pengeluaran."""
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(100), nullable=False, unique=True)
    monthly_limit = Column(Float, nullable=False)
    period = Column(String(7), nullable=False)       # Format: YYYY-MM
    created_at = Column(DateTime, server_default=func.now())


class AcademicDocument(Base):
    """Dokumen akademik yang pernah di-generate."""
    __tablename__ = "academic_documents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    doc_type = Column(String(50), nullable=False)    # laprak, makalah, jurnal, essay
    content_markdown = Column(Text, nullable=True)
    word_count = Column(Integer, nullable=True)
    output_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class MarketAlert(Base):
    """Alert harga pasar yang di-set pengguna."""
    __tablename__ = "market_alerts"

    id = Column(Integer, primary_key=True, index=True)
    asset = Column(String(20), nullable=False)       # BTC, ETH, BBCA, dll
    asset_type = Column(String(20), nullable=False)  # crypto, stock, forex
    condition = Column(String(10), nullable=False)   # above, below
    threshold = Column(Float, nullable=False)
    is_active = Column(Integer, default=1)           # 1 = aktif, 0 = nonaktif
    triggered_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class AuditLog(Base):
    """Audit log setiap akses ke data sensitif."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    action = Column(String(100), nullable=False)     # READ, WRITE, DELETE, LOGIN
    resource = Column(String(200), nullable=False)
    details = Column(Text, nullable=True)
    ip_address = Column(String(50), nullable=True)
    created_at = Column(DateTime, server_default=func.now())


# ─── Helpers ─────────────────────────────────────────────────────────────────

def create_all_tables():
    """Buat semua tabel jika belum ada."""
    Base.metadata.create_all(bind=engine)
    logger.info("Database: Semua tabel siap ✓")


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency untuk mendapatkan sesi database."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_context() -> Generator[Session, None, None]:
    """Context manager untuk penggunaan di luar FastAPI (misalnya scheduler)."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        db.close()
