"""
Scholar Minds — FastAPI Backend
Main application entry point optimized for NVIDIA Jetson Nano 4GB.

Run:
    python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --workers 1
"""

import gc
import sys
import logging
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Ensure project root is on the path so 'rag' package is importable
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import CORS_ORIGINS, CHROMA_DIR, EMBED_MODEL

# ── Logging ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("scholar-minds")

# ── Singleton Retriever ──────────────────────────────────────────────────
# Initialized once at startup, reused for all requests.
# Avoids repeated ChromaDB client creation = less memory on Jetson 4GB.
_retriever = None


def get_retriever():
    """Get the singleton ChromaRetriever instance."""
    return _retriever


# ── Lifespan (startup / shutdown) ────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize resources at startup, cleanup at shutdown."""
    global _retriever

    logger.info("🚀 Starting Scholar Minds Backend...")
    logger.info(f"   ChromaDB dir: {CHROMA_DIR}")
    logger.info(f"   Embed model : {EMBED_MODEL}")

    # Create retriever once
    try:
        from rag.retriever import ChromaRetriever
        _retriever = ChromaRetriever(
            persist_dir=CHROMA_DIR,
            collection_name="papers",
            embed_model=EMBED_MODEL,
        )
        logger.info("✅ ChromaDB retriever initialized")
    except Exception as exc:
        logger.error(f"❌ Failed to init retriever: {exc}")
        _retriever = None

    gc.collect()
    logger.info("✅ Server ready!")

    yield

    # Shutdown cleanup
    logger.info("🛑 Shutting down...")
    _retriever = None
    gc.collect()
    logger.info("👋 Goodbye!")


# ── FastAPI App ──────────────────────────────────────────────────────────
app = FastAPI(
    title="Scholar Minds API",
    description="Offline Research Paper RAG Engine — optimized for Jetson Nano 4GB",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ─────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Global Exception Handler ────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    gc.collect()
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {str(exc)}"},
    )


# ── Register Routers ────────────────────────────────────────────────────
from backend.routes.health import router as health_router
from backend.routes.papers import router as papers_router
from backend.routes.chat import router as chat_router
from backend.routes.report import router as report_router
from backend.routes.saved_chats import router as saved_chats_router

app.include_router(health_router)
app.include_router(papers_router)
app.include_router(chat_router)
app.include_router(report_router)
app.include_router(saved_chats_router)


# ── Root ─────────────────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {
        "app": "Scholar Minds API",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "running",
    }
