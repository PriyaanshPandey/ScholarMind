"""
Scholar Minds — Saved Chats Routes
Persist and retrieve chat sessions as JSON.
"""

import json
import os
from datetime import datetime

from fastapi import APIRouter, HTTPException

from backend.config import CHATS_FILE
from backend.schemas import (
    ChatSaveRequest,
    ChatListResponse,
    ChatDeleteResponse,
    SavedChat,
    ChatMessage,
)

router = APIRouter(prefix="/api/chats", tags=["saved_chats"])


def _load_chats() -> list:
    """Load saved chats from disk."""
    if os.path.exists(CHATS_FILE):
        try:
            with open(CHATS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def _save_chats(chats: list) -> None:
    """Write chats to disk."""
    try:
        with open(CHATS_FILE, "w", encoding="utf-8") as f:
            json.dump(chats, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


@router.post("/save")
async def save_chat(req: ChatSaveRequest):
    """Save a chat session."""
    chats = _load_chats()
    chat_data = {
        "name": req.name,
        "messages": [m.model_dump() for m in req.messages],
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    chats.append(chat_data)
    _save_chats(chats)
    return {"success": True, "message": f"Chat '{req.name}' saved.", "index": len(chats) - 1}


@router.get("", response_model=ChatListResponse)
async def list_chats():
    """List all saved chats."""
    chats = _load_chats()
    saved = []
    for c in chats:
        messages = [ChatMessage(**m) for m in c.get("messages", [])]
        saved.append(SavedChat(
            name=c.get("name", "Unnamed"),
            messages=messages,
            timestamp=c.get("timestamp", ""),
        ))
    return ChatListResponse(chats=saved, total=len(saved))


@router.delete("/{index}", response_model=ChatDeleteResponse)
async def delete_chat(index: int):
    """Delete a saved chat by index."""
    chats = _load_chats()
    if index < 0 or index >= len(chats):
        raise HTTPException(status_code=404, detail=f"Chat at index {index} not found.")

    removed = chats.pop(index)
    _save_chats(chats)
    return ChatDeleteResponse(
        success=True,
        message=f"Chat '{removed.get('name', '')}' deleted.",
    )
