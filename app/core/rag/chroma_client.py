"""
ChromaDB client for vector storage and retrieval.
"""

import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional

from app.config import get_settings, CHROMA_DIR

settings = get_settings()


class ChromaClient:
    """Wrapper for ChromaDB operations."""

    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=str(CHROMA_DIR),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        self._collection = None

    @property
    def collection(self):
        """Get or create the main collection."""
        if self._collection is None:
            self._collection = self.client.get_or_create_collection(
                name=settings.rag_collection_name,
                metadata={"hnsw:space": "cosine"}
            )
        return self._collection

    def add_document(
        self,
        doc_id: str,
        content: str,
        metadata: Dict[str, Any]
    ):
        """
        Add a document to the collection.

        Args:
            doc_id: Unique document ID
            content: Document text content
            metadata: Document metadata (must be flat dict with string/int/float/bool values)
        """
        # Flatten metadata for ChromaDB (only supports primitive types)
        flat_metadata = {}
        for key, value in metadata.items():
            if isinstance(value, (str, int, float, bool)):
                flat_metadata[key] = value
            elif isinstance(value, list):
                flat_metadata[key] = ",".join(str(v) for v in value)
            else:
                flat_metadata[key] = str(value)

        self.collection.add(
            ids=[doc_id],
            documents=[content],
            metadatas=[flat_metadata]
        )

    def update_document(
        self,
        doc_id: str,
        content: str,
        metadata: Dict[str, Any]
    ):
        """Update an existing document."""
        flat_metadata = {}
        for key, value in metadata.items():
            if isinstance(value, (str, int, float, bool)):
                flat_metadata[key] = value
            elif isinstance(value, list):
                flat_metadata[key] = ",".join(str(v) for v in value)
            else:
                flat_metadata[key] = str(value)

        self.collection.update(
            ids=[doc_id],
            documents=[content],
            metadatas=[flat_metadata]
        )

    def delete_document(self, doc_id: str):
        """Delete a document from the collection."""
        try:
            self.collection.delete(ids=[doc_id])
        except Exception:
            pass  # Ignore if not found

    def search(
        self,
        query: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents.

        Args:
            query: Search query text
            n_results: Number of results to return
            where: Optional filter conditions
            user_id: Optional user ID filter

        Returns:
            List of matching documents with scores
        """
        # Build where clause
        where_clause = where or {}
        if user_id:
            where_clause["user_id"] = user_id

        kwargs = {
            "query_texts": [query],
            "n_results": min(n_results, self.collection.count() or 1)
        }

        if where_clause:
            kwargs["where"] = where_clause

        try:
            results = self.collection.query(**kwargs)
        except Exception as e:
            # Collection might be empty
            return []

        # Format results
        documents = []
        if results and results['ids'] and results['ids'][0]:
            for i, doc_id in enumerate(results['ids'][0]):
                doc = {
                    "id": doc_id,
                    "content": results['documents'][0][i] if results['documents'] else "",
                    "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                    "distance": results['distances'][0][i] if results['distances'] else 0
                }
                documents.append(doc)

        return documents

    def get_by_id(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific document by ID."""
        try:
            results = self.collection.get(ids=[doc_id])
            if results and results['ids']:
                return {
                    "id": results['ids'][0],
                    "content": results['documents'][0] if results['documents'] else "",
                    "metadata": results['metadatas'][0] if results['metadatas'] else {}
                }
        except Exception:
            pass
        return None

    def count(self, user_id: Optional[str] = None) -> int:
        """Count documents in collection."""
        if user_id:
            # ChromaDB doesn't support count with where clause easily
            # So we do a large query and count
            results = self.search("", n_results=10000, user_id=user_id)
            return len(results)
        return self.collection.count()

    def clear(self):
        """Clear all documents from collection."""
        self.client.delete_collection(settings.rag_collection_name)
        self._collection = None


# Singleton instance
chroma_client = ChromaClient()
