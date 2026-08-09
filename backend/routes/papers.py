"""
Scholar Minds — Paper Management Routes
Upload, list, delete research papers.
Memory-optimized for Jetson Nano 4GB.
"""

import gc
import os
from datetime import datetime

from fastapi import APIRouter, UploadFile, File, HTTPException

from backend.config import PAPERS_DIR, MAX_UPLOAD_SIZE_MB
from backend.schemas import PaperMeta, PaperListResponse, PaperUploadResponse, PaperDeleteResponse

router = APIRouter(prefix="/api/papers", tags=["papers"])

# In-memory paper metadata (lightweight, no DB needed for this)
_papers_registry: list[dict] = []


def get_papers_registry() -> list[dict]:
    """Access the papers registry."""
    return _papers_registry


@router.post("/upload", response_model=PaperUploadResponse)
async def upload_paper(file: UploadFile = File(...)):
    """
    Upload a PDF, parse → chunk → embed → index into ChromaDB.
    Memory-optimized: eager GC after processing, file size limit enforced.
    """
    # Validate file type
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    # Check for duplicate
    existing_names = {p["name"] for p in _papers_registry}
    if file.filename in existing_names:
        return PaperUploadResponse(
            success=False,
            message=f"'{file.filename}' is already in the library.",
        )

    # Read file content with size check
    content = await file.read()
    size_mb = len(content) / (1024 * 1024)
    if size_mb > MAX_UPLOAD_SIZE_MB:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({size_mb:.1f}MB). Max allowed: {MAX_UPLOAD_SIZE_MB}MB for Jetson 4GB.",
        )

    # Save file to disk
    dest = os.path.join(PAPERS_DIR, file.filename)
    try:
        with open(dest, "wb") as f:
            f.write(content)
    finally:
        # Free the upload content from memory immediately
        del content
        gc.collect()

    # Parse, chunk, and index
    try:
        from rag.pdf_parser import read_pdf
        from rag.chunking import make_chunks
        from backend.main import get_retriever

        pages = read_pdf(dest)
        docs = [{"source": file.filename, "text": p["text"], "page": p["page"]} for p in pages]
        chunks = make_chunks(docs)

        # Free parsed pages from memory
        del pages, docs
        gc.collect()

        retriever = get_retriever()
        if retriever:
            retriever.index_chunks(chunks)

        meta = {
            "name": file.filename,
            "upload_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "num_chunks": len(chunks),
            "num_pages": len(set(c.page for c in chunks)),
            "path": dest,
        }

        # Free chunks from memory
        del chunks
        gc.collect()

        _papers_registry.append(meta)

        return PaperUploadResponse(
            success=True,
            message=f"'{file.filename}' processed successfully.",
            paper=PaperMeta(**meta),
        )

    except Exception as exc:
        # Cleanup on failure
        if os.path.exists(dest):
            os.remove(dest)
        gc.collect()
        raise HTTPException(status_code=500, detail=f"Failed to process PDF: {exc}")


@router.get("", response_model=PaperListResponse)
async def list_papers():
    """List all uploaded papers with metadata."""
    papers = [PaperMeta(**p) for p in _papers_registry]
    return PaperListResponse(papers=papers, total=len(papers))


@router.delete("/{paper_name}", response_model=PaperDeleteResponse)
async def delete_paper(paper_name: str):
    """Delete a paper from library and ChromaDB index."""
    # Find paper in registry
    found_idx = None
    for i, p in enumerate(_papers_registry):
        if p["name"] == paper_name:
            found_idx = i
            break

    if found_idx is None:
        raise HTTPException(status_code=404, detail=f"Paper '{paper_name}' not found.")

    paper = _papers_registry[found_idx]

    # Remove from ChromaDB
    try:
        from backend.main import get_retriever
        retriever = get_retriever()
        if retriever:
            retriever._collection.delete(where={"source": paper_name})
    except Exception:
        pass

    # Remove file from disk
    try:
        if paper.get("path") and os.path.exists(paper["path"]):
            os.remove(paper["path"])
    except Exception:
        pass

    # Remove from registry
    _papers_registry.pop(found_idx)
    gc.collect()

    return PaperDeleteResponse(
        success=True,
        message=f"'{paper_name}' deleted successfully.",
    )
