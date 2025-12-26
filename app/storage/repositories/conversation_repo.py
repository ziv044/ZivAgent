"""
Conversation and RAG document repositories.
"""

from typing import List, Optional
from datetime import datetime

from app.storage.json_store import stores
from app.models.conversation import (
    Conversation, ConversationCreate, Message, MessageCreate, MessageRole,
    RAGDocument, RAGDocumentCreate
)


class ConversationRepository:
    """Repository for Conversation entity."""

    def __init__(self):
        self.store = stores.conversations

    def get_by_id(self, id: str) -> Optional[Conversation]:
        """Get conversation by ID."""
        data = self.store.get_by_id(id)
        return Conversation(**data) if data else None

    def get_all(self, user_id: str) -> List[Conversation]:
        """Get all conversations for a user, newest first."""
        data = self.store.find(lambda x: x.get('user_id') == user_id)
        conversations = [Conversation(**item) for item in data]
        conversations.sort(key=lambda x: x.last_message_at, reverse=True)
        return conversations

    def get_active(self, user_id: str) -> Optional[Conversation]:
        """Get the most recent active conversation."""
        data = self.store.find(
            lambda x: x.get('user_id') == user_id and x.get('is_active')
        )
        if not data:
            return None

        # Sort by last_message_at and return newest
        conversations = [Conversation(**item) for item in data]
        conversations.sort(key=lambda x: x.last_message_at, reverse=True)
        return conversations[0] if conversations else None

    def create(self, user_id: str, title: Optional[str] = None) -> Conversation:
        """Create a new conversation."""
        conversation = Conversation(user_id=user_id, title=title)
        self.store.create(conversation.model_dump())
        return conversation

    def add_message(self, conversation_id: str, message: Message) -> Optional[Conversation]:
        """Add a message to a conversation."""
        conversation = self.get_by_id(conversation_id)
        if not conversation:
            return None

        messages = conversation.messages + [message]

        # Auto-generate title from first user message if not set
        title = conversation.title
        if not title and message.role == MessageRole.USER:
            title = message.content[:50] + ("..." if len(message.content) > 50 else "")

        result = self.store.update(conversation_id, {
            'messages': [m.model_dump() for m in messages],
            'last_message_at': datetime.now(),
            'message_count': len(messages),
            'title': title
        })

        return Conversation(**result) if result else None

    def update_context(self, conversation_id: str, context: dict) -> Optional[Conversation]:
        """Update conversation's active context."""
        result = self.store.update(conversation_id, {
            'active_context': context
        })
        return Conversation(**result) if result else None

    def close(self, conversation_id: str) -> Optional[Conversation]:
        """Close a conversation."""
        result = self.store.update(conversation_id, {
            'is_active': False
        })
        return Conversation(**result) if result else None

    def delete(self, id: str) -> bool:
        """Delete a conversation."""
        return self.store.delete(id)

    def count(self, user_id: str) -> int:
        """Count conversations for a user."""
        return self.store.count(lambda x: x.get('user_id') == user_id)


class RAGDocumentRepository:
    """Repository for RAG documents."""

    def __init__(self):
        self.store = stores.rag_documents

    def get_by_id(self, id: str) -> Optional[RAGDocument]:
        """Get document by ID."""
        data = self.store.get_by_id(id)
        return RAGDocument(**data) if data else None

    def get_all(self, user_id: str) -> List[RAGDocument]:
        """Get all documents for a user."""
        data = self.store.find(
            lambda x: x.get('user_id') == user_id and x.get('is_active')
        )
        return [RAGDocument(**item) for item in data]

    def get_by_type(self, user_id: str, document_type: str) -> List[RAGDocument]:
        """Get documents by type."""
        data = self.store.find(
            lambda x: x.get('user_id') == user_id and
                      x.get('document_type') == document_type and
                      x.get('is_active')
        )
        return [RAGDocument(**item) for item in data]

    def create(self, data: RAGDocumentCreate, user_id: str) -> RAGDocument:
        """Create a new RAG document."""
        doc = RAGDocument(user_id=user_id, **data.model_dump())
        self.store.create(doc.model_dump())
        return doc

    def supersede(self, old_id: str, new_doc: RAGDocument) -> RAGDocument:
        """Mark an old document as superseded by a new one."""
        self.store.update(old_id, {
            'is_active': False,
            'superseded_by': new_doc.id,
            'updated_at': datetime.now()
        })
        return new_doc

    def delete(self, id: str) -> bool:
        """Delete (deactivate) a document."""
        result = self.store.update(id, {
            'is_active': False,
            'updated_at': datetime.now()
        })
        return result is not None

    def search_by_content(self, user_id: str, query: str) -> List[RAGDocument]:
        """Simple text search in document content."""
        query_lower = query.lower()
        data = self.store.find(
            lambda x: x.get('user_id') == user_id and
                      x.get('is_active') and
                      query_lower in x.get('content', '').lower()
        )
        return [RAGDocument(**item) for item in data]

    def count(self, user_id: str) -> int:
        """Count active documents for a user."""
        return self.store.count(
            lambda x: x.get('user_id') == user_id and x.get('is_active')
        )

    def count_by_type(self, user_id: str) -> dict:
        """Count documents by type."""
        data = self.store.find(
            lambda x: x.get('user_id') == user_id and x.get('is_active')
        )
        counts = {}
        for item in data:
            doc_type = item.get('document_type', 'unknown')
            counts[doc_type] = counts.get(doc_type, 0) + 1
        return counts


# Singleton instances
conversation_repository = ConversationRepository()
rag_document_repository = RAGDocumentRepository()
