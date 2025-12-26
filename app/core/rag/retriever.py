"""
RAG retriever for semantic search and document management.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime

from app.core.rag.chroma_client import chroma_client
from app.storage.repositories import rag_document_repository
from app.models.conversation import RAGDocument, RAGDocumentCreate
from app.config import get_settings

settings = get_settings()


class RAGRetriever:
    """
    Retriever for RAG operations.
    Combines ChromaDB for semantic search with JSON storage for metadata.
    """

    def __init__(self):
        self.chroma = chroma_client
        self.repo = rag_document_repository

    def add_document(
        self,
        content: str,
        document_type: str,
        user_id: str,
        entities: List[str] = None,
        topics: List[str] = None,
        importance_score: float = 0.5,
        source_conversation_id: Optional[str] = None
    ) -> RAGDocument:
        """
        Add a document to both vector store and JSON storage.

        Args:
            content: Document text
            document_type: Type of document (user_fact, preference, etc.)
            user_id: User ID
            entities: Named entities in content
            topics: Relevant topics
            importance_score: Importance score 0-1
            source_conversation_id: Source conversation if any

        Returns:
            Created RAGDocument
        """
        # Create in JSON storage first
        doc_create = RAGDocumentCreate(
            content=content,
            document_type=document_type,
            entities=entities or [],
            topics=topics or [],
            importance_score=importance_score,
            source_conversation_id=source_conversation_id
        )

        doc = self.repo.create(doc_create, user_id)

        # Add to ChromaDB for semantic search
        metadata = {
            "user_id": user_id,
            "document_type": document_type,
            "importance_score": importance_score,
            "entities": entities or [],
            "topics": topics or [],
            "created_at": doc.created_at.isoformat()
        }

        self.chroma.add_document(doc.id, content, metadata)

        return doc

    def search(
        self,
        query: str,
        user_id: str,
        top_k: int = None,
        document_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant documents.

        Args:
            query: Search query
            user_id: User ID to filter by
            top_k: Number of results (default from settings)
            document_type: Optional type filter

        Returns:
            List of matching documents with scores
        """
        if top_k is None:
            top_k = settings.rag_top_k

        where = {}
        if document_type:
            where["document_type"] = document_type

        results = self.chroma.search(
            query=query,
            n_results=top_k,
            where=where if where else None,
            user_id=user_id
        )

        # Enrich with full document data from JSON storage
        enriched_results = []
        for result in results:
            doc = self.repo.get_by_id(result["id"])
            if doc and doc.is_active:
                enriched_results.append({
                    "id": doc.id,
                    "content": doc.content,
                    "document_type": doc.document_type,
                    "entities": doc.entities,
                    "topics": doc.topics,
                    "importance_score": doc.importance_score,
                    "created_at": doc.created_at.isoformat(),
                    "relevance_score": 1 - result.get("distance", 0)  # Convert distance to similarity
                })

        return enriched_results

    def get_context_for_query(
        self,
        query: str,
        user_id: str,
        max_tokens: int = 2000
    ) -> str:
        """
        Get relevant context for a query, formatted for prompt injection.

        Args:
            query: The user's query
            user_id: User ID
            max_tokens: Approximate max tokens for context

        Returns:
            Formatted context string
        """
        results = self.search(query, user_id, top_k=10)

        if not results:
            return ""

        # Sort by relevance and importance
        results.sort(
            key=lambda x: x["relevance_score"] * 0.7 + x["importance_score"] * 0.3,
            reverse=True
        )

        # Build context string
        context_parts = []
        estimated_tokens = 0

        for result in results:
            entry = f"[{result['document_type']}] {result['content']}"
            # Rough token estimate (4 chars per token)
            entry_tokens = len(entry) // 4

            if estimated_tokens + entry_tokens > max_tokens:
                break

            context_parts.append(entry)
            estimated_tokens += entry_tokens

        return "\n".join(context_parts)

    def delete_document(self, doc_id: str) -> bool:
        """
        Delete a document from both stores.

        Args:
            doc_id: Document ID

        Returns:
            True if deleted
        """
        # Delete from ChromaDB
        self.chroma.delete_document(doc_id)

        # Mark as inactive in JSON storage
        return self.repo.delete(doc_id)

    def update_document(
        self,
        doc_id: str,
        content: str,
        user_id: str
    ) -> Optional[RAGDocument]:
        """
        Update a document (creates new version, marks old as superseded).

        Args:
            doc_id: Old document ID
            content: New content
            user_id: User ID

        Returns:
            New document if created
        """
        old_doc = self.repo.get_by_id(doc_id)
        if not old_doc:
            return None

        # Create new document
        new_doc = self.add_document(
            content=content,
            document_type=old_doc.document_type,
            user_id=user_id,
            entities=old_doc.entities,
            topics=old_doc.topics,
            importance_score=old_doc.importance_score
        )

        # Mark old as superseded
        self.repo.supersede(doc_id, new_doc)
        self.chroma.delete_document(doc_id)

        return new_doc

    def get_all_for_user(self, user_id: str) -> List[RAGDocument]:
        """Get all active documents for a user."""
        return self.repo.get_all(user_id)

    def get_stats(self, user_id: str) -> Dict[str, Any]:
        """Get statistics about user's documents."""
        counts = self.repo.count_by_type(user_id)
        total = self.repo.count(user_id)

        return {
            "total_documents": total,
            "by_type": counts,
            "vector_store_count": self.chroma.count(user_id)
        }

    def sync_to_chroma(self, user_id: str):
        """
        Sync all JSON documents to ChromaDB.
        Useful after data migration or if ChromaDB gets out of sync.
        """
        docs = self.repo.get_all(user_id)

        for doc in docs:
            metadata = {
                "user_id": user_id,
                "document_type": doc.document_type,
                "importance_score": doc.importance_score,
                "entities": doc.entities,
                "topics": doc.topics,
                "created_at": doc.created_at.isoformat()
            }

            try:
                self.chroma.add_document(doc.id, doc.content, metadata)
            except Exception:
                # Already exists, update it
                self.chroma.update_document(doc.id, doc.content, metadata)


# Singleton instance
rag_retriever = RAGRetriever()
