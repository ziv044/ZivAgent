"""
Chat API endpoints for ZivAgent.
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import json
import asyncio

from app.config import get_settings
from app.core.agent import get_agent
from app.storage.repositories import conversation_repository

settings = get_settings()
router = APIRouter()


class ChatMessage(BaseModel):
    """Request body for chat messages."""
    message: str
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    """Response for chat messages."""
    response: str
    conversation_id: str
    tool_results: List[Dict[str, Any]] = []


@router.post("/message", response_model=ChatResponse)
async def send_message(chat: ChatMessage):
    """
    Send a message to the agent and get a response.
    """
    agent = get_agent(settings.default_user_id)

    result = agent.process_message_sync(
        user_message=chat.message,
        conversation_id=chat.conversation_id
    )

    return ChatResponse(
        response=result["response"],
        conversation_id=result["conversation_id"],
        tool_results=result.get("tool_results", [])
    )


@router.post("/stream")
async def stream_message(chat: ChatMessage):
    """
    Stream a response from the agent using Server-Sent Events.
    """
    agent = get_agent(settings.default_user_id)

    async def generate():
        try:
            async for chunk in agent.process_message(
                user_message=chat.message,
                conversation_id=chat.conversation_id
            ):
                yield f"data: {json.dumps({'text': chunk})}\n\n"

            # Send conversation_id at the end
            yield f"data: {json.dumps({'done': True, 'conversation_id': agent.conversation_id})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@router.get("/conversations")
async def list_conversations(limit: int = 20, offset: int = 0):
    """
    List all conversations for the current user.
    """
    conversations = conversation_repository.get_all(settings.default_user_id)

    # Apply pagination
    paginated = conversations[offset:offset + limit]

    return {
        "total": len(conversations),
        "conversations": [
            {
                "id": c.id,
                "title": c.title or "New conversation",
                "started_at": c.started_at.isoformat(),
                "last_message_at": c.last_message_at.isoformat(),
                "message_count": c.message_count,
                "is_active": c.is_active
            }
            for c in paginated
        ]
    }


@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    """
    Get a specific conversation with all messages.
    """
    conversation = conversation_repository.get_by_id(conversation_id)

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {
        "id": conversation.id,
        "title": conversation.title,
        "started_at": conversation.started_at.isoformat(),
        "last_message_at": conversation.last_message_at.isoformat(),
        "is_active": conversation.is_active,
        "messages": [
            {
                "id": m.id,
                "role": m.role.value,
                "content": m.content,
                "timestamp": m.timestamp.isoformat(),
                "tool_calls": [tc.model_dump() for tc in m.tool_calls] if m.tool_calls else None
            }
            for m in conversation.messages
        ]
    }


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """
    Delete a conversation.
    """
    deleted = conversation_repository.delete(conversation_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {"success": True, "message": "Conversation deleted"}


@router.post("/conversations/{conversation_id}/close")
async def close_conversation(conversation_id: str):
    """
    Close a conversation (mark as inactive).
    """
    conversation = conversation_repository.close(conversation_id)

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {"success": True, "message": "Conversation closed"}
