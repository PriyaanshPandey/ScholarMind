"""
Scholar Minds — Health & Memory Monitoring Routes
Jetson Nano par RAM usage track karne ke liye.
"""

import gc
import os

from fastapi import APIRouter

from backend.config import OLLAMA_MODEL, EMBED_MODEL
from backend.schemas import HealthResponse, MemoryResponse

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Check if Ollama and ChromaDB are accessible."""
    result = HealthResponse(
        model=OLLAMA_MODEL,
        embed_model=EMBED_MODEL,
    )

    # Check Ollama
    try:
        import ollama
        ollama.list()
        result.ollama = True
    except Exception:
        result.ollama = False

    # Check ChromaDB
    try:
        from backend.main import get_retriever
        retriever = get_retriever()
        if retriever is not None:
            result.chromadb = True
    except Exception:
        result.chromadb = False

    result.status = "ok" if (result.ollama and result.chromadb) else "degraded"
    return result


@router.get("/memory", response_model=MemoryResponse)
async def memory_usage():
    """Return current RAM usage — critical for Jetson Nano 4GB monitoring."""
    # Force garbage collection before reporting
    gc.collect()

    try:
        # Try psutil first (most accurate)
        import psutil
        mem = psutil.virtual_memory()
        return MemoryResponse(
            ram_total_mb=round(mem.total / (1024 * 1024), 1),
            ram_used_mb=round(mem.used / (1024 * 1024), 1),
            ram_free_mb=round(mem.available / (1024 * 1024), 1),
            ram_percent=mem.percent,
        )
    except ImportError:
        pass

    # Fallback: read /proc/meminfo (Linux/Jetson)
    try:
        with open("/proc/meminfo", "r") as f:
            lines = f.readlines()
        mem_info = {}
        for line in lines:
            parts = line.split(":")
            if len(parts) == 2:
                key = parts[0].strip()
                val = parts[1].strip().split()[0]  # value in kB
                mem_info[key] = int(val)

        total = mem_info.get("MemTotal", 0) / 1024
        free = mem_info.get("MemAvailable", mem_info.get("MemFree", 0)) / 1024
        used = total - free
        percent = (used / total * 100) if total > 0 else 0

        return MemoryResponse(
            ram_total_mb=round(total, 1),
            ram_used_mb=round(used, 1),
            ram_free_mb=round(free, 1),
            ram_percent=round(percent, 1),
        )
    except Exception:
        return MemoryResponse()


@router.post("/gc")
async def force_gc():
    """Force garbage collection — useful on Jetson when memory is tight."""
    collected = gc.collect()
    return {"collected_objects": collected}
