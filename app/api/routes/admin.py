"""
Admin API endpoints for ZivAgent.
"""

from fastapi import APIRouter, HTTPException
from typing import Optional

from app.config import get_settings
from app.storage.repositories import (
    user_repository,
    reminder_repository,
    goal_repository,
    transaction_repository,
    conversation_repository,
    rag_document_repository
)
from app.core.rag import rag_retriever
from app.core.reminders.service import reminder_service
from app.core.goals.service import goal_service
from app.core.finance.service import finance_service

settings = get_settings()
router = APIRouter()


@router.get("/health")
async def health_check():
    """
    Health check endpoint.
    """
    return {
        "status": "healthy",
        "app": settings.app_name,
        "model": settings.claude_model
    }


@router.get("/stats")
async def get_stats():
    """
    Get overall system statistics.
    """
    user_id = settings.default_user_id

    return {
        "reminders": reminder_service.get_stats(user_id),
        "goals": goal_service.get_stats(user_id),
        "finance": finance_service.get_stats(user_id),
        "rag": rag_retriever.get_stats(user_id),
        "conversations": {
            "total": conversation_repository.count(user_id)
        }
    }


@router.get("/rag/documents")
async def list_rag_documents(
    document_type: Optional[str] = None,
    limit: int = 50
):
    """
    List RAG documents.
    """
    user_id = settings.default_user_id

    if document_type:
        docs = rag_document_repository.get_by_type(user_id, document_type)
    else:
        docs = rag_document_repository.get_all(user_id)

    docs = docs[:limit]

    return {
        "count": len(docs),
        "documents": [
            {
                "id": d.id,
                "content": d.content,
                "document_type": d.document_type,
                "entities": d.entities,
                "topics": d.topics,
                "importance_score": d.importance_score,
                "created_at": d.created_at.isoformat()
            }
            for d in docs
        ]
    }


@router.post("/rag/search")
async def search_rag(query: str, top_k: int = 5):
    """
    Search RAG documents.
    """
    results = rag_retriever.search(
        query=query,
        user_id=settings.default_user_id,
        top_k=top_k
    )

    return {
        "query": query,
        "count": len(results),
        "results": results
    }


@router.delete("/rag/documents/{document_id}")
async def delete_rag_document(document_id: str):
    """
    Delete a RAG document.
    """
    deleted = rag_retriever.delete_document(document_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")

    return {"success": True, "message": "Document deleted"}


@router.get("/rag/stats")
async def get_rag_stats():
    """
    Get RAG statistics.
    """
    stats = rag_retriever.get_stats(settings.default_user_id)
    return stats


@router.post("/rag/sync")
async def sync_rag():
    """
    Sync RAG documents from JSON to ChromaDB.
    """
    rag_retriever.sync_to_chroma(settings.default_user_id)
    return {"success": True, "message": "RAG synced to ChromaDB"}


@router.get("/user")
async def get_user():
    """
    Get current user info.
    """
    user = user_repository.get_or_create_default(
        settings.default_user_id,
        name="Ziv"
    )

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "timezone": user.timezone,
        "created_at": user.created_at.isoformat()
    }


@router.post("/reset")
async def reset_all():
    """
    Reset all data (for testing).
    """
    from app.storage.json_store import stores

    # Clear all stores
    stores.users.clear()
    stores.reminders.clear()
    stores.goals.clear()
    stores.transactions.clear()
    stores.conversations.clear()
    stores.calendar_events.clear()
    stores.rag_documents.clear()

    # Clear ChromaDB
    from app.core.rag import chroma_client
    chroma_client.clear()

    return {"success": True, "message": "All data reset"}


@router.get("/dashboard")
async def get_dashboard():
    """
    Get dashboard data for admin UI.
    """
    user_id = settings.default_user_id

    # Get upcoming reminders
    upcoming_reminders = reminder_service.get_upcoming(user_id, hours=168)[:5]

    # Get active goals
    active_goals = goal_service.get_active(user_id)[:5]

    # Get recent transactions
    recent_transactions = finance_service.get_all(user_id)[:5]

    # Get monthly summary
    monthly_summary = finance_service.get_summary(user_id, "monthly")

    return {
        "upcoming_reminders": [
            {
                "id": r.id,
                "title": r.title,
                "scheduled_at": r.scheduled_at.isoformat()
            }
            for r in upcoming_reminders
        ],
        "active_goals": [
            {
                "id": g.id,
                "title": g.title,
                "progress": (
                    (g.initial_value - g.target.current_value) /
                    (g.initial_value - g.target.target_value) * 100
                ) if g.target.direction == "decrease" and g.initial_value != g.target.target_value else (
                    (g.target.current_value - g.initial_value) /
                    (g.target.target_value - g.initial_value) * 100
                ) if g.initial_value != g.target.target_value else 100
            }
            for g in active_goals
        ],
        "recent_transactions": [
            {
                "id": t.id,
                "description": t.description,
                "amount": t.amount,
                "type": t.transaction_type.value
            }
            for t in recent_transactions
        ],
        "monthly_summary": {
            "income": monthly_summary.total_income,
            "expenses": monthly_summary.total_expenses,
            "net": monthly_summary.net_savings
        }
    }
