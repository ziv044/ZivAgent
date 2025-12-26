"""
Base repository pattern for data access.
"""

from typing import Generic, TypeVar, List, Optional, Type, Dict, Any
from datetime import datetime
from pydantic import BaseModel

from app.storage.json_store import JSONStore

T = TypeVar('T', bound=BaseModel)
CreateT = TypeVar('CreateT', bound=BaseModel)
UpdateT = TypeVar('UpdateT', bound=BaseModel)


class BaseRepository(Generic[T, CreateT, UpdateT]):
    """
    Base repository providing CRUD operations.
    Subclasses should specify the model type and store.
    """

    def __init__(self, store: JSONStore, model_class: Type[T]):
        self.store = store
        self.model_class = model_class

    def _to_model(self, data: Dict[str, Any]) -> T:
        """Convert dictionary to model instance."""
        return self.model_class(**data)

    def _to_dict(self, model: T) -> Dict[str, Any]:
        """Convert model to dictionary."""
        return model.model_dump()

    def get_all(self, user_id: Optional[str] = None) -> List[T]:
        """Get all records, optionally filtered by user_id."""
        data = self.store.get_all()
        if user_id:
            data = [item for item in data if item.get('user_id') == user_id]
        return [self._to_model(item) for item in data]

    def get_by_id(self, id: str) -> Optional[T]:
        """Get a record by ID."""
        data = self.store.get_by_id(id)
        return self._to_model(data) if data else None

    def find(self, predicate: callable) -> List[T]:
        """Find records matching a predicate."""
        data = self.store.find(predicate)
        return [self._to_model(item) for item in data]

    def find_one(self, predicate: callable) -> Optional[T]:
        """Find first record matching a predicate."""
        data = self.store.find_one(predicate)
        return self._to_model(data) if data else None

    def create(self, data: CreateT, user_id: str) -> T:
        """Create a new record."""
        model = self.model_class(
            user_id=user_id,
            **data.model_dump()
        )
        self.store.create(self._to_dict(model))
        return model

    def update(self, id: str, updates: UpdateT) -> Optional[T]:
        """Update a record."""
        # Filter out None values
        update_data = {k: v for k, v in updates.model_dump().items() if v is not None}
        update_data['updated_at'] = datetime.now()

        result = self.store.update(id, update_data)
        return self._to_model(result) if result else None

    def delete(self, id: str) -> bool:
        """Delete a record."""
        return self.store.delete(id)

    def count(self, user_id: Optional[str] = None) -> int:
        """Count records."""
        if user_id:
            return self.store.count(lambda x: x.get('user_id') == user_id)
        return self.store.count()
