"""
Scholar Minds — Report Generation Routes
Full research report pipeline: plan questions → retrieve → summarize → compile.
"""

import asyncio
import gc

from fastapi import APIRouter, HTTPException

from backend.config import OLLAMA_MODEL, TOP_K
from backend.schemas import ReportRequest, ReportResponse, ReportSection

router = APIRouter(prefix="/api", tags=["report"])


@router.post("/report", response_model=ReportResponse)
async def generate_report(req: ReportRequest):
    """
    Generate a full research report.
    This is a heavy operation — uses LLM multiple times.
    """
    model = req.model or OLLAMA_MODEL
    top_k = req.top_k or TOP_K

    try:
        from rag.generator import plan_questions, summarize_question, compile_report
        from backend.main import get_retriever

        retriever = get_retriever()
        if retriever is None:
            raise HTTPException(
                status_code=503,
                detail="Retriever not available. Make sure Ollama is running.",
            )

        loop = asyncio.get_event_loop()

        # Step 1: Plan sub-questions
        questions = await loop.run_in_executor(
            None, plan_questions, req.topic, model, req.num_questions
        )

        # Step 2: Retrieve and summarize each question
        sections = []
        for q in questions:
            hits = await loop.run_in_executor(
                None, retriever.query, q, top_k, None
            )
            ans = await loop.run_in_executor(
                None, summarize_question, q, hits, model
            )
            sections.append({"question": q, "answer": ans})

            # Free intermediate results
            del hits
            gc.collect()

        # Step 3: Compile final report
        report_text = await loop.run_in_executor(
            None, compile_report, req.topic, sections, model
        )

        gc.collect()

        return ReportResponse(
            topic=req.topic,
            sections=[ReportSection(**s) for s in sections],
            report=report_text,
            model=model,
        )

    except HTTPException:
        raise
    except Exception as exc:
        gc.collect()
        raise HTTPException(status_code=500, detail=f"Report generation failed: {exc}")
