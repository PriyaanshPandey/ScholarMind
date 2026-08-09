"""
Scholar Minds — Chat / Q&A Routes
RAG-powered question answering with streaming support.
Memory-optimized for Jetson Nano 4GB.
"""

import asyncio
import gc
import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from backend.config import OLLAMA_MODEL, TOP_K
from backend.schemas import AskRequest, AskResponse

router = APIRouter(prefix="/api", tags=["chat"])

# Semaphore to limit concurrent LLM calls (Jetson 4GB can't handle parallel inference)
_llm_lock = asyncio.Lock()


@router.post("/ask", response_model=AskResponse)
async def ask_question(req: AskRequest):
    """
    Single-question RAG query.
    Uses a lock to prevent concurrent Ollama calls on memory-constrained Jetson.
    """
    model = req.model or OLLAMA_MODEL
    top_k = req.top_k or TOP_K

    async with _llm_lock:
        try:
            from rag.generator import summarize_question
            from backend.main import get_retriever

            retriever = get_retriever()
            if retriever is None:
                raise HTTPException(
                    status_code=503,
                    detail="Retriever not available. Make sure Ollama is running.",
                )

            # Run blocking RAG in thread pool to keep event loop free
            loop = asyncio.get_event_loop()
            chunks = await loop.run_in_executor(
                None, retriever.query, req.question, top_k, req.source_filter
            )

            if not chunks:
                return AskResponse(
                    question=req.question,
                    answer="No relevant content found. Please upload research papers first.",
                    source_filter=req.source_filter,
                    model=model,
                )

            answer = await loop.run_in_executor(
                None, summarize_question, req.question, chunks, model
            )

            # Free chunks from memory
            del chunks
            gc.collect()

            return AskResponse(
                question=req.question,
                answer=answer,
                source_filter=req.source_filter,
                model=model,
            )

        except HTTPException:
            raise
        except Exception as exc:
            gc.collect()
            raise HTTPException(status_code=500, detail=f"Error generating answer: {exc}")


@router.post("/ask/stream")
async def ask_question_stream(req: AskRequest):
    """
    Streaming RAG query using SSE.
    Lower memory peak — response is streamed chunk by chunk instead of
    building the full string in memory. Ideal for Jetson Nano 4GB.
    """
    model = req.model or OLLAMA_MODEL
    top_k = req.top_k or TOP_K

    async def event_stream():
        async with _llm_lock:
            try:
                from rag.generator import _build_rag_prompt
                from backend.main import get_retriever
                import ollama

                retriever = get_retriever()
                if retriever is None:
                    yield f"data: {json.dumps({'error': 'Retriever not available'})}\n\n"
                    return

                loop = asyncio.get_event_loop()
                chunks = await loop.run_in_executor(
                    None, retriever.query, req.question, top_k, req.source_filter
                )

                if not chunks:
                    yield f"data: {json.dumps({'token': 'No relevant content found. Please upload research papers first.', 'done': True})}\n\n"
                    return

                # Build the prompt
                messages = await loop.run_in_executor(
                    None, _build_rag_prompt, req.question, chunks
                )

                # Free chunks
                del chunks
                gc.collect()

                # Stream from Ollama
                def _ollama_stream():
                    return ollama.chat(model=model, messages=messages, stream=True)

                stream = await loop.run_in_executor(None, _ollama_stream)

                for chunk in stream:
                    token = chunk.get("message", {}).get("content", "")
                    if token:
                        yield f"data: {json.dumps({'token': token, 'done': False})}\n\n"

                yield f"data: {json.dumps({'token': '', 'done': True})}\n\n"

            except Exception as exc:
                yield f"data: {json.dumps({'error': str(exc)})}\n\n"
            finally:
                gc.collect()

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
