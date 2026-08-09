"""
Scholar Minds — Backend Configuration
Environment-based config optimized for Jetson Nano 4GB.
"""

import os
from pathlib import Path


# ── Project Paths ────────────────────────────────────────────────────────
ROOT_DIR = Path(__file__).resolve().parent.parent
CHROMA_DIR = str(ROOT_DIR / "chroma_db")
PAPERS_DIR = str(ROOT_DIR / "uploaded_papers")
CHATS_FILE = str(ROOT_DIR / "saved_chats.json")

# Ensure directories exist
os.makedirs(PAPERS_DIR, exist_ok=True)
os.makedirs(CHROMA_DIR, exist_ok=True)

# ── Model Config ─────────────────────────────────────────────────────────
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")

# ── RAG Config ───────────────────────────────────────────────────────────
TOP_K = int(os.getenv("TOP_K", "5"))
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1500"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "500"))

# ── Memory Optimization (Jetson Nano 4GB) ────────────────────────────────
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "20"))
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "1"))  # 1 = one at a time, safest for 4GB

# ── Server Config ────────────────────────────────────────────────────────
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))
