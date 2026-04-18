#!/usr/bin/env python3
"""
NEXUS AI SUITE — run.py
Script untuk menjalankan backend + frontend secara bersamaan.
"""

import subprocess
import sys
import os
import time
import signal

processes = []

def signal_handler(sig, frame):
    print("\n\n🛑 Menghentikan NEXUS AI SUITE...")
    for p in processes:
        p.terminate()
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


def check_dependencies():
    """Cek apakah dependencies penting sudah terinstall."""
    missing = []
    try:
        import fastapi
    except ImportError:
        missing.append("fastapi")
    try:
        import streamlit
    except ImportError:
        missing.append("streamlit")
    try:
        import groq
    except ImportError:
        missing.append("groq")
    
    if missing:
        print(f"❌ Package belum terinstall: {', '.join(missing)}")
        print("   Jalankan: pip install -r requirements.txt")
        sys.exit(1)
    print("✅ Dependencies OK")


def check_env():
    """Cek file .env."""
    if not os.path.exists(".env"):
        print("⚠️  File .env tidak ditemukan!")
        print("   Jalankan: cp .env.example .env")
        print("   Lalu isi API keys di file .env")
        response = input("Lanjutkan tanpa .env? [y/N]: ")
        if response.lower() != 'y':
            sys.exit(1)
    else:
        print("✅ File .env ditemukan")


def main():
    print("=" * 60)
    print("  🧠 NEXUS AI SUITE v1.0.0")
    print("  AI Multi-Agent Personal Productivity Platform")
    print("=" * 60)
    print()
    
    check_env()
    check_dependencies()
    
    print()
    print("🚀 Menjalankan services...")
    print()

    # Start FastAPI backend
    backend_cmd = [
        sys.executable, "-m", "uvicorn",
        "backend.main:app",
        "--host", "127.0.0.1",
        "--port", "8000",
        "--reload"
    ]
    
    print("▶ Starting FastAPI Backend (port 8000)...")
    backend = subprocess.Popen(
        backend_cmd,
        cwd=os.path.dirname(os.path.abspath(__file__)),
    )
    processes.append(backend)
    
    # Tunggu backend ready
    time.sleep(3)
    
    # Start Streamlit frontend
    frontend_cmd = [
        sys.executable, "-m", "streamlit", "run",
        "frontend/app.py",
        "--server.port", "8501",
        "--server.address", "127.0.0.1",
        "--server.headless", "true",
        "--theme.base", "dark",
    ]
    
    print("▶ Starting Streamlit Frontend (port 8501)...")
    frontend = subprocess.Popen(
        frontend_cmd,
        cwd=os.path.dirname(os.path.abspath(__file__)),
    )
    processes.append(frontend)
    
    time.sleep(2)
    
    print()
    print("=" * 60)
    print("✅ NEXUS AI SUITE SIAP!")
    print()
    print("  🌐 Frontend:  http://localhost:8501")
    print("  🔌 Backend:   http://localhost:8000")
    print("  📚 API Docs:  http://localhost:8000/docs")
    print()
    print("  Tekan Ctrl+C untuk berhenti")
    print("=" * 60)
    
    # Tunggu sampai ada proses yang selesai/error
    try:
        while True:
            for p in processes:
                if p.poll() is not None:
                    print(f"\n⚠️ Salah satu service berhenti (code: {p.returncode})")
                    signal_handler(None, None)
            time.sleep(2)
    except KeyboardInterrupt:
        signal_handler(None, None)


if __name__ == "__main__":
    main()
